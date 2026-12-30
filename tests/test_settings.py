import json
import pytest
import desktop, updater
from core import Library
from settings import Settings


@pytest.fixture
def s(tmp_path, monkeypatch):
    monkeypatch.setattr(desktop, "WINDOWS_PATHS", False)
    monkeypatch.setattr(desktop, "music_folder", lambda: tmp_path / "Music")
    return Settings(tmp_path / "settings.json")


def test_first_run_defaults(s, tmp_path):
    assert s.first and s.music == tmp_path / "Music" and s.videos == tmp_path / "Music" / "Vídeos"
    assert s["format"] == "mp3" and s["auto_update"] is True


def test_save_and_reload(s, tmp_path):
    s.update({"music": str(tmp_path / "Nueva"), "format": "m4a", "video_height": 720, "pause": "larga"})
    again = Settings(s.path)
    assert not again.first and again.music == tmp_path / "Nueva" and again["format"] == "m4a"
    assert again.music.is_dir()
    assert again.videos == tmp_path / "Nueva" / "Vídeos"  # follows the music folder until chosen


@pytest.mark.parametrize("bad", [
    {"format": "exe"}, {"video_height": 5}, {"pause": "ninguna"}, {"auto_update": "si"}, {"other": 1},
    {"music": "relativa/x"}, {"music": ""}, {"music": "/no/existe/esto"},
])
def test_bad_values_change_nothing(s, bad):
    with pytest.raises(ValueError):
        s.update({"mp3_quality": "alta", **bad})
    assert s["mp3_quality"] == "normal" and not s.path.exists()


def test_damaged_file_falls_back_to_defaults(s):
    s.path.write_text("{roto")
    assert Settings(s.path)["format"] == "mp3"
    s.path.write_text(json.dumps({"format": "exe", "pause": "larga"}))
    assert Settings(s.path)["format"] == "mp3" and Settings(s.path)["pause"] == "larga"


def test_windows_paths(monkeypatch):
    monkeypatch.setattr(desktop, "WINDOWS_PATHS", True)
    for bad in ("Music", "C:", "/home/x", "..\\x"):
        with pytest.raises(ValueError):
            desktop.to_local(bad)


@pytest.mark.skipif(not desktop.WSL, reason="WSL only")
def test_unknown_drive_is_explained(monkeypatch):
    monkeypatch.setattr(desktop, "WINDOWS_PATHS", True)
    with pytest.raises(ValueError, match="unidad"):
        desktop.to_local("Q:\\no\\existe")


def test_library_keeps_videos_in_their_own_folder(tmp_path):
    lib = Library(tmp_path / "l.json", tmp_path / "m", tmp_path / "v")
    assert lib.locate("Mix") == tmp_path / "m" / "Mix"
    assert lib.locate("Vídeos") == tmp_path / "v"
    assert lib.locate("Vídeos/Mix") == tmp_path / "v" / "Mix"


def test_missing_drive_is_reported(tmp_path):
    lib = Library(tmp_path / "l.json", tmp_path / "usb" / "m")
    with pytest.raises(ValueError, match="No encuentro"):
        lib.check()


def test_update_is_used_only_if_ready_and_newer(tmp_path, monkeypatch):
    monkeypatch.setattr(updater, "LIB", tmp_path / "lib")
    monkeypatch.setattr(updater, "STAGE", tmp_path / "lib-new")
    def stage(version, ready=True):
        (tmp_path / "lib-new" / f"yt_dlp-{version}.dist-info").mkdir(parents=True)
        if ready:
            (tmp_path / "lib-new" / ".ready").touch()
    path = []
    stage("2099.1.1", ready=False)
    assert updater.activate("2026.12.12", path) == "2026.12.12" and path == []
    (tmp_path / "lib-new" / ".ready").touch()
    assert updater.activate("2026.12.12", path) == "2099.1.1" and path == [str(tmp_path / "lib")]
    path.clear()
    assert updater.activate("2100.1.1", path) == "2100.1.1" and path == []
