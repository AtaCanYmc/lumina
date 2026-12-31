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

## Check Before You Print

Open the STL in the [3D viewer](desktop-app.md#3d-viewer) first. If the picture looks flat, try `--normalize` or `--enhance`. If dark areas merge, lower `--max-thick`.
