---
title: Lithophane sizes, shapes and thickness
description: Choose the size, shape, thickness, frame and resolution of a lithophane. Make rectangles, circles, hearts or your own outline, with a caption or a loop.
---

# Sizes and Shapes

## Size

Sizes are in millimeters and include the frame. The finished model measures what you ask for, whatever the shape or resolution.

| You set | Result |
| :--- | :--- |
| `--width` or `--height` | The other follows the photo |
| Neither | The largest size within 100 x 150 mm |
| Both | The photo is stretched to fit |
| Both, with `--crop` | The photo is trimmed to fit |

`-w` and `-h` are the short forms. `-h` means height, so use `--help` for help.

A crop keeps the middle of the photo. If that cuts off the subject, move it with `--crop-x`, from 0 (left) to 1 (right), and `--crop-y`, from 0 (top) to 1 (bottom). This keeps the top of a tall photo:

```bash
lumina flat photo.jpg -w 100 -h 100 --crop --crop-y 0
```

## Brightness and Contrast

`--brightness` and `--contrast` go from -100 to 100. `lumina preview` takes the same options and shows the result lit from behind, before you make a model:

```bash
lumina preview photo.jpg --brightness 15 --contrast 20
```

## Outline

| Shape | Command |
| :--- | :--- |
| Rectangle | `lumina flat photo.jpg` |
| Circle | `lumina flat photo.jpg --shape circle -w 100 -h 100 --crop` |
| Heart | `lumina flat photo.jpg --shape heart -w 100 -h 100 --crop` |
| Your own outline | `lumina flat photo.jpg --outline star.png -w 100` |
| Curved panel or cylinder | See [Lamps and curved panels](lamps.md) |

The frame follows the outline. For a true circle, give width and height the same value.

![Three lithophanes lit from behind: a panel with a caption, a heart and a star, the last two with a loop on top](../assets/custom-shapes.jpg)

### Your Own Outline

`--outline` takes the shape from a picture:

- Draw the shape in black on white, or use a PNG with a transparent background. Empty space around it does not count.
- With only a width or a height, the model keeps the proportions of the outline. The photo is cropped to fill it, and `--crop-x` and `--crop-y` choose which part to keep.
- Holes are fine. Separate parts are refused, because the print would fall apart. Join them in the picture or use a wider frame.
- Thin parts need at least a few millimeters to show any of the photo.

## Caption

`--caption` adds one line of text below the photo. It is dark when lit, and reads the same way round as the photo:

```bash
lumina flat photo.jpg --caption "Ayşe & Çağrı, 2026"
```

The strip is 8 mm high, or `--caption-height`. Long text is made smaller to fit. When both sizes are set, the strip takes its room from the photo.

Captions work on rectangles, curved panels and cylinders. They need OpenCV 5 or later, which a new installation of Lumina includes.

## Hanging Loop

`--loop 4` adds a loop on top with a 4 mm hole, for string or a hook:

```bash
lumina flat photo.jpg --shape heart -w 80 -h 80 --crop --loop 4
```

The loop comes on top of the height you set. It works on every flat shape. Hang the lithophane in a window for light from behind.

## Spiral Betty

A Spiral Betty drawing is one continuous spiral that thickens in the shadows. Make one [in the browser](https://atacanymc.com.tr/lumina/app/spiral-betty/), or on the command line. Print it on paper, or turn it into a lithophane:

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

## STL or 3MF

End the output name in `.3mf` to save a 3MF file:

```bash
lumina flat photo.jpg -o photo.3mf
```

It holds the same model, states that its unit is millimeters and is about a quarter of the size: 8 MB instead of 38 MB for a 100 x 150 mm panel. The 3D viewer reads STL only, so use STL if you want to look at the model there later.

## Many Photos at Once

```bash
lumina batch photos/ -o stl/ --width 80
```

Every photo in the folder gets the same settings. The [command reference](../CLI.md#lumina-batch) covers names and errors.
