"""Everything that touches files: copy, move, undo, duplicates, featurings."""
import hashlib
import json
import re
import shutil
import time

from .library import album_folders
from .metadata import (AUDIO_SUFFIXES, main_artist, normalize, open_audio, tag)
from .paths import data_dir
from .planner import REVIEW_FOLDERS, free_path


def _no_progress(done, total):
    pass


def move_file(origin, target):
    """Move without ever overwriting an existing file."""
    if target.exists():
        raise OSError(f"file already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.move(origin, target)
    except OSError:
        if origin.exists():  # interrupted copy to another disk
            target.unlink(missing_ok=True)
        raise


def journals():
    """Move journals, oldest first (the second prefix is from older versions)."""
    folder = data_dir()
    found = [*folder.glob("move_*.jsonl"), *folder.glob("deplacement_*.jsonl")]
    return sorted(found, key=lambda p: p.name.split("_", 1)[1])


def open_journal():
    name = f"move_{time.strftime('%Y%m%d_%H%M%S')}.jsonl"
    return open(data_dir() / name, "a", encoding="utf-8")


def journaled_move(journal, origin, target):
    """Write the move down BEFORE doing it, so it can be undone after a crash."""
    journal.write(json.dumps([str(origin), str(target)]) + "\n")
    journal.flush()
    move_file(origin, target)


def apply_plan(plan, move=False, progress=_no_progress):
    """Copy (or move) every file of the plan. Returns a list of error texts."""
    errors = []
    journal = None
    try:
        if move:
            journal = open_journal()
        for done, (origin, target) in enumerate(plan, 1):
            try:
                if journal:
                    journaled_move(journal, origin, target)
                elif target.exists():
                    raise OSError(f"file already exists: {target}")
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(origin, target)
            except OSError as error:
                errors.append(f"{origin}: {error}")
            progress(done, len(plan))
    except OSError as error:
        errors.append(f"journal: {error}")
    finally:
        if journal:
            journal.close()
    return errors


def undo_move(journal, progress=_no_progress):
    """Put the files of one journal back. Returns a list of error texts."""
    from pathlib import Path
    lines = journal.read_text(encoding="utf-8").splitlines()
    errors = []
    for done, line in enumerate(reversed(lines), 1):
        try:
            origin, target = map(Path, json.loads(line))
            if not (origin.exists() and not target.exists()):  # else never moved
                move_file(target, origin)
                for folder in list(target.parents)[:3]:  # remove empty folders
                    try:
                        folder.rmdir()
                    except OSError:
                        break
        except (OSError, ValueError) as error:
            errors.append(f"{line}: {error}")
        progress(done, len(lines))
    if not errors:
        journal.unlink()
    return errors


def mp3_fingerprint(path):
    """Hash of the sound only: the ID3 tags at both ends are skipped."""
    data = path.read_bytes()
    start, end = 0, len(data)
    if data[:3] == b"ID3" and len(data) > 10:
        size = 0
        for byte in data[6:10]:
            size = (size << 7) | (byte & 0x7F)
        start = 10 + size + (10 if data[5] & 0x10 else 0)
    if data[-128:-125] == b"TAG":
        end -= 128
    sound = data[start:end]
    if not sound:
        raise ValueError("no audio data")
    return hashlib.sha256(sound).hexdigest()


def _keep_order(path):
    """Sort key: the first file of a group is the one suggested to keep."""
    return (path.suffix.lower() != ".flac",                  # FLAC over MP3
            bool(re.search(r" \(\d+\)$", path.stem)),        # no "(2)"
            any(folder in path.parts for folder in REVIEW_FOLDERS.values()),
            "Albums" not in path.parts,                      # inside an album
            len(str(path)), str(path))                       # shortest name


def find_duplicates(folder, progress=_no_progress):
    """Return (certain, possible): two lists of groups of files.

    certain : exactly the same sound (only the tags may differ)
    possible: same artist and title, but a different sound
    """
    files = [f for f in sorted(folder.rglob("*"))
             if f.suffix.lower() in AUDIO_SUFFIXES and f.is_file()
             and not f.is_symlink()
             and not any(part.startswith(".Trash") for part in f.parts)]
    sounds, titles = {}, {}
    for done, path in enumerate(files, 1):
        progress(done, len(files))
        try:
            audio = open_audio(path)
            if path.suffix.lower() == ".mp3":
                fingerprint = mp3_fingerprint(path)
            else:
                # FLAC files store a checksum of their sound
                fingerprint = (audio.info.md5_signature, audio.info.total_samples)
                if not fingerprint[0]:
                    with open(path, "rb") as stream:
                        fingerprint = hashlib.file_digest(stream, "sha256").hexdigest()
            artist = tag(audio, "artist", "albumartist")
            title = tag(audio, "title")
        except Exception:
            continue  # unreadable: leave it alone
        sounds.setdefault(fingerprint, []).append(path)
        if artist and title:
            titles.setdefault((normalize(artist), normalize(title)), []).append(path)

    certain = [sorted(g, key=_keep_order) for g in sounds.values() if len(g) > 1]
    extra = {f for group in certain for f in group[1:]}
    possible = []
    for group in titles.values():
        remaining = [f for f in group if f not in extra]
        if len(remaining) > 1:
            possible.append(sorted(remaining, key=_keep_order))
    return certain, possible


def find_split_albums(library):
    """Albums cut in two by a featuring: [(duet folder, main folder, artist)]."""
    folders = album_folders(library)
    found = []
    for (_, album), folder in folders.items():
        artist = folder.relative_to(library).parts[0]
        solo = main_artist(artist)
        main = folders.get((normalize(solo), album))
        if solo != artist and main and main != folder:
            found.append((folder, main, main.relative_to(library).parts[0]))
    return found


def merge_split_albums(library, splits):
    """Move the tracks (undoable) and add the missing "album artist" tag."""
    errors, taken = [], set()
    with open_journal() as journal:
        for duet, main, artist in splits:
            for path in sorted(duet.rglob("*")):
                if not path.is_file():
                    continue
                target = free_path(main / path.relative_to(duet), taken)
                try:
                    journaled_move(journal, path, target)
                except OSError as error:
                    errors.append(f"{path}: {error}")
            # Remove the folders left empty
            for folder in [*sorted(duet.rglob("*"), reverse=True), duet, *duet.parents]:
                if folder == library:
                    break
                try:
                    folder.rmdir()
                except OSError:
                    pass
            for path in main.rglob("*"):
                if path.suffix.lower() in AUDIO_SUFFIXES and path.is_file():
                    try:
                        audio = open_audio(path)
                        if not tag(audio, "albumartist"):
                            audio["albumartist"] = [artist]
                            audio.save()
                    except Exception as error:
                        errors.append(f"tags of {path}: {error}")
    return errors
