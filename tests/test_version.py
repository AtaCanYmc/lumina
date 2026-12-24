import json
from pathlib import Path

from lumina import __version__

ROOT = Path(__file__).resolve().parent.parent


def test_version_matches_release_manifest():
    manifest_path = ROOT / ".release-please-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert __version__ == manifest["."]


def test_release_marker_is_on_version_line():
    # release-please only updates versions on the line that carries the marker.
    source = (ROOT / "src/lumina/__init__.py").read_text(encoding="utf-8")
    line = next(line for line in source.splitlines() if line.startswith("__version__"))
    assert "x-release-please-version" in line
