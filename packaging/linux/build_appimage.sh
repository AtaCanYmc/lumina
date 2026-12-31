#!/usr/bin/env bash
# Builds dist/Lumina-linux.AppImage for x86_64. Needs PyInstaller. Build on the
# oldest system you want to support, because the app needs its glibc or newer.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
PYTHON="${PYTHON:-python3}"

TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage"
TOOL_SHA="ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0"
RUNTIME_URL="https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64"
RUNTIME_SHA="2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d"

"${PYTHON}" -m PyInstaller --noconfirm --clean packaging/Lumina.spec

APPDIR="build/Lumina.AppDir"
rm -rf "${APPDIR}"
mkdir -p "${APPDIR}/usr/lib"
cp -R dist/Lumina "${APPDIR}/usr/lib/lumina"
cp packaging/linux/lumina.desktop "${APPDIR}/"
cp src/lumina/gui/icon.png "${APPDIR}/lumina.png"
ln -s usr/lib/lumina/Lumina "${APPDIR}/AppRun"

fetch() {
    curl -fsSL -o "$2" "$1"
    echo "$3  $2" | sha256sum --check --quiet
}
fetch "${TOOL_URL}" build/appimagetool "${TOOL_SHA}"
fetch "${RUNTIME_URL}" build/appimage-runtime "${RUNTIME_SHA}"
chmod +x build/appimagetool

ARCH=x86_64 build/appimagetool --appimage-extract-and-run \
    --runtime-file build/appimage-runtime "${APPDIR}" dist/Lumina-linux.AppImage
ls -lh dist/Lumina-linux.AppImage
