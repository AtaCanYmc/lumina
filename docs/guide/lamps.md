---
title: Make a lithophane lamp or curved panel
description: Turn a photo into a curved lithophane or a cylinder lampshade, and print a base for an LED tea light or a clip for a nightlight.
---

# Lamps and Curved Panels

![A wide curved panel showing snowy peaks above a lake, with simulated light](../assets/gallery/curved-panel.jpg)

**Use LED lights only.** A flame or a hot bulb melts PLA.

## Curved Panel

A curved panel stands without a base. Put a light behind it.

```bash
lumina curved photo.jpg --width 100
```

`--angle` sets the arc, 120 degrees by default. A larger angle bends the same width more tightly.

## Cylinder Lampshade

At 360 degrees the photo wraps all the way round. The edges meet without a gap, and there is a rim at the top and bottom.

```bash
lumina curved panorama.jpg --angle 360 --diameter 80 --height 120 --crop
```

`--diameter` is the inside of the cylinder. Wide photos suit cylinders best: at 80 mm across, the photo is about 251 mm wide, and a portrait photo would need a very tall shade. That is why the example sets a height and crops.

If the left and right edges of the photo differ in brightness, you see a line where they meet. Pick a photo with similar edges, or turn that side to the wall.

## Tea-light Base

The base and the clip below can also be made [in the browser](https://atacanymc.com.tr/lumina/app/parts/).

The base holds an LED tea light and fits inside the cylinder. Give it the same diameter:

```bash
lumina base --diameter 80
```

Set `--light-diameter` if your tea light is not 38 mm across.

## Nightlight Clip

The clip snaps around a nightlight's round lamp holder and holds a flat panel in front of it. Nightlights differ, so measure the lamp holder first:

```bash
lumina mount --socket-diameter 30
lumina flat photo.jpg --width 60
```

The slot fits a panel made with the default thickness and frame. For other panels, set `--panel-thickness` to the thickness at the bottom edge.

## Getting the Fit Right

Both parts leave a 0.3 mm gap on each side. Printers vary, so print the base or clip first and test it. If it is too tight, raise `--tolerance`. If it is loose, lower it.

The base and clip have not been test printed yet. Reports on how they fit are welcome through the [print result form](https://github.com/AtaCanYmc/lumina/issues/new?template=print_result.yml).
