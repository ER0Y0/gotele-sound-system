import json, os, socket, subprocess, threading, time
import pytest
import desktop
from core import Library
from engine import Engine
from server import make_server


class Fake:
    jobs, added = {}, []
    def add(self, *a): self.added.append(a); return "1"
    def state(self, since): return {}


@pytest.fixture
def port():
    Fake.added = []
    s = make_server(Fake(), 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s.server_address[1]
    s.shutdown()


HIDDEN = (b'POST /api/jobs HTTP/1.1\r\nHost: localhost\r\nX-Musica: 1\r\nContent-Length: %d\r\n\r\n%s')
BODY = b'{"url":"https://youtu.be/vQSI-rUUYqA","format":"mp3"}'


@pytest.mark.parametrize("head,junk", [
    (b"Content-Length: {n}", b"x" * 300000), (b"Content-Length: {n}", b""), (b"Transfer-Encoding: chunked", b""), (b"Content-Length: -1", b"")])
def test_a_rejected_request_cannot_carry_another_one_inside(port, head, junk):
    inner = HIDDEN % (len(BODY), BODY)
    head = head.replace(b"{n}", str(len(junk + inner)).encode())
    with socket.create_connection(("127.0.0.1", port), 3) as c:
        try:
            c.sendall(b"POST /x HTTP/1.1\r\nHost: evil.com\r\n" + head + b"\r\n\r\n" + junk + inner)
            while c.recv(65536): pass
        except ConnectionError: pass
    time.sleep(.1)
    assert Fake.added == []


def test_orders_from_another_site_are_refused_even_with_our_header(port):
    import http.client
    c = http.client.HTTPConnection("127.0.0.1", port)
    c.request("POST", "/api/jobs", BODY, {"X-Musica": "1", "Sec-Fetch-Site": "cross-site"})
    assert c.getresponse().status == 403 and Fake.added == []


def test_folder_names_never_become_powershell_code(monkeypatch):
    import base64
    seen = {}
    monkeypatch.setattr(desktop, "WINDOWS_PATHS", True)
    monkeypatch.setattr(subprocess, "run", lambda cmd, **k: seen.update(cmd=cmd) or subprocess.CompletedProcess(cmd, 0, b"C:\\x", b""))
    desktop.pick_folder("C:\\d\u2019Ana\u2019; calc; \u2018", "Elige")
    script = base64.b64decode(seen["cmd"][-1]).decode("utf-16-le")
    assert "calc" not in script and "Ana" not in script


def test_damaged_library_comes_back_from_its_copy(tmp_path):
    path = tmp_path / "library.json"
    lib = Library(path, tmp_path); lib.add("A", "mp3", "x", "x.mp3"); lib.add("A", "mp3", "y", "y.mp3")
    path.write_bytes(b"\0" * 500)
    again = Library(path, tmp_path)
    assert again.data["files"]["A|mp3"]["x"] == "x.mp3"
    path.write_bytes(b""); path.with_suffix(".bak").write_bytes(b"{")
    assert Library(path, tmp_path).data == {"playlists": {}, "files": {}}


def song(video, playlist): return {"title": "T", "entries": [{"id": video or "v", "title": "A - B", "duration": 1}]}


def wait(check):
    for _ in range(300):
        if check(): return
        time.sleep(.01)
    assert check()


def test_unfinished_downloads_survive_a_restart(tmp_path):
    hold = threading.Event()
    lib = Library(tmp_path / "library.json", tmp_path)
    one = Engine(lib, lambda *a: hold.wait(5) or "n.mp3", song, (0, 0))
    one.titles[("bbb", None)] = "Beat It"
    one.add("aaa", None, "mp3"); one.add("bbb", None, "mp3")
    wait(lambda: one.jobs["1"]["status"] == "running")
    done = []
    two = Engine(Library(tmp_path / "library.json", tmp_path), lambda i, f, *a: done.append(i["id"]) or "n.mp3", song, (0, 0))
    assert [(j["key"][0], j["status"]) for j in two.jobs.values()] == [("aaa", "cancelled"), ("bbb", "cancelled")]
    assert two.jobs["2"]["title"] == "Beat It"
    for i in list(two.jobs): two.retry(i)
    wait(lambda: not two.busy())
    assert done == ["aaa", "bbb"]
    assert Engine(Library(tmp_path / "library.json", tmp_path), None, None).jobs == {}
    hold.set()


def test_asking_again_while_it_stops_starts_a_new_one(tmp_path):
    hold = threading.Event()
    e = Engine(Library(tmp_path / "library.json", tmp_path), lambda *a: hold.wait(5) or "n.mp3", song, (0, 0))
    first = e.add("aaa", None, "mp3"); wait(lambda: e.jobs[first]["status"] == "running")
    e.cancel(first)
    assert e.add("aaa", None, "mp3") != first
    hold.set()


def test_a_finished_song_reaches_another_disk_whole_or_not_at_all(tmp_path, monkeypatch):
    import youtube
    real = os.replace
    def other_disk(a, b):
        if not str(a).endswith(".part"): raise OSError(18, "Invalid cross-device link")
        real(a, b)
    monkeypatch.setattr(youtube.os, "replace", other_disk)
    (tmp_path / "a.mp3").write_bytes(b"song")
    youtube.deliver(tmp_path / "a.mp3", tmp_path / "Lista" / "a.mp3")
    assert [p.name for p in (tmp_path / "Lista").iterdir()] == ["a.mp3"] and not (tmp_path / "a.mp3").exists()
    (tmp_path / "b.mp3").write_bytes(b"song")
    monkeypatch.setattr(youtube.shutil, "copyfile", lambda a, b: (b.write_bytes(b"so"), (_ for _ in ()).throw(OSError("full")))[0])
    with pytest.raises(OSError): youtube.deliver(tmp_path / "b.mp3", tmp_path / "Lista" / "b.mp3")
    assert len(list((tmp_path / "Lista").iterdir())) == 1
