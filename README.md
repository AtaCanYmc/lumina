<h1 align="center">
  <img src="https://raw.githubusercontent.com/AtaCanYmc/lumina/main/assets/images/readme/logo.svg" alt="" width="72" height="72"><br>
  Lumina
</h1>

<p align="center">
  <strong>Free lithophane generator: turn a photo into a 3D-printable STL that shows the picture when lit from behind.</strong><br>
  Browser app, desktop app, command line and Python library. Your photos stay on your computer.
</p>

<p align="center">
  <a href="https://pypi.org/project/lumina-tools/"><img src="https://img.shields.io/pypi/v/lumina-tools.svg" alt="PyPI version"></a>
  <a href="https://pypi.org/project/lumina-tools/"><img src="https://img.shields.io/pypi/pyversions/lumina-tools.svg" alt="Supported Python versions"></a>
  <a href="https://github.com/AtaCanYmc/lumina/actions/workflows/ci.yml"><img src="https://github.com/AtaCanYmc/lumina/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="https://github.com/AtaCanYmc/lumina/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://atacanymc.com.tr/lumina/app/"><strong>Try it in your browser</strong></a> |
  <a href="https://atacanymc.com.tr/lumina/">Website</a> |
  <a href="https://atacanymc.com.tr/lumina/guide/">Guide</a> |
  <a href="https://atacanymc.com.tr/lumina/CLI/">Command line</a> |
  <a href="https://atacanymc.com.tr/lumina/API/">Python API</a> |
  <a href="#install">Download</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/AtaCanYmc/lumina/main/assets/images/readme/banner.jpg" alt="A cat lithophane as pale relief with the lamp off and a warm photograph with the lamp on, beside a glowing cylinder lampshade and a round flower panel" width="800">
</p>

<p align="center"><sub>The same panel with the lamp off and on, a cylinder lampshade and a round panel. Rendered from Lumina models with simulated light.</sub></p>

<details>
<summary>Table of contents</summary>

- [Highlights](#highlights)
- [Install](#install)
- [Quick Start](#quick-start)
- [Examples](#examples)
- [Python Library](#python-library)
- [AI Agents](#ai-agents)
- [Lumina Studio](#lumina-studio)
- [Printing](#printing)
- [How It Works](#how-it-works)
- [Help and Contributing](#help-and-contributing)
- [License](#license)

</details>

## Highlights

- **Ready to slice.** Every model is a closed mesh with a frame, sized in millimeters.
- **More than rectangles.** Circles, hearts, curved panels, cylinder lampshades and Spiral Betty drawings.
- **Parts for a lamp.** A base for an LED tea light and a clip for a nightlight, both with adjustable tolerance.
- **See it lit before you print.** The 3D viewer simulates a lamp behind the mesh, in one HTML file that works offline.
- **Tones that fit your filament.** A printed test tile measures how much light the plastic blocks, and the thickness follows it.
- **Made for gifts.** Add a caption or a hanging loop, or take the outline from a picture.
- **Made to automate.** Convert a folder with one command, or call the Python API.
- **Works with AI agents.** Claude and other MCP clients can inspect a photo, preview it lit and save the STL.

## Install

| You want | Install |
| :--- | :--- |
| To try it without installing | [Browser app](https://atacanymc.com.tr/lumina/app/). The photo stays on your device |
| Desktop app for Mac | [Apple Silicon](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-macos.dmg) or [Intel](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-macos-intel.dmg), macOS 12 or later |
| Desktop app for Windows | [Installer](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-windows-setup.exe), 64-bit Windows 10 or 11, also on ARM with Windows 11 |
| Desktop app for Linux | AppImage for [Intel and AMD](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-linux.AppImage), Ubuntu 22.04 or newer, or for [ARM](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-linux-arm64.AppImage), Ubuntu 24.04 or newer |
| Desktop app, command line and library | `pipx install "lumina-tools[gui]"` |
| The same, with HEIC photos from an iPhone | `pipx install "lumina-tools[gui,heic]"` |
| Command line and library | `pip install lumina-tools` |
| Command line, with Homebrew | `brew install AtaCanYmc/tap/lumina` |

The desktop app downloads need no Python. The Python packages run on macOS, Linux and Windows with Python 3.10 or later.

The apps are not signed yet, so macOS and Windows warn before the first launch. [How to open the app on a Mac](https://atacanymc.com.tr/lumina/guide/troubleshooting/#macos-will-not-open-the-app), [on Windows](https://atacanymc.com.tr/lumina/guide/troubleshooting/#windows-protected-your-pc) or [on Linux](https://atacanymc.com.tr/lumina/guide/troubleshooting/#the-linux-app-does-not-start).

## Quick Start

```bash
lumina flat photo.jpg --preview
```

This writes `photo.stl` and opens it in the 3D viewer, lit from behind. The model fits within 100 x 150 mm and keeps the photo's proportions.

Prefer prompts to flags? Run `lumina interactive`. Prefer a window? Install the `gui` extra and run `lumina gui`.

## Examples

The lithophanes and parts are rendered from models Lumina made, with simulated light. The titles lead to the instructions. [Photo credits](https://atacanymc.com.tr/lumina/credits/).

| [Rectangle](https://atacanymc.com.tr/lumina/guide/shapes/#size) | [Circle](https://atacanymc.com.tr/lumina/guide/shapes/#outline) | [Heart](https://atacanymc.com.tr/lumina/guide/shapes/#outline) |
| :---: | :---: | :---: |
| ![A rectangular panel glowing as a photo of a cat](https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/gallery/rectangle.jpg) | ![A round panel glowing as a photo of a dahlia](https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/gallery/circle.jpg) | ![A heart-shaped panel glowing as a photo of a laughing couple](https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/gallery/heart.jpg) |
| Set the width or the height. The other follows the photo. | `--shape circle` cuts the panel and its frame. | `--shape heart`, with `--crop` to fill the outline. |

| [Curved panel](https://atacanymc.com.tr/lumina/guide/lamps/#curved-panel) | [Cylinder lampshade](https://atacanymc.com.tr/lumina/guide/lamps/#cylinder-lampshade) | [Spiral Betty](https://atacanymc.com.tr/lumina/guide/shapes/#spiral-betty) |
| :---: | :---: | :---: |
| ![A wide curved panel showing snowy peaks above a lake, lit from behind](https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/gallery/curved-panel.jpg) | ![A glowing cylinder with a mountain lake panorama wrapped around it](https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/gallery/cylinder.jpg) | ![Girl with a Pearl Earring drawn as one black spiral line](https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/gallery/spiral-betty.jpg) |
| Stands without a base. `--angle` sets the bend. | `--angle 360` wraps the photo without a gap. | `lumina spiral` draws one line that thickens in the shadows. |

| [Tea-light base](https://atacanymc.com.tr/lumina/guide/lamps/#tea-light-base) | [Nightlight clip](https://atacanymc.com.tr/lumina/guide/lamps/#nightlight-clip) | [Relief side](https://atacanymc.com.tr/lumina/guide/shapes/#which-side-faces-you) |
| :---: | :---: | :---: |
| ![A round base with a recess in the middle and a rim for the lampshade](https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/gallery/tealight-base.jpg) | ![An open ring with a slot for a panel on one side](https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/gallery/nightlight-clip.jpg) | ![An unlit pale panel with an owl visible as raised relief](https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/gallery/relief.jpg) |
| `lumina base` holds an LED tea light in a cylinder. | `lumina mount` holds a panel in front of a nightlight. | `--mirror` makes the picture read correctly from here. |

<details>
<summary>All commands</summary>

| Result | Command |
| :--- | :--- |
| Rectangle | `lumina flat photo.jpg` |
| Circle | `lumina flat photo.jpg --shape circle -w 100 -h 100 --crop` |
| Heart | `lumina flat photo.jpg --shape heart -w 100 -h 100 --crop` |
| Curved panel | `lumina curved photo.jpg -w 100` |
| Cylinder lampshade | `lumina curved photo.jpg --angle 360 --diameter 80 -h 120 --crop` |
| Tea-light base | `lumina base --diameter 80` |
| Nightlight clip | `lumina mount --socket-diameter 30` |
| Your own outline | `lumina flat photo.jpg --outline star.png -w 100` |
| Loop for hanging | `lumina flat photo.jpg --loop 4` |
| Caption | `lumina flat photo.jpg --caption "Ayşe & Çağrı"` |
| Keep the top of a tall photo | `lumina flat photo.jpg -w 100 -h 100 --crop --crop-y 0` |
| 3MF, about a quarter of the size | `lumina flat photo.jpg -o photo.3mf` |
| Color, for multi-color printers | `lumina color photo.jpg` |
| Filament test tile | `lumina test-tile` |
| Spiral Betty drawing (PNG) | `lumina spiral photo.jpg --lines 60` |
| Every photo in a folder | `lumina batch photos/ -o stl/` |

</details>

`-w` is width and `-h` is height, in millimeters. For help, use `--help`. The [command reference](https://atacanymc.com.tr/lumina/CLI/) lists every option.

**Use LED lights only.** A flame or a hot bulb melts PLA. The base and clip have not been test printed yet, so print one and check the fit first. The [lamp guide](https://atacanymc.com.tr/lumina/guide/lamps/) covers measuring and tolerance.

## Python Library

```python
from lumina import flat_lithophane, get_mesh_stats

mesh = flat_lithophane("photo.jpg", shape="heart", width_mm=100, height_mm=100, crop=True)
mesh.save("heart.stl")

print(get_mesh_stats(mesh)["weight_grams"])
```

`flat_lithophane`, `curved_lithophane`, `tealight_base` and `nightlight_mount` return a [numpy-stl](https://pypi.org/project/numpy-stl/) mesh. The [API reference](https://atacanymc.com.tr/lumina/API/) documents every public function.

## AI Agents

**Claude Desktop:** download [Lumina.mcpb](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina.mcpb), open it and choose your photo folders. No Python needed.

**Agents that run commands:** Lumina has [skills](https://github.com/AtaCanYmc/lumina/tree/main/skills) that teach an agent to pick settings, check a lit preview and prepare the print. In Claude Code:

```text
/plugin marketplace add AtaCanYmc/lumina
/plugin install lumina@lumina
```

**Other MCP clients:** there is an [MCP](https://modelcontextprotocol.io) server. Add it with the folder that holds your photos:

```bash
claude mcp add lumina -- uvx --from "lumina-tools[mcp]" lumina mcp ~/Pictures
```

Then ask for "a heart lithophane of beach.jpg, 10 cm wide". The server only reaches the folders you name. [Setup for other clients and privacy](https://atacanymc.com.tr/lumina/guide/ai-agents/), [every tool and parameter](https://atacanymc.com.tr/lumina/MCP/).

## Lumina Studio

The desktop app previews the panel lit from behind while you move the crop and change the brightness, contrast or thickness. It makes color lithophanes, converts whole folders, saves STL and 3MF, and remembers your settings. Other tabs make Spiral Betty drawings and lamp parts.

<p align="center">
  <img src="https://raw.githubusercontent.com/AtaCanYmc/lumina/main/docs/assets/desktop.webp" alt="Lumina Studio with size, photo, thickness and shape controls beside a preview of the lithophane lit from behind" width="800">
</p>

Open your lithophane in the 3D viewer from the app, or any STL with `lumina view model.stl`. You can change the lamp's color temperature, brightness and distance.

## Printing

| Setting | Start with |
| :--- | :--- |
| Orientation | Upright, aligned with the Y axis |
| Infill | 100%, so no infill pattern shows when lit |
| Layer height | 0.12 mm or finer |
| Filament | White or natural PLA |

[Slicer presets](https://github.com/AtaCanYmc/lumina/blob/main/presets/README.md) for Bambu Studio, Anycubic Slicer Next, PrusaSlicer and Cura set the infill and layer height. For an Anycubic Kobra, [`lumina slice`](https://atacanymc.com.tr/lumina/guide/printing/#slice-for-an-anycubic-kobra) applies them, stands the panel upright and slices it. For tones that match the photo, [measure your filament](https://atacanymc.com.tr/lumina/guide/printing/#match-your-filament) with a test tile. The [printing guide](https://atacanymc.com.tr/lumina/guide/printing/) explains each setting.

## How It Works

1. The photo becomes grayscale and is resized to the model's size in millimeters times the resolution.
2. Brightness becomes thickness: white is 0.5 mm and lets light through, black is 3 mm and blocks most of it.
3. Lumina adds the frame, then cuts the outline or bends the panel around a cylinder.
4. A flat or smooth back and side walls close the mesh, so a slicer sees a solid.

File size grows with the square of the resolution. For a 100 x 150 mm panel:

| Resolution | Triangles | STL size |
| ---: | ---: | ---: |
| 2 px/mm | 124,012 | 6 MB |
| 3 px/mm | 276,012 | 14 MB |
| 5 px/mm (default) | 760,012 | 38 MB |

## Help and Contributing

- **Something wrong?** Check [Troubleshooting](https://atacanymc.com.tr/lumina/guide/troubleshooting/), then [open an issue](https://github.com/AtaCanYmc/lumina/issues/new/choose).
- **Have a question or a print to show?** Post it in [Discussions](https://github.com/AtaCanYmc/lumina/discussions).
- **Want to contribute?** Start with the [contributing guide](https://github.com/AtaCanYmc/lumina/blob/main/docs/CONTRIBUTING.md). The [roadmap](https://github.com/AtaCanYmc/lumina/blob/main/ROADMAP.md) shows what is planned, and the [changelog](https://github.com/AtaCanYmc/lumina/blob/main/CHANGELOG.md) what has shipped.
- **Found a vulnerability?** Report it privately, as the [security policy](https://github.com/AtaCanYmc/lumina/blob/main/SECURITY.md) describes.

To work on the code:

```bash
git clone https://github.com/AtaCanYmc/lumina.git
cd lumina
python -m venv .venv
source .venv/bin/activate
make dev
make test
```

## License

[MIT](https://github.com/AtaCanYmc/lumina/blob/main/LICENSE)
