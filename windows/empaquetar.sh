#!/bin/bash
# Builds data/build/out/Gotele Sound System (ready to run) and, with "zip", dist/Gotele-Sound-System-Windows.zip.
set -e
cd "$(dirname "$(readlink -f "$0")")/.."
N="Gotele Sound System"; B=data/build; PIEZAS=$PWD/data/piezas/windows; VER=$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml); OUT="$PWD/$B/out"; G="$OUT/$N"; P="$G/resources/programa"
dev/piezas.sh windows
rm -rf "$PWD/data/build/out"; mkdir -p "$G" dist
.venv/bin/python - "$PIEZAS" "$G" <<'PY'
import sys, zipfile
from pathlib import Path
parts, out = map(Path, sys.argv[1:])
zipfile.ZipFile(next(parts.glob("electron-*-win32-x64.zip"))).extractall(out)
for f in (out / "locales").iterdir():
    if f.name not in ("es.pak", "en-US.pak"): f.unlink()
(out / "resources/default_app.asar").unlink(missing_ok=True)
(out / "electron.exe").rename(out / "Gotele Sound System.exe")
(out / "LICENSE").rename(out / "Electron-LICENSE.txt")
app = out / "resources/programa"; (app / "bin").mkdir(parents=True)
zipfile.ZipFile(next(parts.glob("python-*.zip"))).extractall(app / "python")
zipfile.ZipFile(next(parts.glob("deno-*.zip"))).extractall(app / "bin")
with zipfile.ZipFile(next(parts.glob("ffmpeg-*.zip"))) as z:
    for n in z.namelist():
        name = n.rsplit("/", 1)[-1]
        if name.endswith(".dll") or name in ("ffmpeg.exe", "ffprobe.exe", "LICENSE.txt"):
            (app / "bin" / name.replace("LICENSE", "FFmpeg-LICENSE")).write_bytes(z.read(n))
PY
cp ./*.py "$P/"; cp -r web "$P/web"; mkdir -p "$G/resources/app"; cp escritorio/* "$G/resources/app/"
FF=$(basename "$PIEZAS"/ffmpeg-*.zip | grep -oE "N-[0-9]+-g[0-9a-f]+")
sed "s/{VERSION}/$VER/; s/{FFMPEG}/$FF/; s/\$/\r/" windows/LEEME.txt > "$G/LEEME.txt"
sed 's/$/\r/' LICENSE > "$G/Gotele-LICENSE.txt"; sed 's/$/\r/' windows/Deno-LICENSE.txt > "$P/bin/Deno-LICENSE.txt"
V=$(basename "$PIEZAS"/python-*.zip | grep -oE "3\.[0-9]+")
mkdir -p "$P/python/Lib/site-packages"
uv export -q --locked --no-dev --group package --no-emit-project -o "$PWD/data/deps-windows.txt"      # the same versions, with their sums, that the tests ran with
uv pip install -q --require-hashes --python-platform x86_64-pc-windows-msvc --python-version "$V" --only-binary :all: --target "$P/python/Lib/site-packages" -r data/deps-windows.txt
rm -rf "$P/python/Lib/site-packages/bin"      # lanzadores que nadie usa y que llevan rutas de este ordenador
printf 'python%s.zip\r\n.\r\nLib\\site-packages\r\nimport site\r\n' "${V/./}" > "$P/python/python${V/./}._pth"
T=$(mktemp -d "$(wslpath "$(cmd.exe /c "echo %TEMP%" 2>/dev/null | tr -d "\r")")/gota-build.XXXX")      # rcedit necesita una carpeta de Windows
cp "$PIEZAS/rcedit-x64.exe" windows/icon.ico "$G/$N.exe" "$T/"
(cd "$T" && ./rcedit-x64.exe "$N.exe" --set-icon icon.ico --set-version-string ProductName "$N" --set-version-string FileDescription "$N" \
  --set-version-string CompanyName "" --set-version-string OriginalFilename "$N.exe" --set-file-version "$VER" --set-product-version "$VER")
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
