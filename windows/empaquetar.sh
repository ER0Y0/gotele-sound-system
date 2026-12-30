#!/bin/bash
# Builds data/build/out/Gotele Sound System (ready to run) and, with "zip", dist/Gotele-Sound-System-Windows.zip.
set -e
cd "$(dirname "$(readlink -f "$0")")/.."
N="Gotele Sound System"; B=data/build; PIEZAS=${PIEZAS:-$PWD/data/piezas}; OUT="$PWD/$B/out"; G="$OUT/$N"; P="$G/resources/programa"
rm -rf "$PWD/data/build/out"; mkdir -p "$G" dist
.venv/bin/python - "$B" "$PIEZAS" "$G" <<'PY'
import sys, zipfile
from pathlib import Path
build, parts, out = map(Path, sys.argv[1:])
zipfile.ZipFile(next(build.glob("electron-*-win32-x64.zip"))).extractall(out)
for f in (out / "locales").iterdir():
    if f.name not in ("es.pak", "en-US.pak"): f.unlink()
(out / "resources/default_app.asar").unlink(missing_ok=True)
(out / "electron.exe").rename(out / "Gotele Sound System.exe")
(out / "LICENSE").rename(out / "Electron-LICENSE.txt")
app = out / "resources/programa"; (app / "bin").mkdir(parents=True)
zipfile.ZipFile(parts / "python.zip").extractall(app / "python")
zipfile.ZipFile(next(parts.glob("deno-*.zip"))).extractall(app / "bin")
with zipfile.ZipFile(next(parts.glob("ffmpeg-*.zip"))) as z:
    for n in z.namelist():
        name = n.rsplit("/", 1)[-1]
        if name.endswith(".dll") or name in ("ffmpeg.exe", "ffprobe.exe", "LICENSE.txt"):
            (app / "bin" / name.replace("LICENSE", "FFmpeg-LICENSE")).write_bytes(z.read(n))
PY
cp ./*.py "$P/"; cp -r web "$P/web"; mkdir -p "$G/resources/app"; cp escritorio/* "$G/resources/app/"
sed 's/$/\r/' windows/LEEME.txt > "$G/LEEME.txt"
V=$(cut -d. -f1,2 "$PIEZAS/python.version")
mkdir -p "$P/python/Lib/site-packages"
uv pip install -q --python-platform x86_64-pc-windows-msvc --python-version "$V" --only-binary :all: --target "$P/python/Lib/site-packages" 'yt-dlp[default]' pip
rm -rf "$P/python/Lib/site-packages/bin"      # lanzadores que nadie usa y que llevan rutas de este ordenador
printf 'python%s.zip\r\n.\r\nLib\\site-packages\r\nimport site\r\n' "${V/./}" > "$P/python/python${V/./}._pth"
T=$(mktemp -d "$(wslpath "$(cmd.exe /c "echo %TEMP%" 2>/dev/null | tr -d "\r")")/gota-build.XXXX")      # rcedit necesita una carpeta de Windows
cp "$B/rcedit-x64.exe" windows/icon.ico "$G/$N.exe" "$T/"
(cd "$T" && ./rcedit-x64.exe "$N.exe" --set-icon icon.ico --set-version-string ProductName "$N" --set-version-string FileDescription "$N" \
  --set-version-string CompanyName "" --set-version-string OriginalFilename "$N.exe" --set-file-version 1.0.0 --set-product-version 1.0.0)
cp "$T/$N.exe" "$G/$N.exe"; rm -r "$T"
du -sh "$G"
[ "$1" = zip ] && .venv/bin/python - "$OUT" dist/Gotele-Sound-System-Windows.zip <<'PY'
import sys, zipfile
from pathlib import Path
root = Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in sorted(root.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts: z.write(f, f.relative_to(root))
PY
ls -la dist
