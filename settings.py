"""User settings, stored in one small file."""
import json
import os
import tempfile
from pathlib import Path

import desktop
from core import FORMATS, VIDEOS, insist, write_safely

ROOT = Path(__file__).resolve().parent
if os.environ.get("MUSICA_DATA"):
    DATA = Path(os.environ["MUSICA_DATA"])
elif desktop.NATIVE:  # survives replacing the application folder with a newer one
    DATA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Gota"  # the first name: kept so nobody loses their library
else:
    DATA = ROOT / "data"

PAUSES = {"corta": (2, 5), "normal": (5, 10), "larga": (15, 30)}
CHOICES = {"format": FORMATS, "mp3_quality": ("normal", "alta"), "video_height": (720, 1080, 1440, 2160),
           "pause": tuple(PAUSES), "auto_update": (True, False)}
DEFAULTS = {"music": None, "videos": None, "format": "mp3", "mp3_quality": "normal", "video_height": 1080,
            "pause": "normal", "auto_update": True}


def valid(key, value):
    return any(value == c and type(value) is type(c) for c in CHOICES[key])


def usable_folder(text):
    path = desktop.to_local(text)
    if not path.parent.is_dir():
        raise ValueError(f"No existe la carpeta {desktop.shown(path.parent)}.")
    try:
        path.mkdir(exist_ok=True)
        with tempfile.TemporaryFile(dir=path):
            pass
    except OSError:
        raise ValueError(f"No se puede escribir en {desktop.shown(path)}. Elige otra carpeta.") from None
    return path


class Settings:
    def __init__(self, path):
        self.path = Path(path)
        self.first = not self.path.exists()
        self.values = dict(DEFAULTS)
        try:
            saved = json.loads(insist(lambda: self.path.read_text("utf-8")))
        except (OSError, ValueError):
            saved = None
        if not isinstance(saved, dict):  # damaged: better to ask for the folder again than to look empty
            self.first, saved = True, {}
        for key, value in saved.items():
            if (key in CHOICES and valid(key, value)) or (key in ("music", "videos") and isinstance(value, str)):
                self.values[key] = value

    def __getitem__(self, key):
        return self.values[key]

    @property
    def music(self):
        return Path(self.values["music"]) if self.values["music"] else desktop.music_folder()

    @property
    def videos(self):
        return Path(self.values["videos"]) if self.values["videos"] else self.music / VIDEOS

    @property
    def pause(self):
        return PAUSES[self.values["pause"]]

    def update(self, changes):
        new = dict(self.values)
        for key, value in changes.items():
            if key in CHOICES:
                if not valid(key, value):
                    raise ValueError("Uno de los ajustes no es válido.")
                new[key] = value
            elif key not in ("music", "videos"):
                raise ValueError("Uno de los ajustes no es válido.")
        if "music" in changes:
            new["music"] = str(usable_folder(changes["music"]))
        if "videos" in changes:  # empty means "inside the music folder"
            new["videos"] = str(usable_folder(changes["videos"])) if changes["videos"] else None
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_safely(self.path, new)
        self.values, self.first = new, False
