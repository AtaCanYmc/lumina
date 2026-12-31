---
title: Make a color lithophane
description: Turn a photo into a CMYW color lithophane for a multi-color 3D printer. One command makes a 3MF with white, cyan, magenta and yellow parts.
---

# Color Lithophanes

![The painting Girl with a Pearl Earring next to a simulation of it as a lit color lithophane](../assets/color-lithophane.jpg)

*Left: the picture. Right: the simulated result, made with `--brightness 20`.*

An ordinary lithophane shows brightness only. A color lithophane adds thin layers of cyan, magenta and yellow filament behind the white relief, which tint the light on its way through.

You need a printer that changes between four filaments by itself, such as one with an AMS or ACE unit. **No color lithophane from Lumina has been printed yet.** The files have been sliced in Anycubic Slicer Next, and the colors have only been simulated. Start with a small one.

## Make the Model

```bash
lumina color photo.jpg --width 80 --picture result.png
```

This writes `photo_color.3mf`, and `result.png` with the simulated result. You can also choose **Rectangle in color** in the [browser app](https://atacanymc.com.tr/lumina/app/) or the [desktop app](desktop-app.md#in-color), or ask an [AI agent](ai-agents.md).

Color lithophanes are flat rectangles for now. The size, crop, brightness and contrast options work as for [other shapes](shapes.md).

Strong colors and simple shapes work best. Each spot of color is 0.5 mm wide, while the relief keeps its full detail. Colors between two steps are mixed from alternating rows, which you can see as fine lines from close up.

## Print It

| Setting | Use |
| :--- | :--- |
| Orientation | Lying flat, as it opens. Upright, almost every layer would need all four filaments |
| First layer | 0.2 mm |
| Other layers | 0.12 mm, or the value you gave `--layer-height` |
| Infill | 100% |
| Filament 1 | White |
| Filament 2 | Yellow |
| Filament 3 | Magenta |
| Filament 4 | Cyan |

The layer heights matter, because the colors are a whole number of layers thick. The [slicer presets](printing.md) already use 0.12 mm layers. Check that the first layer is 0.2 mm.

Anycubic Slicer Next assigns the four filaments to the parts when it opens the file. In other slicers, check it first. If everything is white, choose the filament for each part yourself: they are named after their colors. The part called `relief` is white too.

Pick filaments sold as translucent or for color lithophanes. Ordinary colored PLA can be too opaque.

An 80 x 118 mm test file needed 12 filament changes and about 46 g of filament in the slicer, purging included.

## Match Your Filaments

Lumina assumes how strongly each filament colors the light. A test chart measures yours:

1. Make the chart with `lumina color-tile`, [in the browser](https://atacanymc.com.tr/lumina/app/parts/#colors) or in the desktop app. It has 0 to 5 layers of each color.
2. Print it lying flat, with the same filaments and layer heights.
3. Hold it in front of an even white light in a dark room, with the smooth side towards you. Turn it so that cyan is at the top and the clear fields are on the left. Take a photo without flash.
4. Crop the photo to the edges of the chart.
5. Read it, then use the three numbers:

```bash
lumina read-color-tile chart.jpg
lumina color photo.jpg --color-absorption 3.2 4.1 2.6
```

The browser page and the **Parts** tab of the desktop app make the chart and measure the photo too. The numbers are for cyan, magenta and yellow, in that order. They say how much more light each color blocks than white filament does. They are estimates, because phones adjust photos, and this method has only been checked with simulated charts. For the white filament, use the [ordinary test tile](printing.md#match-your-filament) and `--absorption`.

## If the Colors Look Wrong

| Lit result | Try |
| :--- | :--- |
| Pale colors | More layers with `--color-layers 7`, or measure the filaments |
| Dark all over | A brighter lamp, a lower `--max-thick`, or `--brightness 20` |
| Colors in the wrong place or swapped | Check which filament is in which slot |
| Back to front | Look at the smooth side, or make it again with `--mirror` |
