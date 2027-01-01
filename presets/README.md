# Slicer Presets

[README](../README.md) | [Print settings](../README.md#printing)

Starting profiles with the recommended settings for lithophanes: 0.12 mm layers and 100% infill. Everything else keeps your slicer's defaults, so check speeds and temperatures for your printer and filament. None have been test printed. The Anycubic presets were sliced in Anycubic Slicer Next 1.4.1.1; the others were written against each slicer's source code.

| Slicer | File | How to import |
| :--- | :--- | :--- |
| Bambu Studio, X1C, X1, X1E and P1S | [lumina-lithophane-x1c.json](bambu-studio/lumina-lithophane-x1c.json) | File, Import, Import Configs |
| Bambu Studio, P1P | [lumina-lithophane-p1p.json](bambu-studio/lumina-lithophane-p1p.json) | File, Import, Import Configs |
| Bambu Studio, A1 | [lumina-lithophane-a1.json](bambu-studio/lumina-lithophane-a1.json) | File, Import, Import Configs |
| Bambu Studio, A1 mini | [lumina-lithophane-a1m.json](bambu-studio/lumina-lithophane-a1m.json) | File, Import, Import Configs |
| Anycubic Slicer Next, Kobra printers | The file for your printer in [anycubic-slicer-next](anycubic-slicer-next/) | File, Import, Import Configs |
| PrusaSlicer | [lumina-lithophane.ini](prusaslicer/lumina-lithophane.ini) | File, Import, Import Config Bundle |
| Cura | [lumina-lithophane.curaprofile](cura/lumina-lithophane.curaprofile) | Preferences, Profiles, Import |

- **Bambu Studio:** each preset builds on the "0.12mm Fine" system preset for a 0.4 mm nozzle. Select your printer first.
- **Anycubic Slicer Next:** there is a preset for the Kobra S1, S1 Max, X, 4, 3, 3 V2, 3 Max, 2, 2 Neo, 2 Plus, 2 Pro and 2 Max. Each builds on the "0.12mm Standard" system preset for a 0.4 mm nozzle and keeps its speeds. Select your printer first.
- **PrusaSlicer:** use Import Config Bundle, not Import Config. It adds a print profile and leaves your printer and filament settings alone.
- **Cura:** the profile needs a printer that offers the "normal" quality type.

With an Anycubic printer, `lumina slice photo.stl --printer kobra-s1` applies the preset, stands the panel upright and slices it in one step.

Slicer profiles do not rotate the model. Stand a flat panel upright, aligned with the Y axis. Curved shapes already stand upright.
