---
title: Lithophane desktop app for Mac, Windows and Linux
description: Use Lumina Studio to turn a photo into a lithophane STL without the command line. Set size and thickness, preview the light and export.
---

# Desktop App

Lumina Studio does the same work as the command line, with a live preview. [Download it](index.md#install) for Mac, Windows or Linux, or run `lumina gui` after installing the `gui` extra. Photos are processed on your own computer.

![Lumina Studio with size, thickness, frame and shape controls beside a photo preview](../assets/desktop.webp)

## Make a Lithophane

1. Drop a photo on the window, or click to choose one.
2. Set the width. **Photo** decides the height: keep the proportions, crop to fit, or stretch to fit.
3. Choose a shape. **Curved panel** adds an arc setting. **Cylinder** shows the inside diameter, which you need for a [matching base](lamps.md#tea-light-base).
4. Check the expected file size under the resolution slider, then press **Generate 3D Lithophane**. The app asks first if the file would be very large.
5. Check the size and estimated weight, then press **Export STL File** or open the 3D viewer.

Tick **Mirror** to view a flat panel from its relief side.

## Make a Spiral Betty Drawing

Open the **Spiral Betty Studio** tab, drop a photo and generate the drawing. You can save it as a PNG or send it to the lithophane tab, which selects the circle shape for you.

## 3D Viewer

The viewer opens in your browser as a single local file and needs no internet connection. It simulates a lamp behind the mesh. Change the light's color temperature, brightness and distance, or switch to the solid and wireframe views.

You can open any STL the same way from the command line:

```bash
lumina view model.stl -o viewer.html
```

## Only on the Command Line

Batch export, the tea-light base and the nightlight clip are not in the app yet. See the [command reference](../CLI.md).
