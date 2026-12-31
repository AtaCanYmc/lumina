# Python API Reference

[README](../README.md) | [Website](https://atacanymc.com.tr/lumina/) | [CLI reference](CLI.md)

Everything below is importable from `lumina`. Install it with `pip install lumina-tools`.

| Function | Purpose |
| :--- | :--- |
| [`flat_lithophane`](#luminaflat_lithophane) | Turn an image into an STL mesh |
| [`curved_lithophane`](#luminacurved_lithophane) | Turn an image into a curved panel or cylinder |
| [`tealight_base`](#luminatealight_base) | Make a base for a cylinder and an LED tea light |
| [`nightlight_mount`](#luminanightlight_mount) | Make a clip that holds a panel in front of a nightlight |
| [`generate_spiral_betty_png`](#luminagenerate_spiral_betty_png) | Draw an image as one spiral line |
| [`open_viewer`](#luminaopen_viewer) | Write a 3D viewer page and open it |
| [`generate_viewer_html`](#luminagenerate_viewer_html) | Build the viewer page as a string |
| [`get_mesh_stats`](#luminaget_mesh_stats) | Measure a mesh and estimate its weight |

## Table of Contents

- [`lumina.flat_lithophane`](#luminaflat_lithophane)
  - [Function Signature](#function-signature)
  - [Parameters](#parameters)
  - [Returns](#returns)
  - [Example](#example)
- [`lumina.curved_lithophane`](#luminacurved_lithophane)
- [`lumina.tealight_base`](#luminatealight_base)
- [`lumina.nightlight_mount`](#luminanightlight_mount)
- [`lumina.generate_spiral_betty_png`](#luminagenerate_spiral_betty_png)
  - [Function Signature](#function-signature-1)
  - [Parameters](#parameters-1)
  - [Returns](#returns-1)
  - [Example](#example-1)
- [`lumina.open_viewer`](#luminaopen_viewer)
  - [Function Signature](#function-signature-2)
  - [Parameters](#parameters-2)
  - [Returns](#returns-2)
  - [Example](#example-2)
- [`lumina.generate_viewer_html`](#luminagenerate_viewer_html)
  - [Function Signature](#function-signature-3)
  - [Parameters](#parameters-3)
  - [Returns](#returns-3)
- [`lumina.get_mesh_stats`](#luminaget_mesh_stats)
  - [Function Signature](#function-signature-4)
  - [Parameters](#parameters-4)
  - [Returns](#returns-4)

---

## `lumina.flat_lithophane`

Generates a flat or shaped 3D-printable lithophane STL mesh from an input image.

### Function Signature

```python
from stl import mesh
from lumina import flat_lithophane

def flat_lithophane(
    image_path: str,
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
) -> mesh.Mesh:
```

### Parameters

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `image_path` | `str` | *required* | Path to the source image file (`.jpg`, `.png`). |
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
| `crop` | `bool` | `False` | With both dimensions set, crop the photo around its center instead of stretching it. |
| `mirror` | `bool` | `False` | Mirror the image, so it reads correctly from the relief side instead of the flat side. |

The size depends on which dimensions you pass:

| Passed | Result |
| :--- | :--- |
| One | The other follows the photo's proportions |
| Neither | The largest size within 100 x 150 mm that keeps the proportions |
| Both | The photo is stretched to fit, or cropped with `crop=True` |

### Returns

- `stl.mesh.Mesh`: A `numpy-stl` mesh. Call `.save(path)` to write a binary STL.

The image reads correctly from the flat side of the mesh. With `mirror=True` it reads correctly from the relief side.

### Errors

- `FileNotFoundError`: `image_path` does not exist.
- `ValueError`: the image cannot be decoded, a dimension or `resolution` is not positive, `min_thickness` is negative or not below `max_thickness`, the frame does not fit, `shape` is unknown, or `normalize=True` is used on an image with no contrast.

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

