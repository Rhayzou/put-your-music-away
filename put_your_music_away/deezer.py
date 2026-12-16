"""Ask Deezer's public API whether a track belongs to an album, EP or single."""
import json
import threading
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

from .metadata import leading_number, normalize

API = "https://api.deezer.com/"
RELEASE_ORDER = ["album", "ep", "single"]  # most preferred first
WORKERS = 4
# Delay between two requests: about 42 per 5 seconds (Deezer allows 50)
INTERVAL = 0.12
RETRY_DELAYS = (0, 5, 10)
GIVE_UP_AFTER = 10  # consecutive failures


def query(**fields):
    """Deezer's advanced search syntax: artist:"..." track:"..." """
    return " ".join('%s:"%s"' % (key, value.replace('"', " "))
                    for key, value in fields.items())


class Deezer:
    """Small cached, rate-limited client. Safe to use from several threads."""

    def __init__(self, cache_file, log=lambda key, **details: None):
        self.cache_file = cache_file
        self.log = log
        self._lock = threading.Lock()
        self._next_slot = 0.0
        try:
            self.cache = json.loads(cache_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.cache = {}

    def save(self):
        """Write next to the file first, so the cache is never half-written."""
        temporary = self.cache_file.with_suffix(".tmp")
        temporary.write_text(json.dumps(dict(self.cache)), encoding="utf-8")
        temporary.replace(self.cache_file)

    def _wait_turn(self):
        with self._lock:
            now = time.monotonic()
            start = max(now, self._next_slot)
            self._next_slot = start + INTERVAL
        time.sleep(start - now)

    def get(self, endpoint, **parameters):
        """Return the decoded answer, or None if Deezer did not reply."""
        url = API + endpoint
        if parameters:
            url += "?" + urllib.parse.urlencode(parameters)
        if url in self.cache:
            return self.cache[url]
        error = None
        for delay in RETRY_DELAYS:  # wait longer after each refusal
            time.sleep(delay)
            self._wait_turn()
            try:
                with urllib.request.urlopen(url, timeout=20) as response:
                    result = json.load(response)
            except (OSError, ValueError) as exception:
                error = exception
                continue
            if "error" in result:  # Deezer reports errors inside the answer
                error = result["error"].get("message", result["error"])
                continue
            self.cache[url] = result
            return result
        self.log("deezer_error", error=error)
        return None

    def find_type(self, tracks):
        """Find the release type of several tracks sharing the same album tag."""
        first = tracks[0]
        answer = self.get("search/album", limit=25,
                          q=query(artist=first.artist, album=first.album))
        if answer is None:
            return False
        names = {"compile": "compilation"}
        kinds = [names.get(hit.get("record_type"), hit.get("record_type"))
                 for hit in answer.get("data", [])
                 if normalize(hit.get("title", "")) == normalize(first.album)
                 and normalize(hit.get("artist", {}).get("name", ""))
                 == normalize(first.artist)]
        if kinds:
            # An album and a single often share a name. A single contains the
            # song it is named after: without it, prefer the album.
            has_title_song = any(normalize(t.title) == normalize(t.album)
                                 for t in tracks)
            order = (RELEASE_ORDER[::-1] if has_title_song and len(tracks) <= 3
                     else RELEASE_ORDER)
            best = min(kinds, key=lambda k: order.index(k) if k in order else 3)
            for track in tracks:
                track.release_type = best
        return True

    def complete(self, tracks, progress=lambda done, total: None):
        """Fill in the release type of every group of tracks that has an album tag.

        Tracks without an album tag are never looked up: a loose track stays
        a single, it is not moved into an album it may also appear on.
        """
        albums = defaultdict(list)
        for track in tracks:
            if not track.compilation and track.album:
                key = (normalize(track.artist), normalize(track.album))
                albums[key].append(track)

        def handle(group):
            if any(t.release_type for t in group):
                return True  # the tags already say it
            return self.find_type(group)

        failures_in_a_row = unanswered = 0
        executor = ThreadPoolExecutor(WORKERS)
        try:
            jobs = [executor.submit(handle, group) for group in albums.values()]
            for done, job in enumerate(as_completed(jobs), 1):
                progress(done, len(albums))
                answered = job.result()
                failures_in_a_row = 0 if answered else failures_in_a_row + 1
                unanswered += not answered
                if done % 50 == 0:
                    self.save()
                if failures_in_a_row >= GIVE_UP_AFTER:
                    self.log("aborted")
                    break
        finally:
            executor.shutdown(cancel_futures=True)
            self.save()
        if unanswered:
            self.log("unanswered", count=unanswered)
