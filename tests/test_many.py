"""Many links at once, and taking songs out of what is being downloaded."""
import json
import threading
import time
from core import Library
from engine import Blocked, Engine
from test_engine import make, ok_fetch, wait
from server import make_server
from test_server import GOOD, call as raw_call

A, B, C = "a" * 11, "b" * 11, "c" * 11


def start(tmp_path):
    engine, _, _ = held(tmp_path)
    server = make_server(engine, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1], engine


def call(*a, **k):
    status, body = raw_call(*a, **k)
    return status, json.loads(body)


def until(ask):
    for _ in range(300):
        if ask():
            return True
        time.sleep(0.01)
    raise AssertionError("timeout")


def single(video, playlist):
    if playlist:
        return {"kind": "list", "title": "Mix", "entries": [{"id": v, "title": v[0], "channel": "C", "duration": 60} for v in (A, B, C)]}
    return {"kind": "single", "title": video[0], "entries": [{"id": video, "title": video[0], "channel": "C", "duration": 60}]}


def held(tmp_path):
    """An engine whose first song stays downloading until it is told to stop or go."""
    go, seen = threading.Event(), []
    def fetch(item, folder, fmt, progress, cancelled):
        seen.append(item["id"])
        while not go.is_set():
            if cancelled():
                raise RuntimeError("cancelled")
            time.sleep(0.005)
        (music / folder).mkdir(parents=True, exist_ok=True)
        (music / folder / f"{item['title']}.{fmt}").write_text("x")
        return f"{item['title']}.{fmt}"
    e, lib, music = make(tmp_path, fetch, single)
    return e, go, seen


def test_many_links_become_one_download_each(tmp_path):
    e, go, seen = held(tmp_path); go.set()
    ids = e.add_many([(A, None), (B, None), (A, None), (None, "PL1")], "mp3")
    assert len(set(ids)) == 3
    assert all(wait(e, i)["status"] == "done" for i in ids)


def test_a_block_holds_everything_that_was_waiting(tmp_path):
    e, lib, music = make(tmp_path, None, single)
    seen, blocked = [], [True]
    good = ok_fetch(lib, music, seen)
    def fetch(item, *a):
        if blocked[0]:
            seen.append("no")
            raise Blocked("demasiado rápido")
        return good(item, *a)
    e.fetch = fetch
    ids = e.add_many([(A, None), (B, None), (C, None)], "mp3")
    until(lambda: all(e.jobs[i]["status"] == "blocked" for i in ids))
    time.sleep(0.05)
    assert seen == ["no"]
    blocked[0] = False
    for i in ids:
        e.retry(i)
    assert all(wait(e, i)["status"] == "done" for i in ids) and seen == ["no", A, B, C]


def test_a_block_while_reading_the_link_also_holds_the_rest(tmp_path):
    asked = []
    def probe(video, playlist):
        asked.append(video)
        raise RuntimeError("Sign in to confirm you're not a bot")
    e, lib, music = make(tmp_path, None, probe)
    ids = e.add_many([(A, None), (B, None)], "mp3")
    until(lambda: all(e.jobs[i]["status"] == "blocked" for i in ids))
    assert asked == [A] and "robot" in e.jobs[ids[0]]["message"]


def test_loose_songs_also_wait_between_downloads(tmp_path):
    e, lib, music = make(tmp_path, None, single)
    times = []
    good = ok_fetch(lib, music, [])
    e.fetch = lambda *a: (times.append(time.monotonic()), good(*a))[1]
    e.pause = (0.15, 0.15)
    for i in e.add_many([(A, None), (B, None)], "mp3"):
        wait(e, i)
    assert times[1] - times[0] >= 0.14


def test_take_one_song_out_of_a_playlist(tmp_path):
    e, go, seen = held(tmp_path)
    job = e.add(None, "PL1", "mp3")
    until(lambda: seen == [A])
    e.skip(job, C)             # still waiting its turn
    e.skip(job, A)             # downloading right now
    until(lambda: seen == [A, B])
    go.set()
    assert [i["status"] for i in wait(e, job)["items"]] == ["left", "done", "left"]
    e.retry(job)
    assert [i["status"] for i in wait(e, job)["items"]] == ["left", "done", "left"]


def test_songs_taken_out_stay_out_after_reopening(tmp_path):
    e, go, seen = held(tmp_path)
    job = e.add(None, "PL1", "mp3")
    until(lambda: seen == [A])
    e.skip(job, C)
    again = Engine(Library(tmp_path / "lib.json", tmp_path / "music"), fetch=e.fetch, probe=single, pause=(0, 0))
    go.set()
    (old,) = again.jobs
    again.retry(old)
    assert [i["status"] for i in wait(again, old)["items"]][2] == "left"


def test_remove_waiting_running_and_finished_downloads(tmp_path):
    e, go, seen = held(tmp_path)
    a, b, c = e.add_many([(A, None), (B, None), (C, None)], "mp3")
    until(lambda: seen == [A])
    e.remove(b)
    assert b not in e.jobs
    e.remove(a)
    until(lambda: a not in e.jobs)
    go.set()
    assert wait(e, c)["status"] == "done" and seen == [A, C]
    e.remove(c)
    assert not e.jobs


def test_server_sorts_a_pasted_list(tmp_path):
    port, engine = start(tmp_path)
    urls = [f"https://youtu.be/{A}", f"https://music.youtube.com/watch?v={A}&list=PL1234", f"https://www.youtube.com/watch?v={B}&list=RDxx",
            "https://www.youtube.com/playlist?list=PL1234", "https://www.youtube.com/@canal"]
    status, out = call(port, "POST", "/api/links", {"urls": urls}, **GOOD)
    assert status == 200 and [(x["video"], x["playlist"]) for x in out["links"]] == [(A, None), (B, None), (None, "PL1234")]
    assert out["repeated"] == 1 and out["bad"] == 1
    assert call(port, "POST", "/api/links", {"urls": "x"}, **GOOD)[0] == 400


def test_server_downloads_a_pasted_list(tmp_path):
    port, engine = start(tmp_path)
    status, out = call(port, "POST", "/api/many", {"urls": [f"https://youtu.be/{A}", f"https://youtu.be/{B}"], "format": "mp3"}, **GOOD)
    assert status == 200 and len(out["ids"]) == 2
    assert call(port, "POST", "/api/many", {"urls": ["https://evil.com"], "format": "mp3"}, **GOOD)[0] == 400
    assert call(port, "POST", "/api/many", {"urls": [f"https://youtu.be/{A}"], "format": "exe"}, **GOOD)[0] == 400
    assert call(port, "POST", "/api/remove", {"id": "999"}, **GOOD)[0] == 404


def test_a_long_notepad_fits(tmp_path):
    port, engine = start(tmp_path)
    urls = [f"https://music.youtube.com/watch?v={n:011d}&si=abcdefghijklmnop" for n in range(500)]
    status, out = call(port, "POST", "/api/links", {"urls": urls}, **GOOD)
    assert status == 200 and len(out["links"]) == 500


def test_peek_gives_title_and_artist(tmp_path):
    port, engine = start(tmp_path)
    engine.peek = lambda video: {"title": "Blur - Song 2", "channel": "Blur"}
    assert call(port, "POST", "/api/peek", {"url": f"https://youtu.be/{A}"}, **GOOD)[1] == {"title": "Song 2", "artist": "Blur"}
    engine.add_many([(A, None)], "mp3")


def test_dead_links_are_not_asked_in_a_burst(tmp_path):
    asked = []
    def probe(video, playlist):
        asked.append(time.monotonic())
        raise RuntimeError("Private video")
    e, lib, music = make(tmp_path, None, probe)
    e.pause = (0.3, 0.3)
    for i in e.add_many([(A, None), (B, None)], "mp3"):
        assert wait(e, i)["status"] == "error"
    assert asked[1] - asked[0] >= 0.09


def test_a_loose_song_already_here_is_not_asked_again(tmp_path):
    e, go, seen = held(tmp_path); go.set()
    wait(e, e.add(A, None, "mp3"))
    e.probe = None
    job = wait(e, e.add(A, None, "mp3"))
    assert job["status"] == "done" and job["items"][0]["status"] == "skipped" and job["title"] == "a"


def test_songs_taken_out_do_not_come_back_as_new(tmp_path):
    e, go, seen = held(tmp_path)
    job = e.add(None, "PL1", "mp3")
    until(lambda: seen == [A])
    e.skip(job, C); go.set(); wait(e, job)
    (again,) = e.sync_all()
    wait(e, again)
    assert seen == [A, B]
    wait(e, e.add(None, "PL1", "mp3"))      # asked for on purpose
    assert seen == [A, B, C]


def test_a_playlist_removed_while_it_is_read_leaves_nothing(tmp_path):
    go, reading = threading.Event(), threading.Event()
    def probe(video, playlist):
        reading.set(); go.wait(3)
        return single(video, playlist)
    e, lib, music = make(tmp_path, None, probe)
    job = e.add(None, "PL1", "mp3")
    reading.wait(3); e.remove(job); go.set()
    until(lambda: job not in e.jobs)
    assert not lib.data["playlists"]


def test_taking_out_the_song_that_is_waiting_shows_at_once(tmp_path):
    e, go, seen = held(tmp_path); go.set()
    e.pause = (1, 1)
    job = e.add(None, "PL1", "mp3")
    until(lambda: len(e.jobs[job]["items"]) == 3 and e.jobs[job]["items"][1]["status"] == "waiting")
    e.skip(job, B)
    assert e.jobs[job]["items"][1]["status"] == "left"
    assert [i["status"] for i in wait(e, job)["items"]] == ["done", "left", "done"]
