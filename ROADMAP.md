# Lumina Roadmap

[README](README.md) | [Changelog](CHANGELOG.md) | [Contributing](docs/CONTRIBUTING.md)

What Lumina can do today, and what comes next. Work is listed in priority order without dates or version numbers. Release versions are set automatically from merged commits.

| Stage | Focus | Status |
| :--- | :--- | :--- |
| [Now](#now) | Every photo and platform gives a correct result | Proposed |
| [Next](#next) | Better looking prints, easier to start | Proposed |
| [Later](#later) | New audiences and kinds of lithophane | To explore |
| [Shipped](#shipped) | Flat and curved lithophanes, lamp parts, Spiral Betty, desktop app, 3D viewer | Done |

## Now

Fixes that protect results people already rely on. The "Today" column was measured on the current code.

| Item | Today | Done when |
| :--- | :--- | :--- |
| Read 16-bit photos | A 16-bit PNG gives a blank panel at minimum thickness, without a warning | 8-bit and 16-bit versions of a photo give the same mesh |
| Respect partial transparency | Only fully transparent pixels turn white. Soft edges come out as solid, dark plastic | Partly transparent pixels blend into white |
| Open iPhone photos | HEIC files are rejected as corrupted or unsupported | HEIC works in the app and on the command line, or the error says how to convert the file |
| Exact dimensions | A 100 x 150 mm panel measures 100.4 x 150.4 mm at 5 px/mm, and 101 x 151 mm at 2 px/mm | The mesh matches the requested size within 0.05 mm |
| Test what ships | CI runs on Linux only and skips the desktop app tests. Python 3.13 and later are not tested | CI runs the full suite, app included, on Linux, macOS and Windows with every supported Python version |
| Warn about huge meshes | A 200 x 300 mm panel at 10 px/mm needs over 4 GB of memory and writes a 600 MB file without warning | The app and command line show the expected file size and ask before making a very large one |

## Next

| Item | Today | Done when |
| :--- | :--- | :--- |
| True tones | Brightness maps to thickness in a straight line, but plastic dims light exponentially, so shades depend on the filament | A printable test tile and a filament setting make mid-tones match the photo |
| Test prints | No lamp part or slicer preset has been confirmed on a printer. See [#39](https://github.com/AtaCanYmc/lumina/issues/39) | Photos and settings of real prints are in the guide |
| 3MF export | STL only: 38 MB for the default panel, with no units. A trial with the same mesh came to about 8 MB | `.3mf` files open at the right size in the slicers that have a Lumina preset |
| Edit the photo in the app | Cropping is always centered, and brightness has to be fixed in another program | The crop can be moved, and brightness and contrast adjusted, with a live preview |
| Complete desktop app | Batch export and lamp parts are command line only, and settings reset at each start. See [#40](https://github.com/AtaCanYmc/lumina/issues/40) | Everything the command line makes can be made in the app, which remembers the last settings |
| Windows app | Windows users need Python to run Lumina Studio | An installer runs on a Windows PC without Python |
| Signed Mac app | macOS blocks the first launch. The build can sign and notarize, but needs an Apple Developer certificate. See [#38](https://github.com/AtaCanYmc/lumina/issues/38) | A release opens without a warning on a Mac that has never run Lumina |

The [contributing guide](docs/CONTRIBUTING.md#signing-the-mac-app) lists what the signed build needs.

## Later

Larger ideas that need a prototype before they are promised.

| Item | Why | First step |
| :--- | :--- | :--- |
| Lumina in the browser | Most lithophane tools run on a web page. This would remove the install step, and photos would still stay on the device | Check that the mesh engine runs in WebAssembly at a usable speed |
| Color lithophanes | Multi-color printers can layer cyan, magenta, yellow and white filament. Needs 3MF export and true tones first | Print a small color test tile |
| Captions and hanging holes | Gifts and window ornaments often need a name, a date or a loop | Raised text on the frame of a rectangle |
| Custom outlines | Shapes are limited to rectangle, circle and heart | Use a black and white image as the outline |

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
