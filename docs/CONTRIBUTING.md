---
title: Contributing
description: Set up a development environment for Lumina, run the tests and linters, and open a pull request.
---

# Contributing to Lumina

Thank you for contributing to Lumina. This document outlines the development workflow, code standards, and pull request verification requirements.

## Getting Started

1. Fork the repository on GitHub.
2. Clone your fork locally:
   ```bash
   git clone https://github.com/<your-username>/lumina.git
   cd lumina
   ```
3. Set upstream remote:
   ```bash
   git remote add upstream https://github.com/AtaCanYmc/lumina.git
   ```

## Development Setup

Install development dependencies and the editable package:

```bash
make dev
```

Alternatively, configure manually:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
pip install pytest ruff black isort pre-commit
```

Install the Git pre-commit hooks:

```bash
pre-commit install
```

## Code Quality and Style

### Formatting and Linting

All code must pass formatting and static analysis checks:

```bash
make lint
# Or individually:
# isort --check-only .
# black --check .
# ruff check .
```

To automatically format files:

```bash
make format
# Or individually:
# isort .
# black .
# ruff check --fix .
```

### Running Tests

Execute the full test suite before committing:

```bash
make test
# Or directly: pytest
```

All tests must pass. GUI tests are skipped when PySide6 is not installed, and HEIC tests without `pi-heif`. CI installs both and runs the suite on Linux, macOS and Windows.

## Project Architecture

```text
lumina/
├── assets/
│   └── images/readme/         # Documentation render assets (logo, sample lithophanes)
├── docs/                      # Documentation and the GitHub Pages site
│   ├── API.md
│   ├── CLI.md
│   ├── MCP.md
│   ├── CONTRIBUTING.md
│   └── index.html             # Website, with app.js, styles.css and assets/
├── skills/                    # Agent skills, with the plugin manifest in .claude-plugin/
├── packaging/                 # Desktop app for macOS, Windows and Linux, and Homebrew
├── mkdocs.yml                 # Documentation site configuration
├── presets/                   # Slicer profiles
├── src/lumina/
│   ├── __init__.py            # Public package exports
│   ├── cli.py                 # Click CLI commands and entry points
│   ├── core/
│   │   ├── accessory_service.py # Tea-light base and nightlight clip
│   │   ├── curved_service.py  # Curved panel and cylinder meshing
│   │   ├── image_service.py   # Resizing, contrast enhancement, spiral algorithms
│   │   ├── shapes.py          # Boundary masking strategies (rect, circle, heart)
│   │   ├── stl_service.py     # Heightmap meshing and STL generation
│   │   └── viewer.py          # 3D WebGL viewport and physical light simulation
│   ├── gui/                   # PySide6 desktop GUI application
│   │   ├── app.py             # Main window and dark theme stylesheet
│   │   ├── main.py            # GUI entry point launcher
│   │   └── widgets/           # Dropzone, LithophaneTab, SpiralTab
│   ├── templates/
│   │   ├── vendor/            # Three.js files embedded in the viewer page
│   │   └── viewer.html        # Standalone Three.js 3D viewer template
│   └── utils/
│       └── common_utils.py    # Shared geometry and array utilities
├── tests/                     # Pytest test suite
├── LICENSE                    # MIT license
├── Makefile                   # Build and development task automation
├── pyproject.toml             # Package specification and tool configuration
├── README.md                  # Project overview and quick start
├── ROADMAP.md                 # Project milestones and feature pipeline
└── SECURITY.md                # Vulnerability disclosure policy
```

## Packaging the Desktop App

`packaging/Lumina.spec` builds the app with PyInstaller on every system, and a script turns it into a download. Each script has to run on its own system:

| System | Command | Result in `dist/` |
| :--- | :--- | :--- |
| macOS | `make macos-app` | `Lumina-macos.dmg`, or `Lumina-macos-intel.dmg` on an Intel Mac |
| Windows | `packaging\windows\build_installer.ps1`, needs [Inno Setup](https://jrsoftware.org/isinfo.php) | `Lumina-windows-setup.exe` |
| Linux | `make linux-app` | `Lumina-linux.AppImage`, or `Lumina-linux-arm64.AppImage` on an ARM computer |

Install what they need with `pip install ".[gui,heic]" pyinstaller`.

A package can miss a library that is there when Lumina runs from source. The packaged app can check itself: it makes a lithophane and a Spiral Betty in the real window, and writes screenshots and `result.txt` to a folder.

```bash
dist/Lumina-linux.AppImage --self-test photo.jpg self-test
```

The `desktop-app.yml` workflow builds all five downloads and runs this check on each. It also runs the Windows app on an ARM computer. On `main` it then attaches them to the latest release.

### Extension for Claude Desktop

`packaging/claude/build_extension.py` builds `dist/Lumina.mcpb`, which adds the MCP server to Claude Desktop. It holds the Lumina wheel, a lock file and a manifest whose tool list comes from the server. Claude Desktop installs the rest with [uv](https://docs.astral.sh/uv/). `check_extension.py` installs the file the same way and makes a model:

```bash
pip install ".[mcp]" uv
python packaging/claude/build_extension.py
python packaging/claude/check_extension.py
```

The same workflow runs both on macOS, Windows and Linux, and attaches the file to the release with the apps.

### Signing the Mac App

Without the secrets below, both Mac downloads are unsigned and macOS blocks their first launch.

| Repository secret | Value |
| :--- | :--- |
| `MACOS_CERTIFICATE_P12` | Developer ID Application certificate with its private key, exported as `.p12` and base64 encoded |
| `MACOS_CERTIFICATE_PASSWORD` | Password of the `.p12` file |
| `APPLE_ID` | Apple Account email used for notarization |
| `APPLE_TEAM_ID` | Team ID of the developer account |
| `APPLE_APP_PASSWORD` | App-specific password for that Apple Account |

The certificate needs a paid Apple Developer account. To sign a local build, set `MACOS_SIGN_IDENTITY` to the certificate's name before running `make macos-app`.

## Working on the Website

The landing page is `docs/index.html`, plain HTML, CSS and JavaScript. The documentation pages are the Markdown files in `docs/`, built with [Zensical](https://zensical.org/) from `mkdocs.yml`. Preview both:

```bash
pip install -r requirements-docs.txt
zensical serve
```

Open `http://localhost:8000/lumina/guide/` for the documentation. New pages go in `docs/guide/` and in the `nav` list in `mkdocs.yml`. Link to files outside `docs/` with their full GitHub address, because they are not part of the site.

`zensical build --clean --strict` fails on broken links. Pull requests run it, and pushing to `main` deploys the site.

### Browser App

The three pages in `docs/app/` run the Python package in the browser with [Pyodide](https://pyodide.org/). `bridge.py` connects the forms to the public API, and `tests/test_browser_app.py` tests it without a browser. To try the whole app, add the engine to a built site and serve it:

```bash
zensical build --clean --strict
python website/build_app.py site
python -m http.server -d site
```

Open `http://localhost:8000/app/`. `python website/check_app.py site` makes models with it in Google Chrome and needs `pip install playwright`. Pull requests that change the package or the website run the same check.

`website/build_app.py` pins Pyodide and its packages by SHA-256. A change to the package on `main` reaches the browser app at once, before the next release.

The social card is `docs/assets/social-card.jpg`, rendered from `website/social-card.html` at 1280 x 640 pixels.

## Commit Message Specification

Lumina enforces the [Conventional Commits](https://www.conventionalcommits.org/) standard. Commit messages must follow the format:

```text
<type>(<scope>): <subject>
```

### Allowed Types

| Type | Description |
| :--- | :--- |
| `feat` | New feature or capability |
| `fix` | Bug fix |
| `docs` | Documentation changes |
| `style` | Formatting, missing semi-colons, no code logic change |
| `refactor` | Code restructuring without changing external behavior |
| `perf` | Code change improving execution performance |
| `test` | Adding missing tests or correcting existing tests |
| `build` | Changes to build system or package manifests |
| `ci` | Changes to CI configuration files and scripts |
| `chore` | Routine repository maintenance |

### Examples

- `feat(shapes): add star-shaped lithophane border strategy`
- `fix(cli): handle non-zero frame border offset calculations`
- `docs(readme): add technical FAQ and slicer print recommendations`

## Pull Request Checklist

Before submitting your pull request, verify:

1. A dedicated feature branch was created (`git checkout -b feat/your-feature`).
2. All unit tests pass locally (`pytest`).
3. Code formatting conforms to repository style (`isort --check-only .`, `black --check .`, `ruff check .`).
4. Commit history follows Conventional Commits.
5. New functionality is covered by unit tests in `tests/`.
6. Relevant documentation in `docs/` or `README.md` is updated.
