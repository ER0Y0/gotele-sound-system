"""Starts Gota's local server. The desktop window (escritorio/) runs this and reads the port from the first line."""
import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import updater
from settings import DATA, Settings

FIRST_PORT = int(os.environ.get("GOTA_PORT", 8770))


def follow_parent():
    # When the window goes away, however it happens, this pipe closes
    try:
        while sys.stdin.buffer.read(1):
            pass
    finally:
        os._exit(0)


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    out = sys.stdout
    sys.stdout = sys.stderr = open(DATA / "server.log", "w", encoding="utf-8", buffering=1)
    updater.activate()
    from core import Library
    from engine import Engine
    from server import make_server
    from youtube import make_fetch, peek, probe, search, tidy
    tidy(DATA / "temp")
    settings = Settings(DATA / "settings.json")
    library = Library(DATA / "library.json", settings.music, settings.videos)
    engine = Engine(library, make_fetch(library, settings), probe, settings.pause, peek, search)
    for port in [*range(FIRST_PORT, FIRST_PORT + 10), 0]:  # 0: whichever is free
        try:
            server = make_server(engine, port, settings)
            break
        except OSError:
            time.sleep(.05)
    else:
        raise SystemExit("No hay ningún puerto libre")
    if os.environ.get("GOTA_HIJO"):
        threading.Thread(target=follow_parent, daemon=True).start()
    if settings["auto_update"]:
        updater.start()
    print(f"GOTA {server.server_address[1]}", file=out, flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
