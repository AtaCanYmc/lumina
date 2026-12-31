---
title: Make a lithophane from a photo
description: Install Lumina on macOS, Windows or Linux and turn your first photo into a 3D-printable lithophane STL with the app, one command or Python.
---

# Get Started

Lumina turns a photo into a lithophane: a thin relief that shows the picture when light shines through it. You get an STL file to slice and print.

## Install

| You want | Install |
| :--- | :--- |
| To try it first | Nothing. Open the [browser app](https://atacanymc.com.tr/lumina/app/) |
| The desktop app on a Mac | Download for [Apple Silicon](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-macos.dmg) or [Intel](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-macos-intel.dmg) |
| The desktop app on Windows | Download the [installer](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-windows-setup.exe) |
| The desktop app on Linux | Download the AppImage for [Intel and AMD](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-linux.AppImage) or [ARM](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-linux-arm64.AppImage) and [make it executable](troubleshooting.md#the-linux-app-does-not-start) |
| The app and the command line | `pipx install "lumina-tools[gui]"` |
| The command line and the Python library | `pip install lumina-tools` |
| HEIC photos from an iPhone as well | Add the `heic` extra: `pip install "lumina-tools[heic]"` or `"lumina-tools[gui,heic]"` |
| The command line, with Homebrew | `brew install AtaCanYmc/tap/lumina` |

The Python packages need Python 3.10 or later and run on macOS, Linux and Windows. The desktop app downloads need no Python. They run on macOS 12 or later, 64-bit Windows 10 and 11, and 64-bit Linux from the time of Ubuntu 22.04 or newer. On ARM computers, Windows 11 runs the normal installer, and Linux has to be from the time of Ubuntu 24.04 or newer. If your system blocks the app, see [macOS](troubleshooting.md#macos-will-not-open-the-app) or [Windows](troubleshooting.md#windows-protected-your-pc).

## Make Your First Lithophane

On the command line:

```bash
lumina flat photo.jpg --preview
```

This writes `photo.stl` next to the photo and opens it in the 3D viewer, lit from behind. The result fits within 100 x 150 mm and keeps the photo's proportions.

In the [browser app](browser.md), choose a photo, press **Make the model**, then **Download STL**.

In the [desktop app](desktop-app.md), drop a photo on the window, press **Generate Lithophane**, then **Save STL or 3MF**.

In Python:

```python
from lumina import flat_lithophane

flat_lithophane("photo.jpg").save("photo.stl")
```

## Pick a Good Photo

Lumina reads JPG, PNG, WebP, BMP and TIFF files, with 8 or 16 bits per channel. HEIC works in the downloaded desktop app and with the `heic` extra.

- **Strong contrast** works best. An ordinary lithophane only shows brightness, not color.
- **A clear subject** reads better than fine detail. At the default resolution, one pixel is 0.2 mm.
- **A flat, grey photo** gains from `--normalize`, which stretches it to the full brightness range, or `--enhance`, which raises local contrast.

## Next Steps

- Choose a [size and shape](shapes.md).
- Build a [lamp](lamps.md) from a curved panel or cylinder.
- Make a [color lithophane](color.md) on a multi-color printer.
- Set up your slicer with the [print settings](printing.md).
- Let an [AI agent](ai-agents.md) do it for you.
