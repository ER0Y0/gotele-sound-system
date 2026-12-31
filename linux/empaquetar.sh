#!/bin/bash
# Builds dist/gotele-sound-system_VERSION_amd64.deb for Ubuntu 22.04+ and Debian 12+.
set -e
cd "$(dirname "$(readlink -f "$0")")/.."
V=$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml); PIEZAS=$PWD/data/piezas/linux; N=gotele-sound-system
dev/piezas.sh linux
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; R="$T/deb"; O="$R/opt/$N"; P="$O/resources/programa"
mkdir -p "$O" "$P/bin" "$R/DEBIAN" "$R/usr/bin" "$R/usr/share/applications" "$R/usr/share/icons/hicolor/512x512/apps" "$R/usr/share/doc/$N" dist
python3 - "$PIEZAS" "$O" "$P/bin" <<'PY'
import sys, zipfile, tarfile
from pathlib import Path
parts, out, tools = map(Path, sys.argv[1:])
def unzip(z, to):
    with zipfile.ZipFile(z) as f:
        for i in f.infolist():
            p = Path(f.extract(i, to)); mode = i.external_attr >> 16
            if mode and p.is_file() and not mode & 0o170000 == 0o120000: p.chmod(mode & 0o755 | 0o644)
unzip(next(parts.glob("electron-*-linux-x64.zip")), out); unzip(next(parts.glob("deno-*-linux-gnu.zip")), tools)
for f in (out / "locales").iterdir():
    if f.name not in ("es.pak", "en-US.pak"): f.unlink()
(out / "resources/default_app.asar").unlink(missing_ok=True)
(out / "electron").rename(out / "gotele-sound-system"); (out / "LICENSE").rename(out / "Electron-LICENSE.txt")
with tarfile.open(next(parts.glob("cpython-*.tar.gz"))) as t: t.extractall(out / "resources/programa", filter="data")
with tarfile.open(next(parts.glob("ffmpeg-*.tar.xz"))) as t:
    for m in t:
        name = m.name.rsplit("/", 1)[-1]
        if m.isfile() and name in ("ffmpeg", "ffprobe", "LICENSE.txt"):
            to = tools / name.replace("LICENSE", "FFmpeg-LICENSE"); to.write_bytes(t.extractfile(m).read()); to.chmod(0o644 if name.endswith(".txt") else 0o755)
(tools / "deno").chmod(0o755)
PY
cp ./*.py "$P/"; cp -r web "$P/web"; mkdir "$O/resources/app"; cp escritorio/* "$O/resources/app/"
PV=$(ls "$P/python/lib" | grep -E '^python3\.[0-9]+$'); S="$P/python/lib/$PV/site-packages"
uv export -q --locked --no-dev --group package --no-emit-project -o "$PWD/data/deps-linux.txt"      # the same versions, with their sums, that the tests ran with
uv pip install -q --require-hashes --python-platform x86_64-unknown-linux-gnu --python-version "${PV#python}" --only-binary :all: --target "$S" -r data/deps-linux.txt
rm -rf "$S/bin" "$P/python/share" "$P/python/include" "$P/python/lib/"{tcl*,tk*,itcl*,thread*,pkgconfig} "$P/python/lib/$PV/"{idlelib,tkinter,turtledemo,ensurepip}
"$P/python/bin/python3" -m compileall -q --invalidation-mode unchecked-hash -s "$R" "$P/python/lib/$PV" "$P"/*.py || true
cat > "$R/usr/bin/$N" <<'S'
#!/bin/sh
# swiftshader: the liquid also works without a graphics card (only our own page is ever shown)
# Under Wayland a window can neither know nor choose where it is, and Gotele is moved by dragging it: use XWayland
exec /opt/gotele-sound-system/gotele-sound-system --ozone-platform=x11 --enable-unsafe-swiftshader "$@"
S
cat > "$R/usr/share/applications/$N.desktop" <<S
[Desktop Entry]
Type=Application
Name=Gotele Sound System
Comment=Descarga y reproduce tu música
Comment[en]=Download and play your music
Exec=$N
Icon=$N
Terminal=false
Categories=AudioVideo;Audio;Player;
Keywords=música;music;youtube;mp3;
StartupWMClass=gotele-sound-system
S
cp escritorio/icon.png "$R/usr/share/icons/hicolor/512x512/apps/$N.png"
{ echo "Gotele Sound System: https://github.com/ER0Y0/gotele-sound-system"; echo; cat LICENSE; echo; sed -n '/^PROGRAMAS INCLUIDOS/,$p' windows/LEEME.txt | sed "s/{FFMPEG}/$(basename "$PIEZAS"/ffmpeg-*.tar.xz | grep -oE 'N-[0-9]+-g[0-9a-f]+')/"; echo; echo DENO; cat windows/Deno-LICENSE.txt; } > "$R/usr/share/doc/$N/copyright"
chmod -R u=rwX,go=rX "$R"; chmod 755 "$R/usr/bin/$N" "$O/$N"; chmod 4755 "$O/chrome-sandbox"
cat > "$R/DEBIAN/control" <<S
Package: $N
Version: $V
Architecture: amd64
Maintainer: Eric <375683848+ER0Y0@users.noreply.github.com>
Installed-Size: $(du -sk "$R" | cut -f1)
Section: sound
Priority: optional
Homepage: https://github.com/ER0Y0/gotele-sound-system
Depends: libc6 (>= 2.34), libgtk-3-0t64 | libgtk-3-0, libnss3, libasound2t64 | libasound2, libgbm1, libdrm2, libxss1, libxtst6, libnotify4, libsecret-1-0, libatspi2.0-0t64 | libatspi2.0-0, libuuid1, xdg-utils, xdg-user-dirs, zenity | kdialog
Recommends: libgl1-mesa-dri
Description: Reproductor de cromo líquido que descarga tu música
 Descarga canciones, vídeos y playlists de YouTube y YouTube Music, los guarda
 en tu carpeta de música y los reproduce. Para uso personal, con música que
 tengas derecho a descargar.
S
dpkg-deb --root-owner-group -Zxz --build "$R" "dist/${N}_${V}_amd64.deb"; ls -la dist/*.deb
