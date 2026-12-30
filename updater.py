"""Keeps yt-dlp up to date. A new version is prepared apart and used from the next start."""
import importlib.metadata
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

import desktop
from settings import DATA

LIB, STAGE = DATA / "lib", DATA / "lib-new"
status = {"version": "", "state": "idle", "message": ""}
lock = threading.Lock()


def number(version):
    return tuple(int(n) for n in re.findall(r"\d+", version))


def version_in(folder):
    found = sorted((re.match(r"yt_dlp-(.+)\.dist-info", p.name)[1] for p in folder.glob("yt_dlp-*.dist-info")), key=number)
    return found[-1] if found else None


def activate(bundled=None, path=sys.path):
    """Choose the newest yt-dlp. Must run before yt_dlp is imported."""
    bundled = bundled or importlib.metadata.version("yt-dlp")
    if (STAGE / ".ready").exists():
        shutil.rmtree(LIB, ignore_errors=True)
        if not LIB.exists():
            STAGE.rename(LIB)
    version = version_in(LIB) if (LIB / ".ready").exists() else None
    if version and number(version) > number(bundled):
        path.insert(0, str(LIB))
    else:
        version = bundled
    status["version"] = version
    return version


def run(command):
    return subprocess.run(command, capture_output=True, text=True, timeout=300, **desktop.HIDDEN)


def update():
    if not lock.acquire(blocking=False):
        return
    try:
        status.update(state="working", message="Buscando una versión nueva…")
        with urllib.request.urlopen("https://pypi.org/pypi/yt-dlp/json", timeout=20) as r:
            latest = json.load(r)["info"]["version"]
        if number(latest) <= number(status["version"]):
            status.update(state="idle", message="Ya tienes la última versión.")
            return
        if not ((STAGE / ".ready").exists() and version_in(STAGE) == latest):
            status["message"] = f"Descargando la versión {latest}…"
            shutil.rmtree(STAGE, ignore_errors=True)
            python = str(Path(sys.executable).with_name("python.exe")) if desktop.NATIVE else sys.executable
            uv = shutil.which("uv") or str(Path.home() / ".local/bin/uv")
            tool = [python, "-m", "pip"] if importlib.util.find_spec("pip") else [uv, "pip"]
            extra = ["--no-input", "--disable-pip-version-check"] if tool[-2] == "-m" else ["--python", python]
            done = run([*tool, "install", *extra, "--only-binary", ":all:", "--target", str(STAGE), f"yt-dlp[default]=={latest}"])
            check = done.returncode == 0 and run([python, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import yt_dlp, yt_dlp_ejs", str(STAGE)])
            if not check or check.returncode:
                raise RuntimeError(done.stderr[-500:])
            (STAGE / ".ready").touch()
        status.update(state="ready", message=f"La versión {latest} está lista. Se usará la próxima vez que abras Gotele.")
    except Exception as error:
        print("update:", error, file=sys.stderr, flush=True)
        status.update(state="error", message="No se ha podido actualizar. Comprueba la conexión e inténtalo otra vez.")
    finally:
        lock.release()


def start():
    threading.Thread(target=update, daemon=True).start()
