---
name: lithophane-lamp
description: Make a photo lamp with Lumina - a cylinder lampshade that wraps a photo all the way round, a curved panel that stands on its own, a matching base for an LED tea light, or a clip that holds a panel in front of a nightlight. Use whenever someone wants a photo lamp, a 3D-printed lampshade or nightlight with a picture, a curved lithophane, or asks how to hold or light a lithophane.
license: MIT
---

# Lithophane Lamp

The `lithophane` skill explains how to install Lumina, choose photo settings and fix a bad crop.

**LED lights only.** PLA softens near a flame or a hot bulb, which is a fire risk. Say this every time you make a shade, base or clip, even if the user did not ask.

## Pick the parts

| The user wants | Make |
| :--- | :--- |
| A lampshade or something with a picture all round | Cylinder and tea-light base |
| A picture that stands on a shelf | Curved panel, with a light behind it |
| A picture on a plug-in nightlight | Flat panel and nightlight clip |

## Cylinder lampshade with a base

```bash
lumina preview photo.jpg --angle 360 --diameter 80 --height 120 --crop -o lamp_preview.png
lumina curved photo.jpg --angle 360 --diameter 80 --height 120 --crop -o lamp.stl
lumina base --diameter 80 -o lamp_base.stl
```

- Give `curved` and `base` **the same diameter**. It is the inside of the cylinder, and the base is already made slightly smaller to fit.
- The photo is as wide as the circumference: 3.14 x diameter, so about 251 mm at 80 mm. Without `--height`, a portrait photo makes a very tall lamp (379 mm for a 2:3 photo).
- That makes the shape about 2:1 landscape in this example. `--crop` cuts a portrait photo down to a strip from its middle. The preview shows the cylinder unrolled: look at it before you make the STL. If the subject is lost, crop a copy of the photo around it or make the shade taller, and tell the user what is still cut off.
- The left and right edges of the photo meet at the back. If their brightness differs, a line shows there.
- `--light-diameter` is 38 mm by default. Ask for the size if the tea light is not standard.

## Curved panel

```bash
lumina curved photo.jpg --width 100 -o panel.stl
```

`--angle` is 120 degrees by default. A larger angle bends the same width more tightly. The photo reads correctly from outside the curve.

## Nightlight clip

Nightlights differ, so ask the user to measure the round lamp holder. Do not guess it.

```bash
lumina mount --socket-diameter 30 -o clip.stl
lumina flat photo.jpg --width 60 -o panel.stl
```

The slot fits a panel with the default thickness and frame, 5 mm in total. If you changed `--max-thick` or `--frame-height`, pass their sum as `--panel-thickness`.

## Fit

Parts leave a 0.3 mm gap on each side. The base and the clip have not been test printed by the project, so be open about that: suggest printing the small part first. If it is too tight, raise `--tolerance`, for example to 0.5. If it is loose, lower it.

Print the shade and panels upright, and the base and clip flat as exported. The `lithophane-printing` skill has the slicer settings.
