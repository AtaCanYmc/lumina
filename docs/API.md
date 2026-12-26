# Python API Reference

[README](../README.md) | [Website](https://atacanymc.com.tr/lumina/) | [CLI reference](CLI.md)

Everything below is importable from `lumina`. Install it with `pip install lumina-tools`.

| Function | Purpose |
| :--- | :--- |
| [`flat_lithophane`](#luminaflat_lithophane) | Turn an image into an STL mesh |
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

The size depends on which dimensions you pass:

| Passed | Result |
| :--- | :--- |
| One | The other follows the photo's proportions |
| Neither | The largest size within 100 x 150 mm that keeps the proportions |
| Both | The photo is stretched to fit, or cropped with `crop=True` |

### Returns

- `stl.mesh.Mesh`: A `numpy-stl` mesh. Call `.save(path)` to write a binary STL.

The image reads correctly from the flat side of the mesh. The relief side is mirrored.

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

Builds the viewer page as an HTML string with the STL embedded in it. The page loads Three.js from a CDN, so viewing it requires an internet connection.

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

