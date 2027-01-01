#!/usr/bin/env bash
# Builds dist/Lumina-linux.AppImage, or dist/Lumina-linux-arm64.AppImage on an ARM
# computer. Needs PyInstaller. Build on the oldest system you want to support,
# because the app needs its glibc or newer.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
PYTHON="${PYTHON:-python3}"

ARCH="$(uname -m)"
case "${ARCH}" in
    x86_64)
        OUTPUT="dist/Lumina-linux.AppImage"
        TOOL_SHA="ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0"
        RUNTIME_SHA="2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d"
        ;;
    aarch64)
        OUTPUT="dist/Lumina-linux-arm64.AppImage"
        TOOL_SHA="f0837e7448a0c1e4e650a93bb3e85802546e60654ef287576f46c71c126a9158"
        RUNTIME_SHA="00cbdfcf917cc6c0ff6d3347d59e0ca1f7f45a6df1a428a0d6d8a78664d87444"
        ;;
    *)
        echo "No AppImage tools for ${ARCH}." >&2
        exit 1
        ;;
esac
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-${ARCH}.AppImage"
RUNTIME_URL="https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-${ARCH}"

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

ARCH="${ARCH}" build/appimagetool --appimage-extract-and-run \
    --runtime-file build/appimage-runtime "${APPDIR}" "${OUTPUT}"
ls -lh "${OUTPUT}"
