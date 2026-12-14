"""Recognising the folders that already exist in a music library."""
import re

from .metadata import (AUDIO_SUFFIXES, leading_number, normalize, open_audio,
                       safe_name, tag)

# Sub-folders of an artist that group releases (singular, normalised)
CATEGORIES = {"album", "ep", "single", "compilation", "live", "remix"}
# In brackets, these words describe the edition rather than the album title
EDITION_WORDS = (r"deluxe|expanded|edition|version|single|\bep\b|remaster|flac|"
                 r"bit\b|soundtrack|\brock\b|clean|web")


def parse_folder_name(name, artist):
    """'Artist - 2009 - Title (Deluxe) [FLAC]' -> (exact key, loose key, year)"""
    name = re.sub(r"\]-\w+$", "]", name)        # uploader signature at the end
    if re.search("flac", name, re.I):           # e.g. "[FLAC] 88", "(24bit FLAC)"
        name = re.sub(r"\s+(44|48|88|96|176|192)\s*$", "", name)
        name = re.sub(r"\([^)]*flac[^)]*\)", " ", name, flags=re.I)
    name = re.sub(r"\[[^\]]*\]|\{[^}]*\}", " ", name)
    parts = name.split(" - ")
    if len(parts) > 1 and normalize(parts[0]) == normalize(artist):
        name = " - ".join(parts[1:])
    year = ""
    match = re.match(r"\s*((?:19|20)\d\d)\s*-\s*", name)
    if match:
        year, name = match[1], name[match.end():]
    match = re.search(r"\(((?:19|20)\d\d)\b[^)]*\)", name)
    if match:
        year = year or match[1]
        name = name[:match.start()] + name[match.end():]
    name = re.sub(r"\bFLAC\b.*$", "", name, flags=re.I).strip()
    loose = re.sub(r"\([^)]*(%s)[^)]*\)" % EDITION_WORDS, "", name, flags=re.I)
    return (normalize(name) or name.casefold(),
            normalize(loose) or name.casefold(), year)


class Library:
    """View of the destination folder, including the folders about to be made."""

    def __init__(self, root):
        self.root = root
        self._folders = {}
        self._tracks = {}

    def subfolders(self, folder):
        if folder not in self._folders:
            self._folders[folder] = sorted(
                d.name for d in folder.iterdir() if d.is_dir()
            ) if folder.is_dir() else []
        return self._folders[folder]

    @staticmethod
    def _match(candidates, artist, album, year):
        """Pick the folder holding this album, if any."""
        exact, loose, _ = parse_folder_name(album, artist)
        parsed = [(c, parse_folder_name(c.name, artist)) for c in candidates]
        # Two different years mean two different albums
        parsed = [(c, p) for c, p in parsed if not (year and p[2] and year != p[2])]
        for rank, key in enumerate((exact, loose)):  # full name first
            found = [c for c, p in parsed if p[rank] == key]
            if found:
                return found[0]
        return None

    def album_folder(self, artist, category, album, year):
        """Where an album goes, reusing existing folders when possible."""
        album_name = safe_name(album) + (f" ({year})" if year else "")
        present = self.subfolders(self.root)
        key = normalize(artist)
        folder = next((self.root / d for d in present if d == safe_name(artist)), None)
        folder = folder or next(
            (self.root / d for d in present if key and normalize(d) == key), None)
        if folder is None:
            # "Artist - Album" folders sitting directly in the library
            loose_albums = [self.root / d for d in present
                            if " - " in d and normalize(d.split(" - ")[0]) == key]
            found = self._match(loose_albums, artist, album, year)
            if found:
                return found
            folder = self.root / safe_name(artist)
            present.append(folder.name)

        children = self.subfolders(folder)
        grouped = {normalize(d).rstrip("s"): folder / d for d in children
                   if normalize(d).rstrip("s") in CATEGORIES}
        direct = [folder / d for d in children if folder / d not in grouped.values()]
        wanted = normalize(category).rstrip("s")
        candidates = list(direct)
        for name in sorted(grouped, key=lambda n: n != wanted):
            candidates += [grouped[name] / d for d in self.subfolders(grouped[name])]
        found = self._match(candidates, artist, album, year)
        if found:
            return found

        # Keep the artist's habit: albums directly inside the artist folder
        if not grouped and any(d.is_dir() for d in direct):
            parent = folder
        else:
            parent = grouped.get(wanted, folder / category)
            if parent.name not in children:
                children.append(parent.name)
        self.subfolders(parent).append(album_name)
        return parent / album_name

    def tracks_in(self, folder):
        """(title, disc, suffix) of the files already in an album folder."""
        if folder not in self._tracks:
            found = self._tracks[folder] = set()
            for path in folder.rglob("*") if folder.is_dir() else []:
                if path.suffix.lower() in AUDIO_SUFFIXES and path.is_file():
                    try:
                        audio = open_audio(path)
                    except Exception:
                        continue
                    found.add((normalize(tag(audio, "title")),
                               leading_number(tag(audio, "discnumber")) or 1,
                               path.suffix.lower()))
        return self._tracks[folder]


def album_folders(root):
    """{(artist, album): folder} for Artist/[Category/]Album layouts."""
    found = {}
    for artist in sorted(root.iterdir()) if root.is_dir() else []:
        if not artist.is_dir():
            continue
        for child in sorted(artist.iterdir()):
            if not child.is_dir():
                continue
            grouped = normalize(child.name).rstrip("s") in CATEGORIES
            for album in sorted(child.iterdir()) if grouped else [child]:
                if album.is_dir():
                    key = (normalize(artist.name),
                           parse_folder_name(album.name, artist.name)[0])
                    found.setdefault(key, album)
    return found
