---
title: Lithophane sizes, shapes and thickness
description: Choose the size, shape, thickness, frame and resolution of a lithophane. Make rectangles, circles, hearts and Spiral Betty drawings from a photo.
---

# Sizes and Shapes

## Size

Sizes are in millimeters and include the frame. The finished model measures what you ask for, whatever the shape or resolution.

| You set | Result |
| :--- | :--- |
| `--width` or `--height` | The other follows the photo |
| Neither | The largest size within 100 x 150 mm |
| Both | The photo is stretched to fit |
| Both, with `--crop` | The photo is trimmed around its center |

`-w` and `-h` are the short forms. `-h` means height, so use `--help` for help.

## Outline

| Shape | Command |
| :--- | :--- |
| Rectangle | `lumina flat photo.jpg` |
| Circle | `lumina flat photo.jpg --shape circle -w 100 -h 100 --crop` |
| Heart | `lumina flat photo.jpg --shape heart -w 100 -h 100 --crop` |
| Curved panel or cylinder | See [Lamps and curved panels](lamps.md) |

The frame follows the outline. For a true circle, give width and height the same value.

## Spiral Betty

A Spiral Betty drawing is one continuous spiral that thickens in the shadows. Print it on paper, or turn it into a lithophane:

```bash
lumina spiral photo.jpg --lines 45
lumina flat photo_spiral.png --shape circle -w 100 -h 100
```

## Thickness and Frame

Brightness becomes thickness. White is `--min-thick`, 0.5 mm by default. Black is `--max-thick`, 3 mm by default.

The frame is `--frame-thick` wide and rises `--frame-height` above the thickest part of the image. With the defaults, that makes the frame about 5 mm thick. Use `--frame-height 0` for a level frame, or `--frame-thick 0` for none.

## Which Side Faces You

A flat panel reads the right way round from its smooth side, with the lamp behind the relief. Add `--mirror` if you want to look at the relief instead.

## Resolution

`--resolution` is in pixels per millimeter. File size grows with its square. These are results for a 100 x 150 mm panel:

| Resolution | Triangles | STL size |
| ---: | ---: | ---: |
| 2 px/mm | 124,012 | 6 MB |
| 3 px/mm | 276,012 | 14 MB |
| 5 px/mm (default) | 760,012 | 38 MB |

Lumina prints the expected file size before it starts. Above 250 MB it also asks first, because building a mesh takes about seven times that much memory. A 200 x 300 mm panel at 10 px/mm makes a 600 MB file.

A 0.4 mm nozzle cannot print detail finer than its own width, so 3 px/mm is enough for most prints.

## Many Photos at Once

```bash
lumina batch photos/ -o stl/ --width 80
```

Every photo in the folder gets the same settings. The [command reference](../CLI.md#lumina-batch) covers names and errors.
