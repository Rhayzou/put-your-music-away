"""Decide where every file goes. Nothing is modified here."""
import re
from collections import defaultdict

from .deezer import Deezer
from .library import Library, album_folders
from .metadata import (AUDIO_SUFFIXES, main_artist, normalize, read_track,
                       safe_name)
from .paths import data_dir

COMPILATIONS = "Compilations"
# Folder for files without enough tags, in each language
REVIEW_FOLDERS = {"en": "_To_check", "fr": "_A_verifier"}
# Files that follow their album: covers, scans, booklets...
COMPANION_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif",
                      ".tiff", ".pdf", ".txt", ".log", ".cue", ".nfo", ".m3u",
                      ".m3u8", ".lrc"}


def category(tracks):
    """Folder name for one release: Albums, EPs, Singles..."""
    # Already filed as live, remix... by the user: keep it that way
    old_folders = {part.casefold() for t in tracks for part in t.path.parts[:-1]}
    for name in ("Lives", "Remixes", COMPILATIONS):
        if name.casefold() in old_folders:
            return name
    kinds = " ".join(t.release_type for t in tracks)
    if "compilation" in kinds:
        return COMPILATIONS
    for word, folder in (("single", "Singles"), ("ep", "EPs"), ("album", "Albums")):
        if re.search(rf"\b{word}\b", kinds):
            return folder
    # No information at all: guess from the number of tracks
    count = max(len(tracks), *(t.total for t in tracks))
    if count <= 3:
        return "Singles"
    if count <= 6:
        return "EPs"
    return "Albums"


def free_path(path, taken):
    """Never overwrite anything: add (2), (3)... when a name is already used."""
    candidate, number = path, 2
    while candidate.exists() or str(candidate).casefold() in taken:
        candidate = path.with_name(f"{path.stem} ({number}){path.suffix}")
        number += 1
    taken.add(str(candidate).casefold())
    return candidate


def merge_featurings(tracks, destination):
    """A duet found on the main artist's album joins that artist.

    Names are only split when such an album exists, so that
    'Simon & Garfunkel' stays whole.
    """
    known = {(normalize(t.artist), normalize(t.album)): t.artist
             for t in tracks if t.album}
    existing = album_folders(destination)
    for track in tracks:
        solo = main_artist(track.artist)
        if solo == track.artist or not track.album:
            continue
        key = (normalize(solo), normalize(track.album))
        if key in known:
            track.artist = known[key]
        elif key in existing:
            track.artist = solo


def companion_files(source, destination, plan, taken):
    """Send covers and booklets along with the album found next to them."""
    arrivals = defaultdict(set)  # source folder -> where its music goes
    for origin, target in plan:
        for folder in origin.parents:
            if folder == source:
                break
            arrivals[folder].add(target.parent)

    extra = []
    for path in sorted(source.rglob("*")):
        if (not path.is_file() or path.is_symlink()
                or path.suffix.lower() not in COMPANION_SUFFIXES):
            continue
        if source in destination.parents and destination in path.parents:
            continue
        for folder in path.parents:
            if folder == source:
                break
            if folder in arrivals:
                # Several possible albums: do not guess, leave the file there
                if len(arrivals[folder]) == 1:
                    album = next(iter(arrivals[folder]))
                    extra.append(
                        (path, free_path(album / path.relative_to(folder), taken)))
                break
    return extra


def make_plan(source, destination, language="en",
              progress=lambda done, total: None,
              log=lambda key, **details: None):
    """Return ([(origin, target), ...], number of files to check by hand).

    `log` receives message keys (see i18n.py) rather than sentences.
    """
    tracks, review = [], []
    for path in sorted(source.rglob("*")):
        if (not path.is_file() or path.suffix.lower() not in AUDIO_SUFFIXES or
                # skip the destination when it lives inside the source
                (source in destination.parents and destination in path.parents)):
            continue
        try:
            track = read_track(path)
        except Exception as error:
            log("unreadable", path=path, error=error)
            review.append(path)
            continue
        if not track.title or not (track.artist or track.compilation):
            review.append(path)
            continue
        tracks.append(track)

    merge_featurings(tracks, destination)
    Deezer(data_dir() / "deezer_cache.json", log).complete(
        tracks, lambda group: category(group) == "Singles", progress)

    releases = defaultdict(list)
    for track in tracks:
        artist = COMPILATIONS if track.compilation else track.artist
        releases[(artist.casefold(),
                  (track.album or track.title).casefold())].append(track)

    library = Library(destination)
    plan, taken, artist_names = [], set(), {}
    already_there = 0
    for (artist_key, _), group in releases.items():
        first = group[0]
        # One spelling per artist
        artist = artist_names.setdefault(
            artist_key, COMPILATIONS if first.compilation else first.artist)
        album = first.album or first.title
        year = min((t.year for t in group if t.year), default="")
        if artist == COMPILATIONS:
            name = safe_name(album) + (f" ({year})" if year else "")
            folder = destination / COMPILATIONS / name
        else:
            folder = library.album_folder(artist, category(group), album, year)

        several_discs = any(t.disc > 1 for t in group)
        present = library.tracks_in(folder)
        for track in group:
            suffix = track.path.suffix.lower()
            if (normalize(track.title), track.disc or 1, suffix) in present:
                already_there += 1
                continue
            prefix = f"{track.number:02d} - " if track.number else ""
            if several_discs and track.number:
                prefix = f"{track.disc or 1}-{prefix}"
            target = folder / f"{prefix}{safe_name(track.title)}{suffix}"
            plan.append((track.path, free_path(target, taken)))

    for path in review:
        target = destination / REVIEW_FOLDERS[language] / path.name
        plan.append((path, free_path(target, taken)))
    plan += companion_files(source, destination, plan, taken)
    if already_there:
        log("already_there", count=already_there)
    return plan, len(review)
