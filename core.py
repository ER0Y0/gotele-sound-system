"""Pure logic: links, names, the library registry and playlist files."""
import json
import os
import re
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

FORMATS = ("mp3", "m4a", "mp4")
SINGLES = "Canciones sueltas"
VIDEOS = "Vídeos"
HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"}
NOISE = re.compile(
    r"\s*[(\[]\s*(official\s*(hd\s*|4k\s*)?(music\s*|lyric\s*)?(video|audio|visualizer)?|(official\s*)?lyrics?(\s*video)?"
    r"|(music\s*)?video(\s*oficial)?|v[ií]deo\s*oficial|audio(\s*oficial)?|visuali[sz]er|hd|hq|4k)\s*[)\]]", re.I)


def classify_url(url):
    """Return (video_id, playlist_id); raise ValueError if it is not a usable YouTube link."""
    url = (url or "").strip()
    if "://" not in url:
        url = "https://" + url
    u = urlparse(url)
    if u.scheme not in ("http", "https") or u.hostname not in HOSTS:
        raise ValueError("Ese enlace no es de YouTube ni de YouTube Music.")
    query = parse_qs(u.query)
    video = query.get("v", [None])[0]
    parts = [p for p in u.path.split("/") if p]
    if u.hostname == "youtu.be" and parts:
        video = parts[0]
    elif len(parts) == 2 and parts[0] in ("shorts", "live", "embed"):
        video = parts[1]
    playlist = query.get("list", [None])[0]
    if video and not re.fullmatch(r"[\w-]{11}", video):
        video = None
    if playlist and not re.fullmatch(r"[\w-]{2,80}", playlist):
        playlist = None
    if not video and not playlist:
        raise ValueError("Pega el enlace de una canción, un vídeo o una playlist.")
    return video, playlist


def clean(text):
    """Half an emoji cannot be written to any file, and would stop everything after it."""
    return text.encode("utf-16", "surrogatepass").decode("utf-16", "replace") if isinstance(text, str) else text


def nice_name(info):
    """Best (artist, title) for a video."""
    artist, title = read_name(info)
    return clean(artist), clean(title)


def read_name(info):
    title = NOISE.sub("", info.get("title") or "").strip() or info.get("title") or "Sin título"
    artists = info.get("artists") or ([info["artist"]] if info.get("artist") else [])
    if artists and info.get("track"):
        return ", ".join(artists), info["track"]
    if " - " in title:
        artist, rest = title.split(" - ", 1)
        if artist.strip() and rest.strip():
            return artist.strip(), rest.strip()
    channel = info.get("channel") or info.get("uploader") or ""
    channel = re.sub(r"( - Topic|\s*VEVO|\s+Official(\s+Channel)?)$", "", channel, flags=re.I).strip()
    return channel, title


def safe_name(text, limit=120):
    """A name that is valid on Windows and cannot leave its folder."""
    for bad, good in {"/": "-", "\\": "-", ":": " -", '"': "'", "|": "-", "?": "", "*": "", "<": "", ">": ""}.items():
        text = text.replace(bad, good)
    text = re.sub(r"[\x00-\x1f]", "", text)
    text = re.sub(r"\s+", " ", text).strip(" .")[:limit].strip(" .")
    if re.fullmatch(r"(con|prn|aux|nul|com\d|lpt\d)", text, re.I):
        text += "_"
    text = text.replace(".{", " {")  # Windows takes «name.{id}» for one of its own folders and hides what is inside
    return text or "Sin nombre"


NO_DISK = "No encuentro la carpeta"
LOCAL_FAULTS = (
    (r"no space left|errno 28\b|winerror 112\b|not enough space", "No queda espacio en el disco.", True),
    (r"winerror 3\b|errno 2\b", "No se encuentra el archivo o su carpeta. Comprueba que el disco sigue conectado.", False),
    (r"errno 30\b", "El disco está protegido y no deja guardar nada.", False),
    (r"errno 5\b", "El disco ha fallado al leer o guardar el archivo.", False),
    (r"errno (22|36)\b|winerror (123|206)\b", "El nombre del archivo es demasiado largo o no vale en ese disco.", False),
    (r"winerror 2\b", "Falta un archivo que se estaba preparando. Puede haberlo quitado el antivirus.", False),
    (r"winerror 5\b|errno 13\b", "No hay permiso para guardar el archivo. Puede ser la carpeta o el antivirus.", False),
    (r"winerror (32|33)\b", "Otro programa está usando el archivo.", False),
)


def explain_error(message):
    """Return (Spanish explanation, whether YouTube is blocking us and we must stop)."""
    m = (message or "").lower().replace("’", "'")
    if m.startswith(NO_DISK.lower()):
        return message, True
    # faults of this computer go first: the name of the song comes inside the message and could be taken for the reason
    for sign, reason, stop in LOCAL_FAULTS:
        if re.search(sign, m):
            return reason, stop
    if "en directo" in m or "live event" in m or "premiere" in m:
        return "Es un directo. Se podrá descargar cuando termine.", False
    if "not a bot" in m or "captcha" in m:
        return "YouTube pide iniciar sesión para comprobar que no eres un robot.", True
    if "try again later" in m or "http error 429" in m or "too many requests" in m or "rate-limit" in m:
        return "YouTube ha limitado las descargas por ir demasiado rápido.", True
    if "confirm your age" in m or "age-restricted" in m:
        return "YouTube exige iniciar sesión para comprobar la edad.", False
    if "private" in m:
        return "Este vídeo es privado.", False
    if "country" in m or "region" in m:
        return "No está disponible en tu país.", False
    if re.search(r"http error 5\d\d|service unavailable|requested format", m):
        return "YouTube no ha respondido bien.", False
    if "unavailable" in m or "not available" in m or "removed" in m or "terminated" in m:
        return "Ya no está disponible en YouTube.", False
    if "resolve" in m or "network" in m or "timed out" in m:
        return "Ha fallado la conexión a internet.", False
    return "No se ha podido descargar: " + re.sub(r"^ERROR:\s*", "", message or "error desconocido")[:160], False


def write_m3u(path, rows):
    lines = ["#EXTM3U"]
    for name, duration in rows:
        if name:
            lines += [f"#EXTINF:{int(duration or -1)},{Path(name).stem}", "./" + name if name.startswith("#") else name]  # a line that starts with # is a comment
    Path(path).write_text("\n".join(lines) + "\n", "utf-8")


def insist(action):
    """Windows refuses a file that another program is looking at, usually for an instant."""
    for wait in (.05, .1, .2, .4):
        try:
            return action()
        except PermissionError:
            time.sleep(wait)
    return action()


def write_safely(path, data):
    """Either the old file or the complete new one, even if the power goes out."""
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1))
        f.flush()
        os.fsync(f.fileno())
    insist(lambda: os.replace(tmp, path))


class Library:
    """Remembers which file belongs to which video, so nothing is downloaded or overwritten twice."""

    def __init__(self, path, music, videos=None):
        self.path, self.music = Path(path), Path(music)
        self.videos = Path(videos) if videos else self.music / VIDEOS
        self.lock = threading.RLock()
        self.rev = 1  # the page reloads the library when this changes
        self.data = {"playlists": {}, "files": {}}
        for path in (self.path, self.path.with_suffix(".bak")):
            try:
                data = json.loads(insist(lambda: path.read_text("utf-8")))
                if isinstance(data["playlists"], dict) and isinstance(data["files"], dict):
                    self.data = data
                    break
            except FileNotFoundError:
                continue
            except PermissionError:
                continue
            except (OSError, ValueError, KeyError, TypeError):  # a power cut can leave it empty
                if path == self.path:
                    path.replace(path.with_suffix(".roto"))

    def locate(self, folder):
        first, _, rest = folder.partition("/")
        return self.videos / rest if first == VIDEOS else self.music / folder

    def check(self, fmt=None):
        """Complain if the disk for that format, or for any of them, is not there."""
        videos = self.music if self.videos.parent == self.music else self.videos
        for root in {None: (self.music, videos), "mp4": (videos,)}.get(fmt, (self.music,)):
            # E:\ is its own parent, and on Linux and Mac the folder where disks appear stays there without them
            if not root.is_dir() and (root == root.parent or not root.parent.is_dir() or re.fullmatch(r"/(run/)?media/[^/]+|/mnt|/Volumes", str(root.parent))):
                raise ValueError(f"{NO_DISK} {root}. Conecta el disco o elige otra en Configuración.")

    def save(self):
        if self.path.exists():
            insist(lambda: os.replace(self.path, self.path.with_suffix(".bak")))
        write_safely(self.path, self.data)
        self.rev += 1

    def playlist_folder(self, playlist_id, title, fmt):
        kind = "video" if fmt == "mp4" else "audio"
        with self.lock:
            entry = self.data["playlists"].setdefault(playlist_id, {"title": title, "folders": {}})
            if kind not in entry["folders"]:
                prefix = f"{VIDEOS}/" if kind == "video" else ""
                taken = {f.lower() for p in self.data["playlists"].values() for f in p["folders"].values()}
                taken |= {SINGLES.lower(), VIDEOS.lower()}
                base = safe_name(title, 80)
                name, n = base, 2
                while (prefix + name).lower() in taken or self.locate(prefix + name).exists():
                    name, n = f"{base} ({n})", n + 1
                entry["folders"][kind] = prefix + name
                self.save()
            return entry["folders"][kind]

    def update_playlist(self, playlist_id, **values):
        with self.lock:
            self.data["playlists"][playlist_id].update(values)
            self.save()

    def find(self, folder, fmt, video_id):
        with self.lock:
            name = self.data["files"].get(f"{folder}|{fmt}", {}).get(video_id)
        return name if name and (self.locate(folder) / name).exists() else None

    def add(self, folder, fmt, video_id, name):
        with self.lock:
            self.data["files"].setdefault(f"{folder}|{fmt}", {})[video_id] = name
            self.save()

    def media(self, key, video_id):
        """The real file behind a registered song, or None. Never built from what the page sends."""
        with self.lock:
            name = self.data["files"].get(key, {}).get(video_id)
        if not name:
            return None
        folder = self.locate(key.rpartition("|")[0]).resolve()
        path = (folder / name).resolve()
        return path if path.parent == folder and path.is_file() else None

    def remember(self, video_id, **values):
        with self.lock:
            self.data.setdefault("songs", {})[video_id] = values
            self.save()

    def groups(self):
        """Everything the library knows, ready to browse and play."""
        with self.lock:
            files = {k: dict(v) for k, v in self.data["files"].items()}
            playlists = json.loads(json.dumps(self.data["playlists"]))
            songs = dict(self.data.get("songs", {}))
        here = {}
        for key in files:
            try:
                here[key] = {e.name for e in os.scandir(self.locate(key.rpartition("|")[0]))}
            except OSError:
                here[key] = set()

        def row(video_id, keys, known=None):
            key = next((k for k in keys if files.get(k, {}).get(video_id) in here.get(k, ())), None)
            info = songs.get(video_id) or known  # a finished download knows the real artist, not just the channel
            if not info:
                stem = Path(next(files[k][video_id] for k in keys if video_id in files.get(k, {}))).stem
                artist, _, title = stem.removesuffix(f" [{video_id}]").rpartition(" - ")
                info = {"title": title, "artist": artist}
            return {"id": video_id, "title": info["title"], "artist": info.get("artist") or "", "duration": info.get("duration"),
                    "key": key, "have": key is not None}

        out = []
        for i, p in playlists.items():
            if not p.get("format"):
                continue
            keys = [f"{folder}|{f}" for f in sorted(FORMATS, key=lambda f: f != p["format"]) for kind, folder in p["folders"].items()
                    if (kind == "video") == (f == "mp4")]
            known = {e["id"]: e for e in p.get("items", [])}
            ids = list(dict.fromkeys([*known, *(v for k in keys for v in files.get(k, {}))]))
            rows = [r for r in (row(v, keys, known.get(v)) for v in ids) if r["have"] or r["id"] in known]
            out.append({"kind": "playlist", "id": i, "title": p["title"], "format": p["format"], "count": max(p.get("count", 0), len(rows)),
                        "have": sum(r["have"] for r in rows), "songs": rows})
        for kind, folder, title in (("single", SINGLES, "Canciones sueltas"), ("video", VIDEOS, "Vídeos sueltos")):
            rows = []
            for f in FORMATS:
                key = f"{folder}|{f}"
                rows += [r for r in (row(v, [key]) for v in files.get(key, {})) if r["have"]]
            if rows:
                out.append({"kind": kind, "id": kind, "title": title, "format": None, "count": len(rows), "have": len(rows), "songs": rows[::-1]})
        return out

    def free_name(self, folder, fmt, video_id, name):
        """The name without extension, tagged with the id if another file already uses it."""
        file = f"{name}.{fmt}"
        with self.lock:
            known = self.data["files"].get(f"{folder}|{fmt}", {})
            if known.get(video_id) == file:
                return name
            taken = {n.lower() for i, n in known.items() if i != video_id}
        if file.lower() in taken or (self.locate(folder) / file).exists():
            return f"{name} [{video_id}]"
        return name
