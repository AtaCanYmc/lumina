---
title: Make a lithophane online without uploading
description: Turn a photo into a printable lithophane in your browser. How to use the browser app, what it can do, and how it keeps your photo on your device.
---

# Browser App

The [browser app](https://atacanymc.com.tr/lumina/app/) makes a lithophane on a web page, with nothing to install. It runs the same Lumina code as the desktop app, inside the browser tab.

## Make a Model

1. Choose a photo, or drop one on the page. The first photo takes longer, because the page loads about 20 MB.
2. Pick a shape and a size. Leave the height empty to follow the photo.
3. Adjust the brightness and contrast. The preview shows the lithophane lit from behind.
4. Press **Make the model**, then download it as [STL or 3MF](shapes.md#stl-or-3mf), or look at it in 3D.

Then set up your slicer with the [print settings](printing.md).

## Your Photo Stays on Your Device

The page downloads the program, and your browser does the work. The photo and the model are never sent anywhere. The page contacts no other website, and the [source code](https://github.com/AtaCanYmc/lumina/tree/main/docs/app) is public.

## What It Can Do

| | Browser app | [Desktop app](desktop-app.md) |
| :--- | :--- | :--- |
| Rectangle, circle, heart, [own outline](shapes.md#your-own-outline), hanging loop | Yes | Yes |
| [Curved panel and cylinder](lamps.md) | Yes | Yes |
| STL, 3MF and 3D view | Yes | Yes |
| HEIC photos from an iPhone | Only if the browser can open them, as Safari does | Yes |
| [Caption](shapes.md#caption) | No | Yes |
| [Lamp parts](lamps.md#tea-light-base), folders and Spiral Betty | No | Yes |
| [Filament matching](printing.md#match-your-filament) | No | Yes |
| Largest model | About 150 MB as STL | Limited by your computer |

It works in current versions of Chrome, Edge, Firefox and Safari. A phone has less memory than a computer, so use a lower detail there if a large model fails.
