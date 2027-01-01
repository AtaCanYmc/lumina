---
title: Python lithophane library
description: Generate lithophane STL meshes and Spiral Betty images in Python with lumina-tools. Functions, parameters, defaults and examples.
---

# Python API Reference

Everything below is importable from `lumina`. Install it with `pip install lumina-tools`.

| Function | Purpose |
| :--- | :--- |
| [`flat_lithophane`](#luminaflat_lithophane) | Turn an image into an STL mesh |
| [`curved_lithophane`](#luminacurved_lithophane) | Turn an image into a curved panel or cylinder |
| [`color_lithophane`](#luminacolor_lithophane) | Turn an image into the parts of a color lithophane |
| [`save_color_3mf`](#luminasave_color_3mf) | Save those parts in one 3MF file |
| [`color_test_tile`](#luminacolor_test_tile) | Make a test chart for colored filaments |
| [`measure_color_absorption`](#luminameasure_color_absorption) | Measure colored filaments from a photo of the chart |
| [`tealight_base`](#luminatealight_base) | Make a base for a cylinder and an LED tea light |
| [`nightlight_mount`](#luminanightlight_mount) | Make a clip that holds a panel in front of a nightlight |
| [`save_mesh`](#luminasave_mesh) | Save a mesh as STL or 3MF |
| [`slice_model`](#luminaslice_model) | Slice a model for an Anycubic Kobra printer |
| [`filament_test_tile`](#luminafilament_test_tile) | Make a test strip to measure a filament with |
| [`measure_absorption`](#luminameasure_absorption) | Measure a filament from a photo of the strip |
| [`generate_spiral_betty_png`](#luminagenerate_spiral_betty_png) | Draw an image as one spiral line |
| [`open_viewer`](#luminaopen_viewer) | Write a 3D viewer page and open it |
| [`generate_viewer_html`](#luminagenerate_viewer_html) | Build the viewer page as a string |
| [`get_mesh_stats`](#luminaget_mesh_stats) | Measure a mesh and estimate its weight |

---

## `lumina.flat_lithophane`

Generates a flat or shaped 3D-printable lithophane STL mesh from an input image.

### Function Signature

```python
from stl import mesh
from lumina import flat_lithophane

def flat_lithophane(
    image_path: str | np.ndarray,
    width_mm: float | None = None,
    height_mm: float | None = None,
    max_thickness: float = 3.0,
    min_thickness: float = 0.5,
    frame_thick_mm: float = 1.0,
    frame_height_mm: float = 2.0,
    resolution: int = 5,
    enhance: bool = False,
    normalize: bool = False,
    shape: str = "rect",
    crop: bool = False,
    mirror: bool = False,
    crop_x: float = 0.5,
    crop_y: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    absorption_per_mm: float | None = None,
    caption: str | None = None,
    caption_height_mm: float = 8.0,
    outline_path: str | None = None,
    loop_mm: float = 0.0,
) -> mesh.Mesh:
```

### Parameters

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `image_path` | `str \| np.ndarray` | *required* | Path to the photo: JPG, PNG, WebP, BMP or TIFF, or HEIC with the `heic` extra. Transparent pixels blend into white. Also takes a grayscale image that was already read, `uint8` or float from 0 to 1. |
| `width_mm` | `float \| None` | `None` | Target width in millimeters, frame included. |
| `height_mm` | `float \| None` | `None` | Target height in millimeters, frame included. |
| `max_thickness` | `float` | `3.0` | Maximum thickness in millimeters, mapped to black pixels. |
| `min_thickness` | `float` | `0.5` | Minimum thickness in millimeters, mapped to white pixels. |
| `frame_thick_mm` | `float` | `1.0` | Width of the boundary frame border in millimeters. |
| `frame_height_mm`| `float` | `2.0` | Height added to the frame above the thickest image point, in millimeters. If `0`, the frame is level with that point. |
| `resolution` | `int` | `5` | Grid resolution in pixels per millimeter. |
| `enhance` | `bool` | `False` | Apply contrast enhancement before meshing. |
| `normalize` | `bool` | `False` | Normalize grayscale dynamic range before processing. |
| `shape` | `str` | `"rect"` | Boundary geometry: `"rect"`, `"circle"`, `"heart"`. |
| `crop` | `bool` | `False` | With both dimensions set, crop the photo instead of stretching it. |
| `mirror` | `bool` | `False` | Mirror the image, so it reads correctly from the relief side instead of the flat side. |
| `crop_x` | `float` | `0.5` | With `crop`, the part of a wide photo to keep, from `0` (left) to `1` (right). |
| `crop_y` | `float` | `0.5` | With `crop`, the part of a tall photo to keep, from `0` (top) to `1` (bottom). |
| `brightness` | `float` | `0.0` | From `-100` to `100`. |
| `contrast` | `float` | `0.0` | From `-100` to `100`. |
| `absorption_per_mm` | `float \| None` | `None` | How strongly the filament dims light. Bends the thickness so the lit tones match the photo. Measure it with [`measure_absorption`](#luminameasure_absorption). |
| `caption` | `str \| None` | `None` | One line of text below the photo, for `shape="rect"`. Needs OpenCV 5 or later. |
| `caption_height_mm` | `float` | `8.0` | Height of the caption. Part of `height_mm`. |
| `outline_path` | `str \| None` | `None` | Picture to use instead of `shape`: black on a white or transparent background, in one piece. Without both sizes, the mesh keeps the proportions of the outline and the photo is cropped to fill it. |
| `loop_mm` | `float` | `0.0` | Adds a loop on top with a hole of this diameter. It comes on top of `height_mm`. |

The size depends on which dimensions you pass:

| Passed | Result |
| :--- | :--- |
| One | The other follows the photo's proportions |
| Neither | The largest size within 100 x 150 mm that keeps the proportions |
| Both | The photo is stretched to fit, or cropped with `crop=True` |

### Returns

- `stl.mesh.Mesh`: A `numpy-stl` mesh. Call `.save(path)` to write a binary STL, or [`save_mesh`](#luminasave_mesh) for STL and 3MF.

The mesh measures the requested size, frame included, for every `shape`. A loop is added to the height.

The image reads correctly from the flat side of the mesh. With `mirror=True` it reads correctly from the relief side.

### Errors

- `FileNotFoundError`: `image_path` does not exist.
- `ValueError`: the image cannot be decoded, a dimension or `resolution` is not positive, `min_thickness` is negative or not below `max_thickness`, the frame does not fit, `shape` is unknown, the outline is empty or in several parts, a caption is used on another shape than a rectangle, or `normalize=True` is used on an image with no contrast.

### Example

```python
from lumina import flat_lithophane

# Generate a heart-shaped lithophane
mesh_obj = flat_lithophane(
    image_path="portrait.jpg",
    shape="heart",
    width_mm=120.0,
    height_mm=120.0,
    crop=True,
    max_thickness=3.0,
    min_thickness=0.5,
    enhance=True,
)

# Save binary STL file
mesh_obj.save("portrait_heart.stl")
```

---

## `lumina.curved_lithophane`

Generates a curved panel that stands on its own, or a closed cylinder lampshade. The relief is on the outside and the image reads correctly from there.

```python
def curved_lithophane(
    image_path: str,
    width_mm: float | None = None,
    height_mm: float | None = None,
    angle: float = 120.0,
    diameter_mm: float | None = None,
    max_thickness: float = 3.0,
    min_thickness: float = 0.5,
    frame_thick_mm: float = 1.0,
    frame_height_mm: float = 2.0,
    resolution: int = 5,
    enhance: bool = False,
    normalize: bool = False,
    crop: bool = False,
    mirror: bool = False,
    crop_x: float = 0.5,
    crop_y: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    absorption_per_mm: float | None = None,
    caption: str | None = None,
    caption_height_mm: float = 8.0,
) -> mesh.Mesh:
```

Parameters not listed here work as in [`flat_lithophane`](#luminaflat_lithophane), including the size rules.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `width_mm` | `float \| None` | `None` | Width along the smooth inner wall in millimeters, frame included. |
| `diameter_mm` | `float \| None` | `None` | Inner diameter in millimeters. Use it instead of `width_mm`. |
| `angle` | `float` | `120.0` | Arc in degrees, from 10 to 360. At 360 the first and last columns share an edge, so the seam has no gap, and only the top and bottom have a frame. |
| `mirror` | `bool` | `False` | Mirror the image, so it reads correctly from the inside. |

The mesh stands on `z = 0` with the cylinder axis at `x = y = 0`. The middle of the photo faces `-y`. In [`get_mesh_stats`](#luminaget_mesh_stats), `depth_mm` is therefore the height.

`ValueError` is raised for the same reasons as in `flat_lithophane`, and if `angle` is out of range, `min_thickness` is 0, `frame_height_mm` is negative, or both `width_mm` and `diameter_mm` are set.

```python
from lumina import curved_lithophane, tealight_base

shade = curved_lithophane(
    "panorama.jpg", angle=360, diameter_mm=80, height_mm=120, crop=True
)
shade.save("shade.stl")
tealight_base(80).save("base.stl")
```

---

## `lumina.tealight_base`

Builds a base that holds an LED tea light inside a cylinder. The cylinder slides over a raised plug and rests on the lip around it.

```python
def tealight_base(
    shade_diameter_mm: float,
    light_diameter_mm: float = 38.0,
    tolerance_mm: float = 0.3,
    lip_mm: float = 6.0,
) -> mesh.Mesh:
```

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `shade_diameter_mm` | `float` | *required* | Inner diameter of the cylinder. |
| `light_diameter_mm` | `float` | `38.0` | Diameter of the tea light. |
| `tolerance_mm` | `float` | `0.3` | Gap on each side of the shade and the light. |
| `lip_mm` | `float` | `6.0` | How far the base reaches past the inside of the shade. |

`ValueError` is raised if a size is not positive or the light does not fit inside the shade.

---

## `lumina.nightlight_mount`

Builds a clip that snaps around a nightlight's round lamp holder and holds a flat panel in a slot in front of it.

```python
def nightlight_mount(
    socket_diameter_mm: float,
    panel_thickness_mm: float = 5.0,
    width_mm: float = 40.0,
    tolerance_mm: float = 0.3,
) -> mesh.Mesh:
```

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `socket_diameter_mm` | `float` | *required* | Outer diameter of the lamp holder. Nightlights differ, so measure yours. |
| `panel_thickness_mm` | `float` | `5.0` | Panel thickness at its bottom edge, frame included. |
| `width_mm` | `float` | `40.0` | Width of the slot. |
| `tolerance_mm` | `float` | `0.3` | Gap on each side of the lamp holder and the panel. |

`ValueError` is raised if a size is not positive or `width_mm` is too small for the lamp holder.

---

## `lumina.save_mesh`

```python
def save_mesh(mesh_obj: mesh.Mesh, path: str) -> None:
```

Saves a mesh as 3MF if `path` ends in `.3mf`, and as STL otherwise. Missing folders are created. A 3MF file states its unit, so it opens at the right size, and is about a quarter of the size of the STL.

---

## `lumina.color_lithophane`

```python
def color_lithophane(
    image_path: str,
    width_mm: float | None = None,
    height_mm: float | None = None,
    max_thickness: float = 2.4,
    min_thickness: float = 0.4,
    frame_thick_mm: float = 2.0,
    frame_height_mm: float = 0.0,
    resolution: int = 5,
    crop: bool = False,
    mirror: bool = False,
    crop_x: float = 0.5,
    crop_y: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    absorption_per_mm: float = 1.2,
    color_absorption: float | tuple[float, float, float] = 4.0,
    color_layers: int = 5,
    layer_mm: float = 0.12,
) -> dict[str, mesh.Mesh]:
```

Returns closed meshes named `white`, `yellow`, `magenta`, `cyan` and `relief`, which is white too. A color that the photo does not need is left out. The parts fit together, so save them with `save_color_3mf`. The [color guide](guide/color.md) explains how to print them.

`max_thickness` and `min_thickness` are for the white relief. Below it is a 0.2 mm base, `color_layers` layers of `layer_mm` for each color, and one white layer between the colors. `color_absorption` says how much more the colored filaments dim light than white. It is one number, or one each for cyan, magenta and yellow. Its default is an estimate. The other arguments work as in [`flat_lithophane`](#luminaflat_lithophane).

```python
from lumina import color_lithophane, save_color_3mf

parts = color_lithophane("photo.jpg", width_mm=80)
save_color_3mf(parts, "photo_color.3mf")
```

---

## `lumina.save_color_3mf`

```python
def save_color_3mf(parts: dict[str, mesh.Mesh], path: str) -> None:
```

Saves the parts as one object with named, colored parts. The filament slots are 1 white, 2 yellow, 3 magenta and 4 cyan. Raises `ValueError` if `path` does not end in `.3mf`.

---

## `lumina.color_test_tile`

```python
def color_test_tile(color_layers: int = 5, layer_mm: float = 0.12) -> dict[str, mesh.Mesh]:
```

Returns the parts of a chart with 0 to `color_layers` layers of each color. Save it with `save_color_3mf` and print it lying flat.

---

## `lumina.measure_color_absorption`

```python
def measure_color_absorption(
    photo_path: str, color_layers: int = 5, layer_mm: float = 0.12
) -> tuple[float, float, float]:
```

Measures how much more cyan, magenta and yellow dim light than white, in that order, from a photo of the lit chart. Crop it to the edges of the chart, with cyan at the top and the clear fields on the left. Raises `ValueError` if the fields are too bright or too dark, or do not get darker evenly.

---

## `lumina.slice_model`

```python
def slice_model(
    model_path: str,
    printer: str,
    output_path: str,
    filament: str = "Anycubic PLA",
    upright: bool | None = None,
    slicer_path: str | None = None,
) -> dict:
```

Slices an STL, or a 3MF made by Lumina, with Anycubic Slicer Next and saves the project as `.3mf`. Nothing is sent to a printer. `printer` is one of the names that [`lumina slice`](CLI.md#lumina-slice) accepts. `upright=None` stands flat panels with a straight bottom edge upright and leaves other models as they are.

Returns a dictionary with `printer`, `filament`, `upright`, `size_mm`, `print_time`, `filament_grams` and `layers`. The last three are the slicer's estimates.

Raises `FileNotFoundError` if the slicer or the model is missing, `ValueError` if the model does not fit the printer or a value is wrong, and `RuntimeError` if the slicer fails.

```python
from lumina import slice_model

result = slice_model("photo.stl", "kobra-s1", "photo_sliced.3mf")
print(result["print_time"], result["filament_grams"])
```

---

## `lumina.filament_test_tile`

```python
def filament_test_tile() -> mesh.Mesh:
```

Returns a strip with eight steps, from 0.5 to 4 mm thick. It stands upright, ready to print.

---

## `lumina.measure_absorption`

```python
def measure_absorption(photo_path: str) -> float:
```

Measures how strongly a filament dims light, from a photo of the printed test tile. The tile has to be lit evenly from behind, and the photo cropped to its edges. Raises `ValueError` if too many steps are white or black, or if they do not get darker evenly.

```python
from lumina import flat_lithophane, measure_absorption, save_mesh

absorption = measure_absorption("tile.jpg")
mesh_obj = flat_lithophane("photo.jpg", absorption_per_mm=absorption)
save_mesh(mesh_obj, "photo.3mf")
```

---

## `lumina.generate_spiral_betty_png`

Generates an Archimedean spiral art raster image where stroke width varies inversely with image brightness.

### Function Signature

```python
import numpy as np
from lumina import generate_spiral_betty_png

def generate_spiral_betty_png(
    image_path: str,
    radius_mm: float = 100.0,
    resolution: int = 5,
    lines: int = 30,
    angle_step: float = 0.05,
) -> np.ndarray:
```

### Parameters

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `image_path` | `str` | *required* | Path to the input image file (`.jpg`, `.png`). |
| `radius_mm` | `float` | `100.0` | Target radius in millimeters. |
| `resolution` | `int` | `5` | Resolution in pixels per millimeter. |
| `lines` | `int` | `30` | Number of spiral rotations from center to radius. |
| `angle_step` | `float` | `0.05` | Angular sampling increment in radians. |

### Returns

- `np.ndarray`: RGBA `uint8` array with a black line on a transparent background. Save it with `cv2.imwrite`.

### Errors

- `FileNotFoundError`: `image_path` does not exist.
- `ValueError`: the image cannot be decoded, or `radius_mm`, `resolution`, `lines` or `angle_step` is not positive.

### Example

```python
import cv2
from lumina import generate_spiral_betty_png

# Generate a Spiral Betty pattern
spiral_image = generate_spiral_betty_png(
    image_path="portrait.jpg",
    radius_mm=75.0,
    lines=45,
    angle_step=0.03,
)

# Save result as PNG
cv2.imwrite("portrait_spiral.png", spiral_image)
```

---

## `lumina.open_viewer`

Generates an interactive WebGL 3D viewer for an STL lithophane file and optionally opens it in the default system web browser.

### Function Signature

```python
from lumina import open_viewer

def open_viewer(
    stl_path: str,
    output_html: str | None = None,
    open_browser: bool = True,
) -> str:
```

### Parameters

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `stl_path` | `str` | *required* | Path to the source `.stl` file. |
| `output_html` | `str \| None` | `None` | Destination path to save the standalone HTML file. If `None`, creates a temporary file. |
| `open_browser` | `bool` | `True` | Whether to automatically launch the default browser with the generated page. |

### Returns

- `str`: Path to the generated HTML file. This is `output_html` as given, or the path of the temporary file.

### Example

```python
from lumina import open_viewer

# Render and open interactive 3D simulation
html_path = open_viewer("lithophane.stl")
print(f"Viewport launched: {html_path}")
```

---

## `lumina.generate_viewer_html`

Builds the viewer page as an HTML string with the STL embedded in it. Three.js is embedded too, so the page opens without an internet connection.

### Function Signature

```python
from typing import Any
from lumina import generate_viewer_html

def generate_viewer_html(
    stl_path_or_bytes: str | bytes,
    title: str = "Lumina 3D Lithophane Viewer",
    mesh_stats: dict[str, Any] | None = None,
) -> str:
```

### Parameters

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `stl_path_or_bytes` | `str \| bytes` | *required* | File path or raw binary byte buffer of the STL mesh. |
| `title` | `str` | `"Lumina 3D Lithophane Viewer"` | Page title string. |
| `mesh_stats` | `dict[str, Any] \| None` | `None` | Precomputed geometric statistics dictionary. |

### Returns

- `str`: HTML document. `FileNotFoundError` is raised if a path is given and does not exist.

---

## `lumina.get_mesh_stats`

Computes dimensional bounds, triangle count, volumetric displacement, and estimated physical PLA filament weight for a given mesh.

### Function Signature

```python
from typing import Any
from stl import mesh
from lumina import get_mesh_stats

def get_mesh_stats(
    mesh_obj: mesh.Mesh,
    density_g_cm3: float = 1.24,
) -> dict[str, Any]:
```

### Parameters

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `mesh_obj` | `stl.mesh.Mesh` | *required* | Input `numpy-stl` mesh object. |
| `density_g_cm3` | `float` | `1.24` | Material density in g/cm³. The default is for PLA. |

### Returns

| Key | Meaning |
| :--- | :--- |
| `facets` | Triangle count |
| `width_mm`, `height_mm`, `depth_mm` | Outer dimensions |
| `min_z`, `max_z` | Lowest and highest Z coordinate, in millimeters |
| `volume_cm3` | Volume |
| `weight_grams` | Volume multiplied by density, assuming a solid print |

