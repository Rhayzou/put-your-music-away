from conftest import make_flac
from put_your_music_away import operations
from put_your_music_away.metadata import open_audio


def test_copy_never_overwrites(tmp_path):
    origin, target = tmp_path / "a", tmp_path / "b"
    origin.write_text("new")
    target.write_text("old")
    assert operations.apply_plan([(origin, target)])
    assert target.read_text() == "old"


def test_move_then_undo(tmp_path):
    origin = make_flac(tmp_path / "in" / "a.flac")
    target = tmp_path / "out" / "X" / "Albums" / "Y" / "a.flac"
    assert operations.apply_plan([(origin, target)], move=True) == []
    assert target.exists() and not origin.exists()
    assert operations.undo_move(operations.journals()[-1]) == []
    assert origin.exists() and not target.exists()
    assert not operations.journals()


def test_duplicates_keep_the_original(tmp_path):
    make_flac(tmp_path / "S (2).flac", sound=1, artist="X", title="S")
    make_flac(tmp_path / "S.flac", sound=1, artist="X", title="S")
    make_flac(tmp_path / "live.flac", sound=2, artist="X", title="S")
    certain, possible = operations.find_duplicates(tmp_path)
    assert [f.name for f in certain[0]] == ["S.flac", "S (2).flac"]
    assert sorted(f.name for f in possible[0]) == ["S.flac", "live.flac"]


def test_merge_split_album(tmp_path):
    make_flac(tmp_path / "A & B" / "Albums" / "M" / "1.flac", artist="A & B")
    make_flac(tmp_path / "A" / "Albums" / "M" / "2.flac", artist="A")
    splits = operations.find_split_albums(tmp_path)
    assert operations.merge_split_albums(tmp_path, splits) == []
    moved = tmp_path / "A" / "Albums" / "M" / "1.flac"
    assert open_audio(moved)["albumartist"] == ["A"]
    assert not (tmp_path / "A & B").exists()
