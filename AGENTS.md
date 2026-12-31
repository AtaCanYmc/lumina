# AGENTS.md

## Project

- `lumina-tools` (PyPI name); import package `lumina`; Python >= 3.10; setuptools src layout at `src/lumina`.
- Converts raster images (JPG/PNG) into 3D-printable lithophane STL meshes and Spiral Betty PNGs, renders a standalone Three.js WebGL viewer HTML, and ships a PySide6 desktop app "Lumina Studio". Not a monorepo.
- Public API defined in `src/lumina/__init__.py`: `flat_lithophane`, `curved_lithophane`, `tealight_base`, `nightlight_mount`, `filament_test_tile`, `measure_absorption`, `save_mesh`, `generate_spiral_betty_png`, `open_viewer`, `generate_viewer_html`, `get_mesh_stats`, `__version__`.
- CLI in `src/lumina/cli.py` (Click); console script `lumina`, also `python -m lumina.cli`. Commands `flat`, `curved`, `batch`, `base`, `mount`, `test-tile`, `read-tile`, `spiral`, `preview`, `view`, `interactive` (alias `wizard`), `mcp`, `gui` (alias `app`).
- `lumina gui` requires PySide6 (`pip install "lumina-tools[gui]"`); core library and CLI must work without it. HEIC photos require `pi-heif` (extra `heic`, decode-only; `pillow-heif` bundles a GPL encoder), also imported lazily. GUI code in `src/lumina/gui/`, imported lazily; GUI optional extra `gui`.
- `lumina mcp [FOLDER]...` runs the MCP server in `src/lumina/mcp_server.py` over stdio (extra `mcp`, SDK 2.x `MCPServer`). Only that command may import it. Tools go through `Workspace`, which confines paths to the allowed folders: keep new tools behind it, never print to stdout, and raise `ValueError` for messages the agent should read. `core/preview_service.py` `render_backlit` draws the preview.
- `skills/*/SKILL.md` are agent skills for users of Lumina, also shipped as a Claude Code plugin (`.claude-plugin/`; release-please updates its version). When you change a command, option or default, update them: `tests/test_skills.py` checks their commands against the CLI. Validate with `claude plugin validate --strict .`.
- `core/image_service.py` (cv2 IO + preprocessing), `core/stl_service.py` (numpy-stl meshing), `core/shapes.py` (`ShapeStrategy` + `ShapeFactory`, `rect`/`circle`/`heart`), `core/curved_service.py` (arc and cylinder mesh), `core/accessory_service.py` (tea-light base, nightlight clip), `core/filament_service.py` (test tile, absorption from its photo), `core/mesh_file.py` (`save_mesh`: STL or 3MF by extension), `core/batch_service.py` (folder export shared by CLI and app), `core/viewer.py`; `utils/common_utils.py` `generate_uuid_filename`.
- `src/lumina/templates/viewer.html` shipped as package data (`[tool.setuptools.package-data]`); loaded via `importlib.resources` with filesystem fallback. `templates/vendor/` holds unmodified Three.js 0.160.0 files, embedded in every page as `data:` modules; do not edit or format them.
- Tests in `tests/` (`testpaths = ["tests"]`, `python_files = ["test_*.py"]`, `tests/__init__.py`); read `assets/images/example_input.jpg`, which must exist.

## Setup

- Prebuilt `.venv/` at repo root (Python 3.11); `lumina-tools` installed editable; `python3` on PATH resolves to `.venv/bin/python3`. Prefer `.venv/bin/python -m ...`.
- `make dev`: `pip install -r requirements.txt` + `pip install -e .` + `pytest pytest-cov ruff black isort pre-commit build twine`. `make install` installs non-editable.
- Sources of truth: `pyproject.toml` (package + tool config) + `requirements.txt`. `uv.lock` is gitignored; `uv` binary exists but lockfile is not committed.
- No env vars needed for tests. GUI tests set `QT_QPA_PLATFORM=offscreen` in their fixture.
- Note: `.gitignore` ignores `scripts/*.py`; NEW `.py` files under `scripts/` are silently untracked (the three existing scripts stay tracked). `*.stl`, `dist/`, `build/`, `*.egg-info`, `.pytest_cache`, `.ruff_cache`, `assets/stl/**`, `locale_*` ignored; LF line endings (`.editorconfig`, `.gitattributes`).

## Commands

- Test: `make test` or `pytest`. Focused: `pytest tests/test_stl_service.py -q`, `pytest tests/test_stl_service.py::test_shape_mask_circle -q`. CI runs `pytest -q --cov=lumina` with `CI=true`.
- Lint: `make lint` = `isort --check-only .` + `black --check .` + `ruff check .`; `make format` auto-fixes. isort `profile=black`, line_length 120; ruff line-length 120, `target-version=py310`, select `E,F,W`, ignore `E501`; black uses defaults. Order in CI: isort, black, ruff, then pytest.
- `make lint` needs `isort` + `black`. The prebuilt `.venv` has `ruff` + `pytest` only; run `make dev` first or `pip install black isort`. Bare `ruff check .` works in `.venv`.
- `pre-commit` hooks (`.pre-commit-config.yaml`, `pre-commit install`) pin older isort/ruff/black than local/CI; `make lint` uses installed versions.
- Verified baseline in `.venv`: `.venv/bin/python -m pytest -q` = 267 passed, 3 skipped (HEIC, MCP); `.venv/bin/ruff check .` passes.
- GUI tests `tests/test_gui.py` skip automatically without PySide6 (`pytest.importorskip`); `.venv` has PySide6. HEIC tests skip without `pi-heif`.
- `scripts/run_locale_tests.py` ad-hoc smoke test writing to gitignored `assets/stl/`; NOT part of pytest. Release helpers `scripts/bump_version.py`, `scripts/check_dist_version.py`.
- `make build` = `python -m build`; `make macos-app`/`make macos-dmg` PyInstaller + `packaging/macos` (`Lumina-macos.dmg` on arm64, `Lumina-macos-intel.dmg` on x86_64; signs when `MACOS_SIGN_IDENTITY` is set); `make linux-app` and `packaging/windows/build_installer.ps1` (Inno Setup) build `Lumina-linux.AppImage` and `Lumina-windows-setup.exe`. All use `packaging/Lumina.spec`; the packaged app checks itself with `--self-test PHOTO FOLDER` (`gui/self_test.py`), which `desktop-app.yml` runs on every system. Download links use these file names, so keep them; `packaging/homebrew`. `presets/` holds slicer profiles, checked by `tests/test_presets.py`. `make clean` removes `build/`, `dist/`, `*.egg-info`, caches.
- CI: `ci.yml` (push/PR to `main`, Linux py3.10-3.14, macOS and Windows on 3.10 and 3.14, with the `gui`, `heic` and `mcp` extras; linters on Linux only; `ruff check .`, `ruff check src tests`, style checks, `pytest`); `well-document-gate.yml`, `desktop-app.yml`, `release-please.yml`, `release.yml`, `publish.yml`, `pages.yml`. No Docker.

## CLI gotchas

- `lumina flat`: `-h` is `--height`, NOT help; help is `--help`. `-w` width, `-r` resolution, `-o` output (default `<input>.stl`), `-p/--preview`, `--max-thick`, `--min-thick`, `--frame-thick`, `--frame-height`, `--shape rect|circle|heart`, `--enhance/--no-enhance`, `--normalize/--no-normalize`, `--mirror`, `--crop`. `curved` and `batch` share these through `shared_options`; `curved` adds `-a/--angle`, `-d/--diameter`. `lumina -v/--version` prints `__version__`.
- `lumina spiral`: `-r` is `--radius` (not resolution); `--resolution`, `-o`, `--lines`, `--angle-step`; output default `<input>_spiral.png`.
- `lumina view`: `-o/--output` standalone HTML, `--no-browser`. `lumina interactive`/`wizard` prompts; `lumina gui`/`app` GUI.
- Sizing (`core.image_service.fit_dimensions`): one of width/height omitted -> derived from the photo inside the frame; both omitted -> fits within `DEFAULT_SIZE_MM` 100x150; both given -> stretched, or center-cropped with `crop`/`--crop`. Other `flat_lithophane` defaults: `resolution=5`, `frame_thick_mm=1.0`, `frame_height_mm=2.0`, `max_thickness=3.0`, `min_thickness=0.5`.

## Domain gotchas

- `flat_lithophane(...) -> stl.mesh.Mesh`; `.save(path)`. `generate_spiral_betty_png(...) -> np.ndarray` (RGBA uint8 spiral, transparent bg + black line), NOT a file; save with `cv2.imwrite`. `open_viewer` returns path to generated HTML; `generate_viewer_html(str|bytes, ...) -> str`.
- Exact size: `image_to_flat_stl` spaces the grid with `fit_to_size`, so the outline's bounding box equals `width_mm` x `height_mm`. Shape masks must fill their box.
- `estimate_stl_bytes` predicts the file size; above `LARGE_STL_BYTES` the CLI (`confirm_large_file`, `-y/--yes`, only asks on a TTY) and GUI ask first.
- `resolution` int pixels/mm; `int(width*resolution)` floor; vertex count grows quadratically; default 5.
- `shape`: `rect`/`circle`/`heart`; `ShapeFactory` raises `ValueError` on unknown. `frame_thick_mm` shrinks inner width/height by 2x each dim; `frame_thick=0` no frame; `frame_height_mm=0` auto-matches max relief; `frame_height` forced to max z in frame region.
- Validation raises `ValueError`: positive `width_mm`/`height_mm`/`resolution`, `min_thickness >= 0`, `min_thickness < max_thickness`, `frame_thick >= 0`, frame must fit inside dimensions, `radius_mm`, `lines`, `angle_step` > 0. `jpg_to_stl` `min_thick < max_thick`, grayscale-only.
- `read_image(path, is_grayscale)` always returns uint8: `np.fromfile` + `cv2.imdecode` (`cv2.imread`/`imwrite` fail on non-ASCII Windows paths, so use `read_image`/`write_image`); `IMREAD_UNCHANGED` to detect alpha, then decoded again without it so EXIF rotation applies; 16-bit scaled to 8-bit; alpha blended into white; HEIC through `decode_heic`; `PHOTO_SUFFIXES` is shared by `batch` and the GUI; `FileNotFoundError`, `ValueError` on corrupt/unsupported. `np.flipud` image, `x = np.fliplr(x)`. `normalize_image` min-max to uint8, raises `ValueError("Image has no contrast.")` on constant image. `flat_lithophane` applies `normalize` BEFORE `enhance`. `enhance_contrast` CLAHE returns float32 0..1. `jpg_to_stl` accepts uint8 0-255 or float 0..1.
- Geometry (`jpg_to_stl` + `image_to_flat_stl` + `create_solid_lithophane`): grayscale INVERTED, dark -> thicker (`max_thickness`, backlit dark); white -> `min_thickness`; `z = (1-img)*(max_th-min_th)+min_th`; 1px zero back-plane border; watertight solid; the flat back skips grid points that are not on the outline (`flat_back_faces`), so check any mesher change with `tests/helpers.py` `is_closed`; non-finite z replaced + clamped; z clipped to `[min_th, max_th + frame_height]`. Shaped masks keep full 4-corner cells, dilate `cv2.MORPH_ELLIPSE` `2*frame_pxl+1`, frame region z = max z. Default slicer guidance in README.
- Curved: mesh stands on z=0, axis at x=y=0, relief outside, `width_mm` along the inner wall. The inner radius is stored in the STL header (`lumina-curved r=...`); the viewer reads it to get wall thickness.
- Viewer backlight: flat panels take thickness from a map rendered from the relief (`renderThicknessMap`), because the flat back has no relief in its own vertices; the lamp stays on the side facing away from the camera. `tests/test_viewer_render.py` checks both sides in headless Chrome and skips without Chrome.
- Viewer: `generate_viewer_html` base64-inlines STL into template, replaces `__TITLE__`, `__FILENAME__`, `__STATS_JSON__`, `__STL_B64__`. `open_viewer` writes temp `tempfile.mkstemp` or `output_html`, `webbrowser.open`, returns path. `get_mesh_stats` PLA density 1.24 g/cm3. Spiral PNG chains into `flat_lithophane`.
- `to_spiral`: Archimedean spiral `r = theta/(2pi) * max_r/lines`, `angle_step`, thickness `int((255-img[y,x])/50)+1`, `cv2.LINE_AA`, `h,w,4` RGBA canvas.
- `jpg_to_stl`, `shape_mask`, `apply_shape_to_heightmap`, `add_frame_to_z`, `create_solid_lithophane`, `image_to_flat_stl` are public in `core.stl_service` (`shape_mask` deprecated wrapper over `ShapeFactory`).

## Release and versioning

- release-please manages versions; Conventional Commits REQUIRED (`feat:`, `fix:`, etc., `docs/CONTRIBUTING.md`); `release-type python`, package `lumina-tools`; `.release-please-manifest.json` + `release-please-config.json`; `extra-files`: `src/lumina/__init__.py`, `README.md`, `docs/index.html`. `CHANGELOG.md` generated.
- Don't hand-bump versions. `# x-release-please-version` / `<!-- x-release-please-version -->` markers. `README.md` has no marker despite being in `extra-files`. `scripts/bump_version.py` only edits pyproject `[project].version`. Published `1.3.0`.
- `src/lumina/__init__.py` `__version__` must match `.release-please-manifest.json` (checked by `tests/test_version.py`). Keep `# x-release-please-version` on the same line as `__version__`; release-please ignores a marker on the line above. `lumina --version` and the DMG file name use `__version__`.
- Commit/PR conventions (`docs/CONTRIBUTING.md`, `.github/pull_request_template.md`, `.github/CODEOWNERS` @AtaCanYmc): feature branch, Conventional Commits, `make lint`, `make test`, new tests in `tests/`, update `README.md`/`docs/`.

## Docs and markdown

- `README.md`, `docs/API.md`, `docs/CLI.md`, `docs/MCP.md`, `docs/CONTRIBUTING.md`, `ROADMAP.md`, `CHANGELOG.md`, `SECURITY.md`; `docs/` ALSO is the website: `docs/index.html` (`app.js`, `styles.css`, `assets/`) is a hand-written landing page, and the Markdown files are built by Zensical (`mkdocs.yml`, `requirements-docs.txt`, `website/overrides/`, `docs/stylesheets/docs.css`). Example images live in `docs/assets/gallery/` (also used by `README.md`) and `docs/assets/hero/`; list the source of any new photo in `docs/credits.md`. `zensical build --clean --strict` writes gitignored `site/` and fails on broken links; inside `docs/`, link to files outside it with full GitHub URLs. `pages.yml` builds on PRs and deploys from `main`. MkDocs hooks do not run in Zensical.
- `well-document-gate.yml`: requires `README.md`, `LICENSE`, `SECURITY.md`, `ROADMAP.md`, `docs/CONTRIBUTING.md`; README anti-slop buzzword + em-dash check; verifies ALL relative markdown links in `**/*.md`. `.markdownlint.json`. `README.md` is also the PyPI page, so its links and images must be absolute URLs. Keep new markdown clean; this AGENTS.md is also link-checked.
