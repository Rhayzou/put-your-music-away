# Put Your Music Away

*[Version française](README.fr.md)*

Turn a messy folder of FLAC and MP3 files into a clean library:

```
Artist/
  Albums/
    Album title (2018)/
      01 - Song.flac
  EPs/
  Singles/
```

![Preview](assets/screenshot.png)

## Features

- Preview of every file's destination before anything happens
- Uses the tags, and Deezer to tell albums, EPs and singles apart
- Copy (default) or move, with undo for moves
- Reuses the artist and album folders you already have
- Covers and booklets follow their album
- Duplicate finder (sends files to the trash, never deletes them for good)
- Merges albums split in two by a featuring
- Light and dark themes, English and French

## ⚠️ Before you start

This program moves files and can edit tags. **Back up your music first**, and
try it on a small folder.

Online search sends artist, album and track names to Deezer's public API.
This project is not affiliated with Deezer.

## Install

You need Python 3.11 or newer.

**Linux**

```bash
./scripts/install_linux.sh
```

**Windows**

```bat
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m put_your_music_away
```

**macOS**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m put_your_music_away
```

Developed on Linux (Bazzite). Windows and macOS are **not yet tested by hand**:
feedback is welcome.

A terminal version (copy only) is available with `python -m put_your_music_away --cli`.

## Limitations

- Results depend on the quality of your tags.
- Standard and deluxe editions can be mixed up: check the preview.
- Undoing a featuring merge puts files back but keeps the added tag.

## Development

```bash
pip install -r requirements-dev.txt
pytest
```

| File | Role |
|---|---|
| `metadata.py` | reading tags, cleaning names |
| `deezer.py` | online search, cache, rate limit |
| `library.py` | recognising existing folders |
| `planner.py` | deciding where each file goes |
| `operations.py` | copy, move, undo, duplicates |
| `gui.py`, `dialogs.py`, `theme.py` | the window |
| `i18n.py` | English and French texts |

The code was written with the help of an AI (Claude).

## License

[GNU GPL v3 or later](LICENSE): you may use, modify and share this program;
modified versions that you distribute must stay open source under the same license.
