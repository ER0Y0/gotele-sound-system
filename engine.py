"""Download queue: one song at a time, with pauses, reporting live progress."""
import itertools
import json
import queue
import random
import re
import threading
import time
from pathlib import Path

from core import NO_DISK, SINGLES, VIDEOS, clean, explain_error, insist, nice_name, write_m3u, write_safely


# nothing that another video would solve: faults of this computer and live streams
LOCAL = re.compile(r"postprocessing|ffmpeg|permission denied|errno (2|5|13|22|28|30|36)\b|winerror (2|3|5|32|33|123|206)\b|unable to open for writing|su carpeta|en directo|live event|premiere", re.I)
# what YouTube calls the songs it no longer has
NAMELESS = ("[Deleted video]", "[Private video]")
# reasons that trying the same video again does not change
GONE = ("Ya no está", "Este vídeo es privado", "No está disponible en tu país", "YouTube exige iniciar sesión")


class Blocked(Exception):
    """YouTube is refusing us: going on would only make it worse."""


class Missing(Exception):
    """The song could not be had from any video. Its text is already meant for the user."""


class Engine:
    def __init__(self, library, fetch, probe, pause=(5, 10), peek=None, search=None):
        self.lib, self.fetch, self.probe, self.pause, self.peek, self.search = library, fetch, probe, pause, peek, search
        self.ready = 0  # when YouTube may be asked again: the pause also counts between loose songs
        self.jobs, self.version = {}, int(time.time() * 1000)  # never repeats after a restart
        self.lock = threading.RLock()
        self.stops = {}
        self.todo = queue.Queue()
        self.ids = itertools.count(1)
        self.titles = {}  # what the page already knows about a link
        self.saved, self.kept = library.path.with_name("cola.json"), None
        self._restore()
        threading.Thread(target=self._work, daemon=True).start()

    # ---- used by the web page

    def add(self, video, playlist, fmt, limit=None):
        return self.add_many([(video, playlist)], fmt, limit)[0]

    def add_many(self, links, fmt, limit=None, left=()):
        """One download per link, written down once. The ones already on their way are not repeated."""
        ids, new = [], []
        with self.lock:
            live = {tuple(j["key"]): j["id"] for j in self.jobs.values()
                    if j["status"] in ("queued", "running") and not self.stops[j["id"]].is_set()}
            for video, playlist in links:
                job_id = live.get((video, playlist, fmt))
                if not job_id:
                    job_id = live[(video, playlist, fmt)] = str(next(self.ids))
                    self.jobs[job_id] = self._job(job_id, [video, playlist, fmt], limit, "queued", self.titles.get((video, playlist)))
                    self.jobs[job_id]["left"] = list(left)
                    new.append(job_id)
                ids.append(job_id)
            if new:
                self._enqueue(*new)
        return ids

    def cancel(self, job_id):
        self.stops[job_id].set()
        with self.lock:
            if self.jobs[job_id]["status"] == "queued":
                self._set(self.jobs[job_id], status="cancelled")

    def skip(self, job_id, video):
        """Take one song out of a download; the rest go on."""
        job = self.jobs[job_id]
        with self.lock:
            item = next((i for i in job["items"] if i["id"] == video), None)
            if not item:
                raise KeyError(video)
            if item["status"] in ("done", "skipped", "left"):
                return
            job["left"].append(video)
            if item["status"] in ("pending", "waiting", "error"):
                item["status"] = "left"
            if job["key"][1]:
                self.lib.update_playlist(job["key"][1], left=list(job["left"]))
            self.version += 1  # the one in progress stops by itself
            self._keep()

    def remove(self, job_id):
        """Stop a download and forget it."""
        with self.lock:
            job = self.jobs[job_id]
            self.stops[job_id].set()
            if job["status"] == "running":
                job["gone"] = True
            else:
                del self.jobs[job_id]
            self.version += 1
            self._keep()

    def retry(self, job_id):
        job = self.jobs[job_id]
        with self.lock:
            if job["status"] in ("queued", "running"):
                return
            for item in job["items"]:
                if item["status"] == "error":
                    item.update(status="pending", error="", pct=0)
            self._set(job, status="queued", message="")
        self._enqueue(job_id)

    def busy(self):
        with self.lock:
            return any(j["status"] in ("queued", "running") for j in self.jobs.values())

    def clear(self):
        with self.lock:
            self.jobs = {k: j for k, j in self.jobs.items() if j["status"] in ("queued", "running")}
            self.version += 1
            self._keep()

    def sync_all(self):
        """Look for new songs everywhere. The ones taken out by hand are not new."""
        with self.lib.lock:
            left = {i: list(p.get("left") or []) for i, p in self.lib.data["playlists"].items()}
        return [self.add_many([(None, p["id"])], p["format"], left=left[p["id"]])[0] for p in self.playlists()]

    def playlists(self):
        with self.lib.lock:
            return [{"id": i, "title": p["title"], "format": p["format"], "count": p.get("count", 0),
                     "have": p.get("have", 0), "cover": p.get("cover"), "synced": p.get("synced")}
                    for i, p in self.lib.data["playlists"].items() if p.get("format")]

    def state(self, since=0):
        with self.lock:
            if since == self.version:
                return {"version": self.version}
            return {"version": self.version, "jobs": list(self.jobs.values()), "playlists": self.playlists(),
                    "library": self.lib.rev}

    # ---- worker

    def _job(self, job_id, key, limit, status, title=None):
        return {"id": job_id, "key": key, "format": key[2], "limit": limit, "status": status,
                "title": title or ("Leyendo la playlist" if key[1] else "Leyendo el enlace"), "folder": None, "items": [], "message": "", "left": []}

    def _keep(self):
        """Unfinished downloads are written down, so closing never loses them."""
        with self.lock:
            rows = [{"key": j["key"], "limit": j["limit"], "title": j["title"], "left": list(j["left"])} for j in self.jobs.values()
                    if not j.get("gone") and (j["status"] in ("queued", "running", "cancelled", "blocked", "error")
                                              or not j["key"][1] and any(i["status"] == "error" for i in j["items"]))]
            if rows != self.kept:
                try:
                    write_safely(self.saved, rows)
                    self.kept = rows
                except (OSError, ValueError):
                    pass  # a full disk must not stop what is running

    def _restore(self):
        try:
            for row in json.loads(insist(lambda: self.saved.read_text("utf-8"))):
                video, playlist, fmt = row["key"]
                job_id = str(next(self.ids))
                self.jobs[job_id] = self._job(job_id, [video, playlist, fmt], row["limit"], "cancelled", row["title"])
                self.jobs[job_id]["left"] = [str(v) for v in row.get("left") or []]
                self.stops[job_id] = threading.Event()
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def _enqueue(self, *ids):
        with self.lock:
            self.stops.update((i, threading.Event()) for i in ids)
            self.version += 1
            self._keep()
        for job_id in ids:
            self.todo.put(job_id)

    def _set(self, target, **values):
        with self.lock:
            target.update(values)
            self.version += 1
            if "key" in target and ("status" in values or "title" in values):
                self._keep()

    def _work(self):
        while True:
            job_id = self.todo.get()  # first wait, then look: clear() changes the dictionary meanwhile
            job = self.jobs.get(job_id)
            if not job or job["status"] != "queued":
                continue
            try:
                self._run(job)
            except Exception as error:
                message, blocked = explain_error(str(error))
                self._set(job, status="blocked" if blocked else "error", message=message)
            if job.get("gone"):
                with self.lock:
                    self.jobs.pop(job["id"], None)
                    self.version += 1
            elif job["status"] == "blocked" and not job["message"].startswith(NO_DISK):  # the rest may go to another disk
                self._hold(job["message"])

    def _hold(self, message):
        """YouTube is refusing us, so nothing that was waiting goes on until it is asked to."""
        with self.lock:
            for job in self.jobs.values():
                if job["status"] == "queued":
                    job.update(status="blocked", message=message)
            self.version += 1
            self._keep()

    def _rest(self, stop):
        """Wait what is left of the pause since the last time. True if told to stop."""
        return stop.wait(max(0, self.ready - time.monotonic()))

    def _tire(self, part=1):
        self.ready = time.monotonic() + random.uniform(*self.pause) * part

    def _run(self, job):
        stop = self.stops[job["id"]]
        video, playlist, fmt = job["key"]
        self.lib.check(fmt)
        self._set(job, status="running")
        mine = VIDEOS if fmt == "mp4" else SINGLES
        if not job["items"] and video and self.lib.find(mine, fmt, video):  # already here: no need to ask YouTube
            known = self.lib.data.get("songs", {}).get(video) or {"title": Path(self.lib.find(mine, fmt, video)).stem}
            self._set(job, title=known["title"], folder=mine, items=[{"id": video, "title": known["title"], "artist": known.get("artist") or "",
                      "duration": known.get("duration"), "status": "skipped", "pct": 100, "error": ""}])
        if not job["items"]:
            if video and self._rest(stop):
                return self._set(job, status="cancelled")
            try:
                found = self.probe(video, playlist)
            except Exception as error:
                self._tire(1 / 3)  # a run of dead links must not become a burst of questions
                found = self.remembered(video, str(error)) if video and not playlist else None
                if not found:
                    raise
            if stop.is_set():  # nothing is written down about a link that is no longer wanted
                return self._set(job, status="cancelled")
            found["title"] = clean(found["title"])
            found["entries"] = [self._named(e) for e in found["entries"]]
            items = [{"id": e["id"], "title": nice_name(e)[1], "artist": nice_name(e)[0], "duration": e.get("duration"),
                      "status": "left" if e["id"] in job["left"] else "pending", "pct": 0, "error": ""} for e in found["entries"][:job["limit"]]]
            folder = (self.lib.playlist_folder(playlist, found["title"], fmt) if playlist
                      else mine)
            title = found["title"] if playlist else items[0]["title"]
            self._set(job, items=items, title=title, folder=folder)
            if playlist:
                self.lib.update_playlist(playlist, title=title, format=fmt, count=len(found["entries"]),
                                         left=list(job["left"]), items=[{"id": e["id"], "title": nice_name(e)[1], "artist": nice_name(e)[0],
                                                 "duration": e.get("duration")} for e in found["entries"]],
                                         cover=items[0]["id"] if items else None)
        folder, end = job["folder"], "done"
        for item in job["items"]:
            if stop.is_set():
                break
            if item["status"] in ("done", "skipped", "left"):
                continue
            if self.lib.find(folder, fmt, item["id"]):
                self._set(item, status="skipped", pct=100)
                continue
            gone = lambda i=item: i["id"] in job["left"]
            if self.ready > time.monotonic():
                self._set(item, status="waiting")
            if self._rest(stop):
                self._set(item, status="pending")
                break
            if gone():
                self._set(item, status="left")
                continue
            self._set(item, status="downloading", pct=0)
            try:
                self.lib.check(fmt)
                name = self._bring(item, folder, fmt, stop, lambda: stop.is_set() or gone())
                self.lib.add(folder, fmt, item["id"], name)
                other = {"source": item["source"]} if item.get("source") else {}
                self.lib.remember(item["id"], title=item["title"], artist=item["artist"], duration=item["duration"], **other)
                self._set(item, status="done", pct=100)
            except Blocked as error:
                self._set(item, status="error", error=str(error))
                self._set(job, message=str(error))
                end = "blocked"
                break
            except Exception as error:
                if stop.is_set():
                    self._set(item, status="pending", pct=0)
                    break
                if gone():
                    self._set(item, status="left", pct=0)
                    continue
                message, blocked = (str(error), False) if isinstance(error, Missing) else explain_error(str(error))
                self._set(item, status="error", error=message)
                if blocked:
                    self._set(job, message=message)
                    end = "blocked"
                    break
            finally:
                self._tire()
        if playlist:
            self._finish_playlist(job, playlist, folder, fmt)
        self._set(job, status="cancelled" if stop.is_set() else end)

    def _known(self, video):
        """What the library wrote down about a song: title, artist and duration."""
        with self.lib.lock:
            rows = [self.lib.data.get("songs", {}).get(video)]
            rows += [e for p in self.lib.data["playlists"].values() for e in p.get("items") or [] if e["id"] == video]
        known = next((r for r in rows if r and r["title"] not in NAMELESS), None)
        return known and {"id": video, "title": known["title"], "track": known["title"], "artist": known.get("artist"),
                          "channel": known.get("artist") or "", "duration": known.get("duration")}

    def _named(self, entry):
        """YouTube forgets the name of what it takes down; the library does not."""
        return entry if entry.get("title") not in NAMELESS else self._known(entry["id"]) or entry

    def remembered(self, video, message):
        """What is known about a link that YouTube no longer opens, so the same song can be looked for."""
        if not self.search or explain_error(message)[1] or LOCAL.search(message):
            return None
        info = self._known(video)
        if not info:
            try:
                info = self.peek(video) if self.peek else {}
            except Exception:
                return None
        return {"kind": "single", "title": info["title"], "entries": [{**info, "id": video}]} if info.get("title") else None

    def _bring(self, item, folder, fmt, stop, unwanted):
        """Download a song. If its video fails, try once more and then get the very same song from another video."""
        report = lambda **v: self._set(item, **v)

        def pause():
            self._tire()
            self._set(item, status="searching", pct=0)
            while time.monotonic() < self.ready and not unwanted():
                stop.wait(.2)
            if unwanted():
                raise RuntimeError("cancelled")

        def attempt(source=None):
            """The file name, or the reason why not."""
            try:
                return self.fetch({**item, "source": source} if source else item, folder, fmt, report, unwanted), None
            except Blocked:
                raise
            except Exception as error:
                if unwanted() or not self.search or LOCAL.search(str(error)):  # another video would fail just the same
                    raise
                return None, explain_error(str(error))[0]

        self._set(item, source=None)
        name, reason = attempt()
        if name:
            return name
        if not reason.startswith(GONE):  # it may have been a hiccup
            pause()
            self._set(item, status="downloading")
            name, reason = attempt()
            if name:
                return name
        if item["title"] in NAMELESS:
            raise Missing(f"{reason} No se sabe qué canción era.")
        pause()
        try:
            others = self.search(item)
        except Exception as error:
            message, blocked = explain_error(str(error))
            if blocked:
                raise Blocked(message) from error
            raise Missing(f"{reason} La búsqueda de otro vídeo con la misma canción también ha fallado.") from error
        for source in others:
            pause()
            self._set(item, status="downloading")
            name, _ = attempt(source)
            if name:
                self._set(item, source=source)
                return name
        raise Missing(f"{reason} " + ("Los otros vídeos con la misma canción tampoco se han podido descargar." if others
                                      else "No se ha encontrado la misma canción en otro vídeo."))

    def _finish_playlist(self, job, playlist, folder, fmt):
        rows = [(self.lib.find(folder, fmt, i["id"]), i["duration"]) for i in job["items"]]
        have = sum(1 for name, _ in rows if name)
        if have:
            write_m3u(self.lib.locate(folder) / f"{folder.split('/')[-1]}.m3u8", rows)
        self.lib.update_playlist(playlist, have=have, synced=int(time.time()))
