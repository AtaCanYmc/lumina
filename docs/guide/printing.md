---
title: Lithophane print settings and slicer presets
description: The infill, layer height, filament and orientation to use for 3D printing lithophanes, with presets for Bambu Studio, Anycubic, PrusaSlicer and Cura.
---

# Printing

## Settings to Start From

| Setting | Start with | Why |
| :--- | :--- | :--- |
| Orientation | Vertical, aligned with the Y axis | The nozzle controls thickness more finely than layer height can |
| Infill | 100% | An infill pattern shows when lit |
| Layer height | 0.12 mm or finer | Layer lines are less visible |
| Filament | White or natural PLA | Lets the most light through |

Flat panels need to be stood upright in the slicer. Curved panels and cylinders already stand upright. Print the tea-light base and the nightlight clip flat, as exported.

## Slicer Presets

Starting profiles set the infill and layer height for Bambu Studio, Anycubic Slicer Next, PrusaSlicer and Cura. [Download them and read how to import each one](https://github.com/AtaCanYmc/lumina/blob/main/presets/README.md).

## Slice for an Anycubic Kobra

With Anycubic Slicer Next installed, one command stands the panel upright, applies the settings above and slices it:

```bash
lumina slice photo.stl --printer kobra-s1
```

Open the new `photo_kobra-s1.3mf` in the slicer, look at the preview and start the print from there. Lumina never starts one. The command tells you when a model is too large for the printer, and how long the print should take.

- **Circles and hearts** have no straight edge to stand on, so they stay lying down. Turn them in the slicer and add supports.
- **Another filament:** use its name from the slicer, such as `--filament "Anycubic PLA+"`.
- **Windows and Linux:** add the path of the slicer's program with `--slicer`. This has only been tried on macOS.

[All options](../CLI.md#lumina-slice) lists the printers. The sliced files have not been test printed yet.

## Match Your Filament

Lumina turns brightness into thickness in a straight line, but plastic dims light faster than that. How much depends on the filament, so mid-tones can come out too light or too dark. A test tile measures your filament once:

1. Make the tile with `lumina test-tile`, or in the **Parts** tab of the desktop app. It has eight steps, from 0.5 to 4 mm thick.
2. Print it upright, with the filament and settings you use for lithophanes. The tile is narrow, so a brim helps.
3. Hold it in front of an even light, such as a white screen, in a dark room. Take a photo without flash. The thinnest step should not be pure white.
4. Crop the photo to the edges of the tile, with the steps side by side.
5. Read it, then use the number for your lithophanes:

```bash
lumina read-tile tile.jpg
lumina flat photo.jpg --absorption 1.4
```

The [browser app](https://atacanymc.com.tr/lumina/app/parts/#filament) makes and measures the tile too. In the desktop app, **Measure Photo** does the same and fills in **Match filament** for you. The number is an estimate, because phones adjust photos. This method has been checked with simulated tiles, not yet with printed ones.

## Check Before You Print

Open the STL in the [3D viewer](desktop-app.md#3d-viewer) first. If the picture looks flat, try `--normalize`, `--enhance` or more `--contrast`. If dark areas merge, lower `--max-thick`.
