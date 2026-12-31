"""The program is started here the way its window starts it."""
import http.client
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def start(folder):
    p = subprocess.Popen([sys.executable, str(ROOT / "launch.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         env={**os.environ, "MUSICA_DATA": str(folder), "GOTA_HIJO": "1", "GOTA_PORT": "18770", "PYTHONUTF8": "1"})
    mark = p.stdout.readline().decode().split()
    return p, mark


@pytest.fixture
def program(tmp_path):
    (tmp_path / "settings.json").write_text(json.dumps({"auto_update": False, "music": str(tmp_path / "Music")}), "utf-8")
    p, mark = start(tmp_path)
    try:
        assert mark and mark[0] == "GOTA" and len(mark) == 3, (tmp_path / "server.log").read_text("utf-8")
        yield p, int(mark[1]), mark[2]
    finally:
        p.kill()
        p.wait()


def ask(port, path, method="GET", body=None, **headers):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request(method, path, body, headers)
    r = c.getresponse()
    return r.status, r.headers, r.read()


def test_it_starts_and_serves_the_page(program):
    _, port, key = program
    status, h, body = ask(port, f"/?clave={key}")
    cookie = h["Set-Cookie"].partition(";")[0]
    assert status == 200 and h["Content-Type"].startswith("text/html") and b"<" in body
    assert "default-src 'self'" in h["Content-Security-Policy"] and h["X-Content-Type-Options"] == "nosniff"
    assert "HttpOnly" in h["Set-Cookie"] and "SameSite=Strict" in h["Set-Cookie"]
    assert json.loads(ask(port, "/api/state?since=0", Cookie=cookie)[2])["jobs"] == []
    settings = json.loads(ask(port, "/api/settings", Cookie=cookie)[2])
    assert settings["format"] == "mp3" and settings["update"]["version"]
    assert ask(port, "/api/settings", "POST", b'{"format":"m4a"}', Cookie=cookie, **{"X-Musica": "1"})[0] == 200
    assert json.loads(ask(port, "/api/settings", Cookie=cookie)[2])["format"] == "m4a"


def test_another_program_without_the_key_gets_nothing(program):
    _, port, key = program
    for path in ("/", "/?clave=otra", "/?clave="):
        assert ask(port, path)[1]["Set-Cookie"] is None
    for cookie in ({}, {"Cookie": "gotele=otra"}, {"Cookie": "gotele="}, {"Cookie": "gotele=ñ".encode().decode("latin-1")}):
        for path in ("library", "state", "settings", "media", "cover"):
            assert ask(port, "/api/" + path, **cookie)[0] == 403
        assert ask(port, "/api/settings", "POST", b"{}", **{"X-Musica": "1", **cookie})[0] == 403


def test_it_dies_with_its_window(program):
    p, *_ = program
    p.stdin.close()
    assert p.wait(5) == 0


def test_the_last_log_survives_opening_again(tmp_path):
    (tmp_path / "server.log").write_text("the reason", "utf-8")
    (tmp_path / "settings.json").write_text(json.dumps({"auto_update": False, "music": str(tmp_path)}), "utf-8")
    p, _ = start(tmp_path)
    p.kill()
    p.wait()
    assert (tmp_path / "server.anterior.log").read_text("utf-8") == "the reason"


def test_it_opens_with_a_damaged_ytdlp(tmp_path):
    lib = tmp_path / "lib"
    (lib / "yt_dlp").mkdir(parents=True)
    (lib / "yt_dlp/__init__.py").write_bytes(b"\0" * 60)
    (lib / "yt_dlp-2099.1.1.dist-info").mkdir()
    (lib / ".ready").touch()
    (tmp_path / "settings.json").write_text(json.dumps({"auto_update": False, "music": str(tmp_path)}), "utf-8")
    p, mark = start(tmp_path)
    p.kill()
    p.wait()
    assert mark and mark[0] == "GOTA"
