# Lumina Roadmap

[README](README.md) | [Changelog](CHANGELOG.md) | [Contributing](docs/CONTRIBUTING.md)

What Lumina can do today, and what comes next. Work is listed in priority order without dates or version numbers. Release versions are set automatically from merged commits.

| Stage | Focus | Status |
| :--- | :--- | :--- |
| [Next](#next) | Signed Mac app | Needs an Apple Developer account |
| [Shipped](#shipped) | Flat and curved lithophanes, lamp parts, Spiral Betty, desktop app, 3D viewer | Done |

## Next

| Item | Today | Done when |
| :--- | :--- | :--- |
| Signed Mac app | macOS blocks the first launch. The build can sign and notarize the app, but no Developer ID certificate is configured | A release opens without a warning on a Mac that has never run Lumina |

The [contributing guide](docs/CONTRIBUTING.md#signing-the-mac-app) lists what the build needs.

## Shipped

### Next release

- [x] Photos keep their proportions, with an option to crop to a fixed size.
- [x] Phone photos are read the right way up.
- [x] Mirror option, so the relief side reads correctly.
- [x] 3D viewer pages that open without an internet connection.
- [x] Half the triangles. A 100 x 150 mm panel went from 76 MB to 38 MB.
- [x] Curved panels that stand without a base.
- [x] Cylinder lampshades with no gap at the seam.
- [x] Tea-light base and nightlight clip with adjustable fit.
- [x] Batch command for a folder of photos.
- [x] [Slicer presets](presets/README.md) for Bambu Studio, Anycubic Slicer Next, PrusaSlicer and Cura.
- [x] Mac app for Intel.

### 1.3.0

- [x] Project website with downloads and install instructions.
- [x] Stable download link for the latest Mac app.

### 1.2.0

- [x] Lumina Studio, a desktop app with drag-and-drop import and separate lithophane and Spiral Betty tabs.
- [x] One-click conversion of a Spiral Betty drawing into a lithophane.
- [x] Mac app packaged as a DMG.
- [x] 3D viewer with backlit, solid and wireframe modes.
- [x] Backlight controls for color temperature, intensity, distance and contrast.
- [x] Triangle count, dimensions and estimated PLA weight.
- [x] Guided command-line wizard.

### 1.1.0

- [x] Homebrew formula for the command line.
- [x] Clear errors for missing images, unreadable files and invalid sizes.

### 1.0.0 and earlier

- [x] Lithophane meshes from JPG and PNG photos.
- [x] Rectangle, circle and heart outlines with matching frames.
- [x] Spiral Betty drawings.
- [x] `lumina flat` and `lumina spiral` commands.

See the [changelog](CHANGELOG.md) for the full history.

## Design Decision: Desktop Toolkit

Lumina Studio uses PySide6 (Qt). The table records the options considered before it was built. Bundle sizes for the other two are estimates from that time.

| | PySide6 (chosen) | Tauri and Three.js | SwiftUI |
| :--- | :--- | :--- | :--- |
| Language | Python | Rust and TypeScript | Swift |
| Access to Lumina | Direct function calls | Python subprocess | Python subprocess |
| Bundle size | 78 MB DMG | 40 to 60 MB | 30 MB, plus Python |
| Platforms | macOS, Linux, Windows | macOS, Linux, Windows | macOS |

PySide6 keeps one Python codebase and calls the mesh engine directly. The 3D viewer runs in the browser with Three.js, so the app does not need its own 3D renderer.

## Suggest a Change

[Open a feature request](https://github.com/AtaCanYmc/lumina/issues/new?template=feature_request.yml) and describe what you want to print. To build one of these items, comment on or open an issue first so the approach can be agreed.
