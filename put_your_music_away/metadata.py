"""Reading tags and cleaning up names."""
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from mutagen import File as open_mutagen

AUDIO_SUFFIXES = {".flac", ".mp3"}

# Names that Windows refuses for files and folders
WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL",
                    *(f"COM{i}" for i in range(1, 10)),
                    *(f"LPT{i}" for i in range(1, 10))}


@dataclass
class Track:
    """What we know about one audio file."""
    path: Path
    artist: str = ""
    album: str = ""
    title: str = ""
    year: str = ""
    release_type: str = ""  # "album", "ep", "single", "compilation" or unknown
    number: int = 0
    disc: int = 0
    total: int = 0          # number of tracks on the release, if tagged
    compilation: bool = False


def open_audio(path):
    """Open a FLAC or MP3 file so that both expose the same tag names."""
    audio = open_mutagen(path, easy=True)
    if audio is None:
        raise ValueError("unknown format")
    return audio


def tag(audio, *keys):
    """First non-empty value among several tag names, or an empty string."""
    for key in keys:
        values = audio.get(key)
        if values and values[0].strip():
            return values[0].strip()
    return ""


def leading_number(text):
    """'3/12' -> 3"""
    match = re.match(r"\s*(\d+)", text)
    return int(match.group(1)) if match else 0


def read_track(path):
    audio = open_audio(path)
    artist = tag(audio, "albumartist", "album artist")
    if not artist:
        # Do not create one artist folder per featured guest
        artist = re.split(r"\s+[\(\[]?(?:feat\.?|ft\.|featuring)\s",
                          tag(audio, "artist"), flags=re.I)[0]
    number = tag(audio, "tracknumber")
    total = tag(audio, "tracktotal", "totaltracks")
    if not total and "/" in number:
        total = number.split("/")[1]
    return Track(
        path=path,
        artist=artist,
        album=tag(audio, "album"),
        title=tag(audio, "title"),
        year=tag(audio, "date", "year")[:4],
        release_type=tag(audio, "releasetype", "musicbrainz_albumtype").lower(),
        number=leading_number(number),
        disc=leading_number(tag(audio, "discnumber")),
        total=leading_number(total),
        compilation=tag(audio, "compilation") == "1",
    )


def safe_name(name):
    """Turn any text into a valid file or folder name on every system."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = name[:100].strip().rstrip(". ")
    if name.split(".")[0].upper() in WINDOWS_RESERVED:
        name = "_" + name
    return name or "Unknown"


def normalize(text):
    """Comparison key ignoring case, accents, punctuation and '(feat. X)'."""
    text = re.sub(r"[\(\[]\s*(feat|ft|featuring)\b[^\)\]]*[\)\]]", "", text,
                  flags=re.I)
    text = unicodedata.normalize("NFKD", text.casefold().replace("&", "and"))
    return "".join(c for c in text if c.isalnum())


def main_artist(artist):
    """'Imagine Dragons & JID' -> 'Imagine Dragons'"""
    return re.split(r"\s*(?:&|,|;|/|\s+x\s+|\s+(?:feat|ft)\.?\s+)\s*",
                    artist, maxsplit=1, flags=re.I)[0]
