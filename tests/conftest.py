"""Tiny fake audio files and a fake Deezer: the tests never go online."""
import io
import json
import struct
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest
from mutagen.flac import FLAC

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from put_your_music_away import deezer  # noqa: E402


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Private data folder, no network, no waiting."""
    monkeypatch.setenv("PYMA_DATA", str(tmp_path / "data"))
    monkeypatch.setattr(deezer, "INTERVAL", 0)
    monkeypatch.setattr(deezer, "RETRY_DELAYS", (0,))
    answers = {}

    def fake_urlopen(url, timeout=None):
        endpoint = urllib.parse.urlparse(url).path.strip("/")
        return io.BytesIO(json.dumps(answers.get(endpoint, {"data": []})).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return answers


def make_flac(path, sound=0, **tags):
    """A minimal valid FLAC: header plus STREAMINFO. `sound` is its checksum."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    info = (struct.pack(">HH", 4096, 4096) + b"\0" * 6 +
            ((44100 << 44) | (1 << 41) | (15 << 36) | 1000).to_bytes(8, "big") +
            sound.to_bytes(16, "big"))
    path.write_bytes(b"fLaC" + b"\x80\x00\x00\x22" + info)
    audio = FLAC(path)
    audio.update(tags)
    audio.save()
    return path
