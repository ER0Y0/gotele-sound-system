"""What only happens on macOS."""
import types
import pytest
import desktop


@pytest.fixture
def mac(monkeypatch):
    seen = []
    answer = types.SimpleNamespace(stdout="", stderr="", returncode=0)
    for name, value in {"NATIVE": False, "WSL": False, "WINDOWS_PATHS": False, "MAC": True}.items():
        monkeypatch.setattr(desktop, name, value)
    monkeypatch.setattr(desktop.subprocess, "run", lambda command, **k: seen.append(command) or answer)
    monkeypatch.setattr(desktop.subprocess, "Popen", lambda command, **k: seen.append(command))
    return types.SimpleNamespace(seen=seen, answer=answer)


def test_music_folder(mac, monkeypatch, tmp_path):
    monkeypatch.setattr(desktop.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(desktop.shutil, "which", lambda n: "/opt/homebrew/bin/" + n)
    assert desktop.music_folder() == tmp_path / "Music" and not mac.seen


def test_folder_dialog(mac, tmp_path):
    mac.answer.stdout = "/Users/ana/Mi música/\n"
    title = 'Elige" & (do shell script "x") & "'
    assert desktop.pick_folder(str(tmp_path), title) == "/Users/ana/Mi música"
    command = mac.seen[0]
    assert command[0] == "osascript" and command[-2:] == [title, str(tmp_path)]
    assert not any(title in part for part in command[:-2])  # the texts never become part of the script
    mac.answer.stdout = "/\n"
    assert desktop.pick_folder("", "Elige") == "/"
    mac.answer.returncode, mac.answer.stdout = 1, ""  # Cancel
    assert desktop.pick_folder("--raro", "Elige") is None and "--raro" not in mac.seen[-1]


def test_open_folder(mac, tmp_path):
    desktop.open_folder(tmp_path)
    assert mac.seen == [["open", str(tmp_path)]]
