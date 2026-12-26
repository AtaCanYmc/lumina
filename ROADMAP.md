# Lumina Roadmap

[README](README.md) | [Changelog](CHANGELOG.md) | [Contributing](docs/CONTRIBUTING.md)

What Lumina can do today, and what comes next. Work is listed in priority order without dates or version numbers. Release versions are set automatically from merged commits.

| Stage | Focus | Status |
| :--- | :--- | :--- |
| [Now](#now-remove-everyday-friction) | Remove everyday friction | Proposed |
| [Next](#next-lamps-and-curved-shapes) | Lamps and curved shapes | Planned |
| [Later](#later-batches-and-slicer-setup) | Batches and slicer setup | Planned |
| [Shipped](#shipped) | Flat lithophanes, Spiral Betty, desktop app, 3D viewer | Done |

## Now: Remove Everyday Friction

These items address limits in the current release.

| Item | Today | Done when |
| :--- | :--- | :--- |
| Keep photo proportions | The photo is stretched to the given width and height | One dimension can be left out, or the photo can be cropped to fit, in the CLI, API and app |
| Mirror option | The relief side is mirrored and must be flipped in the slicer | One option makes the relief side read correctly |
| Offline 3D viewer | The page loads Three.js from a CDN | A saved viewer page opens without an internet connection |
| Smaller meshes | The default 100 x 150 mm panel has 1.5 million triangles and is 76 MB | The flat back uses far fewer triangles, and the mesh is still closed |
| Trusted Mac app | macOS blocks the first launch, and the build is for Apple Silicon only | The app is signed and notarized, and an Intel build is available |

## Next: Lamps and Curved Shapes

Move from flat panels to objects that stand and light up on their own.

- [ ] **Cylinder**: a 360-degree lampshade with a clean seam where the photo's edges meet.
- [ ] **Curved panel**: an arc that stands without a separate base.
- [ ] **Tea-light base**: a printed base for an LED tea light, with adjustable fit tolerance.
- [ ] **Nightlight mount**: a clip for standard nightlight sockets.

Curved shapes need a new meshing step. The current one builds a flat grid with a flat back.

## Later: Batches and Slicer Setup

- [ ] **Batch export**: turn a folder of photos into STL files with shared settings.
- [ ] **Slicer presets**: starting profiles for Bambu Studio, PrusaSlicer and Cura that match the [recommended print settings](README.md#printing).

## Shipped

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
