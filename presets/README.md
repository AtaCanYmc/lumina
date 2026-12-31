# Slicer Presets

[README](../README.md) | [Print settings](../README.md#printing)

Starting profiles with the recommended settings for lithophanes: 0.12 mm layers and 100% infill. Everything else keeps your slicer's defaults, so check speeds and temperatures for your printer and filament. They were written against each slicer's source code and have not been test printed.

| Slicer | File | How to import |
| :--- | :--- | :--- |
| Bambu Studio, X1C, X1, X1E and P1S | [lumina-lithophane-x1c.json](bambu-studio/lumina-lithophane-x1c.json) | File, Import, Import Configs |
| Bambu Studio, P1P | [lumina-lithophane-p1p.json](bambu-studio/lumina-lithophane-p1p.json) | File, Import, Import Configs |
| Bambu Studio, A1 | [lumina-lithophane-a1.json](bambu-studio/lumina-lithophane-a1.json) | File, Import, Import Configs |
| Bambu Studio, A1 mini | [lumina-lithophane-a1m.json](bambu-studio/lumina-lithophane-a1m.json) | File, Import, Import Configs |
| PrusaSlicer | [lumina-lithophane.ini](prusaslicer/lumina-lithophane.ini) | File, Import, Import Config Bundle |
| Cura | [lumina-lithophane.curaprofile](cura/lumina-lithophane.curaprofile) | Preferences, Profiles, Import |

- **Bambu Studio:** each preset builds on the "0.12mm Fine" system preset for a 0.4 mm nozzle. Select your printer first.
- **PrusaSlicer:** use Import Config Bundle, not Import Config. It adds a print profile and leaves your printer and filament settings alone.
- **Cura:** the profile needs a printer that offers the "normal" quality type.

Slicer profiles do not rotate the model. Stand a flat panel upright, aligned with the Y axis. Curved shapes already stand upright.
