"""A whole download, with the real yt-dlp and ffmpeg, against a server in this computer. Nothing goes out to the internet."""
import http.server
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

import youtube
from core import Library

os.environ["PATH"] = str(Path(__file__).resolve().parents[1] / "bin") + os.pathsep + os.environ["PATH"]
ID = "a" * 11


@pytest.fixture
def channel(tmp_path, monkeypatch):
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    src = tmp_path / "src"; src.mkdir()
    ff = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True, stdin=subprocess.DEVNULL)
    ff("-f", "lavfi", "-i", "sine=440:d=2", "-c:a", "aac", str(src / "a.m4a")); ff("-f", "lavfi", "-i", "color=red:s=640x480", "-frames:v", "1", str(src / "c.jpg"))
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a): super().__init__(*a, directory=str(src))
        def log_message(self, *a): pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{s.server_address[1]}"
    class YDL(youtube.yt_dlp.YoutubeDL):
        def extract_info(self, url, download=True, **k):
            return self.process_ie_result({"id": url[-11:], "extractor": "youtube", "extractor_key": "Youtube", "webpage_url": url, "duration": 2, "title": 'Ana: "Sol?" - Mar/Cielo (Official Video)',
                "thumbnails": [{"url": base + "/c.jpg", "id": "0"}], "formats": [{"format_id": "140", "url": base + "/a.m4a", "ext": "m4a", "vcodec": "none", "acodec": "mp4a.40.2", "abr": 128}]}, download=download)
    base_options = youtube.base_options
    monkeypatch.setattr(youtube, "base_options", lambda: {**base_options(), "ffmpeg_location": shutil.which("ffmpeg")})
    monkeypatch.setattr(youtube.yt_dlp, "YoutubeDL", YDL); monkeypatch.setattr(youtube, "DATA", tmp_path / "data")
    yield tmp_path
    s.shutdown()


@pytest.mark.parametrize("fmt", ["mp3", "m4a"])
def test_a_whole_download(channel, fmt):
    lib = Library(channel / "l.json", channel / "music"); seen = []
    fetch = youtube.make_fetch(lib, {"mp3_quality": "normal", "video_height": 1080})
    name = fetch({"id": ID, "title": "x", "artist": "y"}, "Mix", fmt, lambda **v: seen.append(v), lambda: False)
    assert name == f"Ana - 'Sol' - Mar-Cielo.{fmt}" and [p.name for p in (channel / "music/Mix").iterdir()] == [name]
    assert (channel / "music/Mix" / name).stat().st_size > 5000 and not (channel / "data/temp" / f"{ID}-{fmt}").exists()
    data = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(channel / "music/Mix" / name)], capture_output=True, check=True).stdout)
    tracks = {p["codec_type"]: p["codec_name"] for p in data["streams"]}
    assert tracks["audio"] == ("mp3" if fmt == "mp3" else "aac") and "video" in tracks  # the cover
    assert {k: data["format"]["tags"][k] for k in ("title", "artist")} == {"title": "Mar/Cielo", "artist": 'Ana: "Sol?"'}
    other = fetch({"id": ID, "title": "Hey", "artist": "Outkast", "source": "b" * 11}, "Mix", fmt, lambda **v: None, lambda: False)
    assert other == f"Outkast - Hey.{fmt}"


def test_a_429_from_ytdlp_stops_everything(tmp_path, monkeypatch):
    from engine import Blocked
    from test_rescue import item
    class Fake:
        def __init__(self, options): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def add_post_processor(self, *a, **k): pass
        def extract_info(self, url): raise RuntimeError("HTTP Error 429: Too Many Requests")
    monkeypatch.setattr(youtube, "DATA", tmp_path)
    monkeypatch.setattr(youtube.yt_dlp, "YoutubeDL", Fake)
    fetch = youtube.make_fetch(Library(tmp_path / "l.json", tmp_path), {"mp3_quality": "alta", "video_height": 1080})
    with pytest.raises(Blocked):
        fetch(item(), "Mix", "mp3", lambda **v: None, lambda: False)
