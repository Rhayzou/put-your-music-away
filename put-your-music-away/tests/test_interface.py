import string

import pytest

from conftest import make_flac
from put_your_music_away.i18n import TEXTS


def fields(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def test_both_languages_use_the_same_placeholders():
    for key, (english, french) in TEXTS.items():
        assert fields(english) == fields(french), key


@pytest.mark.parametrize("language", ["en", "fr"])
def test_window_analyse_and_copy(tmp_path, monkeypatch, language):
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtCore import QSettings
    from put_your_music_away import gui

    ini = str(tmp_path / "settings.ini")
    monkeypatch.setattr(gui, "settings", lambda: QSettings(ini, QSettings.IniFormat))
    gui.settings().setValue("language", language)
    app = widgets.QApplication.instance() or widgets.QApplication([])
    monkeypatch.setattr(widgets.QMessageBox, "question",
                        lambda *a: widgets.QMessageBox.Yes)
    make_flac(tmp_path / "in" / "a.flac", artist="X", album="Y", title="S",
              releasetype="album")
    window = gui.Window()
    window.source.setText(str(tmp_path / "in"))
    window.destination.setText(str(tmp_path / "out"))
    for action in (window.analyse, window.apply):
        action()
        window.worker.wait()
        for _ in range(5):
            app.processEvents()
    assert (tmp_path / "out" / "X" / "Albums" / "Y" / "S.flac").exists()
    assert window.counters["Albums"].text() == "1"
