---
title: Command line reference
description: Every lumina command and option for flat, curved and batch lithophanes, tea-light bases, nightlight clips, Spiral Betty drawings and the 3D viewer.
---

# CLI Reference

| Command | Purpose |
| :--- | :--- |
| [`lumina flat`](#lumina-flat) | Turn an image into a lithophane |
| [`lumina curved`](#lumina-curved) | Turn an image into a curved panel or cylinder lampshade |
| [`lumina color`](#lumina-color) | Turn an image into a color lithophane for multi-color printers |
| [`lumina batch`](#lumina-batch) | Turn a folder of photos into flat lithophanes |
| [`lumina preview`](#lumina-preview) | Save a picture of the lit result without making an STL |
| [`lumina base`](#lumina-base) | Make a tea-light base for a cylinder |
| [`lumina mount`](#lumina-mount) | Make a clip that holds a panel in front of a nightlight |
| [`lumina test-tile`](#lumina-test-tile) | Make a test strip to measure a filament with |
| [`lumina read-tile`](#lumina-read-tile) | Measure a filament from a photo of the strip |
| [`lumina color-tile`](#lumina-color-tile) | Make a test chart to measure colored filaments with |
| [`lumina read-color-tile`](#lumina-read-color-tile) | Measure colored filaments from a photo of the chart |
| [`lumina spiral`](#lumina-spiral) | Draw an image as a Spiral Betty PNG |
| [`lumina slice`](#lumina-slice) | Prepare a model for an Anycubic Kobra printer |
| [`lumina view`](#lumina-view) | Inspect an STL with a simulated backlight |
| [`lumina interactive`](#interactive-wizard) | Answer prompts instead of passing flags |
| [`lumina mcp`](#lumina-mcp) | Let AI agents use Lumina |
| [`lumina gui`](#lumina-gui) | Open the desktop app |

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

The wizard covers `flat` and `spiral`. Use the commands below for curved shapes, batches and accessories.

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
| `--output` | `-o` | `[input].stl` | Path of the model. End it in `.3mf` for a 3MF file, which states its unit and is about a quarter of the size. |
| `--width` | `-w` | From photo | Target width in millimeters. |
| `--height` | `-h` | From photo | Target height in millimeters. |
| `--crop / --no-crop` | | `False` | With both dimensions set, crop the photo instead of stretching it. |
| `--crop-x` | | `0.5` | With `--crop`, the part of a wide photo to keep, from `0` (left) to `1` (right). |
| `--crop-y` | | `0.5` | With `--crop`, the part of a tall photo to keep, from `0` (top) to `1` (bottom). |
| `--mirror / --no-mirror` | | `False` | Mirror the image, so it reads correctly from the relief side instead of the flat side. |
| `--max-thick` | | `3.0` | Maximum thickness in mm for darkest pixels. |
| `--min-thick` | | `0.5` | Minimum thickness in mm for lightest pixels. |
| `--frame-thick` | | `1.0` | Border frame width in millimeters. |
| `--frame-height` | | `2.0` | Height added to the frame above the thickest image point. Set to `0` to keep it level with that point. |
| `--resolution` | `-r` | `5` | Grid resolution in pixels per millimeter. |
| `--shape` | | `rect` | Boundary geometry: `rect`, `circle`, `heart`. |
| `--outline` | | none | Picture to use as the shape, black on a white or transparent background. Use it instead of `--shape`. The photo is cropped to fill it. |
| `--loop` | | `0` | Add a loop on top with a hole of this diameter in mm. It comes on top of `--height`. |
| `--caption` | | none | One line of text below the photo. Not for circles, hearts and outlines. |
| `--caption-height` | | `8` | Height of the caption in mm. |
| `--enhance / --no-enhance` | | `False` | Apply contrast enhancement before meshing. |
| `--normalize / --no-normalize` | | `False` | Normalize grayscale levels across dynamic range before processing. |
| `--brightness` | | `0` | Make the photo brighter or darker, from `-100` to `100`. |
| `--contrast` | | `0` | Raise or lower the contrast, from `-100` to `100`. |
| `--absorption` | | none | How strongly the filament dims light per mm. Bends the thickness so the lit tones match the photo. Measure it with [`lumina read-tile`](#lumina-read-tile). |
| `--preview` | `-p` | `False` | Launch 3D WebGL viewport in browser upon completion. |
| `--yes` | `-y` | `False` | Make files above 250 MB without asking. |

`INPUT_PATH` can be a JPG, PNG, WebP, BMP or TIFF file. HEIC needs `pip install "lumina-tools[heic]"`.

If the STL would be larger than 250 MB, the command shows the expected size and memory use, then asks before it continues. In a script, where nobody can answer, it prints the warning and carries on.

---

### `lumina curved`

Generates a curved panel that stands on its own, or a closed cylinder. The relief is on the outside, and the STL stands upright.

```bash
lumina curved [OPTIONS] INPUT_PATH
```

It takes every option of [`lumina flat`](#lumina-flat) except `--shape`, `--outline` and `--loop`, with the same size rules. `--mirror` makes the image read correctly from the inside.

#### Options for `curved`

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--width` | `-w` | From photo | Width in millimeters, measured along the smooth inner wall. |
| `--diameter` | `-d` | `None` | Inner diameter in millimeters. Use it instead of `--width`. |
| `--angle` | `-a` | `120` | Arc in degrees, from 10 to 360. `360` makes a closed cylinder with a rim at the top and bottom. |

`--min-thick` must be more than 0. A full cylinder from a portrait photo gets tall: at 80 mm diameter, a 2:3 photo is 379 mm high. Set `--height` with `--crop` to limit it.

---

### `lumina batch`

Turns every photo in a folder into a flat lithophane with shared settings. It picks up JPG, PNG, WebP, BMP, TIFF and HEIC files. Subfolders are skipped.

```bash
lumina batch [OPTIONS] INPUT_DIR
```

It takes every option of [`lumina flat`](#lumina-flat) except `--preview`. `--output` is a folder and defaults to the input folder. `--format 3mf` saves 3MF files instead of STL. Existing files with the same name are replaced.

A photo that fails does not stop the others, but the command then exits with an error. If two photos differ only in their extension, the new names keep it, as in `photo.jpg.stl`.

---

### `lumina preview`

Saves a picture of the lithophane with a simulated lamp behind it. It makes no STL, so it is a quick way to check the crop and the contrast.

```bash
lumina preview [OPTIONS] INPUT_PATH
```

It takes every option of [`lumina flat`](#lumina-flat) except `--preview` and `--yes`, plus `--angle` and `--diameter` from [`lumina curved`](#lumina-curved). `--resolution` and `--frame-height` make no difference to the picture. Curved shapes are shown unrolled. `--output` defaults to `[input]_preview.png`.

---

### `lumina mcp`

Runs an MCP server, so AI agents can use Lumina on this computer. The agent's app starts this command itself. See [AI agents](guide/ai-agents.md) for the setup and the [MCP reference](MCP.md) for its tools.

```bash
lumina mcp [FOLDER]...
```

The agent can only read and write inside the given folders, or the current folder if you name none. The whole disk is refused. It needs `pip install "lumina-tools[mcp]"`.

---

### `lumina base`

Generates a base that holds an LED tea light. The cylinder slides over a raised plug and rests on the lip around it.

```bash
lumina base --diameter 80
```

#### Options for `base`

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--diameter` | `-d` | *required* | Inner diameter of the cylinder in millimeters. Use the value you gave `lumina curved`. |
| `--light-diameter` | | `38.0` | Diameter of the tea light in millimeters. |
| `--tolerance` | `-t` | `0.3` | Gap on each side in millimeters. Raise it if the parts fit too tightly. |
| `--output` | `-o` | `tealight_base.stl` | Path of the model, `.stl` or `.3mf`. |

Use LED lights only. A flame melts PLA.

---

### `lumina mount`

Generates a clip that snaps around a nightlight's round lamp holder and holds a flat panel in front of it.

```bash
lumina mount --socket-diameter 30
```

#### Options for `mount`

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--socket-diameter` | `-d` | *required* | Outer diameter of the lamp holder in millimeters. Nightlights differ, so measure yours. |
| `--panel-thickness` | | `5.0` | Thickness of the panel at its bottom edge in millimeters, frame included. |
| `--width` | `-w` | `40.0` | Width of the slot in millimeters. |
| `--tolerance` | `-t` | `0.3` | Gap on each side in millimeters. Raise it if the parts fit too tightly. |
| `--output` | `-o` | `nightlight_mount.stl` | Path of the model, `.stl` or `.3mf`. |

The default panel thickness matches a panel made with default settings: 3 mm of image plus 2 mm of frame. Use LED lights only. A hot bulb melts PLA.

---

### `lumina test-tile`

Generates a strip with eight steps, from 0.5 to 4 mm thick, to measure a filament with. Print it upright, with the filament and settings you use for lithophanes.

```bash
lumina test-tile
```

`--output`, or `-o`, defaults to `test_tile.stl`.

---

### `lumina read-tile`

Measures how strongly a filament dims light, from a photo of the printed test tile. It prints the value for `--absorption`.

```bash
lumina read-tile tile.jpg
```

Light the tile evenly from behind and crop the photo to its edges. The [printing guide](guide/printing.md#match-your-filament) describes each step.

---

### `lumina color`

Turns an image into a flat color lithophane of white, cyan, magenta and yellow parts, for printers that change filament by themselves. The [color guide](guide/color.md) explains how to print it.

```bash
lumina color [OPTIONS] INPUT_PATH
```

`--width`, `--height`, `--crop`, `--crop-x`, `--crop-y`, `--mirror`, `--resolution`, `--brightness` and `--contrast` work as in [`lumina flat`](#lumina-flat). The other options are:

| Option | Short | Default | Description |
| :--- | :---: | :--- | :--- |
| `--output` | `-o` | `<input>_color.3mf` | Path of the model. It has to be a `.3mf` file, because STL has no colors. |
| `--max-thick` | | `2.4` | Largest thickness of the white relief in millimeters. The color layers, 2.24 mm by default, come on top of that. |
| `--min-thick` | | `0.4` | Smallest thickness of the white relief in millimeters. |
| `--frame-thick` | | `2.0` | Width of the white frame in millimeters. |
| `--absorption` | | `1.2` | How strongly the white filament dims light per mm. Measure it with [`lumina read-tile`](#lumina-read-tile). |
| `--color-absorption` | | `4.0 4.0 4.0` | How much more cyan, magenta and yellow filament dim light than white, per mm and in that order. Measure it with [`lumina read-color-tile`](#lumina-read-color-tile). |
| `--color-layers` | | `5` | Most layers of each color, from 1 to 20. |
| `--layer-height` | | `0.12` | Layer height you print with, in millimeters. The first layer must be 0.2 mm. |
| `--picture` | | none | Also saves a PNG of the simulated result, lit from behind. |
| `--yes` | `-y` | off | Make very large models without asking. |

---

### `lumina color-tile`

Generates a chart with 0 to 5 layers of cyan, magenta and yellow, to measure the filaments with. Print it lying flat.

```bash
lumina color-tile
```

`--output`, or `-o`, defaults to `color_tile.3mf`. `--color-layers` and `--layer-height` work as in [`lumina color`](#lumina-color).

---

### `lumina read-color-tile`

Measures the three colored filaments from a photo of the printed chart. It prints the values for `--color-absorption`.

```bash
lumina read-color-tile chart.jpg
```

Crop the photo to the edges of the chart, with cyan at the top and the clear fields on the left. Pass the same `--color-layers` and `--layer-height` that the chart was made with.

---

### `lumina slice`

Slices a model with the [lithophane settings](guide/printing.md#slice-for-an-anycubic-kobra) and saves a project for Anycubic Slicer Next. It needs the slicer on the same computer, and sends nothing to the printer.

```bash
lumina slice [OPTIONS] MODEL_PATH
```

`MODEL_PATH` is an STL or a 3MF file made by Lumina. Color lithophanes need four filaments, so open those in the slicer yourself.

#### Options for `slice`

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--printer` | | Required | `kobra-2`, `kobra-2-max`, `kobra-2-neo`, `kobra-2-plus`, `kobra-2-pro`, `kobra-3`, `kobra-3-max`, `kobra-3-v2`, `kobra-4`, `kobra-s1`, `kobra-s1-max` or `kobra-x`, with a 0.4 mm nozzle. |
| `--filament` | | `Anycubic PLA` | Name of a filament in the slicer's profiles for the printer. |
| `--upright` / `--as-exported` | | Upright for flat panels with a straight bottom edge | Stand the model on its bottom edge, or leave it as it is. |
| `--slicer` | | Found by itself on macOS | Path of Anycubic Slicer Next. |
| `--output` | `-o` | `<model>_<printer>.3mf` | The sliced project. |

---

### `lumina view`

Launches an interactive 3D WebGL viewport with real-time physical backlight simulation for an STL model.

```bash
lumina view [OPTIONS] STL_PATH
```

It reads STL files only, not 3MF.

#### Options for `view`

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output` | `-o` | `None` | Save the generated standalone HTML viewer file. |
| `--no-browser` | | `False` | Generate the HTML without opening the default web browser. |

The page includes the mesh and Three.js, so it opens without an internet connection.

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
- A preview of the lit result that follows every setting. Drag it to move the crop.
- Brightness, contrast and filament settings.
- Tabs for lithophanes, Spiral Betty drawings and printable parts.
- Conversion of a whole folder of photos.
- STL and 3MF export.
- The last settings are remembered.
- Curved panels and cylinders, with the inside diameter shown for a matching base.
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

### 4. Cylinder Lampshade with a Matching Base

```bash
lumina curved panorama.jpg --angle 360 --diameter 80 --height 120 --crop
lumina base --diameter 80
```

### 5. Folder of Photos at 80 mm Width

```bash
lumina batch photos/ --output stl/ --width 80
```

### 6. Standard Spiral Betty Art

```bash
lumina spiral portrait.jpg --radius 80.0 --lines 35
```

### 7. High-Resolution Spiral for Laser Engraving

```bash
lumina spiral sketch.jpg --radius 150.0 --lines 60 --resolution 10 --angle-step 0.02
```
