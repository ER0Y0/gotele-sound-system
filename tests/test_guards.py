"""Protections that work today and that one careless line could remove."""
import json
import re
import threading
from pathlib import Path, PureWindowsPath

import pytest

import desktop
import updater
from core import Library, safe_name
from engine import Engine
from match import best
from server import make_server
from settings import Settings
from test_many import A, B, held, until
from test_rescue import item, row
from test_server import GOOD, SONG, call, port

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("bad, good", [
    ("AC/DC: Back\\Black", "AC-DC - Back-Black"), ('¿Qué? *"<Hola>"*|', "¿Qué 'Hola'-"), ("Fin...", "Fin"), (" . .hola. . ", "hola"),
    ("CON", "CON_"), ("nul", "nul_"), ("com1", "com1_"), ("a\x00b\x1fc\td", "abcd"), ("..", "Sin nombre"), ("", "Sin nombre"),
    ("x" * 300, "x" * 120), ("x" * 119 + ". y", "x" * 119)])
def test_names_are_valid_on_windows(bad, good):
    assert safe_name(bad) == good


@pytest.mark.parametrize("bad", [{"Host": "evil.com"}, {"Sec-Fetch-Site": "same-site"}, {"Transfer-Encoding": "chunked"},
                                 {"Content-Length": "x"}, {"Content-Length": "1000001"}])
def test_each_lock_holds_on_its_own(port, bad):
    assert call(port, "POST", "/api/jobs", None, **{**GOOD, **bad})[0] == 403


def test_a_disguised_domain_cannot_give_orders(port):
    assert call(port, "POST", "/api/jobs", SONG, **{**GOOD, "Host": "evil.com", "Sec-Fetch-Site": "same-origin"})[0] == 403


def test_only_this_computer_can_reach_it():
    server = make_server(None, 0)
    try:
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.server_close()


@pytest.mark.parametrize("seconds", [245, 227])  # 236 s: up to 5.9 s apart
def test_a_different_length_is_another_recording(seconds):
    assert best(item(), [row("Hey Ya!", "Outkast", seconds)]) == []


@pytest.fixture
def buttons(tmp_path):
    engine, go, seen = held(tmp_path)
    server = make_server(engine, 0, Settings(tmp_path / "settings.json"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    def send(path, **data):
        status, body = call(server.server_address[1], "POST", "/api/" + path, data, **GOOD)
        return status, json.loads(body)
    yield engine, go, seen, send
    go.set()
    server.shutdown()


def test_the_buttons_reach_the_engine(buttons):
    engine, go, seen, send = buttons
    job = engine.add(None, "PL1", "mp3")
    until(lambda: seen == [A])
    assert send("clear")[0] == 200 and job in engine.jobs      # what is being downloaded is not cleared
    assert send("skip", id=job, song=B)[0] == 200 and engine.jobs[job]["items"][1]["status"] == "left"
    assert send("cancel", id=job)[0] == 200
    until(lambda: engine.jobs[job]["status"] == "cancelled")
    go.set()
    assert send("retry", id=job)[0] == 200
    until(lambda: engine.jobs[job]["status"] == "done")
    assert [i["status"] for i in engine.jobs[job]["items"]] == ["done", "left", "done"]
    assert send("sync")[0] == 200
    until(lambda: not engine.busy())
    assert send("clear")[0] == 200 and not engine.jobs


def test_the_folder_does_not_change_with_downloads_going_on(buttons, tmp_path):
    engine, _, seen, send = buttons
    engine.add(None, "PL1", "mp3")
    until(lambda: seen == [A])
    before = engine.lib.music
    status, answer = send("settings", format="m4a")
    assert status == 400 and "descargas en marcha" in answer["error"] and engine.lib.music == before


def test_the_buttons_that_open_something(buttons, tmp_path, monkeypatch):
    engine, _, _, send = buttons
    seen = []
    monkeypatch.setattr(desktop, "open_folder", lambda p: seen.append(p))
    monkeypatch.setattr(desktop, "open_browser", lambda u: seen.append(u))
    monkeypatch.setattr(desktop, "pick_folder", lambda start, title: "/elegida")
    monkeypatch.setattr(updater, "start", lambda by_hand=False: seen.append(by_hand))
    monkeypatch.setattr(updater, "go_back", lambda: seen.append("back"))
    engine.lib.music.mkdir(exist_ok=True)
    assert send("folder")[0] == 200 and send("pick")[1] == {"path": "/elegida"} and send("update")[0] == 200
    assert send("go_back")[0] == 200 and send("new_gotele")[0] == 200
    assert seen == [engine.lib.music, True, "back", updater.DOWNLOAD]


def test_the_new_gotele_comes_for_this_system():
    import re
    import subprocess
    import sys
    for native, mac, name in ((True, False, "Gotele-Sound-System-Windows.zip"), (False, True, "Gotele-Sound-System-Mac.dmg"), (False, False, "Gotele-Sound-System-Linux.deb")):
        code = "import sys; sys.path.insert(0, sys.argv[1]); import desktop; desktop.NATIVE, desktop.MAC = sys.argv[2] == 'True', sys.argv[3] == 'True'; import updater; print(updater.DOWNLOAD, updater.status['windows'], updater.status['mac'])"
        out = subprocess.run([sys.executable, "-c", code, str(ROOT), str(native), str(mac)], capture_output=True, text=True).stdout.split()
        assert out == ["https://github.com/ER0Y0/gotele-sound-system/releases/latest/download/" + name, str(native), str(mac)]
    readme = (ROOT / "README.md").read_text("utf-8")      # the same name that people download the first time
    assert set(re.findall(r"latest/download/([\w.-]+)", readme)) <= {"Gotele-Sound-System-Windows.zip", "Gotele-Sound-System-Mac.dmg", "Gotele-Sound-System-Linux.deb"}


def test_windows_paths_are_accepted(monkeypatch):
    monkeypatch.setattr(desktop, "WINDOWS_PATHS", True)
    monkeypatch.setattr(desktop, "WSL", False)
    monkeypatch.setattr(desktop, "Path", PureWindowsPath)      # the rules of Windows, from any system
    for good in (r"C:\Users\Ana\Music", "D:/Música", r"\\nas\musica\Ana", '"E:\\Mi música"'):
        assert str(desktop.to_local(good)) == good.strip('"').replace("/", "\\")


def test_a_damaged_queue_does_not_stop_the_program(tmp_path):
    for broken in (b"", b"\0" * 300, b"{}", b'[{"key": null}]', b"[1]"):
        (tmp_path / "cola.json").write_bytes(broken)
        assert Engine(Library(tmp_path / "library.json", tmp_path), None, None).jobs == {}


def test_the_version_is_the_same_everywhere():
    assert f'version = "{updater.VERSION}"' in (ROOT / "pyproject.toml").read_text("utf-8")
    assert json.loads((ROOT / "escritorio/package.json").read_text("utf-8"))["version"] == updater.VERSION
    for script in ("windows", "linux"):
        assert not re.search(r"\b1\.0\.\d", (ROOT / script / "empaquetar.sh").read_text("utf-8")), script


def test_what_only_windows_uses(tmp_path, monkeypatch):
    import subprocess
    import sys
    import youtube
    code = "import sys; sys.path.insert(0, sys.argv[1]); import desktop; desktop.NATIVE = True; import settings; print(settings.DATA.name, settings.DATA.parent)"
    env = {k: v for k, v in __import__("os").environ.items() if k != "MUSICA_DATA"}
    out = subprocess.run([sys.executable, "-c", code, str(ROOT)], cwd=ROOT, env={**env, "LOCALAPPDATA": str(tmp_path), "PYTHONUTF8": "1"}, capture_output=True, text=True, encoding="utf-8")
    assert out.stdout.strip() == f"Gota {tmp_path}"      # with another name, everybody would lose their library
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/deno.exe").touch()
    monkeypatch.setattr(youtube, "ROOT", tmp_path)
    monkeypatch.setattr(desktop, "NATIVE", True)
    assert youtube.runtimes() == {"deno": {"path": str(tmp_path / "bin" / "deno.exe")}}


def test_what_ytdlp_says_is_cleaned(monkeypatch):
    import youtube
    class Fake:
        def __init__(self, options): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def extract_info(self, url, download): return {"title": "a\ud83d", "channel": "c\ud83d", "entries": []}
    monkeypatch.setattr(youtube.yt_dlp, "YoutubeDL", Fake)
    assert youtube.probe(None, "PL1")["title"] == "a\ufffd"
    found = youtube.probe(A, None)
    assert found["title"] == "a\ufffd" and found["entries"][0]["channel"] == "c\ufffd"
