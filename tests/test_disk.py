"""Disks that come and go, files that others hold, and names that only bother some systems."""
import json
import os
import shutil
from pathlib import PureWindowsPath

import pytest

import core
from core import Library, explain_error, nice_name, safe_name, write_m3u
from engine import Engine
from match import best
from settings import Settings
from test_engine import wait
from test_rescue import item, row

A, B = "a" * 11, "b" * 11


def listed(n=9):
    entries = [{"id": str(i) * 11, "title": f"s{i}", "channel": "c", "duration": 9} for i in range(n)]
    return lambda v, p: {"kind": "list" if p else "single", "title": "Mix", "entries": entries if p else [{**entries[0], "id": v}]}


def test_a_disk_that_leaves_halfway_stops_the_list(tmp_path):
    usb, asked = tmp_path / "usb", []
    (usb / "m").mkdir(parents=True)
    lib = Library(tmp_path / "l.json", usb / "m")
    def fetch(song, folder, fmt, progress, cancelled):
        asked.append(song["id"])
        lib.locate(folder).mkdir(parents=True, exist_ok=True)
        (lib.locate(folder) / f"{song['id']}.mp3").touch()
        if len(asked) == 2:
            shutil.rmtree(usb)
        return f"{song['id']}.mp3"
    e = Engine(lib, fetch, listed(), (0, 0))
    job = wait(e, e.add(None, "PL1", "mp3"))
    assert len(asked) == 2 and job["status"] == "blocked" and "Conecta el disco" in job["message"]
    assert [i["status"] for i in job["items"]][3:] == ["pending"] * 6


class Gone(PureWindowsPath):
    def is_dir(self):
        return False


@pytest.mark.parametrize("music, videos", [("E:\\", "E:\\Vídeos"), ("E:\\Música", "E:\\Música\\Vídeos"), ("E:\\Música", "F:\\")])
@pytest.mark.parametrize("fmt", [None, "mp3", "mp4"])
def test_a_missing_windows_disk_is_noticed(tmp_path, music, videos, fmt):
    lib = Library(tmp_path / "l.json", tmp_path)
    lib.music, lib.videos = Gone(music), Gone(videos)
    with pytest.raises(ValueError, match="Conecta el disco"):
        lib.check(fmt)


def test_only_the_disk_in_use_matters(tmp_path):
    (tmp_path / "m").mkdir()
    lib = Library(tmp_path / "l.json", tmp_path / "m", tmp_path / "usb" / "v")
    lib.check("mp3")
    lib.check("m4a")
    with pytest.raises(ValueError):
        lib.check("mp4")
    Library(tmp_path / "l2.json", tmp_path / "new").check("mp4")   # both will be created


def test_damaged_settings_ask_for_the_folder_again(tmp_path):
    path = tmp_path / "settings.json"
    for text in ("", "\0" * 90, "[]"):
        path.write_text(text)
        assert Settings(path).first
    path.write_text("{}")
    assert not Settings(path).first


def test_settings_reach_the_disk_before_replacing_the_old_ones(tmp_path, monkeypatch):
    synced = []
    monkeypatch.setattr(core.os, "fsync", lambda f: synced.append(f))
    Settings(tmp_path / "settings.json").update({"format": "m4a"})
    assert synced


def busy(times, real):
    left = [times]
    def call(*a, **k):
        if left[0]:
            left[0] -= 1
            raise PermissionError(13, "in use")
        return real(*a, **k)
    return call


def test_a_library_held_for_an_instant_is_still_saved(tmp_path, monkeypatch):
    lib = Library(tmp_path / "l.json", tmp_path)
    lib.save()
    monkeypatch.setattr(core.os, "replace", busy(2, os.replace))
    lib.add("P", "mp3", A, "x.mp3")
    assert json.loads((tmp_path / "l.json").read_text("utf-8"))["files"]["P|mp3"][A] == "x.mp3"


def test_a_file_that_is_never_released_is_an_error(tmp_path, monkeypatch):
    lib = Library(tmp_path / "l.json", tmp_path)
    monkeypatch.setattr(core.os, "replace", busy(99, os.replace))
    with pytest.raises(PermissionError):
        lib.save()


def test_a_queue_held_for_an_instant_is_still_read(tmp_path, monkeypatch):
    from pathlib import Path
    (tmp_path / "cola.json").write_text(json.dumps([{"key": [A, None, "mp3"], "limit": None, "title": "t"}]))
    lib = Library(tmp_path / "l.json", tmp_path)
    monkeypatch.setattr(Path, "read_text", busy(2, Path.read_text))
    assert len(Engine(lib, None, None).jobs) == 1


def test_a_name_never_becomes_a_special_windows_folder():
    guid = "{645FF040-5081-101B-9F08-00AA002F954E}"
    for title in (f"Verano.{guid}", f"Verano.?{guid}"):
        assert safe_name(title) == f"Verano {guid}"


def test_a_file_that_looks_like_a_comment_stays_in_the_list(tmp_path):
    write_m3u(tmp_path / "l.m3u8", [("#1 - Hit.mp3", 3), ("b.mp3", 4)])
    assert (tmp_path / "l.m3u8").read_text("utf-8").splitlines()[2::2] == ["./#1 - Hit.mp3", "b.mp3"]


@pytest.mark.parametrize("message, says, stops", [
    ("[WinError 5] Acceso denegado: 'Tina Turner - Private Dancer.mp3'", "permiso", False),
    ("[Errno 13] Permission denied: 'x (En Directo).mp3'", "permiso", False),
    ("[WinError 32] El proceso no tiene acceso: 'Removed.mp3'", "Otro programa", False),
    ("[WinError 3] El sistema no puede encontrar la ruta: 'E:\\Private'", "disco", False),
    ("got 1429311 bytes, expected 2000000", "No se ha podido descargar", False),
    ("HTTP Error 429: Too Many Requests", "demasiado rápido", True),
    ("Video unavailable. YouTube is requiring a captcha challenge before playback", "robot", True),
    ("[Errno 28] No space left on device: 'Private'", "espacio", True),
    ("[Errno -2] Name or service not known: failed to resolve", "conexión", False),
])
def test_the_real_reason_is_told(message, says, stops):
    text, blocked = explain_error(message)
    assert says in text and blocked is stops


@pytest.mark.parametrize("title", ["Hey Ya! - Outkast (Glastonbury 2011)", "Hey Ya! - Outkast [8 bit]"])
def test_a_note_beside_the_artist_is_part_of_the_song(title):
    assert best(item(), [row(title, "x", 236)]) == []


def test_an_artist_with_brackets_in_the_name_is_still_found():
    assert best(item("Queencard", "(G)I-DLE", 160), [row("(G)I-DLE - Queencard (Official Music Video)", "1theK", 161)])


def test_a_remix_after_the_guests_is_not_the_original():
    assert best(item("Song ft. Someone Remix", "Band", 200), [row("Band - Song", "Band", 200)]) == []


def test_half_an_emoji_does_not_stop_the_queue(tmp_path):
    half = "a\ud83d"
    assert nice_name({"title": half, "channel": half}) == ("a\ufffd", "a\ufffd")
    assert nice_name({"title": "a\ud83d\ude00", "channel": "c"})[1] == "a😀"
    def probe(v, p):
        return {"kind": "list", "title": half, "entries": [{"id": v or B, "title": half, "channel": half, "duration": 3}]}
    def fetch(song, folder, *a):
        (tmp_path / folder).mkdir(exist_ok=True)
        (tmp_path / folder / f"{song['id']}.mp3").touch()
        return f"{song['id']}.mp3"
    e = Engine(Library(tmp_path / "l.json", tmp_path), fetch, probe, (0, 0))
    for link in ((A, None), (None, "PL1"), (B, None)):
        assert wait(e, e.add(*link, "mp3"))["status"] == "done"
    json.dumps(e.state(), ensure_ascii=False).encode()
    assert json.loads((tmp_path / "l.json").read_text("utf-8"))["playlists"]


def test_a_missing_disk_for_videos_does_not_hold_the_songs(tmp_path):
    (tmp_path / "m").mkdir()
    lib = Library(tmp_path / "l.json", tmp_path / "m", tmp_path / "usb" / "v")
    def fetch(song, folder, fmt, *a):
        lib.locate(folder).mkdir(exist_ok=True)
        (lib.locate(folder) / f"{song['id']}.mp3").touch()
        return f"{song['id']}.mp3"
    e = Engine(lib, fetch, listed(), (0, 0))
    ids = [e.add(A, None, "mp3"), e.add(A, None, "mp4"), e.add(B, None, "mp3")]
    assert [wait(e, i)["status"] for i in ids] == ["done", "blocked", "done"]


@pytest.mark.parametrize("folder", ["/media/ana/USB", "/run/media/ana/USB", "/mnt/usb", "/Volumes/USB"])
def test_on_linux_and_mac_an_unplugged_disk_is_not_made_up(tmp_path, folder):
    from pathlib import PurePosixPath
    class Unplugged(PurePosixPath):
        def is_dir(self):
            return str(self) != folder
    lib = Library(tmp_path / "l.json", tmp_path)
    lib.music = Unplugged(folder)
    lib.videos = lib.music / "Vídeos"
    with pytest.raises(ValueError, match="Conecta el disco"):
        lib.check("mp3")
    lib.music = Unplugged(folder + "/Música")      # another folder, on a disk that is there
    lib.check("mp3")


def test_files_held_while_opening_lose_nothing(tmp_path, monkeypatch):
    from pathlib import Path
    Settings(tmp_path / "settings.json").update({"format": "m4a"})
    lib = Library(tmp_path / "l.json", tmp_path)
    lib.add("P", "mp3", A, "a.mp3")
    lib.add("P", "mp3", B, "b.mp3")
    real = Path.read_text
    monkeypatch.setattr(Path, "read_text", busy(2, real))
    again = Settings(tmp_path / "settings.json")
    assert again["format"] == "m4a" and not again.first
    monkeypatch.setattr(Path, "read_text", busy(2, real))
    assert B in Library(tmp_path / "l.json", tmp_path).data["files"]["P|mp3"]
    monkeypatch.setattr(Path, "read_text", busy(5, real))      # never released: at least it is not set aside as broken
    Library(tmp_path / "l.json", tmp_path)
    assert (tmp_path / "l.json").exists()


@pytest.mark.parametrize("message, says", [
    ("[Errno 30] Read-only file system: 'Private Dancer.mp3'", "protegido"), ("[Errno 5] Input/output error: 'Private'", "disco"),
    ("[Errno 22] Invalid argument: 'Private?.mp3'", "nombre"), ("[WinError 206] El nombre es demasiado largo: 'Private'", "nombre"),
    ("[Errno 36] File name too long: 'Private'", "nombre"), ("[Errno 2] No such file or directory: 'Private'", "archivo")])
def test_more_faults_of_this_computer(message, says):
    assert says in explain_error(message)[0]


@pytest.mark.parametrize("title", ["Queencard - (G)I-DLE (8 bit)", "(G)I-DLE (Glastonbury 2011) - Queencard"])
def test_an_artist_with_brackets_is_not_an_excuse(title):
    assert best(item("Queencard", "(G)I-DLE", 160), [row(title, "x", 160)]) == []
