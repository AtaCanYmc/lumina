---
title: Fix common lithophane problems
description: Fix stretched or mirrored lithophanes, large STL files, and problems installing or opening Lumina.
---

# Troubleshooting

## macOS will not open the app

The app is not signed with an Apple Developer certificate, so macOS blocks the first launch. Try to open it once. Then go to System Settings, Privacy & Security, and choose **Open Anyway**.

## `lumina gui` says PySide6 is required

The desktop app is an optional part of the Python package. Install it with:

```bash
pip install "lumina-tools[gui]"
```

The Homebrew package has the command line only.

## The picture is stretched

You set both width and height. Leave one out to keep the proportions, or add `--crop`.

## The picture is back to front

You are looking at the relief side of a flat panel. Turn it round, or generate it again with `--mirror`.

## The slicer struggles with the file

Lower the resolution. `--resolution 3` makes a file about a third of the size, and a 0.4 mm nozzle prints it about as sharply.

## The model is thicker than `--max-thick`

The frame rises above the image. Use `--frame-height 0` for a level frame, or `--frame-thick 0` for none.

## "Image has no contrast"

`--normalize` cannot stretch a photo that is a single brightness. Leave the option out or use another photo.

## Transparent parts of a PNG come out thin

Fully transparent pixels count as white, the thinnest part. Give the image a darker background if you want them thicker.

## Something else

Ask in [Discussions](https://github.com/AtaCanYmc/lumina/discussions/categories/q-a), or [report a bug](https://github.com/AtaCanYmc/lumina/issues/new/choose). For security problems, follow the [security policy](https://github.com/AtaCanYmc/lumina/blob/main/SECURITY.md).
