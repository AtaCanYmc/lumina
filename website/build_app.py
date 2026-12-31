"""Adds the Python engine of the browser app to a built website.

    zensical build --clean --strict
    python website/build_app.py site

Every file is served from the website itself, so the page contacts nobody else.
Downloads are pinned and checked, and kept in build/web-engine for the next run.
"""

import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "build" / "web-engine"

# To update Pyodide, change the version and these SHA-256 sums. Its lock file has
# the sums of its packages.
PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/"
PYODIDE_FILES = {
    "pyodide.mjs": "1bb8cc14f9405aaa7cd4e00c12edd0a8539de9cc026618d6ee5a9663f367dc70",
    "pyodide.asm.mjs": "22514b8be6980e28a02c8b1d6387ce8dfe666fc4edf8d547cff5dce29ff4d972",
    "pyodide.asm.wasm": "e14d49ceca9b4a0e274ea918f3a898de2d3880b6e5573a6cfe1a2267ecc70329",
    "python_stdlib.zip": "2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28",
    "pyodide-lock.json": "5dc2fc119108bc148c7457dc86e7675b5c87e1cafd420b9c34c1eaef7b36c010",
}
PYODIDE_PACKAGES = ("numpy", "opencv-python", "typing-extensions")
PYPI = "https://files.pythonhosted.org/packages/"
PYPI_WHEELS = {
    "f0/cb/ad83833d22ee0e01803f1cdc1bd0df37e220f38e777c8353f1d014b694b8/numpy_stl-4.1.4-py3-none-any.whl": "b54aa2792ed70a52440c0be0167a4cf6bca67e4d2b5f69de73f796bfaaece640",
    "7e/65/57b1583708f7a6ce7b4bce5cec15a7a7b06676dfc69c744c35471b8b33ea/python_utils-5.0.0-py3-none-any.whl": "530f3228feca032cfd4f65e5a7fc7a7185f61bb3db01026d8b2fb061b629a15f",
}


def fetch(url: str, sha256: str) -> Path:
    path = CACHE / url.rsplit("/", 1)[1]
    if not path.exists() or digest(path.read_bytes()) != sha256:
        with urllib.request.urlopen(url, timeout=120) as response:
            data = response.read()
        if digest(data) != sha256:
            sys.exit(f"{url} does not match its SHA-256 sum.")
        path.write_bytes(data)
    return path


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main(site: Path) -> None:
    if not (site / "app" / "index.html").exists():
        sys.exit(f"{site} has no app page. Build the website first.")
    CACHE.mkdir(parents=True, exist_ok=True)
    engine = site / "app" / "engine"
    shutil.rmtree(engine, ignore_errors=True)
    engine.mkdir()

    files = [fetch(PYODIDE + name, sha) for name, sha in PYODIDE_FILES.items()]
    packages = json.loads((CACHE / "pyodide-lock.json").read_text())["packages"]
    for name in PYODIDE_PACKAGES:
        package = packages[name]
        files.append(fetch(PYODIDE + package["file_name"], package["sha256"]))
    wheels = [fetch(PYPI + path, sha) for path, sha in PYPI_WHEELS.items()]
    for file in files + wheels:
        shutil.copy(file, engine)

    pip = [sys.executable, "-m", "pip", "wheel", "--quiet", "--no-deps"]
    subprocess.run([*pip, "--wheel-dir", engine, ROOT], check=True)
    lumina = next(engine.glob("lumina_tools-*.whl"))
    names = [wheel.name for wheel in [*wheels, lumina]]
    (engine / "wheels.json").write_text(json.dumps(names))
    size = sum(file.stat().st_size for file in engine.iterdir())
    print(f"Added {lumina.name} and its engine to {engine} ({size / 1e6:.0f} MB)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python website/build_app.py SITE_FOLDER")
    main(Path(sys.argv[1]))
