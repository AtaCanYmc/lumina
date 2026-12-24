# Contributing to Lumina

[README](../README.md) | [Website](https://atacanymc.github.io/lumina/) | [Roadmap](../ROADMAP.md)

Thank you for contributing to Lumina. This document outlines the development workflow, code standards, and pull request verification requirements.

## Table of Contents

- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Code Quality and Style](#code-quality-and-style)
- [Project Architecture](#project-architecture)
- [Working on the Website](#working-on-the-website)
- [Commit Message Specification](#commit-message-specification)
- [Pull Request Checklist](#pull-request-checklist)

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

All tests must pass. GUI tests are skipped when PySide6 is not installed.

## Project Architecture

```text
lumina/
├── assets/
│   └── images/readme/         # Documentation render assets (logo, sample lithophanes)
├── docs/                      # Documentation and the GitHub Pages site
│   ├── API.md
│   ├── CLI.md
│   ├── CONTRIBUTING.md
│   └── index.html             # Website, with app.js, styles.css and assets/
├── src/lumina/
│   ├── __init__.py            # Public package exports
│   ├── cli.py                 # Click CLI commands and entry points
│   ├── core/
│   │   ├── image_service.py   # Resizing, contrast enhancement, spiral algorithms
│   │   ├── shapes.py          # Boundary masking strategies (rect, circle, heart)
│   │   ├── stl_service.py     # Heightmap meshing and STL generation
│   │   └── viewer.py          # 3D WebGL viewport and physical light simulation
│   ├── gui/                   # PySide6 desktop GUI application
│   │   ├── app.py             # Main window and dark theme stylesheet
│   │   ├── main.py            # GUI entry point launcher
│   │   └── widgets/           # Dropzone, LithophaneTab, SpiralTab
│   ├── templates/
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

## Working on the Website

The site in `docs/` is plain HTML, CSS and JavaScript with no build step. Serve it locally:

```bash
python -m http.server 8000 --directory docs
```

Pushing a change under `docs/` to `main` deploys it.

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
