"""Keeps yt-dlp up to date, and says when there is a newer Gotele. A new yt-dlp is prepared apart and used from the next start."""
import datetime
import importlib
import importlib.metadata
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import desktop
from core import write_safely
from settings import DATA

VERSION = "1.0.1"
DOWNLOAD = "https://github.com/ER0Y0/gotele-sound-system/releases/latest/download/Gotele-Sound-System-" + ("Windows.zip" if desktop.NATIVE else "Mac.dmg" if desktop.MAC else "Linux.deb")
LIB, STAGE = DATA / "lib", DATA / "lib-new"
WAIT = 3  # days: a stolen publication is usually found and taken down within hours
status = {"version": "", "state": "idle", "message": "", "own": False, "app": VERSION, "gotele": None, "windows": desktop.NATIVE, "mac": desktop.MAC}
lock = threading.Lock()


def number(version):
    return tuple(int(n) for n in re.findall(r"\d+", version))


def version_in(folder):
    found = sorted((re.match(r"yt_dlp-(.+)\.dist-info", p.name)[1] for p in folder.glob("yt_dlp-*.dist-info")), key=number)
    return found[-1] if found else None


def activate(bundled=None, path=sys.path, trust=True):
    """Choose the newest yt-dlp. Must run before yt_dlp is imported."""
    bundled = bundled or importlib.metadata.version("yt-dlp")
    if trust and (STAGE / ".ready").exists():
        shutil.rmtree(LIB, ignore_errors=True)
        if not LIB.exists():
            try:
                STAGE.rename(LIB)
            except OSError:  # the antivirus is still reading it: next time
                pass
    version = version_in(LIB) if trust and (LIB / ".ready").exists() else None
    own = bool(version and number(version) > number(bundled))
    if own:
        path.insert(0, str(LIB))
    else:
        version = bundled
    status.update(version=version, own=own)
    return version


def load():
    """Leave yt_dlp imported. A damaged copy is put aside, because otherwise the program would never open again."""
    bundled = importlib.metadata.version("yt-dlp")
    version = activate(bundled, sys.path)
    try:
        importlib.import_module("yt_dlp")
        importlib.import_module("yt_dlp_ejs")
        return version
    except Exception as error:
        if not status["own"]:
            raise
        print("damaged yt-dlp:", repr(error), file=sys.stderr, flush=True)
    sys.path.remove(str(LIB))
    for name, module in list(sys.modules.items()):
        if name.partition(".")[0] in ("yt_dlp", "yt_dlp_ejs") or str(getattr(module, "__file__", None) or "").startswith(str(LIB)):
            del sys.modules[name]
    importlib.invalidate_caches()
    try:
        (LIB / ".ready").unlink(missing_ok=True)
    except OSError:
        pass
    version = activate(bundled, sys.path, trust=False)
    importlib.import_module("yt_dlp")
    return version


def go_back():
    """Use the yt-dlp that came with the program from the next start."""
    if not lock.acquire(blocking=False):
        raise ValueError("Se está actualizando. Espera a que termine.")
    try:
        tried = [version_in(f) for f in (STAGE, LIB) if (f / ".ready").exists()]
        if any(tried):
            write_safely(DATA / "descartada.json", max(filter(None, tried), key=number))
        for folder in (STAGE, LIB):
            (folder / ".ready").unlink(missing_ok=True)
        status.update(version=importlib.metadata.version("yt-dlp"), own=False, state="back",
                      message="La próxima vez que abras Gotele se usará la versión incluida, hasta que salga otra más nueva.")
    finally:
        lock.release()


def run(command):
    # without DEVNULL the child inherits the pipe that follow_parent is reading, and on Windows it would never start
    return subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300, **desktop.HIDDEN)


def rejected():
    """The version that was put back by hand: it does not return alone."""
    try:
        return json.loads((DATA / "descartada.json").read_text("utf-8"))
    except (OSError, ValueError):
        return None


def ask(url):
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)


def age(release):
    """Days since it was published; none if it does not say."""
    try:
        times = [datetime.datetime.fromisoformat(f["upload_time_iso_8601"]) for f in release["urls"]]
        return (datetime.datetime.now(datetime.timezone.utc) - max(times)).total_seconds() / 86400
    except (KeyError, TypeError, ValueError):
        return 0


def update(by_hand=False):
    if not lock.acquire(blocking=False):
        return
    try:
        status.update(state="working", message="Buscando una versión nueva…")
        look_for_gotele(by_hand)
        try:
            release = ask("https://pypi.org/pypi/yt-dlp/json")
            latest = release["info"]["version"]
        except Exception as error:
            print("update:", repr(error), file=sys.stderr, flush=True)
            status.update(state="error", message="No se ha podido buscar. Comprueba la conexión e inténtalo otra vez.")
            return
        if number(latest) <= number(status["version"]):
            status.update(state="idle", message="Ya tienes la última versión.")
            return
        if not ((STAGE / ".ready").exists() and version_in(STAGE) == latest):
            if not by_hand and latest == rejected():
                status.update(state="idle", message=f"La {latest} no se instala sola porque volviste a la incluida.")
                return
            if not by_hand and age(release) < WAIT:
                status.update(state="idle", message=f"La {latest} acaba de salir. Se instalará sola en unos días.")
                return
            install(latest)
        status.update(state="ready", message=f"La versión {latest} está lista. Se usará la próxima vez que abras Gotele.")
    except Exception as error:
        print("update:", error, file=sys.stderr, flush=True)
        status.update(state="error", message="No se ha podido instalar la versión nueva. Gotele sigue con la que tiene.")
    finally:
        lock.release()


def install(version):
    status["message"] = f"Descargando la versión {version}…"
    shutil.rmtree(STAGE, ignore_errors=True)
    python = str(Path(sys.executable).with_name("python.exe")) if desktop.NATIVE else sys.executable
    if importlib.util.find_spec("pip"):  # isolated: the pip settings of this computer could make it fail
        tool = [python, "-m", "pip", "--isolated", "install", "--no-input", "--disable-pip-version-check", "--no-cache-dir"]
    else:
        tool = [shutil.which("uv") or str(Path.home() / ".local/bin/uv"), "pip", "install", "--python", python]
    # pin: the other packages, in the exact versions yt-dlp was tried with
    done = run([*tool, "--only-binary", ":all:", "--target", str(STAGE), f"yt-dlp[default,pin]=={version}"])
    if done.returncode == 0:
        done = run([python, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import yt_dlp, yt_dlp_ejs", str(STAGE)])
    if done.returncode:
        raise RuntimeError(done.stderr[-500:])
    (STAGE / ".ready").touch()


def look_for_gotele(by_hand=False):
    """Only says that there is a newer Gotele. Asks GitHub once a day at most."""
    note = DATA / "novedad.json"
    try:
        known = json.loads(note.read_text("utf-8"))
        latest, fresh = known["latest"], 0 <= time.time() - known["asked"] < 86400
    except (OSError, ValueError, KeyError, TypeError):
        latest, fresh = None, False
    try:
        if by_hand or not fresh:
            latest = ask("https://api.github.com/repos/ER0Y0/gotele-sound-system/releases/latest")["tag_name"].removeprefix("v")
            write_safely(note, {"asked": time.time(), "latest": latest})
    except Exception as error:
        print("gotele:", repr(error), file=sys.stderr, flush=True)
    good = isinstance(latest, str) and re.fullmatch(r"\d+(\.\d+)+", latest)
    status["gotele"] = latest if good and number(latest) > number(VERSION) else None


def start(by_hand=False):
    threading.Thread(target=update, args=(by_hand,), daemon=True).start()
