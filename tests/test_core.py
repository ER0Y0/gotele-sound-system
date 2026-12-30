import pytest
from core import Library, classify_url, explain_error, nice_name, write_m3u


@pytest.mark.parametrize("url,expected", [
    ("https://music.youtube.com/playlist?list=PLabc-1&drli=1", (None, "PLabc-1")),
    ("https://www.youtube.com/watch?v=vQSI-rUUYqA", ("vQSI-rUUYqA", None)),
    ("https://music.youtube.com/watch?v=vQSI-rUUYqA&list=PLabc", ("vQSI-rUUYqA", "PLabc")),
    ("https://youtu.be/vQSI-rUUYqA?si=x", ("vQSI-rUUYqA", None)),
    ("youtube.com/shorts/vQSI-rUUYqA", ("vQSI-rUUYqA", None)),
])
def test_classify_url(url, expected):
    assert classify_url(url) == expected


@pytest.mark.parametrize("url", [
    "", "hola", "file:///etc/passwd", "https://evil.com/watch?v=vQSI-rUUYqA",
    "https://youtube.com.evil.com/watch?v=vQSI-rUUYqA", "https://www.youtube.com/",
    "https://www.youtube.com/watch?v=../../etc",
])
def test_classify_url_rejects(url):
    with pytest.raises(ValueError):
        classify_url(url)


@pytest.mark.parametrize("info,expected", [
    ({"artists": ["Keni Burke"], "track": "Risin' to the Top", "title": "x"}, ("Keni Burke", "Risin' to the Top")),
    ({"title": "George Michael - One More Try (Official Video)", "channel": "George Michael"}, ("George Michael", "One More Try")),
    ({"title": "Too Close", "channel": "Next - Topic"}, ("Next", "Too Close")),
    ({"title": "Freek'n You", "channel": "JodeciVEVO"}, ("Jodeci", "Freek'n You")),
    ({"title": "Come & Talk To Me (Radio Remix)", "channel": "Jodeci"}, ("Jodeci", "Come & Talk To Me (Radio Remix)")),
    ({"title": "Little L", "channel": "Jamiroquai Official"}, ("Jamiroquai", "Little L")),
    ({"title": "Solo", "channel": None}, ("", "Solo")),
])
def test_nice_name(info, expected):
    assert nice_name(info) == expected


def test_folder_never_reuses_someone_elses(tmp_path):
    (tmp_path / "music" / "coses").mkdir(parents=True)
    lib = Library(tmp_path / "lib.json", tmp_path / "music")
    assert lib.playlist_folder("PL1", "coses", "mp3") == "coses (2)"
    assert lib.playlist_folder("PL1", "renamed", "mp3") == "coses (2)"
    assert lib.playlist_folder("PL2", "coses", "mp3") == "coses (3)"
    assert lib.playlist_folder("PL3", "a/b: ../c", "mp3").count("/") == 0
    assert lib.playlist_folder("PL4", "..", "mp3") not in ("..", ".", "")
    assert lib.playlist_folder("PL1", "coses", "mp4") == "Vídeos/coses"


def test_library_remembers_files_and_avoids_collisions(tmp_path):
    music = tmp_path / "music"
    (music / "P").mkdir(parents=True)
    lib = Library(tmp_path / "lib.json", music)
    assert lib.find("P", "mp3", "id1") is None
    (music / "P" / "A - B.mp3").write_text("x")
    # A file we did not download must not be overwritten
    assert lib.free_name("P", "mp3", "id1", "A - B") == "A - B [id1]"
    lib.add("P", "mp3", "id1", "A - B.mp3")
    again = Library(tmp_path / "lib.json", music)
    assert again.find("P", "mp3", "id1") == "A - B.mp3"
    assert again.free_name("P", "mp3", "id1", "A - B") == "A - B"
    assert again.free_name("P", "mp3", "id2", "a - b") == "a - b [id2]"
    (music / "P" / "A - B.mp3").unlink()
    assert again.find("P", "mp3", "id1") is None


def test_m3u_keeps_order_and_skips_missing(tmp_path):
    write_m3u(tmp_path / "l.m3u8", [("b.mp3", 10), (None, 5), ("a.mp3", 20)])
    assert (tmp_path / "l.m3u8").read_text("utf-8").splitlines() == [
        "#EXTM3U", "#EXTINF:10,b", "b.mp3", "#EXTINF:20,a", "a.mp3"]


def test_explain_error():
    assert explain_error("ERROR: Sign in to confirm you’re not a bot")[1] is True
    assert explain_error("This content isn't available, try again later")[1] is True
    assert explain_error("HTTP Error 429: Too Many Requests")[1] is True
    msg, stop = explain_error("Sign in to confirm your age")
    assert "edad" in msg and not stop
    assert explain_error("Private video")[1] is False
