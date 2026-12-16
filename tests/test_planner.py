from conftest import make_flac
from put_your_music_away import planner
from put_your_music_away.metadata import safe_name


def plan(source, destination, **options):
    result, _ = planner.make_plan(source, destination, **options)
    return sorted(t.relative_to(destination).as_posix() for _, t in result)


def test_safe_name():
    assert safe_name('a/b: "c"?') == "a_b_ _c__"
    assert safe_name("CON") == "_CON"


def test_album_and_missing_tags(tmp_path):
    source = tmp_path / "in"
    make_flac(source / "a.flac", artist="X", album="Y", title="Song",
              tracknumber="2", date="2001", releasetype="album")
    make_flac(source / "b.flac")
    assert plan(source, tmp_path / "out", language="fr") == [
        "X/Albums/Y (2001)/02 - Song.flac", "_A_verifier/b.flac"]


def test_never_two_files_with_the_same_name(tmp_path):
    source = tmp_path / "in"
    for name in ("a", "b"):
        make_flac(source / f"{name}.flac", artist="X", album="Y", title="S",
                  releasetype="album")
    assert plan(source, tmp_path / "out") == [
        "X/Albums/Y/S (2).flac", "X/Albums/Y/S.flac"]


def test_existing_folders_are_reused(tmp_path):
    library = tmp_path / "lib"
    (library / "Linkin Park" / "Linkin Park - Meteora (2003) [FLAC] 88").mkdir(parents=True)
    source = tmp_path / "in"
    make_flac(source / "a.flac", artist="LINKIN PARK", album="Meteora",
              title="Numb", date="2003", releasetype="album")
    assert plan(source, library) == [
        "Linkin Park/Linkin Park - Meteora (2003) [FLAC] 88/Numb.flac"]


def test_covers_follow_their_album(tmp_path):
    source = tmp_path / "in"
    make_flac(source / "disc" / "a.flac", artist="X", album="Y", title="S",
              releasetype="album")
    (source / "disc" / "cover.jpg").write_bytes(b"x")
    assert "X/Albums/Y/cover.jpg" in plan(source, tmp_path / "out")


def test_featuring_joins_the_main_artist_but_duos_stay(tmp_path):
    source = tmp_path / "in"
    make_flac(source / "a.flac", artist="Imagine Dragons & JID", album="M",
              title="Enemy", releasetype="album")
    make_flac(source / "b.flac", artist="Imagine Dragons", album="M",
              title="Waves", releasetype="album")
    make_flac(source / "c.flac", artist="Simon & Garfunkel", album="Z",
              title="T", releasetype="album")
    result = plan(source, tmp_path / "out")
    assert "Imagine Dragons/Albums/M/Enemy.flac" in result
    assert "Simon & Garfunkel/Albums/Z/T.flac" in result


def test_a_loose_track_stays_a_single(tmp_path, isolated):
    artist = {"name": "X"}
    isolated.update({
        "search": {"data": [{"title": "Song", "artist": artist, "album": {"id": 2}}]},
        "album/2": {"record_type": "album", "artist": artist, "title": "Big",
                    "release_date": "2018-06-01", "nb_tracks": 12},
    })
    source = tmp_path / "in"
    make_flac(source / "a.flac", artist="X", title="Song")
    make_flac(source / "b.flac", artist="X", title="Tagged", releasetype="single")
    assert plan(source, tmp_path / "out") == [
        "X/Singles/Song/Song.flac", "X/Singles/Tagged/Tagged.flac"]


def test_a_track_of_a_tagged_album_uses_deezer_for_the_type(tmp_path, isolated):
    artist = {"name": "5SOS"}
    isolated.update({"search/album": {"data": [
        {"title": "Youngblood", "artist": artist, "record_type": "single"},
        {"title": "Youngblood", "artist": artist, "record_type": "album"}]}})
    source = tmp_path / "in"
    make_flac(source / "a.flac", artist="5SOS", album="Youngblood",
              title="Want You Back", tracknumber="2")
    assert plan(source, tmp_path / "out") == [
        "5SOS/Albums/Youngblood/02 - Want You Back.flac"]
