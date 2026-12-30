"""When a video fails, the very same song is looked for in another one."""
import json
import threading

import pytest

from core import Library, explain_error
from engine import Blocked, Engine
from match import best
from server import make_server
from settings import Settings
from test_engine import wait
from test_many import until
from test_server import GOOD as GOOD_HEADERS, call

DEAD, GOOD, OTHER = "d" * 11, "g" * 11, "o" * 11
SONG = {"id": DEAD, "title": "Hey Ya!", "channel": "Outkast", "duration": 236}


def row(title, channel, duration, video=GOOD):
    return {"id": video, "title": title, "channel": channel, "duration": duration}


def item(title="Hey Ya!", artist="Outkast", duration=236):
    return {"id": DEAD, "title": title, "artist": artist, "duration": duration}


@pytest.mark.parametrize("wanted, found", [
    (item(), row("Hey Ya!", "Outkast", 236)),
    (item(), row("OutKast - Hey Ya! (Lyrics)", "7clouds", 237)),
    (item("Don't Stop Me Now (Remastered 2011)", "Queen", 210), row("Queen - Don’t Stop Me Now (Official Lyric Video)", "Queen Official", 211)),
    (item("Another Brick In The Wall (Part 2)", "Pink Floyd", 239), row("Another Brick in the Wall, Pt. 2", "Pink Floyd", 242)),
    (item("Didn't I", "Darondo", 210), row("Didn't I", "Darondo - Topic", 210)),
    (item("Something About You", "EYEDRESS", 154), row("Eyedress - Something About You (Lyrics) ft. Dent May", "Blissful Mind", 154)),
    (item("Song (Live)", "Band", 200), row("Band - Song (Live)", "Band", 201)),
])
def test_the_same_song(wanted, found):
    assert best(wanted, [found]) == [GOOD]


@pytest.mark.parametrize("wanted, found", [
    (item(), row("Hey Ya! (Live)", "Outkast", 236)),
    (item(), row("Hey Ya! (Karaoke Version)", "Outkast", 236)),
    (item(), row("Outkast - Hey Ya! (slowed)", "x", 236)),
    (item(), row("Hey Ya!", "Outkast Tribute Band", 236)),
    (item(), row("Outkast - Hey Ya!", "Piano Covers", 236)),
    (item(), row("Hey Ya!", "Obadiah Parker", 236)),
    (item(), row("Outkast - Hey Ya! (Official HD Video)", "Outkast", 304)),
    (item(), row("Outkast - Roses", "Outkast", 236)),
    (item("Song (Live)", "Band", 200), row("Band - Song", "Band", 200)),
    (item("La Bicicleta", "Carlos Vives", 230), row("Carlos Vives - La Bicicleta ft. Shakira (En Vivo)", "Carlos Vives", 230)),
    (item("Song ft. X (Remix)", "Band", 200), row("Band - Song", "Band", 200)),
    (item("Song ft. X (Live)", "Band", 200), row("Band - Song ft. X", "Band", 200)),
    (item("Don't Stop Me Now", "Queen", 210), row("Don't Stop Me Now (With Long-Lost Guitars)", "Queen Official", 210)),
    (item("Heaven (Classic Version)", "Bryan Adams", 264), row("Heaven", "Bryan Adams", 264)),
    (item(duration=None), row("Hey Ya!", "Outkast", 236)),
    (item(artist=""), row("Hey Ya!", "Outkast", 236)),
    (item(), row("Hey Ya!", "Outkast", 236, DEAD)),
])
def test_not_the_same_song(wanted, found):
    assert best(wanted, [found]) == []


def test_the_closest_goes_first():
    assert best(item(), [row("Outkast - Hey Ya! (Lyrics)", "x", 237, OTHER), None, row("Hey Ya!", "Outkast", 236)]) == [GOOD, OTHER]


def test_the_search_itself_can_tell_the_length():
    assert best(item(duration=None), [row("Hey Ya!", "Outkast", 236, DEAD), row("Hey Ya!", "Outkast", 236)]) == [GOOD]


def rig(tmp_path, bad, search, probe=None, peek=None):
    """An engine where `bad` maps a video to the errors it gives, one per attempt (the last one repeats)."""
    music, tried = tmp_path / "music", []
    lib = Library(tmp_path / "library.json", music)

    def fetch(item, folder, fmt, progress, cancelled):
        video = item.get("source") or item["id"]
        tried.append(video)
        errors = bad.get(video)
        if errors:
            error = errors.pop(0) if len(errors) > 1 else errors[0]
            if error:
                raise error if isinstance(error, Exception) else RuntimeError(error)
        (music / folder).mkdir(parents=True, exist_ok=True)
        (music / folder / f"{item['title']}.{fmt}").write_text("x")
        return f"{item['title']}.{fmt}"

    listing = probe or (lambda v, p: {"kind": "list", "title": "Mix", "entries": [SONG]})
    return Engine(lib, fetch, listing, (0, 0), peek, search), lib, tried


def test_a_dead_video_is_replaced_and_kept_under_its_own_id(tmp_path):
    e, lib, tried = rig(tmp_path, {DEAD: ["Video unavailable"]}, lambda i: [GOOD])
    job = wait(e, e.add(None, "PL1", "mp3"))
    assert job["items"][0]["status"] == "done" and job["items"][0]["source"] == GOOD
    assert tried == [DEAD, GOOD] and lib.find("Mix", "mp3", DEAD) and e.playlists()[0]["have"] == 1
    assert wait(e, e.add(None, "PL1", "mp3"))["items"][0]["status"] == "skipped" and len(tried) == 2


def test_a_hiccup_only_needs_another_try(tmp_path):
    e, _, tried = rig(tmp_path, {DEAD: ["timed out", None]}, lambda i: pytest.fail("no search needed"))
    assert wait(e, e.add(None, "PL1", "mp3"))["items"][0]["status"] == "done" and tried == [DEAD, DEAD]


def test_the_next_candidate_is_tried(tmp_path):
    e, _, tried = rig(tmp_path, {DEAD: ["private video"], OTHER: ["Video unavailable"]}, lambda i: [OTHER, GOOD])
    assert wait(e, e.add(None, "PL1", "mp3"))["items"][0]["status"] == "done" and tried == [DEAD, OTHER, GOOD]


def test_without_the_same_song_the_error_is_shown(tmp_path):
    e, _, _ = rig(tmp_path, {DEAD: ["Video unavailable"]}, lambda i: [])
    got = wait(e, e.add(None, "PL1", "mp3"))["items"][0]
    assert got["status"] == "error"
    assert got["error"] == "Ya no está disponible en YouTube. No se ha encontrado la misma canción en otro vídeo."


def test_a_block_stops_everything_without_searching(tmp_path):
    e, _, _ = rig(tmp_path, {DEAD: [Blocked("stop")]}, lambda i: pytest.fail("must not insist"))
    assert wait(e, e.add(None, "PL1", "mp3"))["status"] == "blocked"


def test_a_block_while_searching_also_stops(tmp_path):
    def search(i):
        raise RuntimeError("HTTP Error 429")
    e, _, _ = rig(tmp_path, {DEAD: ["Video unavailable"]}, search)
    assert wait(e, e.add(None, "PL1", "mp3"))["status"] == "blocked"


def test_taking_it_out_while_searching(tmp_path):
    def search(i):
        e.skip(job_id, DEAD)
        return [GOOD]
    e, _, tried = rig(tmp_path, {DEAD: ["Video unavailable"]}, search)
    job_id = e.add(None, "PL1", "mp3")
    assert wait(e, job_id)["items"][0]["status"] == "left" and tried == [DEAD]


def test_a_loose_link_that_no_longer_opens_uses_what_is_known(tmp_path):
    def probe(video, playlist):
        raise RuntimeError("Video unavailable")
    e, lib, _ = rig(tmp_path, {DEAD: ["Video unavailable"]}, lambda i: [GOOD] if i["artist"] == "Outkast" and i["duration"] == 236 else [], probe)
    lib.remember(DEAD, title="Hey Ya!", artist="Outkast", duration=236)
    job = wait(e, e.add(DEAD, None, "mp3"))
    assert job["items"][0]["status"] == "done" and job["title"] == "Hey Ya!"


def test_a_loose_link_nobody_knows_still_fails(tmp_path):
    def probe(video, playlist):
        raise RuntimeError("Video unavailable")
    e, _, _ = rig(tmp_path, {}, lambda i: [GOOD], probe, peek=lambda v: {"title": None, "channel": ""})
    assert wait(e, e.add(DEAD, None, "mp3"))["status"] == "error"


def test_a_fault_of_this_computer_does_not_look_for_other_videos(tmp_path):
    e, _, tried = rig(tmp_path, {DEAD: ["ERROR: Postprocessing: Conversion failed!"]}, lambda i: pytest.fail("no use"))
    assert wait(e, e.add(None, "PL1", "mp3"))["items"][0]["status"] == "error" and tried == [DEAD]


def test_a_full_disk_when_writing_it_down_stops_everything(tmp_path):
    two = lambda v, p: {"kind": "list", "title": "Mix", "entries": [SONG, {**SONG, "id": GOOD}]}
    e, lib, tried = rig(tmp_path, {}, lambda i: [], two)
    def full(*a):
        raise OSError(28, "No space left on device")
    lib.add = full
    assert wait(e, e.add(None, "PL1", "mp3"))["status"] == "blocked" and tried == [DEAD]


def test_a_deleted_song_keeps_the_name_it_had(tmp_path):
    listing = [SONG]
    e, lib, _ = rig(tmp_path, {DEAD: ["Video unavailable"]}, lambda i: [GOOD] if i["title"] == "Hey Ya!" and i["duration"] == 236 else [],
                    lambda v, p: {"kind": "list", "title": "Mix", "entries": list(listing)})
    lib.playlist_folder("PL1", "Mix", "mp3")
    lib.update_playlist("PL1", format="mp3", items=[{"id": DEAD, "title": "Hey Ya!", "artist": "Outkast", "duration": 236}])
    listing[0] = {"id": DEAD, "title": "[Deleted video]", "channel": None, "duration": None}
    assert wait(e, e.add(None, "PL1", "mp3"))["items"][0]["status"] == "done"
    assert lib.data["playlists"]["PL1"]["items"][0]["title"] == "Hey Ya!"


def test_a_deleted_song_nobody_knows_is_not_searched(tmp_path):
    e, _, _ = rig(tmp_path, {DEAD: ["Video unavailable"]}, lambda i: pytest.fail("nothing to look for"),
                  lambda v, p: {"kind": "list", "title": "Mix", "entries": [{"id": DEAD, "title": "[Deleted video]"}]})
    assert "No se sabe" in wait(e, e.add(None, "PL1", "mp3"))["items"][0]["error"]


def test_a_server_hiccup_is_not_a_dead_video():
    assert explain_error("HTTP Error 503: Service Unavailable")[0] != explain_error("Video unavailable")[0]


def test_taking_it_out_does_not_wait_for_the_pause(tmp_path):
    e, _, _ = rig(tmp_path, {DEAD: ["Video unavailable"]}, lambda i: [GOOD])
    e.pause = (30, 30)
    job_id = e.add(None, "PL1", "mp3")
    until(lambda: e.jobs[job_id]["items"] and e.jobs[job_id]["items"][0]["status"] == "searching")
    e.skip(job_id, DEAD)
    until(lambda: e.jobs[job_id]["items"][0]["status"] == "left")


def inspect(e, url):
    server = make_server(e, 0, Settings(e.lib.path.with_name("settings.json")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    status, body = call(server.server_address[1], "POST", "/api/inspect", {"url": url}, **GOOD_HEADERS)
    return status, json.loads(body)


def test_pasting_a_dead_link_that_is_known(tmp_path):
    def probe(video, playlist):
        if playlist:
            return {"kind": "list", "title": "Mix", "entries": [SONG]}
        raise RuntimeError("Video unavailable")
    e, lib, _ = rig(tmp_path, {}, lambda i: [GOOD], probe, peek=lambda v: {"title": None, "channel": ""})
    link = f"https://www.youtube.com/watch?v={DEAD}"
    assert inspect(e, link)[0] == 502
    status, both = inspect(e, link + "&list=PL123")
    assert status == 200 and both["list"]["count"] == 1 and "single" not in both
    lib.remember(DEAD, title="Hey Ya!", artist="Outkast", duration=236)
    status, one = inspect(e, link)
    assert status == 200 and one["single"]["title"] == "Hey Ya!" and one["single"]["gone"]


def test_a_half_finished_video_is_never_continued_with_another(tmp_path, monkeypatch):
    import youtube
    seen = []

    class Fake:
        def __init__(self, options): seen.append(options["paths"]["temp"])
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def add_post_processor(self, *a, **k): pass
        def extract_info(self, url): raise RuntimeError("cut")
    monkeypatch.setattr(youtube, "DATA", tmp_path)
    monkeypatch.setattr(youtube.yt_dlp, "YoutubeDL", Fake)
    fetch = youtube.make_fetch(Library(tmp_path / "l.json", tmp_path), {"mp3_quality": "alta", "video_height": 1080})
    for one in (item(), {**item(), "source": GOOD}, {**item(), "source": OTHER}):
        with pytest.raises(RuntimeError):
            fetch(one, "Mix", "mp3", lambda **v: None, lambda: False)
    assert len(set(seen)) == 3
