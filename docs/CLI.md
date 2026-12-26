# CLI Reference

[README](../README.md) | [Website](https://atacanymc.com.tr/lumina/) | [Python API](API.md)

| Command | Purpose |
| :--- | :--- |
| [`lumina flat`](#lumina-flat) | Turn an image into a lithophane STL |
| [`lumina spiral`](#lumina-spiral) | Draw an image as a Spiral Betty PNG |
| [`lumina view`](#lumina-view) | Inspect an STL with a simulated backlight |
| [`lumina interactive`](#interactive-wizard) | Answer prompts instead of passing flags |
| [`lumina gui`](#lumina-gui) | Open the desktop app |

## Table of Contents

- [Invocation](#invocation)
- [Interactive Wizard](#interactive-wizard)
- [Commands](#commands)
  - [`lumina flat`](#lumina-flat)
  - [`lumina spiral`](#lumina-spiral)
  - [`lumina view`](#lumina-view)
  - [`lumina gui`](#lumina-gui)
  - [`lumina interactive`](#interactive-wizard)
- [Examples](#examples)

## Invocation

After installing `lumina-tools`, execute via the console script:

```bash
lumina --help
```

Running `lumina` without subcommands in an interactive terminal prints the brand banner and available commands.

Alternatively, run the module directly through Python:

```bash
python -m lumina.cli --help
```

---

## Interactive Wizard

For guided configuration without memorizing CLI flags, run the interactive wizard:

```bash
lumina interactive
# or via shorthand alias:
lumina wizard
```

The wizard prompts step-by-step for:
1. Target generation mode (Flat Lithophane STL vs. Spiral Betty PNG).
2. Input source image file.
3. Dimensional parameters, resolution, shape, and frame settings.
4. Output file path (a default is suggested).
5. Final confirmation prompt before processing.

---

## Commands

### `lumina flat`

Generates a flat or shaped lithophane STL mesh from a source image.

```bash
lumina flat [OPTIONS] INPUT_PATH
```

`-h` sets the height. Use `--help` for help. Set one dimension and the other follows the photo's proportions. Set neither and the result fits within 100 x 150 mm. Set both and the photo is stretched to fit, or cropped with `--crop`.

#### Options for `flat`

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output` | `-o` | `[input].stl` | Path for the destination STL file. |
| `--width` | `-w` | From photo | Target width in millimeters. |
| `--height` | `-h` | From photo | Target height in millimeters. |
| `--crop / --no-crop` | | `False` | With both dimensions set, crop the photo around its center instead of stretching it. |
| `--max-thick` | | `3.0` | Maximum thickness in mm for darkest pixels. |
| `--min-thick` | | `0.5` | Minimum thickness in mm for lightest pixels. |
| `--frame-thick` | | `1.0` | Border frame width in millimeters. |
| `--frame-height` | | `2.0` | Height added to the frame above the thickest image point. Set to `0` to keep it level with that point. |
| `--resolution` | `-r` | `5` | Grid resolution in pixels per millimeter. |
| `--shape` | | `rect` | Boundary geometry: `rect`, `circle`, `heart`. |
| `--enhance / --no-enhance` | | `False` | Apply contrast enhancement before meshing. |
| `--normalize / --no-normalize` | | `False` | Normalize grayscale levels across dynamic range before processing. |
| `--preview` | `-p` | `False` | Launch 3D WebGL viewport in browser upon completion. |

---

### `lumina view`

Launches an interactive 3D WebGL viewport with real-time physical backlight simulation for an STL model.

```bash
lumina view [OPTIONS] STL_PATH
```

#### Options for `view`

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output` | `-o` | `None` | Save the generated standalone HTML viewer file. |
| `--no-browser` | | `False` | Generate the HTML without opening the default web browser. |

The page loads Three.js from a CDN, so viewing it requires an internet connection.

---

### `lumina spiral`

Generates a Spiral Betty raster pattern from a source image.

```bash
lumina spiral [OPTIONS] INPUT_PATH
```

#### Options for `spiral`

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output` | `-o` | `[input]_spiral.png` | Destination PNG image file path. |
| `--radius` | `-r` | `100.0` | Radius of the spiral boundary in millimeters. |
| `--resolution` | | `5` | Grid resolution in pixels per millimeter. |
| `--lines` | | `30` | Number of concentric spiral rotations. |
| `--angle-step` | | `0.05` | Angular increment in radians per step. |

---

### `lumina gui`

Opens Lumina Studio, the desktop app. It needs PySide6:

```bash
pip install "lumina-tools[gui]"
```

The Homebrew package does not include it.

```bash
lumina gui
# or shorthand alias:
lumina app
```

Features:
- Native drag-and-drop file ingestion zone with live thumbnail preview.
- Dual-mode tabs: 3D Lithophane STL generator and Spiral Betty continuous line studio.
- Live 2D boundary shape masking (`rect`, `circle`, `heart`).
- One-click chaining: Pipe generated Spiral Betty raster into a 3D circular lithophane STL.
- Integrated button to launch the WebGL 3D physical backlight simulation.

---

## Examples

### 1. Basic Rectangular Lithophane

```bash
lumina flat landscape.jpg
```

### 2. Circular Lithophane with Reinforced Frame

```bash
lumina flat portrait.jpg --shape circle --width 120.0 --height 120.0 --crop --frame-thick 3.0 --frame-height 4.0
```

### 3. Heart-Shaped Lithophane with Contrast Enhancement

```bash
lumina flat photo.jpg --shape heart --width 100 --height 100 --crop --enhance --max-thick 3.2 --min-thick 0.6
```

### 4. Standard Spiral Betty Art

```bash
lumina spiral portrait.jpg --radius 80.0 --lines 35
```

### 5. High-Resolution Spiral for Laser Engraving

```bash
lumina spiral sketch.jpg --radius 150.0 --lines 60 --resolution 10 --angle-step 0.02
```
