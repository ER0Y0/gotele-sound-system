#!/bin/bash
# Builds "dist/Gotele Sound System.app" and, with "dmg", dist/Gotele-Sound-System-Mac.dmg. Apple Silicon only. Has to run on a Mac.
# FIRMA: identity to sign with. Without it the app is signed "ad hoc": it works, but macOS asks for permission the first time.
set -e
cd "$(dirname "$0")/.."
V=$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml); PIEZAS=$PWD/data/piezas/mac; FIRMA=${FIRMA:--}; N="Gotele Sound System"; ID=io.github.er0y0.gotele-sound-system
A="$PWD/dist/$N.app"; C="$A/Contents"; P="$C/Resources/programa"; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
dev/piezas.sh mac
rm -rf "$A"; mkdir -p dist
ditto -xk "$PIEZAS"/electron-*-darwin-arm64.zip "$T"; mv "$T/Electron.app" "$A"
mkdir -p "$P/bin" "$C/Resources/app"; rm -f "$C/Resources/default_app.asar"
cp "$T/LICENSE" "$C/Resources/Electron-LICENSE.txt"
find "$C/Resources" -maxdepth 1 -name '*.lproj' ! -name es.lproj ! -name en.lproj -exec rm -r {} +

# --- name, icon and permissions
plist() { /usr/libexec/PlistBuddy -c "Delete :$2" "$1" 2>/dev/null || true; /usr/libexec/PlistBuddy -c "Add :$2 string $3" "$1"; }
mv "$C/MacOS/Electron" "$C/MacOS/$N"
I="$C/Info.plist"
plist "$I" CFBundleExecutable "$N"; plist "$I" CFBundleName "$N"; plist "$I" CFBundleDisplayName "$N"; plist "$I" CFBundleIdentifier "$ID"
plist "$I" CFBundleShortVersionString "$V"; plist "$I" CFBundleVersion "$V"; plist "$I" CFBundleIconFile gotele.icns
plist "$I" LSApplicationCategoryType public.app-category.music
/usr/libexec/PlistBuddy -c "Delete :ElectronAsarIntegrity" "$I" 2>/dev/null || true
for k in NSMicrophoneUsageDescription NSCameraUsageDescription NSBluetoothAlwaysUsageDescription NSBluetoothPeripheralUsageDescription NSAudioCaptureUsageDescription; do
  /usr/libexec/PlistBuddy -c "Delete :$k" "$I" 2>/dev/null || true; done      # Electron asks for them; Gotele does not use them
for k in Desktop Documents Downloads; do plist "$I" "NS${k}FolderUsageDescription" "Para guardar tu música en la carpeta que elijas."; done
plist "$I" NSRemovableVolumesUsageDescription "Para guardar tu música en el disco que elijas."
for h in "" " (GPU)" " (Plugin)" " (Renderer)"; do
  F="$C/Frameworks"; [ -d "$F/Electron Helper$h.app" ] || continue
  mv "$F/Electron Helper$h.app" "$F/$N Helper$h.app"; H="$F/$N Helper$h.app/Contents"
  mv "$H/MacOS/Electron Helper$h" "$H/MacOS/$N Helper$h"
  s=$(echo "$h" | tr -d ' ()'); plist "$H/Info.plist" CFBundleExecutable "$N Helper$h"; plist "$H/Info.plist" CFBundleName "$N Helper$h"
  plist "$H/Info.plist" CFBundleDisplayName "$N Helper$h"; plist "$H/Info.plist" CFBundleIdentifier "$ID.helper${s:+.$s}"
done
S="$T/gotele.iconset"; mkdir "$S"
for s in 16 32 128 256 512; do sips -z $s $s escritorio/icon.png --out "$S/icon_${s}x$s.png" >/dev/null; done
for s in 16 32 128 256; do sips -z $((s*2)) $((s*2)) escritorio/icon.png --out "$S/icon_${s}x$s@2x.png" >/dev/null; done
iconutil -c icns "$S" -o "$C/Resources/gotele.icns"; rm -f "$C/Resources/electron.icns"

# --- the program and its tools
cp ./*.py "$P/"; cp -r web "$P/web"; cp escritorio/* "$C/Resources/app/"
tar -xzf "$PIEZAS"/cpython-*.tar.gz -C "$P"
for z in deno-aarch64-apple-darwin ffmpeg ffprobe; do ditto -xk "$PIEZAS/$z.zip" "$P/bin"; done
chmod 755 "$P/bin/"{deno,ffmpeg,ffprobe}
cp LICENSE "$C/Resources/Gotele-LICENSE.txt"; cp windows/Deno-LICENSE.txt "$P/bin/"
FF=$(grep -oE '_[0-9.]+/ffmpeg.zip' mac/piezas.txt | tr -d _ | cut -d/ -f1); sed "s/{VERSION}/$V/; s/{FFMPEG}/$FF/" mac/LEEME.txt > "$T/LEEME.txt"
PV=$(basename "$(ls -d "$P"/python/lib/python3.*)"); L="$P/python/lib/$PV"
uv export -q --locked --no-dev --group package --no-emit-project -o "$PWD/data/deps-mac.txt"      # the same versions, with their sums, that the tests ran with
uv pip install -q --require-hashes --python-platform aarch64-apple-darwin --python-version "${PV#python}" --only-binary :all: --target "$L/site-packages" -r data/deps-mac.txt
rm -rf "$L/site-packages/bin" "$P/python/share" "$P/python/include" "$P/python/lib/"{tcl*,tk*,itcl*,thread*,pkgconfig,libtcl*,libtk*} "$L/"{idlelib,tkinter,turtledemo,ensurepip} "$L/lib-dynload/"_tkinter*
"$P/python/bin/python3" -m compileall -q --invalidation-mode unchecked-hash -s "$P" "$L" "$P"/*.py || true

# --- signature: from the inside out
xattr -cr "$A"
O=(--force --sign "$FIRMA"); [ "$FIRMA" = - ] || O+=(--options runtime --timestamp --entitlements mac/permisos.plist)
find "$P" -type f \( -perm +111 -o -name '*.so' -o -name '*.dylib' \) -print0 | while IFS= read -r -d '' f; do
  file -b "$f" | grep -q Mach-O && codesign "${O[@]}" "$f" 2>/dev/null; done || true
codesign "${O[@]}" --deep "$A"; codesign --verify --deep --strict "$A" && echo "firma correcta ($FIRMA)"
du -sh "$A"
if [ "$1" = dmg ]; then
  D="$T/dmg"; mkdir "$D"; ditto "$A" "$D/$N.app"; ln -s /Applications "$D/Aplicaciones"; cp "$T/LEEME.txt" "$D/LEEME.txt"
  hdiutil create -quiet -ov -format ULFO -fs HFS+ -volname "$N" -srcfolder "$D" dist/Gotele-Sound-System-Mac.dmg; ls -la dist/*.dmg
fi
