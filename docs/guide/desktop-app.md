---
title: Lithophane desktop app for Mac, Windows and Linux
description: Use Lumina Studio to turn a photo into a lithophane STL without the command line. Set size and thickness, preview the light and export.
---

# Desktop App

Lumina Studio does the same work as the command line, with a preview that follows every setting. [Download it](index.md#install) for Mac, Windows or Linux, or run `lumina gui` after installing the `gui` extra. Photos are processed on your own computer.

![Lumina Studio with size, photo, thickness and shape controls beside a preview of the lithophane lit from behind](../assets/desktop.webp)

## Make a Lithophane

1. Drop a photo on the window, or click to choose one.
2. Set the width. **Photo** decides the height: keep the proportions, crop to fit, or stretch to fit.
3. Choose a shape. **Curved panel** adds an arc setting. **Cylinder** shows the inside diameter, which you need for a [matching base](lamps.md#tea-light-base). **Custom outline** takes the [shape from a picture](shapes.md#your-own-outline). **Rectangle in color** makes a [color lithophane](#in-color).
4. Adjust the photo. The preview shows the panel lit from behind.
    - **Brightness** and **Contrast** change the whole photo. **Normalize** uses the full range from black to white, and **Enhance** brings out small details.
    - With **Crop to fit**, drag the preview to choose what to keep. You can also click it and use the arrow keys.
    - **Caption** adds a line of text below the photo.
    - **Match filament** bends the thickness to [suit your filament](printing.md#match-your-filament).
5. Check the expected file size under the resolution slider, then press **Generate Lithophane**. The app asks first if the file would be very large.
6. Check the size and estimated weight, then press **Save STL or 3MF** or open the 3D viewer.

Set **Loop hole** to add a loop on top of a flat shape. 4 mm suits string.

Tick **Mirror** to view a flat panel from its relief side.

## In Color

Choose the shape **Rectangle in color** for a printer that changes between white, yellow, magenta and cyan filament by itself. The preview shows the simulated colors, and the model is saved as a 3MF. Print it lying flat, with a first layer of 0.2 mm. The [color guide](color.md) has all print settings.

To get the colors right, print the **Color Test Chart** from the Parts tab and photograph it. **Measure Chart** reads your filaments from the photo and fills in the numbers.

Enhance, Normalize, captions, folders and the 3D viewer are not available in color.

## Convert a Folder

**Convert a Folder** makes a model of every photo in a folder, with the settings of the Lithophane tab. Choose where to save them and the file format. A photo that fails is listed, and the others still finish. You can stop at any time.

## Make a Spiral Betty Drawing

Open the **Spiral Betty** tab, drop a photo and generate the drawing. You can save it as a PNG or send it to the lithophane tab, which selects the circle shape for you.

## 3D Viewer

The viewer opens in your browser as a single local file and needs no internet connection. It simulates a lamp behind the mesh. Change the light's color temperature, brightness and distance, or switch to the solid and wireframe views.

You can open any STL the same way from the command line:

```bash
lumina view model.stl -o viewer.html
```

## Parts

The **Parts** tab makes the [tea-light base](lamps.md#tea-light-base), the [nightlight clip](lamps.md#nightlight-clip) the [filament test tile](printing.md#match-your-filament) and the [color test chart](color.md#match-your-filaments).

## Settings

The app remembers sizes, shape, thickness, filaments and part sizes for the next start. Changes made for one photo, such as the crop and brightness, are not kept. **File > Reset Settings** brings back the defaults.
