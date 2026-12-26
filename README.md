<p align="center">
  <img src="assets/images/readme/logo.svg" alt="Lumina logo" width="96" height="96">
</p>

<h1 align="center">Lumina</h1>

<p align="center">
  <strong>Turn a photo into a 3D-printable lithophane: a thin relief that shows the picture when lit from behind.</strong>
</p>

<p align="center">
  <a href="https://pypi.org/project/lumina-tools/"><img src="https://img.shields.io/pypi/v/lumina-tools.svg" alt="PyPI version"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10+-blue.svg" alt="Python 3.10 or later"></a>
  <a href="https://github.com/AtaCanYmc/lumina/actions/workflows/ci.yml"><img src="https://github.com/AtaCanYmc/lumina/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://atacanymc.com.tr/lumina/">Website</a> |
  <a href="#installation">Install</a> |
  <a href="docs/CLI.md">CLI reference</a> |
  <a href="docs/API.md">Python API</a> |
  <a href="ROADMAP.md">Roadmap</a>
</p>

<p align="center">
  <img src="assets/images/readme/banner.jpg" alt="One lithophane shown twice: pale relief with the lamp off, a warm photograph with the lamp on" width="800">
</p>

<p align="center"><sub>One Lumina mesh, lamp off and lamp on. Simulated from the generated geometry.</sub></p>

## Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [What It Makes](#what-it-makes)
- [Python API](#python-api)
- [Lumina Studio](#lumina-studio)
- [3D Viewer](#3d-viewer)
- [Printing](#printing)
- [How It Works](#how-it-works)
- [Technical FAQ](#technical-faq)
- [Development](#development)
- [Documentation](#documentation)
- [License](#license)

## Installation

| Method | Command | Includes |
| :--- | :--- | :--- |
| Mac app | [Download the DMG](https://github.com/AtaCanYmc/lumina/releases/latest/download/Lumina-macos.dmg) | Desktop app. Apple Silicon, macOS 12 or later |
| pipx | `pipx install "lumina-tools[gui]"` | Desktop app, CLI and library |
| pip | `pip install lumina-tools` | CLI and library |
| Homebrew | `brew install AtaCanYmc/tap/lumina` | CLI |

The Python packages need Python 3.10 or later and run on macOS, Linux and Windows.

The Mac app is not signed with an Apple Developer certificate, so macOS blocks the first launch. Try to open it once, then choose **Open Anyway** under System Settings, Privacy & Security.

## Quick Start

```bash
lumina flat photo.jpg --preview
```

This writes `photo.stl`, at most 100 x 150 mm, and opens it in the 3D viewer. Prefer prompts to flags? Run `lumina interactive`.

Set `--width` or `--height` and the other follows the photo's proportions. With both set, the photo is stretched to fit. Add `--crop` to trim it around the center instead.

## What It Makes

<p align="center">
  <img src="assets/images/readme/shapes.jpg" alt="Lit lithophanes: a circle, a heart, and one made from a Spiral Betty drawing" width="800">
</p>

| Output | Command | File |
| :--- | :--- | :--- |
| Rectangle | `lumina flat photo.jpg` | `.stl` |
| Circle | `lumina flat photo.jpg --shape circle -w 100 -h 100 --crop` | `.stl` |
| Heart | `lumina flat photo.jpg --shape heart -w 100 -h 100 --crop` | `.stl` |
| Spiral Betty drawing | `lumina spiral photo.jpg --lines 45` | `.png` |
| 3D viewer page | `lumina view photo.stl -o viewer.html` | `.html` |

A Spiral Betty drawing is one continuous spiral that thickens in the shadows. Feed its PNG back into `lumina flat` to print it as a lithophane.

In `lumina flat`, `-h` means height. Use `--help` for help. The [CLI reference](docs/CLI.md) lists every option.

## Python API

```python
from lumina import flat_lithophane, get_mesh_stats

mesh = flat_lithophane(
    "photo.jpg",
    shape="heart",
    width_mm=100,
    height_mm=100,
    crop=True,
    max_thickness=3.0,
    min_thickness=0.5,
)
mesh.save("heart.stl")
print(get_mesh_stats(mesh)["weight_grams"])
```

Chain a spiral drawing into a lithophane:

```python
import cv2
from lumina import flat_lithophane, generate_spiral_betty_png

spiral = generate_spiral_betty_png("portrait.jpg", radius_mm=50, lines=45)
cv2.imwrite("spiral.png", spiral)

mesh = flat_lithophane("spiral.png", shape="circle", width_mm=100, height_mm=100)
mesh.save("spiral.stl")
```

See the [API reference](docs/API.md) for all five public functions.

## Lumina Studio

The desktop app has drag-and-drop import, a live shape preview, mesh statistics and a second tab for Spiral Betty drawings. Open the Mac app, or run `lumina gui` after installing the `gui` extra.

<p align="center">
  <img src="docs/assets/desktop.webp" alt="Lumina Studio with size, thickness, frame and shape controls beside a photo preview" width="800">
</p>

## 3D Viewer

`lumina view model.stl` opens any STL in the browser and simulates a lamp behind it. You can change the light's color temperature, intensity and distance, or switch to solid and wireframe views.

The mesh is embedded in the HTML file and is not uploaded. The page loads Three.js from a CDN, so viewing it requires an internet connection.

<p align="center">
  <img src="docs/assets/viewport.webp" alt="A backlit lithophane in the viewer with light and camera controls" width="800">
</p>

## Printing

| Setting | Start with |
| :--- | :--- |
| Orientation | Vertical, aligned with the Y axis |
| Infill | 100%, so no infill pattern shows when lit |
| Layer height | 0.12 mm or finer |
| Filament | White or natural PLA |

The picture reads the right way round from the flat side. The relief side is mirrored, so mirror the model in your slicer if you want the relief facing the viewer.

## How It Works

```mermaid
flowchart LR
    A["Photo"] --> B["Grayscale, optional contrast"]
    B --> C["Resize to mm x px/mm"]
    C --> D["Dark = thick, bright = thin"]
    D --> E["Add frame, cut shape"]
    E --> F["Closed STL mesh"]
    B --> G["Spiral Betty drawing (PNG)"]
    G -.-> A
```

Brightness maps linearly to thickness, from `min_thickness` for white to `max_thickness` for black. Each grid cell gets front and back faces, and walls close the mesh along the outline.

## Technical FAQ

### Which resolution should I use?

Resolution is in pixels per millimeter, and mesh size grows with its square. These are results for a 100 x 150 mm rectangle:

| Resolution | Triangles | STL size |
| ---: | ---: | ---: |
| 2 px/mm | 244,012 | 12 MB |
| 3 px/mm | 546,012 | 27 MB |
| 5 px/mm (default) | 1,510,012 | 76 MB |

Lower the resolution if your slicer struggles with the file.

### Why is the model thicker than `--max-thick`?

`--frame-height` is added on top of the thickest part of the image. With the defaults, the frame reaches about 5 mm: 3 mm of image plus 2 mm of frame. Set `--frame-height 0` for a frame level with the thickest part, or `--frame-thick 0` for no frame.

### When should I use `--normalize` or `--enhance`?

`--normalize` stretches a flat photo to the full brightness range. `--enhance` raises local contrast with CLAHE. If you set both, normalization runs first.

### Are my photos uploaded?

No. Images are read and meshed on your computer.

## Development

```bash
git clone https://github.com/AtaCanYmc/lumina.git
cd lumina
python -m venv .venv
source .venv/bin/activate
make dev
make test
make lint
```

Read the [contributing guide](docs/CONTRIBUTING.md) before opening a pull request.

## Documentation

- [CLI reference](docs/CLI.md): commands, options and examples.
- [Python API](docs/API.md): signatures, return values and errors.
- [Contributing](docs/CONTRIBUTING.md): setup, commit format and pull request checklist.
- [Roadmap](ROADMAP.md): what has shipped and what is planned.
- [Security policy](SECURITY.md): how to report a vulnerability.
- [Changelog](CHANGELOG.md): changes in each release.

## License

[MIT](LICENSE)
