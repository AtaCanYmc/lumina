---
title: MCP server reference
description: Every tool and parameter of the Lumina MCP server, with limits, results and errors. For AI agents and developers who connect their own MCP client.
---

# MCP Server Reference

`lumina mcp` serves Lumina's functions to AI agents over the [Model Context Protocol](https://modelcontextprotocol.io). To add it to Claude Desktop or connect another app, start with the [AI agents guide](guide/ai-agents.md). This page lists every tool and parameter.

| Tool | Purpose | Writes |
| :--- | :--- | :--- |
| [`inspect_photo`](#inspect_photo) | Measure a photo and suggest settings | Nothing |
| [`preview_lithophane`](#preview_lithophane) | Show the lithophane lit from behind | Nothing |
| [`create_lithophane`](#create_lithophane) | Turn a photo into a printable model | `.stl` or `.3mf` |
| [`preview_color_lithophane`](#preview_color_lithophane) | Show a color lithophane lit from behind | Nothing |
| [`create_color_lithophane`](#create_color_lithophane) | Turn a photo into a model for a multi-color printer | `.3mf` |
| [`create_spiral_betty`](#create_spiral_betty) | Draw a photo as one spiral line | `.png` |
| [`create_tealight_base`](#create_tealight_base) | Make a base for a cylinder lampshade | `.stl` or `.3mf` |
| [`create_nightlight_clip`](#create_nightlight_clip) | Make a clip that holds a panel in front of a nightlight | `.stl` or `.3mf` |
| [`create_viewer_page`](#create_viewer_page) | Show a model in 3D in the browser | `.html` |

## Run the Server

```bash
pip install "lumina-tools[mcp]"
lumina mcp ~/Pictures ~/Prints
```

An MCP client normally starts this command itself. The server uses standard input and output, and opens no network port.

## Rules for Every Tool

- **Folders:** a path must be inside a folder named on the command line, or inside the current folder if you named none. Links that lead outside are refused.
- **Paths:** absolute, or relative to the first folder. Missing output folders are created.
- **Photos:** JPG, PNG, WebP, BMP and TIFF. HEIC needs the `heic` extra.
- **Units:** sizes are in millimeters and include the frame.
- **Existing files:** kept, unless `overwrite` is `true`.
- **Errors:** a failed call returns `isError` with a message that says what to change.

## Tools

### `inspect_photo`

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `photo_path` | string | required | Path to the photo |

Returns `width_px`, `height_px`, `darkest`, `brightest` and `average_brightness` (0 to 255), `default_width_mm` and `default_height_mm` (the size you get without setting one), and `advice`, a list of suggestions.

### `preview_lithophane`

Returns a PNG image and saves nothing. The light is simulated, and curved shapes are shown unrolled.

It takes the parameters of [`create_lithophane`](#create_lithophane), except `output_path`, `frame_height_mm`, `resolution`, `allow_large_file` and `overwrite`.

### `create_lithophane`

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `photo_path` | string | required | Path to the photo |
| `output_path` | string | required | Where to save the model, as `.stl` or `.3mf` |
| `shape` | string | `rect` | `rect`, `circle`, `heart`, `curved` or `cylinder` |
| `width_mm` | number | from the photo | Outer width. On curved shapes, measured along the inner wall |
| `height_mm` | number | from the photo | Outer height |
| `crop` | boolean | `false` | With both sizes set, crop the photo instead of stretching it |
| `crop_x` | number | `0.5` | With `crop`, the part of a wide photo to keep, `0` (left) to `1` (right) |
| `crop_y` | number | `0.5` | With `crop`, the part of a tall photo to keep, `0` (top) to `1` (bottom) |
| `diameter_mm` | number | none | Inner diameter, for `curved` and `cylinder`. Replaces `width_mm` |
| `angle` | number | `120` | Arc in degrees for `curved`, 10 to 360 |
| `normalize` | boolean | `false` | Stretch a flat, grey photo over the full thickness range |
| `enhance` | boolean | `false` | Raise the local contrast |
| `brightness` | number | `0` | `-100` to `100` |
| `contrast` | number | `0` | `-100` to `100` |
| `absorption_per_mm` | number | none | How strongly the filament dims light, [measured with a test tile](guide/printing.md#match-your-filament) |
| `caption` | string | none | One line of text below the photo, for `rect`, `curved` and `cylinder` |
| `caption_height_mm` | number | `8` | Height of the caption |
| `outline_path` | string | none | Picture to use as the shape: black on a white or transparent background, in one piece. Leave `shape` at `rect`. Without both sizes, the model keeps the proportions of the outline |
| `loop_mm` | number | `0` | Adds a loop on top of a flat shape, with a hole of this diameter. It comes on top of `height_mm` |
| `mirror` | boolean | `false` | Mirror the image |
| `min_thickness_mm` | number | `0.5` | Thickness of white areas |
| `max_thickness_mm` | number | `3.0` | Thickness of black areas |
| `frame_width_mm` | number | `1.0` | Frame width. `0` for no frame |
| `frame_height_mm` | number | `2.0` | How far the frame rises above the image |
| `resolution` | integer | `5` | Pixels per mm, 1 to 20 |
| `allow_large_file` | boolean | `false` | Allow an STL above 250 MB |
| `overwrite` | boolean | `false` | Replace an existing file |

Without `width_mm` and `height_mm`, the model fits within 100 x 150 mm. With one of them, the other follows the photo.

Returns a [model report](#model-report).

### `preview_color_lithophane`

Returns a PNG image and saves nothing. The colors are simulated and have not been compared with a print yet.

It takes the parameters of [`create_color_lithophane`](#create_color_lithophane), except `output_path`, `resolution`, `allow_large_file` and `overwrite`.

### `create_color_lithophane`

Makes a flat rectangle of white, yellow, magenta and cyan parts, for a printer that changes filament by itself. The [color guide](guide/color.md) explains how to print it.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `photo_path` | string | required | Path to the photo |
| `output_path` | string | required | Where to save the model, as `.3mf` |
| `width_mm` | number | from the photo | Outer width |
| `height_mm` | number | from the photo | Outer height |
| `crop` | boolean | `false` | With both sizes set, crop the photo instead of stretching it |
| `crop_x` | number | `0.5` | With `crop`, the part of a wide photo to keep, `0` (left) to `1` (right) |
| `crop_y` | number | `0.5` | With `crop`, the part of a tall photo to keep, `0` (top) to `1` (bottom) |
| `brightness` | number | `0` | `-100` to `100` |
| `contrast` | number | `0` | `-100` to `100` |
| `mirror` | boolean | `false` | Mirror the image |
| `absorption_per_mm` | number | `1.2` | How strongly the white filament dims light, [measured with a test tile](guide/printing.md#match-your-filament) |
| `color_absorption` | list of 3 numbers | an estimate | Cyan, magenta and yellow filament, [measured with a test chart](guide/color.md#match-your-filaments) |
| `color_layers` | integer | `5` | Most layers of each color, 1 to 20 |
| `layer_height_mm` | number | `0.12` | Layer height you print with. The first layer must be 0.2 mm |
| `min_thickness_mm` | number | `0.4` | Smallest thickness of the white relief |
| `max_thickness_mm` | number | `2.4` | Largest thickness of the white relief |
| `frame_width_mm` | number | `2.0` | Frame width. `0` for no frame |
| `resolution` | integer | `5` | Pixels per mm of the relief, 1 to 20 |
| `allow_large_file` | boolean | `false` | Allow a model above 250 MB as STL |
| `overwrite` | boolean | `false` | Replace an existing file |

Returns a [model report](#model-report) that also has `filaments`, in the order of the slots, `first_layer_mm` and `layer_height_mm`.

### `create_spiral_betty`

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `photo_path` | string | required | Path to the photo |
| `output_path` | string | required | Where to save the `.png` file |
| `radius_mm` | number | `100` | Radius, up to 500 |
| `lines` | integer | `60` | Turns of the spiral, 1 to 300 |
| `resolution` | integer | `5` | Pixels per mm, 1 to 20 |
| `overwrite` | boolean | `false` | Replace an existing file |

Returns `path`.

### `create_tealight_base`

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `output_path` | string | required | Where to save the model, as `.stl` or `.3mf` |
| `shade_diameter_mm` | number | required | The `diameter_mm` of the cylinder |
| `light_diameter_mm` | number | `38` | Diameter of the LED tea light |
| `tolerance_mm` | number | `0.3` | Gap on each side. Raise it if parts fit tightly |
| `overwrite` | boolean | `false` | Replace an existing file |

Returns a [model report](#model-report). Use LED lights only: a flame melts PLA.

### `create_nightlight_clip`

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `output_path` | string | required | Where to save the model, as `.stl` or `.3mf` |
| `socket_diameter_mm` | number | required | Measured diameter of the lamp holder |
| `panel_thickness_mm` | number | `5.0` | Panel thickness at the bottom, frame included |
| `width_mm` | number | `40` | Width of the slot |
| `tolerance_mm` | number | `0.3` | Gap on each side. Raise it if parts fit tightly |
| `overwrite` | boolean | `false` | Replace an existing file |

Returns a [model report](#model-report). Use LED nightlights only.

### `create_viewer_page`

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `stl_path` | string | required | Path to an STL file |
| `output_path` | string | required | Where to save the `.html` file |
| `overwrite` | boolean | `false` | Replace an existing file |

Returns `path`. The page contains the model and works offline.

## Model Report

| Field | Description |
| :--- | :--- |
| `path` | Absolute path of the saved file |
| `width_mm`, `height_mm`, `depth_mm` | Measured size of the model |
| `triangles` | Number of triangles |
| `file_size_mb` | File size in MB |
| `pla_weight_grams` | Weight when printed solid in PLA |

## Call It from Python

The `mcp` package also has a client. This example starts the server, creates a model and prints its report:

```python
import asyncio

from mcp import Client, StdioServerParameters, stdio_client


async def main():
    server = StdioServerParameters(command="lumina", args=["mcp", "photos"])
    async with Client(stdio_client(server)) as client:
        result = await client.call_tool(
            "create_lithophane",
            {"photo_path": "photo.jpg", "output_path": "photo.stl", "width_mm": 80},
        )
        print(result.structured_content)


asyncio.run(main())
```
