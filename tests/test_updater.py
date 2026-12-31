"""Getting a new yt-dlp must never leave the program without one."""
import io
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

import updater

ROOT = Path(__file__).resolve().parents[1]
OLD, NEW = "2026.12.12", "2099.1.1"


def ago(days):
    return time.strftime("%Y-%m-%dT%H:%M:%S.000000Z", time.gmtime(time.time() - days * 86400))


@pytest.fixture
def up(tmp_path, monkeypatch):
    monkeypatch.setattr(updater, "DATA", tmp_path)
    monkeypatch.setattr(updater, "LIB", tmp_path / "lib")
    monkeypatch.setattr(updater, "STAGE", tmp_path / "lib-new")
    monkeypatch.setattr(updater, "status", {**updater.status, "version": OLD, "state": "idle", "message": "", "own": False, "gotele": None})
    up = type("Up", (), {"orders": [], "days": 30, "pypi": NEW, "github": "v" + updater.VERSION, "pip": 0, "imports": 0, "asked": []})()
    def urlopen(request, **k):
        url = getattr(request, "full_url", request)
        up.asked.append(url)
        answer = up.github if "github" in url else up.pypi
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(json.dumps({"tag_name": answer} if "github" in url else
                                     {"info": {"version": answer}, "urls": [{"upload_time_iso_8601": ago(up.days)}]}).encode())
    def run(command):
        up.orders.append(command)
        if "install" in command:
            (tmp_path / "lib-new" / f"yt_dlp-{up.pypi}.dist-info").mkdir(parents=True)
            return subprocess.CompletedProcess(command, up.pip, "", "pip says no")
        return subprocess.CompletedProcess(command, up.imports, "", "import says no")
    monkeypatch.setattr(updater.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(updater, "run", run)
    return up


@pytest.mark.parametrize("latest, pip, imports, state, ready", [
    (NEW, 0, 0, "ready", True), ("2026.1.1", 0, 0, "idle", False), (NEW, 1, 0, "error", False), (NEW, 0, 1, "error", False)])
def test_a_new_version_is_prepared_apart(up, tmp_path, latest, pip, imports, state, ready):
    up.pypi, up.pip, up.imports = latest, pip, imports
    updater.update()
    assert updater.status["state"] == state and (tmp_path / "lib-new/.ready").exists() == ready
    if up.orders:
        assert "--only-binary" in up.orders[0] and f"yt-dlp[default,pin]=={latest}" in up.orders[0]


def test_a_version_just_published_waits_unless_asked_for(up):
    up.days = 1
    updater.update()
    assert not up.orders and updater.status["state"] == "idle"
    updater.update(by_hand=True)
    assert up.orders and updater.status["state"] == "ready"


def test_after_the_wait_it_is_installed_alone(up):
    up.days = 4
    updater.update()
    assert updater.status["state"] == "ready"


def test_only_a_lost_connection_is_called_that(up, capsys):
    up.pypi = OSError("no route")
    updater.update()
    assert "conexión" in updater.status["message"] and "no route" in capsys.readouterr().err
    up.pypi, up.imports = NEW, 1
    updater.update()
    assert "conexión" not in updater.status["message"] and "import says no" in capsys.readouterr().err


def test_a_child_does_not_wait_for_the_window():
    """On Windows, a child that inherits the pipe the window holds never starts."""
    code = ("import sys, threading, time, os; sys.path.insert(0, sys.argv[1]); import launch, updater\n"
            "threading.Thread(target=launch.follow_parent, daemon=True).start(); time.sleep(.3)\n"
            "print(updater.run([sys.executable, '-c', 'print(7)']).stdout.strip(), flush=True); os._exit(0)")
    p = subprocess.Popen([sys.executable, "-c", code, str(ROOT)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        assert p.wait(20) == 0 and p.stdout.read().split() == [b"7"]
    finally:
        p.kill()


def copy(tmp_path, folder="lib", version=NEW, code="", ejs=""):
    lib = tmp_path / folder
    for name, text in {"yt_dlp": code, "yt_dlp_ejs": ejs}.items():
        (lib / name).mkdir(parents=True)
        (lib / name / "__init__.py").write_text(text)
    (lib / f"yt_dlp-{version}.dist-info").mkdir()
    (lib / ".ready").touch()
    return lib


@pytest.fixture
def modules():
    kept = {k: v for k, v in sys.modules.items() if k.partition(".")[0] in ("yt_dlp", "yt_dlp_ejs")}
    for k in kept:
        del sys.modules[k]
    yield
    for k in [k for k in sys.modules if k.partition(".")[0] in ("yt_dlp", "yt_dlp_ejs")]:
        del sys.modules[k]
    sys.modules.update(kept)


def test_a_damaged_copy_is_put_aside(up, tmp_path, modules, monkeypatch):
    lib = copy(tmp_path, code="import helper_of_ytdlp\n", ejs="raise ImportError('half written')")
    (lib / "helper_of_ytdlp.py").write_text("")
    monkeypatch.setattr(sys, "path", list(sys.path))
    assert updater.load() == updater.importlib.metadata.version("yt-dlp")
    import yt_dlp
    assert "helper_of_ytdlp" not in sys.modules and str(lib) not in sys.path and not Path(yt_dlp.__file__).is_relative_to(lib)
    assert not (lib / ".ready").exists() and updater.status["own"] is False


def test_a_good_copy_is_used(up, tmp_path, modules, monkeypatch):
    lib = copy(tmp_path)
    monkeypatch.setattr(sys, "path", list(sys.path))
    assert updater.load() == NEW and updater.status["own"] is True
    import yt_dlp
    assert Path(yt_dlp.__file__).is_relative_to(lib)


def test_a_folder_held_by_the_antivirus_does_not_stop_the_start(up, tmp_path, monkeypatch):
    copy(tmp_path, "lib-new")
    def busy(self, target):
        raise PermissionError(13, "busy")
    monkeypatch.setattr(Path, "rename", busy)
    path = []
    assert updater.activate(OLD, path) == OLD and path == []
    monkeypatch.undo()


def test_going_back_to_the_bundled_one(up, tmp_path):
    copy(tmp_path)
    copy(tmp_path, "lib-new")
    updater.status.update(version=NEW, own=True)
    updater.go_back()
    assert updater.status["version"] == updater.importlib.metadata.version("yt-dlp") and updater.status["own"] is False
    path = []
    assert updater.activate(OLD, path) == OLD and path == []


def test_what_was_put_back_returns_only_by_hand_or_with_a_newer_one(up, tmp_path):
    copy(tmp_path)
    updater.status.update(version=NEW, own=True)
    updater.go_back()
    updater.status["version"] = OLD
    updater.update()
    assert not up.orders
    up.pypi = "2099.2.2"
    updater.update()
    assert up.orders and updater.status["state"] == "ready"
    up.orders.clear()
    up.pypi = NEW
    updater.update(by_hand=True)
    assert up.orders


def test_it_is_already_working_while_it_asks_about_gotele(up, monkeypatch):
    seen = []
    monkeypatch.setattr(updater, "look_for_gotele", lambda by_hand: seen.append((updater.status["state"], updater.lock.locked(), by_hand)))
    updater.start(by_hand=True)
    for _ in range(200):
        if updater.status["state"] == "ready":
            break
        time.sleep(.01)
    assert seen == [("working", True, True)]


def test_the_pip_of_this_computer_has_no_say(up, monkeypatch):
    monkeypatch.setattr(updater.importlib.util, "find_spec", lambda name: True)
    updater.update()
    assert {"--isolated", "--no-cache-dir"} <= set(up.orders[0])


def test_going_back_waits_for_an_update_in_progress(up, tmp_path):
    lib = copy(tmp_path)
    with updater.lock:
        with pytest.raises(ValueError):
            updater.go_back()
    assert (lib / ".ready").exists()


def test_a_new_gotele_is_announced_and_asked_for_once_a_day(up, tmp_path):
    up.github = "v99.0.0"
    updater.look_for_gotele()
    updater.look_for_gotele()
    assert updater.status["gotele"] == "99.0.0" and len(up.asked) == 1
    updater.status["gotele"] = None
    updater.look_for_gotele()          # opened again the same day: still known without asking
    assert updater.status["gotele"] == "99.0.0" and len(up.asked) == 1
    updater.look_for_gotele(by_hand=True)
    assert len(up.asked) == 2


@pytest.mark.parametrize("answer", ["v" + updater.VERSION if hasattr(updater, "VERSION") else "", "v0.9", "nightly", None, OSError("offline")])
def test_no_news_is_no_announcement(up, answer):
    up.github = answer
    updater.look_for_gotele()
    assert updater.status["gotele"] is None


def test_a_damaged_note_about_gotele_is_ignored(up, tmp_path):
    for text in ("", "[]", '{"asked": "x"}', '{"asked": 9999999999999, "latest": 3}'):
        (tmp_path / "novedad.json").write_text(text)
        updater.look_for_gotele()
        assert updater.status["gotele"] is None
