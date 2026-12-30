import time
from core import Library
from engine import Blocked, Engine


def make(tmp_path, fetch, probe=None):
    music = tmp_path / "music"
    music.mkdir()
    lib = Library(tmp_path / "lib.json", music)
    entries = [{"id": f"id{i}", "title": f"T{i}", "channel": "C", "duration": 60} for i in range(3)]
    probe = probe or (lambda v, l: {"kind": "list" if l else "single", "title": "Mix", "entries": entries if l else entries[:1]})
    return Engine(lib, fetch=fetch, probe=probe, pause=(0, 0)), lib, music


def wait(engine, job):
    for _ in range(300):
        if engine.jobs[job]["status"] not in ("queued", "running"):
            return engine.jobs[job]
        time.sleep(0.01)
    raise AssertionError("timeout")


def ok_fetch(lib, music, seen):
    def fetch(item, folder, fmt, progress, cancelled):
        seen.append(item["id"])
        name = f"{item['title']}.{fmt}"
        (music / folder).mkdir(parents=True, exist_ok=True)
        (music / folder / name).write_text("x")
        return name
    return fetch


def test_playlist_downloads_then_only_new(tmp_path):
    seen = []
    e, lib, music = make(tmp_path, None)
    e.fetch = ok_fetch(lib, music, seen)
    job = wait(e, e.add(None, "PL1", "mp3"))
    assert job["status"] == "done" and seen == ["id0", "id1", "id2"]
    assert (music / "Mix" / "Mix.m3u8").exists()
    job = wait(e, e.add(None, "PL1", "mp3"))
    assert [i["status"] for i in job["items"]] == ["skipped"] * 3 and len(seen) == 3
    assert [p["title"] for p in e.playlists()] == ["Mix"]


def test_one_failure_does_not_stop_the_rest_and_retry_works(tmp_path):
    seen, broken = [], {"id1"}
    e, lib, music = make(tmp_path, None)
    good = ok_fetch(lib, music, seen)
    def fetch(item, *a):
        if item["id"] in broken:
            raise RuntimeError("Private video")
        return good(item, *a)
    e.fetch = fetch
    job = wait(e, e.add(None, "PL1", "mp3"))
    assert [i["status"] for i in job["items"]] == ["done", "error", "done"]
    broken.clear()
    e.retry(job["id"])
    job = wait(e, job["id"])
    assert [i["status"] for i in job["items"]] == ["done"] * 3 and len(seen) == 3


def test_block_stops_job(tmp_path):
    calls = []
    def fetch(item, *a):
        calls.append(1)
        raise Blocked("bloqueo")
    e, *_ = make(tmp_path, fetch)
    job = wait(e, e.add(None, "PL1", "mp3"))
    assert job["status"] == "blocked" and len(calls) == 1
    assert job["items"][2]["status"] == "pending"


def test_cancel(tmp_path):
    def fetch(item, folder, fmt, progress, cancelled):
        while not cancelled():
            time.sleep(0.005)
        raise RuntimeError("stopped")
    e, *_ = make(tmp_path, fetch)
    j = e.add(None, "PL1", "mp3")
    time.sleep(0.05)
    e.cancel(j)
    job = wait(e, j)
    assert job["status"] == "cancelled" and not any(i["status"] == "error" for i in job["items"])


def test_single_goes_to_its_folder(tmp_path):
    seen = []
    e, lib, music = make(tmp_path, None)
    e.fetch = ok_fetch(lib, music, seen)
    wait(e, e.add("id0", None, "mp3"))
    wait(e, e.add("id0", None, "mp4"))
    assert (music / "Canciones sueltas" / "T0.mp3").exists()
    assert (music / "Vídeos" / "T0.mp4").exists()
    assert e.playlists() == []
