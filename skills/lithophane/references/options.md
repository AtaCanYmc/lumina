# Options, file sizes and Python

## `lumina flat`, `lumina curved` and `lumina preview`

| Option | Default | Notes |
| :--- | :--- | :--- |
| `--output`, `-o` | next to the photo | `photo.stl`, or `photo_preview.png` for `preview`. End it in `.3mf` for a smaller file |
| `--width`, `-w` | from the photo | mm, frame included |
| `--height`, `-h` | from the photo | mm, frame included |
| `--crop` | off | Only has an effect with both dimensions set |
| `--crop-x` | 0.5 | Part of a wide photo to keep: 0 left, 1 right |
| `--crop-y` | 0.5 | Part of a tall photo to keep: 0 top, 1 bottom |
| `--mirror` | off | Reads correctly from the other side |
| `--min-thick` | 0.5 | White areas, in mm |
| `--max-thick` | 3.0 | Black areas, in mm |
| `--frame-thick` | 1.0 | Frame width in mm. 0 for no frame |
| `--frame-height` | 2.0 | Rise above the thickest part of the image |
| `--resolution`, `-r` | 5 | Whole pixels per mm |
| `--normalize` | off | Stretches the photo over the full brightness range |
| `--enhance` | off | Raises local contrast |
| `--brightness` | 0 | -100 to 100 |
| `--contrast` | 0 | -100 to 100 |
| `--absorption` | off | Matches the tones to a filament. Only use a value from `lumina read-tile` |
| `--caption` | none | One line below the photo. Not for circles, hearts and outlines |
| `--caption-height` | 8.0 | mm, part of the height |

- `flat`, `batch` and `preview` add `--shape rect|circle|heart`, `--outline FILE` and `--loop MM`.
- `curved` and `preview` add `--angle` (10 to 360) and `--diameter`.
- `batch` adds `--format 3mf`.
- `flat` and `curved` add `--preview`, which opens the 3D viewer in a browser, and `--yes`, which skips the question before a very large file.

## File size

For a 100 x 150 mm panel:

| Resolution | STL |
| ---: | ---: |
| 2 | 6 MB |
| 3 | 14 MB |
| 5 | 38 MB |

The same model as 3MF is about a quarter of the size. `lumina view` reads STL only.

Size grows with the square of the resolution and with the area. Building a mesh takes about seven times the file size in memory. Above 250 MB Lumina asks before it starts, but only in a terminal. In a script it warns and carries on, so read the "Expected file size" line and stop if the user did not ask for something that big.

## Photos

JPG, PNG, WebP, BMP and TIFF. Transparent areas count as white. HEIC needs the `heic` extra.

## Python

```python
from lumina import flat_lithophane, get_mesh_stats

mesh = flat_lithophane("photo.jpg", width_mm=80, resolution=3)
mesh.save("photo.stl")
print(get_mesh_stats(mesh))
```

Full reference: <https://atacanymc.com.tr/lumina/API/>
