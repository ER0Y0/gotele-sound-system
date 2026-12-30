import http.client, json, threading
import pytest
from server import make_server


class FakeEngine:
    jobs = {}
    def add(self, v, l, fmt, limit=None): return f"{v}|{l}|{fmt}"
    def state(self, since): return {"version": 1, "jobs": []}


@pytest.fixture
def port():
    s = make_server(FakeEngine(), 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s.server_address[1]
    s.shutdown()


def call(port, method, path, body=None, **headers):
    c = http.client.HTTPConnection("127.0.0.1", port)
    c.request(method, path, json.dumps(body) if body is not None else None, headers)
    r = c.getresponse()
    return r.status, r.read()


GOOD = {"X-Musica": "1", "Content-Type": "application/json"}
SONG = {"url": "https://youtu.be/vQSI-rUUYqA", "format": "mp3"}


def test_add(port):
    status, body = call(port, "POST", "/api/jobs", SONG, **GOOD)
    assert status == 200 and json.loads(body)["id"] == "vQSI-rUUYqA|None|mp3"


def test_rejects_other_sites_and_bad_input(port):
    assert call(port, "POST", "/api/jobs", SONG)[0] == 403
    assert call(port, "GET", "/api/state", Host="evil.com")[0] == 403
    assert call(port, "POST", "/api/jobs", {**SONG, "format": "exe"}, **GOOD)[0] == 400
    assert call(port, "POST", "/api/jobs", {"url": "https://evil.com", "format": "mp3"}, **GOOD)[0] == 400


def test_static_does_not_escape(port):
    assert call(port, "GET", "/../pyproject.toml")[0] == 404
    assert call(port, "GET", "/fonts/../../core.py")[0] == 404


def test_javascript_type_does_not_depend_on_windows_registry(port, monkeypatch):
    import mimetypes
    monkeypatch.setattr(mimetypes, "guess_type", lambda *_: ("text/plain", None))
    c = http.client.HTTPConnection("127.0.0.1", port)
    c.request("GET", "/gota.js")
    assert c.getresponse().getheader("Content-Type").startswith("text/javascript")


def test_settings_need_our_page(port):
    assert call(port, "POST", "/api/settings", {"format": "m4a"})[0] == 403
