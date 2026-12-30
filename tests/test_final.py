"""What a review of the whole app found before giving it away."""
import json
import threading

import pytest

import youtube
from core import Library, explain_error
from engine import Engine
from server import make_server
from settings import Settings
from test_engine import make, wait
from test_many import held, until
from test_server import GOOD, call

A, B = "a" * 11, "b" * 11


def test_a_download_after_clearing_the_finished_ones(tmp_path):
    e, go, _ = held(tmp_path); go.set()
    assert wait(e, e.add(A, None, "mp3"))["status"] == "done"
    until(lambda: not e.busy())
    threading.Event().wait(.05)  # the worker is already waiting for the next one
    e.clear()
    assert wait(e, e.add(B, None, "mp3"))["status"] == "done"


def test_a_loose_song_that_failed_is_remembered_after_closing(tmp_path):
    def fetch(*a):
        raise RuntimeError("Temporary failure in name resolution")
    e, lib, _ = make(tmp_path, fetch)
    wait(e, e.add(A, None, "mp3"))
    until(lambda: json.loads(e.saved.read_text("utf-8")))
    again = Engine(lib, fetch, e.probe, (0, 0))
    assert [j["key"][0] for j in again.jobs.values()] == [A]
    again.clear()
    assert json.loads(again.saved.read_text("utf-8")) == []


@pytest.mark.parametrize("info", [{"is_live": True}, {"live_status": "is_upcoming"}])
def test_a_live_stream_is_refused(tmp_path, info):
    naming = youtube.Naming(Library(tmp_path / "l.json", tmp_path), "x", "mp3", {"id": A})
    with pytest.raises(Exception) as error:
        naming.run({"id": A, "title": "Radio", **info})
    assert "directo" in explain_error(str(error.value))[0]


def test_a_live_stream_is_not_replaced_by_another_video(tmp_path):
    def fetch(*a):
        raise RuntimeError("ERROR: Postprocessing: en directo")
    e, _, _ = make(tmp_path, fetch)
    e.search = lambda i: pytest.fail("no use")
    assert "directo" in wait(e, e.add(A, None, "mp3"))["items"][0]["error"]


@pytest.mark.parametrize("playlist", ["WL", "LL", "LM", "PLprivada"])
def test_a_song_inside_a_private_list_still_opens(tmp_path, playlist):
    e, lib, music = make(tmp_path, None)
    single = e.probe
    def probe(video, wanted):
        if wanted:
            raise RuntimeError("This playlist is private")
        return single(video, None)
    e.probe = probe
    server = make_server(e, 0, Settings(tmp_path / "s.json"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    status, body = call(server.server_address[1], "POST", "/api/inspect", {"url": f"https://www.youtube.com/watch?v={A}&list={playlist}"}, **GOOD)
    body = json.loads(body)
    assert status == 200 and body["single"]["title"] == "T0" and "list" not in body and body["playlist"] is None
