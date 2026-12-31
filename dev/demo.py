"""Gota with pretend downloads: .venv/bin/python dev/demo.py [port] [scenario]
Scenarios: normal (a playlist being downloaded, one song rescued from another video, one failure, 60 songs ready to play), vacia, primera (first run), bloqueo, terminada.
Never touches YouTube or the real library: everything lives in a temporary folder."""
import json, os, random, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8790
scene = sys.argv[2] if len(sys.argv) > 2 else "normal"
tmp = Path(tempfile.gettempdir()) / f"gota-demo-{port}"; shutil.rmtree(tmp, ignore_errors=True); (tmp / "data").mkdir(parents=True)
os.environ["MUSICA_DATA"] = str(tmp / "data")
import desktop, updater
from core import Library
from engine import Engine, Blocked
from server import make_server
from settings import Settings
FF = str(ROOT / "bin/ffmpeg"); music = tmp / "Música"; music.mkdir()
samples = Path(__file__).parent / "muestras"; samples.mkdir(exist_ok=True)

def sample(n):
    """Half a minute of synthetic music with a beat, bass and a cover, so the visuals have something to follow."""
    a, b = [(110, 330), (82, 247), (98, 392)][n % 3]
    out = samples / f"{n % 3}.mp3"
    if not out.exists():
        beat = f"0.6*sin(2*PI*{a}/2*t)*exp(-9*mod(t,0.5))+0.18*sin(2*PI*{b}*t)*(0.5+0.5*sin(2*PI*0.25*t))+0.12*sin(2*PI*{b}*1.5*t)*exp(-6*mod(t+0.25,0.5))+0.08*(random(0)-0.5)*exp(-30*mod(t,0.25))"
        k = n % 3; wav, jpg = samples / f"{k}.wav", samples / f"{k}.jpg"
        colors = [("0x0a7f9c", "0xc6f02b"), ("0xe05a2b", "0xffd45e"), ("0x5b2bd9", "0x37e0ff")][k]
        run = lambda *a: subprocess.run([FF, "-v", "error", "-y", *a], check=True)
        run("-f", "lavfi", "-i", f"aevalsrc='{beat}':s=44100:d=34", str(wav))
        run("-f", "lavfi", "-i", f"gradients=s=600x600:c0={colors[0]}:c1={colors[1]}", "-frames:v", "1", str(jpg))
        run("-i", str(wav), "-i", str(jpg), "-map", "0:a", "-map", "1:v", "-c:v", "mjpeg", "-disposition:v", "attached_pic", "-id3v2_version", "3", "-b:a", "128k", str(out))
    video = samples / "v.mp4"
    if not video.exists():
        subprocess.run([FF, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=30", "-i", str(out), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(video)], check=True)
    return out

raw = json.loads((Path(__file__).parent / "lista.json").read_text("utf-8")); raw = raw.get("entries", raw) if isinstance(raw, dict) else raw
songs = [{"id": e["id"], "title": e["title"], "channel": e.get("channel") or e.get("uploader") or "", "duration": e.get("duration") or 200} for e in raw]
lib = Library(tmp / "data/library.json", music)

def put(folder, fmt, e, n=0):
    from core import nice_name, safe_name
    a, t = nice_name(e); name = safe_name(f"{a} - {t}" if a else t) + "." + fmt
    lib.locate(folder).mkdir(parents=True, exist_ok=True)
    src = sample(n); target = lib.locate(folder) / name
    if fmt == "mp4": shutil.copy(samples / "v.mp4", target)
    elif fmt == "m4a": subprocess.run([FF, "-v", "error", "-y", "-i", str(src), "-vn", "-c:a", "aac", str(target)], check=True)
    else: shutil.copy(src, target)
    lib.data["files"].setdefault(f"{folder}|{fmt}", {})[e["id"]] = name
    return name

def playlist(pid, title, fmt, entries, have):
    from core import nice_name
    folder = lib.playlist_folder(pid, title, fmt)
    for n, e in enumerate(entries[:have]): put(folder, fmt, e, n)
    lib.update_playlist(pid, format=fmt, count=len(entries), have=have, cover=entries[0]["id"], synced=int(time.time()),
                        items=[{"id": e["id"], "title": nice_name(e)[1], "artist": nice_name(e)[0], "duration": e["duration"]} for e in entries])

def probe(video, plist):
    time.sleep(1.2)
    if plist: return {"kind": "list", "title": {"PLcromado": "Verano cromado"}.get(plist, "Verano 2003"), "entries": songs if plist == "PLcromado" else songs[200:226]}
    e = next((s for s in songs if s["id"] == video), {**songs[40], "id": video}); return {"kind": "single", "title": e["title"], "entries": [e]}

count = {"n": 0}
def fetch(item, folder, fmt, progress, cancelled):
    if not item.get("source"): count["n"] += 1
    n = 0 if item.get("source") else count["n"]; pct = 0
    while pct < 100:
        if cancelled(): raise RuntimeError("cancelled")
        time.sleep(.12); pct += random.uniform(.8, 2.6); progress(status="downloading", pct=round(min(pct, 100), 1), speed=random.uniform(2e6, 5e6), eta=5)
        if scene == "bloqueo" and n == 3 and pct > 40: raise Blocked("YouTube ha limitado las descargas por ir demasiado rápido.")
        if n in (1, 2) and pct > 30 and scene != "terminada": raise RuntimeError("ERROR: Video unavailable")
    progress(status="converting"); time.sleep(1.2)
    return put(folder, fmt, {"id": item["id"], "title": f"{item['artist']} - {item['title']}", "channel": item["artist"]}, n)

def search(item):
    """The first song that fails is found in another video; the second one is not."""
    time.sleep(1.5); return ["o" * 11] if count["n"] < 2 else []

settings = Settings(tmp / "data/settings.json")
desktop.WINDOWS_PATHS = False
if scene != "primera": settings.update({"music": str(music)})
settings.values["music"] = str(music)
if scene in ("normal", "bloqueo", "terminada"):
    playlist("PLcromado", "Verano cromado", "mp3", songs, 60); playlist("PLgym", "Gimnasio", "m4a", songs[60:83], 23)
    playlist("PLcar", "Para el coche", "mp3", songs[90:138], 31); playlist("PLlarga", "Canciones para una noche de verano muy larga", "mp3", songs[140:171], 12)
    playlist("PLcine", "Bandas sonoras", "mp4", songs[180:186], 2)
    for n, (e, f) in enumerate([(songs[230], "m4a"), (songs[231], "mp3"), (songs[232], "mp3"), (songs[233], "mp3")]): put("Canciones sueltas", f, e, n)
    put("Vídeos", "mp4", songs[234]); lib.save()
engine = Engine(lib, fetch, probe, (1, 3), peek=lambda v: probe(v, None)["entries"][0], search=search)
if scene in ("normal", "bloqueo"):
    engine.add(None, "PLcromado", "mp3"); engine.add(songs[240]["id"], None, "mp3")
desktop.open_folder = lambda p: print("abrir", p); desktop.pick_folder = lambda *a: str(music); updater.start = lambda by_hand=False: None
server = make_server(engine, port, settings); print("listo", port, scene, flush=True); server.serve_forever()
