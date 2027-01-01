---
name: lithophane-printing
description: Slicer settings and presets for 3D printing lithophanes in Bambu Studio, Anycubic Slicer Next, PrusaSlicer, Cura and other slicers. Use whenever someone asks how to print a lithophane, which infill, layer height, filament or orientation to use, wants a slicer profile for one, or has a printed lithophane that looks too dark, blurry, striped or patterned when lit.
license: MIT
---

# Printing a Lithophane

Most disappointing lithophanes are good models printed with everyday settings. Four settings matter:

| Setting | Use | Why |
| :--- | :--- | :--- |
| Orientation | Standing upright, aligned with the Y axis | The nozzle sets the thickness much more finely than layers can |
| Infill | 100% | Any infill pattern shows up as a shadow when lit |
| Layer height | 0.12 mm or finer | Coarser layers show as lines |
| Filament | White or natural PLA | Colored and filled plastics block the light |

These are for one white filament. A color lithophane from `lumina color` is the exception: it prints lying flat, with a 0.2 mm first layer, 0.12 mm layers and filament slots 1 white, 2 yellow, 3 magenta, 4 cyan.

Other flat panels lie down when imported, so tell the user to rotate them. Curved panels and cylinders already stand upright. Tea-light bases and nightlight clips print flat, as exported.

Take speeds and temperatures from the user's own printer and filament profiles. A tall, thin panel may need a brim. These depend on the machine, so do not present guesses as tested values.

## Presets

Lumina has starting presets that set the layer height and the infill. They have not been test printed. Download the file for the slicer from <https://github.com/AtaCanYmc/lumina/tree/main/presets>:

| Slicer | File | Import with |
| :--- | :--- | :--- |
| Bambu Studio | `bambu-studio/lumina-lithophane-x1c.json` (X1C, X1, X1E, P1S), `-p1p`, `-a1` or `-a1m` | File, Import, Import Configs |
| Anycubic Slicer Next | the Kobra model's file in `anycubic-slicer-next/` | File, Import, Import Configs |
| PrusaSlicer | `prusaslicer/lumina-lithophane.ini` | File, Import, Import Config **Bundle** |
| Cura | `cura/lumina-lithophane.curaprofile` | Preferences, Profiles, Import |

Select the printer in the slicer before importing. The Bambu Studio and Anycubic presets are for a 0.4 mm nozzle. Presets do not rotate the model.

For any other slicer, give the four settings above.

## Slice it for an Anycubic Kobra

If Anycubic Slicer Next is installed on the same computer, `lumina slice` does the steps above: it stands a flat panel upright, applies the settings and slices.

```bash
lumina slice photo.stl --printer kobra-s1 -o photo_sliced.3mf
```

- Ask which printer the user has. `lumina slice --help` lists the names. They are all for a 0.4 mm nozzle.
- Report the print time and filament as the slicer's estimates.
- Circles and hearts stay lying down. Tell the user, because they look better printed upright with supports.
- Color lithophanes are refused. The user opens those in the slicer.
- If the slicer is not found, ask for its path and pass it with `--slicer`, or fall back to the presets.

The user opens the project, checks the preview and starts the print. Never start a print for them.

## When a print looks wrong

Ask how it was printed before you change the model.

| Lit result | Likely cause |
| :--- | :--- |
| A grid or honeycomb shows through | Infill below 100% |
| Horizontal bands | Layers too thick, or the panel was printed lying down |
| Blurry, few shades | Printed lying down: 0.12 mm layers give only about 20 steps between white and black |
| Dark all over | Colored filament, a weak lamp or a dark photo. Make it again with `--normalize` or a lower `--max-thick` |
| Dark areas merge | Lower `--max-thick` |
| Mid-tones do not match the photo | Measure the filament, as described below |
| Back to front | The relief faces the viewer. Turn it round, or make it again with `--mirror` |
| Slicer is slow or fails | Make it again with `--resolution 3` |

The last rows need a new model: see the `lithophane` skill.

## Measure the filament

Filaments dim light differently, which shifts the mid-tones. This is worth it for someone who makes several lithophanes with one filament. Do not guess the value.

```bash
lumina test-tile -o test_tile.stl
```

1. The user prints the tile upright, with their lithophane filament and settings.
2. They hold it in front of an even white light in a dark room and take a photo without flash.
3. The photo is cropped to the edges of the tile, with the eight steps side by side.
4. Read it, and pass the number to every lithophane in that filament:

```bash
lumina read-tile tile.jpg
lumina flat photo.jpg --absorption 1.4 -o photo.stl
```

The result is an estimate. The method has been checked with simulated photos, not with printed tiles, so say so.

A small test is cheaper than a second full print. Suggest one when the filament or lamp is new:

```bash
lumina flat photo.jpg --width 40 --resolution 3 -o test.stl
```
