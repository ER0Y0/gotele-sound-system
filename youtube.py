"""Everything that talks to yt-dlp."""
import json
import os
import shutil
import time
import urllib.error
import urllib.request
from pathlib import Path

import yt_dlp
from yt_dlp.postprocessor.common import PostProcessor

from core import clean, explain_error, nice_name, safe_name
from engine import Blocked
from match import best
import desktop
from desktop import free_space
from settings import DATA, ROOT

SQUARE = "crop='min(iw,ih)':'min(iw,ih)'"


class Quiet:
    def debug(self, msg): pass
    info = warning = error = debug


def find_node():
    # A desktop shortcut does not load nvm, so look for it by hand
    found = shutil.which("node")
    if found:
        return found
    versions = sorted((Path.home() / ".nvm/versions/node").glob("v*/bin/node"),
                      key=lambda p: [int(n) for n in p.parts[-3][1:].split(".")])
    return str(versions[-1]) if versions else None


def runtimes():
    # yt-dlp needs one of these to understand YouTube's pages
    deno = ROOT / "bin" / ("deno.exe" if desktop.NATIVE else "deno")
    if deno.exists():
        return {"deno": {"path": str(deno)}}
    return {"node": {"path": find_node()}, "deno": {}}


def video_format(height):
    normal = f"bv*[height<={min(height, 1080)}]"
    chain = f"{normal}[vcodec^=avc1]+ba[ext=m4a]/{normal}+ba/b[height<={height}]/b"
    return f"bv*[height>1080][height<={height}]+ba/{chain}" if height > 1080 else chain


def base_options():
    return {"quiet": True, "no_warnings": True, "noprogress": True, "logger": Quiet(), "socket_timeout": 30,
            "js_runtimes": runtimes(), "ffmpeg_location": str(ROOT / "bin"),
            "cachedir": str(DATA / "cache")}


def refuse_live(info):
    """A stream never ends, and ffmpeg would record it without anyone being able to stop it."""
    if info.get("is_live") or info.get("live_status") in ("is_live", "is_upcoming"):
        raise yt_dlp.utils.PostProcessingError("en directo")


def probe(video, playlist):
    """List what a link contains, without downloading it."""
    url = f"https://www.youtube.com/playlist?list={playlist}" if playlist else f"https://www.youtube.com/watch?v={video}"
    with yt_dlp.YoutubeDL({**base_options(), "extract_flat": "in_playlist", "skip_download": True}) as ydl:
        info = ydl.extract_info(url, download=False)
    if not playlist:
        refuse_live(info)
        info.update(title=clean(info["title"]), channel=clean(info.get("channel")))
        return {"kind": "single", "title": info["title"], "entries": [info]}
    entries, seen = [], set()
    for e in info.get("entries") or []:
        if e and e.get("id") not in seen:
            seen.add(e["id"])
            entries.append(e)
    return {"kind": "list", "title": clean(info.get("title")) or "Playlist", "entries": entries}


def peek(video):
    """Title and channel of a video, from YouTube's own light service: fifty of these do not look like an attack."""
    url = "https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=" + video
    try:
        with urllib.request.urlopen(url, timeout=12) as r:
            info = json.loads(r.read(100_000))
    except urllib.error.HTTPError as error:
        if error.code in (400, 404):
            raise RuntimeError("video unavailable") from error
        return {"title": None, "channel": ""}  # it does not say, but it may still download
    except (OSError, ValueError):
        return {"title": None, "channel": ""}
    return {"title": clean(info.get("title")), "channel": clean(info.get("author_name"))}


def search(item):
    """Ids of other videos with the very same song, the surest first."""
    options = {**base_options(), "extract_flat": True, "skip_download": True}
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(f"ytsearch15:{item['artist']} {item['title']}", download=False)
    return best(item, info.get("entries") or [])


class Naming(PostProcessor):
    """Clean the names before yt-dlp decides the file name and the tags."""

    def __init__(self, library, folder, fmt, item):
        super().__init__()
        self.args = (library, folder, fmt, item)

    def run(self, info):
        refuse_live(info)
        library, folder, fmt, item = self.args
        # taken from another video, the song keeps its own name
        artist, title = (item["artist"], item["title"]) if item.get("source") else nice_name(info)
        name = safe_name(f"{artist} - {title}" if artist else title)
        info["nice_name"] = library.free_name(folder, fmt, item["id"], name)
        info["meta_title"], info["meta_artist"] = title, artist
        return [], info


def tidy(folder, days=7):
    """Forget the pieces of downloads that were stopped long ago."""
    for path in sorted(folder.rglob("*"), reverse=True) if folder.is_dir() else ():
        try:
            if path.is_file() and time.time() - path.stat().st_mtime > days * 86400:
                path.unlink()
            elif path.is_dir() and not any(path.iterdir()):
                path.rmdir()
        except OSError:
            pass


def deliver(source, target):
    """Put the finished file in its place in one step, also when it goes to another disk."""
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.replace(source, target)
    except OSError:
        part = target.with_name(target.name + ".part")
        try:
            shutil.copyfile(source, part)
            os.replace(part, target)
        except OSError:
            part.unlink(missing_ok=True)
            raise
        source.unlink(missing_ok=True)


def make_fetch(library, settings):
    def fetch(item, folder, fmt, progress, cancelled):
        parts = {"n": 0, "last": None}

        def on_progress(d):
            if cancelled():
                raise yt_dlp.utils.DownloadCancelled()
            if d["status"] != "downloading":
                return
            if d.get("filename") != parts["last"]:
                parts["last"], parts["n"] = d.get("filename"), parts["n"] + 1
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            pct = 100 * d.get("downloaded_bytes", 0) / total if total else 0
            if fmt == "mp4":  # the video comes first, then a small audio track
                pct = pct * .9 if parts["n"] == 1 else 90 + pct * .1
            progress(status="downloading", pct=round(min(pct, 100), 1), speed=d.get("speed"), eta=d.get("eta"))

        def on_convert(d):
            if d["status"] == "started" and d["postprocessor"] != "Naming":
                progress(status="converting")

        audio = fmt != "mp4"
        mp3_quality = {"normal": "2", "alta": "0"}[settings["mp3_quality"]]
        post = [{"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"}]
        if audio:
            post.append({"key": "FFmpegExtractAudio", "preferredcodec": fmt, "preferredquality": mp3_quality if fmt == "mp3" else None})
        post += [{"key": "FFmpegMetadata", "add_metadata": True, "add_chapters": False}, {"key": "EmbedThumbnail"}]
        # each video has its own corner: a half-finished one must never be continued with another recording
        video = item.get("source") or item["id"]
        temp = DATA / "temp" / f"{video}-{fmt}"
        options = {
            **base_options(),
            "format": {"mp3": "bestaudio/best", "m4a": "bestaudio[ext=m4a]/bestaudio/best",
                       "mp4": video_format(settings["video_height"])}[fmt],
            "merge_output_format": None if audio else "mp4",
            "paths": {"home": str(temp / "listo"), "temp": str(temp)},
            "outtmpl": {"default": "%(nice_name)s.%(ext)s"}, "windowsfilenames": True,
            "writethumbnail": True, "postprocessors": post, "updatetime": False, "noplaylist": True,
            "progress_hooks": [on_progress], "postprocessor_hooks": [on_convert], "retries": 5, "fragment_retries": 5,
        }
        if audio:  # square covers, like an album
            options["postprocessor_args"] = {"thumbnailsconvertor+ffmpeg_o": ["-vf", SQUARE]}
        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.add_post_processor(Naming(library, folder, fmt, item), when="pre_process")
                info = ydl.extract_info(f"https://www.youtube.com/watch?v={video}")
            ready = Path(info["requested_downloads"][0]["filepath"])
            name = ready.name
            if not cancelled():
                deliver(ready, library.locate(folder) / name)
                shutil.rmtree(temp, ignore_errors=True)
        except Exception as error:
            message, stop = explain_error(str(error))
            if not cancelled():
                if stop:
                    raise Blocked(message) from error
                if min(free_space(temp), free_space(library.locate(folder))) < 30_000_000:  # ffmpeg does not always say it
                    raise Blocked("No queda espacio en el disco.") from error
            raise
        if not (library.locate(folder) / name).exists():
            raise RuntimeError("el archivo no ha llegado a su carpeta")
        progress(artist=info.get("meta_artist") or item["artist"], title=info.get("meta_title") or item["title"])
        return name
    return fetch
