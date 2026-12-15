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

    def find_origin(self, track):
        """Is this single track also part of an album or an EP?

        Updates the track in place. Returns False if Deezer did not answer.
        """
        answer = self.get("search", limit=25,
                          q=query(artist=track.artist, track=track.title))
        if answer is None:
            return False
        artist, title = normalize(track.artist), normalize(track.title)
        ids = []
        for hit in answer.get("data", []):
            if (normalize(hit.get("title", "")) == title
                    and normalize(hit.get("artist", {}).get("name", "")) == artist
                    and hit["album"]["id"] not in ids):
                ids.append(hit["album"]["id"])

        releases = []
        for release_id in ids[:6]:
            release = self.get(f"album/{release_id}")
            if release is None:
                return False
            kind = release.get("record_type", "")
            # Ignore compilations and releases by other artists
            if (kind in RELEASE_ORDER
                    and normalize(release.get("artist", {}).get("name", "")) == artist):
                date = release.get("release_date") or "9999"
                releases.append((RELEASE_ORDER.index(kind), date, release_id, release))
        if not releases:
            return True

        # Album before EP before single, then the oldest one
        rank, date, release_id, release = min(releases, key=lambda r: r[:3])
        track.release_type = RELEASE_ORDER[rank]
        if track.release_type == "single":
            return True
        listing = self.get(f"album/{release_id}/tracks", limit=200)
        if listing is None:
            track.release_type = ""
            return False
        track.album = release["title"]
        track.year = date[:4] if date != "9999" else ""
        track.total = release.get("nb_tracks", 0)
        track.number = track.disc = 0
        for item in listing.get("data", []):
            if normalize(item.get("title", "")) == title:
                track.number = item.get("track_position", 0)
                track.disc = item.get("disk_number", 0)
                break
        return True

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

    def complete(self, tracks, is_single, progress=lambda done, total: None):
        """Fill in the release type (and album) of every track.

        `is_single(group)` tells whether a group would be filed as a single.
        """
        albums = defaultdict(list)
        for track in tracks:
            if not track.compilation:
                key = (normalize(track.artist), normalize(track.album or track.title))
                albums[key].append(track)

        def handle(group):
            first = group[0]
            answered = True
            if not any(t.release_type for t in group):
                alone = (len(group) == 1 and
                         normalize(first.album) in ("", normalize(first.title)))
                answered = (self.find_origin(first) if alone
                            else self.find_type(group))
            # Albums come first: before filing something as a single (even if
            # its tags say so), check that it is not also on an album
            if answered and is_single(group):
                for track in group:
                    answered = self.find_origin(track) and answered
            return answered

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
