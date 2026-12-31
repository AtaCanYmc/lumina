---
title: Make a lithophane online without uploading
description: Turn a photo into a printable lithophane in your browser. How to use the browser app, what it can do, and how it keeps your photo on your device.
---

# Browser App

The [browser app](https://atacanymc.com.tr/lumina/app/) makes lithophanes, Spiral Betty drawings and lamp parts on a web page, with nothing to install. It runs the same Lumina code as the desktop app, inside the browser tab.

## Make a Model

1. Choose a photo, or drop one on the page. The first photo takes longer, because the page loads about 20 MB.
2. Pick a shape and a size. Leave the height empty to follow the photo.
3. Adjust the brightness and contrast. The preview shows the lithophane lit from behind.
4. Press **Make the model**, then download it as [STL or 3MF](shapes.md#stl-or-3mf), or look at it in 3D.

Then set up your slicer with the [print settings](printing.md).

## Spiral Betty

[Make a Spiral Betty](https://atacanymc.com.tr/lumina/app/spiral-betty/) draws the photo as one spiral line and saves it as a PNG with a transparent background. Fewer turns make a bolder drawing. The photo is cropped to a square, and you choose which part stays.

## Lamp Parts and Filament

[Lamp parts and filament](https://atacanymc.com.tr/lumina/app/parts/) makes the [tea-light base](lamps.md#tea-light-base), the [nightlight clip](lamps.md#nightlight-clip) and the [filament test tile](printing.md#match-your-filament) as STL files. Measure a photo of the printed tile there, and the page passes the number on to the lithophane page.

## Your Photo Stays on Your Device

The page downloads the program, and your browser does the work. The photo and the model are never sent anywhere. The page contacts no other website, and the [source code](https://github.com/AtaCanYmc/lumina/tree/main/docs/app) is public.

## In Color

Choose **Rectangle in color** as the shape to make a [color lithophane](color.md) for a printer that changes between four filaments. It downloads as a 3MF. The parts page also has the color test chart, and measures your filaments from a photo of it.

## What It Can Do

| | Browser app | [Desktop app](desktop-app.md) |
| :--- | :--- | :--- |
| Rectangle, circle, heart, [own outline](shapes.md#your-own-outline), hanging loop | Yes | Yes |
| [Curved panel and cylinder](lamps.md) | Yes | Yes |
| STL, 3MF and 3D view | Yes | Yes |
| HEIC photos from an iPhone | Only if the browser can open them, as Safari does | Yes |
| [Color lithophane](color.md) | Yes | No, use the command line |
| [Lamp parts](lamps.md#tea-light-base) and Spiral Betty | Yes | Yes |
| [Filament matching](printing.md#match-your-filament) | Yes | Yes |
| [Caption](shapes.md#caption) | No | Yes |
| Whole folders | No | Yes |
| Largest model | About 150 MB as STL | Limited by your computer |

It works in current versions of Chrome, Edge, Firefox and Safari. A phone has less memory than a computer, so use a lower detail there if a large model fails.
