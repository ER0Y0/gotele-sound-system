"""What changes between plain Windows, Windows through WSL, macOS, and Linux."""
import base64
import os
import re
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

NATIVE = os.name == "nt"
MAC = sys.platform == "darwin"
# GOTA_HIJO: started by its own window, so an installed Linux package is plain Linux even inside WSL
WSL = not NATIVE and not os.environ.get("GOTA_HIJO") and "microsoft" in os.uname().release.lower()
WINDOWS_PATHS = NATIVE or WSL
HIDDEN = {"creationflags": subprocess.CREATE_NO_WINDOW} if NATIVE else {}
SYSTEM = "/mnt/c/Windows/" if WSL else os.environ.get("SystemRoot", r"C:\Windows") + "\\"


def to_local(text):
    """Turn what the user sees (C:\\...) into a path this program can open."""
    text = str(text or "").strip().strip('"')
    if WINDOWS_PATHS:
        if not re.match(r"^([A-Za-z]:[\\/]|\\\\[^\\]+\\[^\\]+)", text):
            raise ValueError(r"Escribe la ruta completa, por ejemplo C:\Users\Ana\Music.")
        if WSL:
            text = subprocess.run(["wslpath", "-u", text], capture_output=True, text=True).stdout.strip()
            if not text:
                raise ValueError("No encuentro esa unidad de disco.")
    path = Path(text)
    if not text or not path.is_absolute():
        raise ValueError("Escribe la ruta completa de la carpeta.")
    return path


def shown(path):
    if not WSL:
        return str(path)
    # wslpath only converts paths that exist
    base, rest = Path(path), []
    while not base.exists() and base != base.parent:
        rest.insert(0, base.name)
        base = base.parent
    text = subprocess.run(["wslpath", "-w", str(base)], capture_output=True, text=True).stdout.strip()
    return "\\".join([text.rstrip("\\"), *rest]) if rest else text


def music_folder():
    if NATIVE:
        import winreg
        try:  # it may have been moved to OneDrive or another drive
            key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
                return Path(os.path.expandvars(winreg.QueryValueEx(k, "My Music")[0]))
        except OSError:
            pass
    elif not WSL and not MAC and shutil.which("xdg-user-dir"):  # «Música», «Musik»…
        text = subprocess.run(["xdg-user-dir", "MUSIC"], capture_output=True, text=True).stdout.strip()
        if text.startswith("/") and Path(text) != Path.home():
            return Path(text)
    return Path.home() / "Music"


def open_folder(path):
    if NATIVE:
        os.startfile(path)
    else:
        command = [SYSTEM + "explorer.exe", shown(path)] if WSL else ["open" if MAC else "xdg-open", str(path)]
        subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def open_browser(url):
    if WSL:
        subprocess.Popen([SYSTEM + "System32/cmd.exe", "/c", "start", "", url], cwd="/mnt/c",
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        webbrowser.open(url)


def pick_folder(start, title):
    """Show the system's folder dialog; return the chosen path, or None if it was closed."""
    if not WINDOWS_PATHS:
        start = start if Path(start).is_dir() and Path(start).is_absolute() else str(Path.home())
        if MAC:  # both texts go as arguments, never inside the script
            command = ["osascript", "-e", "on run argv", "-e", "tell me to activate", "-e", "POSIX path of (choose folder with prompt (item 1 of argv)"
                       " default location (POSIX file (item 2 of argv)))", "-e", "end run", title, start]
        elif tool := shutil.which("zenity"):
            command = [tool, "--file-selection", "--directory", f"--title={title}", f"--filename={start}/"]
        elif tool := shutil.which("kdialog"):
            command = [tool, "--title", title, "--getexistingdirectory", start]
        else:
            raise ValueError("Escribe la ruta a mano.")
        out = subprocess.run(command, capture_output=True, text=True, timeout=600)
        path = out.stdout.rstrip("\n")
        return ((path.rstrip("/") or path) if MAC else path) or None if out.returncode == 0 else None
    # Never as readable text: PowerShell also ends a string at a curly quote, and the rest would run as an order
    quote = lambda s: f"[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{base64.b64encode(str(s).encode()).decode()}'))"
    script = f"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Windows.Forms
$owner = New-Object System.Windows.Forms.Form -Property @{{TopMost=$true; ShowInTaskbar=$false; Opacity=0; StartPosition='CenterScreen'}}
$owner.Show(); $owner.Activate()
$d = New-Object System.Windows.Forms.FolderBrowserDialog -Property @{{Description=({quote(title)}); SelectedPath=({quote(start)})}}
if ($d.ShowDialog($owner) -eq 'OK') {{ [Console]::Write($d.SelectedPath) }}
$owner.Close()"""
    exe = SYSTEM + ("System32/WindowsPowerShell/v1.0/powershell.exe" if WSL else r"System32\WindowsPowerShell\v1.0\powershell.exe")
    out = subprocess.run([exe, "-NoProfile", "-STA", "-EncodedCommand", base64.b64encode(script.encode("utf-16-le")).decode()],
                         capture_output=True, timeout=600, **HIDDEN)
    return out.stdout.decode("utf-8", "replace").strip().lstrip("\ufeff") or None


def free_space(path):
    path = Path(path)
    while not path.exists() and path != path.parent:
        path = path.parent
    return shutil.disk_usage(path).free
