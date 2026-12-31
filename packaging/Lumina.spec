# -*- mode: python ; coding: utf-8 -*-
# Desktop app for macOS, Windows and Linux. The scripts in macos/, windows/ and
# linux/ turn the result into a download.
import os
import sys
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

# Base path relative to spec file
SPEC_DIR = os.path.abspath(SPECPATH)
PROJECT_ROOT = os.path.dirname(SPEC_DIR)

# Dynamically extract version from package
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))
from lumina import __version__ as APP_VERSION

# Set by build_dmg.sh users who have a Developer ID certificate. Unsigned without it.
SIGN_IDENTITY = os.environ.get("MACOS_SIGN_IDENTITY") or None

datas = [
    (os.path.join(PROJECT_ROOT, "src", "lumina", "templates"), os.path.join("lumina", "templates")),
    (os.path.join(PROJECT_ROOT, "src", "lumina", "gui", "icon.png"), os.path.join("lumina", "gui")),
]

hiddenimports = [
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtWidgets",
    "cv2",
    "pi_heif",
    "numpy",
    "stl",
    "stl.mesh",
] + collect_submodules("lumina")

a = Analysis(
    [os.path.join(PROJECT_ROOT, "src", "lumina", "gui", "main.py")],
    pathex=[os.path.join(PROJECT_ROOT, "src")],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "scipy"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Lumina",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=sys.platform == "darwin",
    icon=os.path.join(PROJECT_ROOT, "assets", "icons", "lumina.ico") if sys.platform == "win32" else None,
    target_arch=None,  # Native arch (arm64 on Apple Silicon, x86_64 on Intel)
    codesign_identity=SIGN_IDENTITY,
    entitlements_file=os.path.join(SPEC_DIR, "macos", "entitlements.plist") if SIGN_IDENTITY else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="Lumina",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Lumina.app",
        icon=os.path.join(PROJECT_ROOT, "assets", "icons", "lumina.icns"),
        bundle_identifier="com.atacan.lumina",
        info_plist={
            "CFBundleName": "Lumina",
            "CFBundleDisplayName": "Lumina Studio",
            "CFBundleIdentifier": "com.atacan.lumina",
            "CFBundleVersion": APP_VERSION,
            "CFBundleShortVersionString": APP_VERSION,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "12.0",
            "NSRequiresAquaSystemAppearance": False,
            "CFBundlePackageType": "APPL",
            "CFBundleDocumentTypes": [
                {
                    "CFBundleTypeName": "Image Files",
                    "CFBundleTypeRole": "Viewer",
                    "LSItemContentTypes": [
                        "public.jpeg",
                        "public.png",
                        "public.image"
                    ]
                }
            ]
        },
    )
