"""Where the program keeps its own files (Deezer cache and move journals)."""
import os
import sys
from pathlib import Path


def data_dir():
    """Return the per-user data folder, creating it if needed.

    The program folder may be read-only once packaged, so nothing is written
    there. PYMA_DATA overrides the location (used by the tests).
    """
    custom = os.environ.get("PYMA_DATA")
    if custom:
        folder = Path(custom)
    elif sys.platform == "win32":
        folder = Path(os.environ.get("APPDATA", Path.home())) / "put-your-music-away"
    elif sys.platform == "darwin":
        folder = Path.home() / "Library" / "Application Support" / "put-your-music-away"
    else:
        base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
        folder = Path(base) / "put-your-music-away"
    folder.mkdir(parents=True, exist_ok=True)
    return folder
