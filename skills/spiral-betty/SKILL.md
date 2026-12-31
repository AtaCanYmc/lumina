---
name: spiral-betty
description: Draw a photo as a Spiral Betty, one continuous spiral line that thickens in the shadows, and save it as a PNG for paper, laser engraving or a round lithophane. Use whenever someone mentions Spiral Betty, spiral art, a spiral portrait, one-line or single-line photo art, or wants a photo turned into a spiral.
license: MIT
---

# Spiral Betty

Needs Lumina. The `lithophane` skill explains how to install it.

```bash
lumina spiral photo.jpg --lines 45 -o photo_spiral.png
```

The result is a round black line on a transparent background. Existing files are replaced, so check the path first.

1. **Choose the photo.** One large, high-contrast subject in the middle, such as a face, works best. The photo is fitted to a square, so first crop a copy to a square around the subject, or it is stretched.
2. **Draw it, then look at it.** The PNG is transparent, so many viewers show it as solid black. This puts it on a light background:

   ```bash
   lumina preview photo_spiral.png --shape circle --width 100 --height 100 -o spiral_check.png
   ```

3. **Adjust `--lines`.** This is the number of turns. More turns show more detail but leave less room for the line to thicken. Start between 30 and 60. If the picture merges into black, use fewer turns or a higher `--resolution`.

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `--lines` | 30 | Turns of the spiral |
| `--radius` | 100 | Radius in mm. `-r` is the radius here, not the resolution |
| `--resolution` | 5 | Pixels per mm. Use 10 for engraving |
| `--angle-step` | 0.05 | Smaller makes a smoother curve |

## As a lithophane

```bash
lumina flat photo_spiral.png --shape circle --width 100 --height 100 -o spiral.stl
```

The black line becomes thick plastic and the gaps stay thin.

## For a laser or a plotter

Lumina writes a PNG, not a vector file. If the machine needs SVG or DXF, say so and trace the PNG in a tool such as Inkscape.
