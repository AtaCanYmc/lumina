# Lumina Roadmap

[README](README.md) | [Changelog](CHANGELOG.md) | [Contributing](docs/CONTRIBUTING.md)

What Lumina can do today, and what comes next. Work is listed in priority order without dates or version numbers. Release versions are set automatically from merged commits.

| Stage | Focus | Status |
| :--- | :--- | :--- |
| [Next](#next) | Better looking prints, easier to start | Proposed |
| [Desktop app](#desktop-app) | A download that opens without a warning on macOS, Windows and Linux | Step 1 done |
| [AI agents](#ai-agents) | Agents such as Claude make lithophanes on request | Steps 1 and 2 done |
| [Later](#later) | New audiences and kinds of lithophane | To explore |
| [Shipped](#shipped) | Flat and curved lithophanes, lamp parts, Spiral Betty, desktop app, 3D viewer | Done |

## Next

| Item | Today | Done when |
| :--- | :--- | :--- |
| True tones | Brightness maps to thickness in a straight line, but plastic dims light exponentially, so shades depend on the filament | A printable test tile and a filament setting make mid-tones match the photo |
| Test prints | No lamp part or slicer preset has been confirmed on a printer. See [#39](https://github.com/AtaCanYmc/lumina/issues/39) | Photos and settings of real prints are in the guide |
| 3MF export | STL only: 38 MB for the default panel, with no units. A trial with the same mesh came to about 8 MB | `.3mf` files open at the right size in the slicers that have a Lumina preset |
| Edit the photo in the app | Cropping is always centered, and brightness has to be fixed in another program | The crop can be moved, and brightness and contrast adjusted, with a live preview |
| Complete desktop app | Batch export and lamp parts are command line only, and settings reset at each start. See [#40](https://github.com/AtaCanYmc/lumina/issues/40) | Everything the command line makes can be made in the app, which remembers the last settings |

## Desktop App

Lumina Studio is one Python and Qt program, so every system gets the same features. The work left is about how it is installed.

| Step | Scope | Done when |
| :--- | :--- | :--- |
| 1. A download for each system (done) | Installer for Windows, AppImage for Linux and disk images for both kinds of Mac, all without Python. Each one makes a lithophane in the real window before it is released | The same release has a tested download for macOS, Windows and Linux |
| 2. Signed downloads | macOS and Windows warn before the first launch. The Mac build can sign and notarize, but needs an Apple Developer certificate. Windows needs a code signing certificate. See [#38](https://github.com/AtaCanYmc/lumina/issues/38) | A release opens without a warning on a computer that has never run Lumina |
| 3. App stores and package managers | Winget for Windows, Flathub for Linux and a Homebrew cask for the Mac app | Installing and updating takes one command or click |
| 4. ARM computers | Windows and Linux downloads are for Intel and AMD processors. ARM Linux works through Python | A Raspberry Pi and an ARM laptop run the download |

The [contributing guide](docs/CONTRIBUTING.md#packaging-the-desktop-app) explains how the packages are built and signed.

## AI Agents

Agents such as Claude can already use Lumina in two ways. The [Model Context Protocol](https://modelcontextprotocol.io) (MCP) server gives them tools. The skills teach them when and how to use those tools, or the command line. The work is planned in steps, and each one is useful without the next.

| Step | Scope | Done when |
| :--- | :--- | :--- |
| 1. Local server (done) | `lumina mcp` with seven tools: inspect, preview, lithophanes, Spiral Betty, lamp base, nightlight clip and viewer page. Agents only reach the folders the user names, and never replace a file unless told to | An MCP client goes from photo to printable STL without the command line |
| 2. Skills (done) | Four skills for lithophanes, lamps, printing and Spiral Betty, in the open `SKILL.md` format and as a Claude Code plugin. `lumina preview` lets an agent look at the result first. Tests check every command in the skills against the real one | An agent that only has the skills makes the right model from an everyday request |
| 3. Easy to add | A one-click extension for Claude Desktop, and listings in the MCP registry and plugin directories | Someone without Python can add Lumina to their agent |
| 4. Better judgment | Settings for a named printer and filament, using the slicer presets and [true tones](#next). Repeatable evaluations with real photos | An agent can explain why it chose a thickness and resolution, and test prints confirm it |
| 5. From STL to printer | Hand the model to a slicer with the matching preset. The user still starts the print | A sliced file opens in one supported slicer |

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
- [x] Windows installer and Linux AppImage of the desktop app.
- [x] The desktop app opens the photo it is started with, for example from the file manager on Linux.
- [x] [MCP server](docs/guide/ai-agents.md), so AI agents can make lithophanes.
- [x] [Agent skills](skills/README.md) and a Claude Code plugin.
- [x] `lumina preview`, a picture of the lit result without making an STL.
- [x] 16-bit photos, soft transparent edges and iPhone HEIC photos give a correct relief.
- [x] Models measure exactly what was asked for, hearts included.
- [x] Size and weight summary without a wait. It took about 7 seconds for the default panel.
- [x] Expected file size before a mesh is built, and a question before a very large one.
- [x] Automatic tests of the desktop app, and of Lumina on Linux, macOS and Windows.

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
