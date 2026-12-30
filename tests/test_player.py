import http.client, json, threading
import pytest
from core import Library
from engine import Engine
from server import make_server

SONG = bytes(range(256)) * 40


@pytest.fixture
def app(tmp_path):
    music = tmp_path / "music"
    lib = Library(tmp_path / "library.json", music)
    folder = lib.playlist_folder("PLx", "Mi lista", "mp3")
    lib.locate(folder).mkdir(parents=True)
    (lib.locate(folder) / "Blur - Song 2.mp3").write_bytes(SONG)
    (tmp_path / "secreto.mp3").write_bytes(b"no")
    lib.add(folder, "mp3", "aaaaaaaaaaa", "Blur - Song 2.mp3")
    lib.add(folder, "mp3", "ccccccccccc", "Borrada - A mano.mp3")
    lib.update_playlist("PLx", format="mp3", count=2, items=[
        {"id": "aaaaaaaaaaa", "title": "Song 2", "artist": "Blur", "duration": 122},
        {"id": "bbbbbbbbbbb", "title": "Beat It", "artist": "Michael Jackson", "duration": 258}])
    (music / "Canciones sueltas").mkdir()
    (music / "Canciones sueltas" / "Keni Burke - Risin' to the Top.m4a").write_bytes(b"x")
    lib.add("Canciones sueltas", "m4a", "ddddddddddd", "Keni Burke - Risin' to the Top.m4a")
    s = make_server(Engine(lib, None, None), 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s.server_address[1], lib
    s.shutdown()


def get(port, path, method="GET", **headers):
    c = http.client.HTTPConnection("127.0.0.1", port)
    c.request(method, path, headers={k.replace("_", "-"): v for k, v in headers.items()})
    r = c.getresponse()
    return r.status, r.read(), r


ONE = "/api/media?key=Mi%20lista%7Cmp3&id=aaaaaaaaaaa"


def test_library_lists_what_is_here_and_what_is_missing(app):
    groups = json.loads(get(app[0], "/api/library")[1])["groups"]
    lista = next(g for g in groups if g["kind"] == "playlist")
    assert [(s["title"], s["have"]) for s in lista["songs"]] == [("Song 2", True), ("Beat It", False)]
    assert lista["songs"][0]["key"] == "Mi lista|mp3"
    suelta = next(g for g in groups if g["kind"] == "single")["songs"][0]
    assert (suelta["artist"], suelta["title"], suelta["have"]) == ("Keni Burke", "Risin' to the Top", True)


def test_old_playlists_without_a_saved_list_still_show_their_files(app):
    port, lib = app
    del lib.data["playlists"]["PLx"]["items"]
    group = next(g for g in json.loads(get(port, "/api/library")[1])["groups"] if g["kind"] == "playlist")
    assert [s["title"] for s in group["songs"]] == ["Song 2"]


def test_plays_whole_and_in_pieces(app):
    status, body, r = get(app[0], ONE)
    assert (status, body, r.getheader("Content-Type"), r.getheader("Accept-Ranges")) == (200, SONG, "audio/mpeg", "bytes")
    status, body, r = get(app[0], ONE, Range="bytes=100-199")
    assert (status, body, r.getheader("Content-Range")) == (206, SONG[100:200], f"bytes 100-199/{len(SONG)}")
    assert get(app[0], ONE, Range="bytes=10200-")[1] == SONG[10200:]
    assert get(app[0], ONE, Range="bytes=-5")[1] == SONG[-5:]
    assert get(app[0], ONE, Range="bytes=99999-")[0] == 416
    assert get(app[0], ONE, Range="bytes=1-2,5-6")[0] == 200


def test_only_registered_songs(app):
    port = app[0]
    for bad in ("key=..%7Cmp3&id=secreto.mp3", "key=Mi%20lista%7Cmp3&id=../../secreto", "key=Mi%20lista%7Cmp3&id=ccccccccccc",
                "key=Mi%20lista&id=aaaaaaaaaaa", "", "key=%00%7Cmp3&id=a"):
        assert get(port, "/api/media?" + bad)[0] == 404


def test_registry_cannot_point_outside_its_folder(app):
    app[1].add("Mi lista", "mp3", "eeeeeeeeeee", "../../secreto.mp3")
    assert get(app[0], "/api/media?key=Mi%20lista%7Cmp3&id=eeeeeeeeeee")[0] == 404


def test_other_sites_cannot_listen(app):
    assert get(app[0], ONE, Host="evil.com")[0] == 403
    assert get(app[0], ONE, Sec_Fetch_Site="cross-site")[0] == 403
    assert get(app[0], "/api/library", Sec_Fetch_Site="cross-site")[0] == 403


def test_a_finished_song_shows_its_real_artist(app):
    app[1].remember("aaaaaaaaaaa", title="Song 2", artist="Blur (de verdad)", duration=122)
    lista = json.loads(get(app[0], "/api/library")[1])["groups"][0]
    assert lista["songs"][0]["artist"] == "Blur (de verdad)"
