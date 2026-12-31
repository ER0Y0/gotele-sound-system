"""Local web server. Only this computer can reach it."""
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import desktop
import updater
from core import FORMATS, VIDEOS, classify_url, explain_error, nice_name
from settings import DATA, ROOT

WEB = Path(__file__).resolve().parent / "web"
# Written down because on Windows the system can report .js as plain text, and browsers reject it
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".svg": "image/svg+xml", ".woff2": "font/woff2", ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".json": "application/json"}
MEDIA = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".mp4": "video/mp4"}
POLICY = ("default-src 'self'; img-src 'self' data: blob: https://i.ytimg.com; style-src 'self' 'unsafe-inline'; "
          "media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


def sort_links(urls):
    """(links, repeated, not usable) out of a pasted list. A song copied from inside a playlist counts as that song."""
    if not isinstance(urls, list) or len(urls) > 1000:
        raise ValueError("Son demasiados enlaces de golpe. Pega como mucho 1000.")
    links, bad = [], 0
    for url in urls:
        try:
            video, playlist = classify_url(url)
            links.append((video, None if video else playlist))
        except (ValueError, AttributeError):
            bad += 1
    once = list(dict.fromkeys(links))
    return once, len(links) - len(once), bad


def byte_range(header, size):
    """(first, last) for a single valid range, None for the whole file; ValueError if it cannot be served."""
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", (header or "").strip())
    if not m or m.groups() == ("", ""):
        return None
    first, last = m.groups()
    if not first:
        first, last = max(size - int(last), 0), size - 1
    else:
        first, last = int(first), min(int(last or size - 1), size - 1)
    if first > last:
        raise ValueError
    return first, last


def make_cover(path, target):
    """Take the picture out of the song itself, so it also works offline."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tool = ROOT / "bin" / ("ffmpeg.exe" if desktop.NATIVE else "ffmpeg")
    tool = str(tool) if tool.exists() else shutil.which("ffmpeg")
    if not tool:
        return
    tmp = target.with_name(f"{target.stem}.{threading.get_ident()}.jpg")
    pick = ["-map", "0:v", "-map", "-0:V"] if path.suffix == ".mp4" else ["-map", "0:v:0"]
    subprocess.run([tool, "-v", "error", "-y", "-i", str(path), *pick, "-frames:v", "1", "-vf", "scale=720:-2", str(tmp)],
                   stdin=subprocess.DEVNULL, capture_output=True, timeout=20, **desktop.HIDDEN)
    if tmp.exists() and tmp.stat().st_size:
        os.replace(tmp, target)


def bitrates(settings):
    """Rough kbit/s, only for the size estimate."""
    return {"mp3": {"normal": 190, "alta": 245}[settings["mp3_quality"]], "m4a": 130,
            "mp4": {720: 1500, 1080: 2500, 1440: 7000, 2160: 14000}[settings["video_height"]]}


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows this option would let two copies share the same port
    allow_reuse_address = os.name != "nt"

    def handle_error(self, request, client_address):
        # A closed browser tab is not worth logging
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args): pass

    def reply(self, status, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        if kind.startswith("text/html"):
            self.send_header("Content-Security-Policy", POLICY)
            if self.server.key and self.same(parse_qs(urlparse(self.path).query).get("clave", [""])[0]):
                self.send_header("Set-Cookie", f"gotele={self.server.key}; Path=/; HttpOnly; SameSite=Strict")
        self.end_headers()
        self.wfile.write(data)

    def stream(self, path):
        size = path.stat().st_size
        try:
            part = byte_range(self.headers.get("Range"), size)
        except ValueError:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        first, last = part or (0, size - 1)
        self.send_response(206 if part else 200)
        self.send_header("Content-Type", MEDIA[path.suffix.lower()])
        self.send_header("Content-Length", str(last - first + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        if part:
            self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
        self.end_headers()
        with path.open("rb") as f:
            f.seek(first)
            left = last - first + 1
            while left:
                block = f.read(min(left, 262144))
                if not block:  # the file shrank meanwhile
                    self.close_connection = True
                    break
                self.wfile.write(block)
                left -= len(block)

    def local(self):
        # Stops other websites from reaching us through a disguised domain
        return (self.headers.get("Host") or "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")

    def ours(self):
        return self.headers.get("Sec-Fetch-Site", "same-origin") in ("same-origin", "none")

    def same(self, key):
        return secrets.compare_digest(key.encode("utf-8", "replace"), self.server.key.encode())

    def known(self):
        """Whether it is our window: it was given a key on opening. Without a window there is no key."""
        return not self.server.key or any(self.same(c.strip().removeprefix("gotele=")) for c in (self.headers.get("Cookie") or "").split(";"))

    def do_GET(self):
        url = urlparse(self.path)
        if not self.local() or url.path.startswith("/api/") and not self.known():
            return self.reply(403, {"error": "Prohibido"})
        if url.path == "/api/state":
            since = parse_qs(url.query).get("since", ["0"])[0]
            with getattr(self.server.engine, "lock", threading.Lock()):
                body = json.dumps(self.server.engine.state(int(since) if since.isdigit() else 0), ensure_ascii=False).encode()
            return self.reply(200, body)
        if url.path == "/api/settings":
            return self.reply(200, self.settings())
        if url.path in ("/api/library", "/api/media", "/api/cover"):
            # A strange website could otherwise put our songs inside its own player
            if not self.ours():
                return self.reply(403, {"error": "Prohibido"})
            lib = self.server.engine.lib
            if url.path == "/api/library":
                return self.reply(200, {"version": lib.rev, "groups": lib.groups()})
            query = parse_qs(url.query)
            key, video = query.get("key", [""])[0], query.get("id", [""])[0]
            path = lib.media(key, video)
            if not path or path.suffix.lower() not in MEDIA:
                return self.reply(404, {"error": "Esa canción ya no está en su carpeta."})
            if url.path == "/api/media":
                return self.stream(path)
            cover = DATA / "covers" / f"{re.sub(r'[^A-Za-z0-9_-]', '', video)}{path.suffix.lower()}.jpg"
            if not cover.exists():
                make_cover(path, cover)
            return self.reply(200, cover.read_bytes(), "image/jpeg") if cover.exists() else self.reply(404, {"error": "Sin portada"})
        file = (WEB / (url.path.lstrip("/") or "index.html")).resolve()
        if not file.is_relative_to(WEB) or not file.is_file():
            return self.reply(404, {"error": "No existe"})
        self.reply(200, file.read_bytes(), TYPES.get(file.suffix, "application/octet-stream"))

    def do_POST(self):
        # A custom header cannot be sent by another website without our permission.
        # Whatever is left unread must not be taken for a second request, so a refused connection is closed.
        size = self.headers.get("Content-Length") or "0"
        if (not self.local() or not self.known() or self.headers.get("X-Musica") != "1" or not self.ours() or self.headers.get("Transfer-Encoding")
                or not size.isdecimal() or int(size) > 1000000):
            self.close_connection = True
            return self.reply(403, {"error": "Prohibido"})
        raw = self.rfile.read(int(size))
        try:
            self.reply(200, self.act(urlparse(self.path).path, json.loads(raw or b"{}")))
        except ValueError as error:
            self.reply(400, {"error": str(error)})
        except KeyError:
            self.reply(404, {"error": "Eso ya no está en la lista."})
        except Exception as error:
            self.reply(502, {"error": explain_error(str(error))[0]})

    def settings(self):
        s = self.server.settings
        return {"app": "gota", "first": s.first, **s.values, "music": desktop.shown(s.music),
                "videos": desktop.shown(s.videos) if s["videos"] else "", "videos_default": desktop.shown(s.videos),
                "update": updater.status}

    def save_settings(self, data):
        engine, s = self.server.engine, self.server.settings
        with engine.lock:
            if engine.busy():
                raise ValueError("Hay descargas en marcha. Detenlas o espera a que terminen para cambiar la configuración.")
            s.update(data)
            engine.lib.music, engine.lib.videos, engine.pause = s.music, s.videos, s.pause
        return self.settings()

    def free(self, lib):
        """Free space for each format, none where the disk is missing. It is only an error if there is no disk at all."""
        out = {}
        for fmt in FORMATS:
            try:
                lib.check(fmt)
                out[fmt] = desktop.free_space(lib.videos if fmt == "mp4" else lib.music)
            except ValueError as error:
                out[fmt], missing = None, error
        if not any(v is not None for v in out.values()):
            raise missing
        return out

    def act(self, path, data):
        engine = self.server.engine
        if path == "/api/inspect":
            video, playlist = classify_url(data.get("url"))
            # Automatic mixes (RD...) are endless and personal: treat the link as its song
            # «Ver más tarde» and «Me gusta» are private: nobody else can open them
            if video and playlist and (playlist.startswith("RD") or playlist in ("WL", "LL", "LM")):
                playlist = None
            out = {"video": video, "playlist": playlist, "free": self.free(engine.lib)}
            if playlist:
                try:
                    found = engine.probe(None, playlist)
                except Exception as error:
                    if not video or explain_error(str(error))[1]:
                        raise
                    playlist = out["playlist"] = None  # a private list must not hide its song
            if playlist:
                seconds = sum(e.get("duration") or 0 for e in found["entries"])
                engine.titles[(None, playlist)] = found["title"]
                out["list"] = {"title": found["title"], "count": len(found["entries"]), "seconds": seconds,
                               "covers": [e["id"] for e in found["entries"][:4]]}
            if video:
                gone = False
                try:
                    info = engine.probe(video, None)["entries"][0]
                except Exception as error:
                    found, gone = engine.remembered(video, str(error)), True
                    if not found and (not playlist or explain_error(str(error))[1]):
                        raise
                    info = found and found["entries"][0]
            if video and not info:  # the song cannot be opened, but its playlist can
                out["video"] = None
            elif video:
                engine.titles[(video, None)] = nice_name(info)[1]
                out["single"] = {"title": info["title"], "channel": info.get("channel"), "seconds": info.get("duration") or 0, "gone": gone}
            out["bitrate"] = bitrates(self.server.settings)
            return out
        if path == "/api/jobs":
            if data.get("format") not in FORMATS:
                raise ValueError("Elige MP3, M4A o MP4.")
            video, playlist = classify_url(data.get("url"))
            if video and playlist:
                video, playlist = (None, playlist) if data.get("scope") == "list" else (video, None)
            limit = data.get("limit")
            return {"id": engine.add(video, playlist, data["format"], limit if isinstance(limit, int) and limit > 0 else None)}
        if path == "/api/links":
            links, repeated, bad = sort_links(data.get("urls"))
            return {"links": [{"video": v, "playlist": p, "title": engine.titles.get((v, p))} for v, p in links],
                    "repeated": repeated, "bad": bad}
        if path == "/api/peek":
            video, _ = classify_url(data.get("url"))
            found = engine.peek(video)
            if not found["title"]:
                return {"title": None, "artist": ""}
            artist, title = nice_name(found)
            engine.titles[(video, None)] = title
            return {"title": title, "artist": artist}
        if path == "/api/many":
            if data.get("format") not in FORMATS:
                raise ValueError("Elige MP3, M4A o MP4.")
            links, _, _ = sort_links(data.get("urls"))
            if not links:
                raise ValueError("No hay ningún enlace de YouTube en lo que has pegado.")
            return {"ids": engine.add_many(links, data["format"])}
        if path == "/api/skip":
            engine.skip(data["id"], data["song"])
            return {"ok": True}
        if path == "/api/remove":
            engine.remove(data["id"])
            return {"ok": True}
        if path == "/api/sync":
            if data.get("id"):
                p = next(p for p in engine.playlists() if p["id"] == data["id"])
                return {"ids": [engine.add(None, p["id"], p["format"])]}
            return {"ids": engine.sync_all()}
        if path == "/api/cancel":
            engine.cancel(data["id"])
        elif path == "/api/retry":
            engine.retry(data["id"])
        elif path == "/api/clear":
            engine.clear()
        elif path == "/api/folder":
            folder = engine.jobs[data["id"]]["folder"] if data.get("id") else ""
            target = engine.lib.locate(folder) if folder else engine.lib.music
            target = target if target.is_dir() else engine.lib.music
            if not target.is_dir():
                engine.lib.check("mp4" if folder and folder.startswith(VIDEOS) else "mp3")
                raise ValueError("Esa carpeta todavía no existe. Se creará con la primera descarga.")
            desktop.open_folder(target)
        elif path == "/api/settings":
            return self.save_settings(data)
        elif path == "/api/pick":
            return {"path": desktop.pick_folder(data.get("start") or "", "Elige una carpeta")}
        elif path == "/api/update":
            updater.start(by_hand=True)
        elif path == "/api/go_back":
            updater.go_back()
            self.server.settings.update({"auto_update": False})
        elif path == "/api/new_gotele":
            desktop.open_browser(updater.RELEASES)
        elif path == "/api/quit":
            threading.Timer(.3, lambda: os._exit(0)).start()
        else:
            raise ValueError("Acción desconocida.")
        return {"ok": True}


def make_server(engine, port, settings=None):
    server = Server(("127.0.0.1", port), Handler)
    server.engine, server.settings, server.key = engine, settings, None
    return server
