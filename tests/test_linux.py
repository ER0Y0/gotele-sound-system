"""What only happens in the Linux package."""
import subprocess
import types
from pathlib import Path
import pytest
import desktop, youtube


@pytest.fixture
def linux(monkeypatch):
    monkeypatch.setattr(desktop, "NATIVE", False)
    monkeypatch.setattr(desktop, "MAC", False)
    monkeypatch.setattr(desktop, "WSL", False)
    monkeypatch.setattr(desktop, "WINDOWS_PATHS", False)


def answer(monkeypatch, out="", code=0, seen=None):
    def run(command, **k):
        if seen is not None: seen.append(command)
        return types.SimpleNamespace(stdout=out, returncode=code, stderr="")
    monkeypatch.setattr(desktop.subprocess, "run", run)


@pytest.mark.skipif(desktop.NATIVE, reason="Linux paths")
def test_music_folder_follows_the_language_of_the_system(linux, monkeypatch, tmp_path):
    monkeypatch.setattr(desktop.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(desktop.shutil, "which", lambda n: "/usr/bin/" + n)
    answer(monkeypatch, f"{tmp_path}/Música\n")
    assert desktop.music_folder() == tmp_path / "Música"
    answer(monkeypatch, f"{tmp_path}\n")          # xdg-user-dir says home when there is none
    assert desktop.music_folder() == tmp_path / "Music"
    monkeypatch.setattr(desktop.shutil, "which", lambda n: None)
    assert desktop.music_folder() == tmp_path / "Music"


def test_folder_dialog(linux, monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(desktop.shutil, "which", lambda n: "/usr/bin/zenity" if n == "zenity" else None)
    answer(monkeypatch, "/home/ana/Mi música\n", seen=seen)
    assert desktop.pick_folder(str(tmp_path), "Elige") == "/home/ana/Mi música"
    assert seen[0][0] == "/usr/bin/zenity" and f"--filename={tmp_path}/" in seen[0]
    answer(monkeypatch, "", 1)
    assert desktop.pick_folder(str(tmp_path), "Elige") is None
    monkeypatch.setattr(desktop.shutil, "which", lambda n: "/usr/bin/kdialog" if n == "kdialog" else None)
    answer(monkeypatch, "/x\n", seen=seen)
    assert desktop.pick_folder("--raro", "Elige") == "/x" and "--raro" not in seen[-1]
    monkeypatch.setattr(desktop.shutil, "which", lambda n: None)
    with pytest.raises(ValueError, match="a mano"):
        desktop.pick_folder("", "Elige")


def test_uses_its_own_deno(monkeypatch, tmp_path):
    (tmp_path / "bin").mkdir(); (tmp_path / "bin/deno").touch()
    monkeypatch.setattr(youtube, "ROOT", tmp_path)
    monkeypatch.setattr(desktop, "NATIVE", False)
    assert youtube.runtimes() == {"deno": {"path": str(tmp_path / "bin/deno")}}
