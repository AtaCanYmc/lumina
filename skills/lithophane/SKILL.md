---
name: lithophane
description: Turn a photo into a 3D-printable lithophane STL with the Lumina command line. Use whenever someone wants a lithophane, a photo that glows or appears when lit from behind, a backlit picture to 3D print, or an STL made from a JPG, PNG or iPhone photo, even if they never say "lithophane". Covers rectangles, circles, hearts, whole folders of photos, choosing sizes and settings, and fixing results that look flat, stretched, mirrored or too large.
license: MIT
---

# Lithophane

A lithophane is a thin relief. Dark parts of the photo become thick plastic and light parts thin, so the picture appears when a lamp shines through. Lumina makes the STL.

Related skills: `lithophane-lamp` for lampshades and curved panels, `lithophane-printing` for slicer settings, `spiral-betty` for one-line drawings.

## Check the tool

```bash
lumina flat --help
```

If the help lists `--outline`, everything here works. Go on, whatever the version number says. Without it, Lumina is 1.4.0 or older, which lacks `--crop-x`, `--crop-y`, `--brightness`, `--contrast`, `--absorption`, `--caption`, `--outline`, `--loop` and 3MF. If the command is missing, Lumina is not installed. Offer to install or upgrade it, and ask first, because that changes the user's system:

```bash
pipx install lumina-tools
```

`uvx --from lumina-tools lumina` runs it without installing. Photos from an iPhone (`.heic`) need `"lumina-tools[heic]"`.

If you have Lumina's MCP tools (`preview_lithophane`, `create_lithophane`), use those instead of the commands below. The advice here still applies.

## Workflow

1. **Look at the photo.** Strong light and dark areas and a clear subject work best. Tell the user early if the photo is dark, tiny or nearly one tone, because no setting adds detail that is not there.
2. **Settle the size and shape.** Use what the user said. Otherwise the defaults are fine: a rectangle within 100 x 150 mm. Do not stop to ask about thickness or resolution.
3. **Preview, then look at the picture yourself.** This takes a second and saves a print of several hours:

   ```bash
   lumina preview photo.jpg -o photo_preview.png
   ```

   Check that nobody's face is cut off, that nothing is stretched, and that the subject stands out from the background. If something is wrong, change it and preview again. The light is simulated, so it shows composition and contrast, not exact brightness.
4. **Check the output path.** Lumina replaces an existing file without asking. If the target exists, pick another name or ask.
5. **Make the STL** with the same options you previewed:

   ```bash
   lumina flat photo.jpg -o photo.stl
   ```

6. **Report** the path, the finished size, the weight and which side to look at. Add the three print settings that matter most: stand it upright, 100% infill, white PLA.

## Size

Sizes are in millimeters and include the frame.

| Options | Result |
| :--- | :--- |
| `--width` or `--height` | The other follows the photo |
| Neither | The largest size within 100 x 150 mm |
| Both, with `--crop` | The photo is trimmed to fit |
| Both, without `--crop` | The photo is **stretched**. Almost never what people want |

`-h` means height, not help. Use `--help` for help.

Convert other units yourself: 10 cm is `--width 100`, 4 inches is `--width 101.6`.

## Shape

```bash
lumina flat photo.jpg --shape heart --width 100 --height 100 --crop
```

`--shape` is `rect`, `circle` or `heart`. Circles and hearts need equal width and height plus `--crop`, or they come out distorted. Both cut away the corners, and a heart also loses a notch at the top center, so preview them: a face near an edge often disappears. The crop keeps the middle. When that cuts off the subject, move it with `--crop-x` (0 left, 1 right) or `--crop-y` (0 top, 1 bottom) and preview again.

If no crop can save it, for example two faces side by side in a heart, still make the best version. An STL takes seconds and costs nothing until it is printed. Say plainly what is lost and suggest a rectangle or another photo.

### Your own outline, caption and loop

```bash
lumina flat photo.jpg --outline star.png --width 100 --loop 4
lumina flat photo.jpg --caption "Ada, 2026"
```

- `--outline` takes the shape from a picture: black on white, or a PNG with transparency, in one piece. Set only one size, so the outline keeps its proportions. If the user describes a shape and has no picture, draw a simple one yourself, for example with Pillow or as an SVG converted to PNG.
- `--loop 4` adds a loop with a 4 mm hole on top of a flat shape, for an ornament or a window. It adds up to about 8 mm to the height.
- `--caption` works on rectangles, curved panels and cylinders. Use the user's exact words and accents, and read them in the preview. A character the font lacks shows as a question mark.

## When the result is not right

| Problem | Try |
| :--- | :--- |
| Looks flat or grey | `--normalize`, then `--enhance` if it is still weak |
| Too dark or too light | `--brightness` from -100 to 100, in steps of about 15 |
| Dark areas merge into black | `--max-thick 2.5` |
| Reads back to front | The user is looking at the relief side. Turn it round, or add `--mirror` |
| Stretched | Leave out one dimension, or add `--crop` |
| File too large for the slicer | `-o photo.3mf`, a quarter of the size, or `--resolution 3`, a third of the size and enough for a 0.4 mm nozzle |
| Mid-tones of a finished print are off | Measure the filament, see the `lithophane-printing` skill |
| Thicker than expected | The frame rises 2 mm above the image. `--frame-height 0` makes it level |

Read [references/options.md](references/options.md) for every option with its default, file sizes by resolution and the Python API.

## Many photos

```bash
lumina batch photos/ -o stl/ --width 80
```

Every photo gets the same settings. STL files with the same name in the output folder are replaced, so use a new folder. If one photo fails, the rest still finish and the command exits with an error that names it.

## Color, for multi-color printers

Only when the user has a printer that changes between four filaments by itself:

```bash
lumina color photo.jpg --width 80 --picture result.png
```

This writes `photo_color.3mf` and a simulated picture of the result. Look at the picture before you hand over the model. It is a flat rectangle and prints lying flat. No color lithophane from Lumina has been test printed, so say so and suggest a small one first.

## Very large models

Lumina warns when a model would be above 250 MB as STL. At the default resolution, that is a lithophane of about 260 x 390 mm, or a color lithophane of about 160 x 240 mm. Building one takes about 2 GB of memory or more.

In a terminal, the command asks before it goes on. When you run it, nobody can answer, so it prints the warning and builds the model anyway. Ask the user before you start one near these sizes, and tell them the size and the memory from the warning if you see it. A smaller size always helps. A lower `--resolution` helps too, but less in color, where most of the size comes from the color layers.

Add `--yes` only after the user agreed. It skips the question.

## Show it in 3D

```bash
lumina view photo.stl -o photo.html --no-browser
```

This writes one HTML file that works offline. Leave out `--no-browser` to open it for the user.
