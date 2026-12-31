---
title: What is a lithophane? How to make one from a photo
description: A lithophane is a thin relief that shows a picture when lit from behind. See how it works, which 3D print settings matter and how to make one from a photo.
---

# What Is a Lithophane?

A lithophane is a thin, translucent relief that shows a picture when light shines through it. Without a light it looks like a pale, uneven panel. With a lamp behind it, the picture appears with smooth shades, like a black and white photograph.

![A rectangular lithophane of a cat glowing in front of a light](../assets/gallery/rectangle.jpg)

## How a Lithophane Works

The picture is made of thickness. Thick areas block more light and look dark. Thin areas let more light through and look bright. The material has one color; only its depth changes.

Lithophanes were first made in porcelain in the 1820s, from molds of hand-carved wax. A 3D printer builds the same kind of relief from plastic, and software replaces the carving: each pixel of a photo becomes a height.

## What You Need to Print One

| Part | Good choice |
| :--- | :--- |
| Photo | Clear light and dark areas, one main subject |
| Printer | Any filament printer; a 0.4 mm nozzle is fine |
| Filament | White or natural PLA |
| Settings | 100% infill, 0.12 mm layers, printed standing up |
| Light | An LED. A flame or a hot bulb melts PLA |

The [printing guide](printing.md) explains the settings and links to slicer presets.

## Make a Lithophane from a Photo

1. [Install Lumina](index.md#install). It is free and runs on your computer, so the photo is not uploaded.
2. Turn the photo into an STL file, in the [desktop app](desktop-app.md) or with one command:

    ```bash
    lumina flat photo.jpg --preview
    ```

3. Check the picture in the 3D viewer, which simulates the light.
4. Open the STL in your slicer, stand the panel upright and print it.
5. Put an LED behind it.

## Kinds of Lithophane

- **Flat panels** suit frames, windows and nightlights. They can be [rectangles, circles or hearts](shapes.md#outline).
- **Curved panels** stand on a desk without a base.
- **[Cylinder lampshades](lamps.md#cylinder-lampshade)** wrap the photo around an LED tea light.

## Common Questions

### How thick should a lithophane be?

Lumina uses 0.5 mm for white and 3 mm for black. If dark areas merge into one, [lower the maximum thickness](shapes.md#thickness-and-frame).

### Can a lithophane be in color?

Yes, on a printer that changes between four filaments. Lumina can make [color lithophanes](color.md) from white, cyan, magenta and yellow. An ordinary lithophane shows brightness only, and a warm or cool LED changes the tint of the whole picture.

### Which photos work best?

Portraits, pets and landscapes with strong contrast. See [how to pick a good photo](index.md#pick-a-good-photo).
