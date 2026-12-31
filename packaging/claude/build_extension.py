"""Builds dist/Lumina.mcpb, the extension for Claude Desktop.

    pip install ".[mcp]" uv
    python packaging/claude/build_extension.py

The file holds this version of Lumina and a lock file. Claude Desktop installs
Python and the other packages with uv when the extension is added, so one file
works on every system. Format: https://github.com/modelcontextprotocol/mcpb
"""

import asyncio
import json
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from mcp import Client

from lumina import __version__
from lumina.mcp_server import create_server

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUTPUT = ROOT / "dist" / "Lumina.mcpb"
REPOSITORY = "https://github.com/AtaCanYmc/lumina"
WEBSITE = "https://atacanymc.com.tr/lumina/"

# Python is capped at the newest version that Lumina is tested with.
PYPROJECT = """\
[project]
name = "lumina-extension"
version = "{version}"
requires-python = ">=3.10,<3.15"
dependencies = ["lumina-tools[mcp,heic]"]

[tool.uv]
package = false

[tool.uv.sources]
lumina-tools = {{ path = "{wheel}" }}
"""


def list_tools() -> list[dict[str, str]]:
    async def ask():
        async with Client(create_server([HERE])) as client:
            return (await client.list_tools()).tools

    return [
        {"name": tool.name, "description": tool.description.strip().splitlines()[0]}
        for tool in asyncio.run(ask())
    ]


def make_manifest() -> dict:
    return {
        "manifest_version": "0.4",
        "name": "lumina",
        "display_name": "Lumina Lithophanes",
        "version": __version__,
        "description": "Turn photos into 3D-printable lithophanes.",
        "long_description": (
            "Ask Claude to turn a photo into a lithophane, a thin 3D-printed relief "
            "that shows the picture when lit from behind. Claude checks the photo, "
            "shows a lit preview and saves an STL or 3MF file for your slicer. It "
            "also makes lampshades, a tea-light base, a nightlight clip and Spiral "
            "Betty drawings.\n\n"
            "Lumina works on your computer and only reaches the folders you choose. "
            "Preview pictures go to Claude. The first start downloads Python "
            "packages and can take a minute."
        ),
        "author": {"name": "Ata Can Yaymacı", "url": "https://github.com/AtaCanYmc"},
        "repository": {"type": "git", "url": REPOSITORY},
        "homepage": WEBSITE,
        "documentation": WEBSITE + "guide/ai-agents/",
        "support": REPOSITORY + "/issues",
        "icon": "icon.png",
        "server": {
            "type": "uv",
            "entry_point": "server.py",
            "mcp_config": {
                "command": "uv",
                "args": [
                    "run",
                    "--directory",
                    "${__dirname}",
                    "--frozen",
                    "server.py",
                    "${user_config.folders}",
                ],
            },
        },
        "tools": list_tools(),
        "user_config": {
            "folders": {
                "type": "directory",
                "title": "Photo folders",
                "description": (
                    "Claude can read photos and save models in these folders, and "
                    "nowhere else through Lumina."
                ),
                "multiple": True,
                "required": True,
                "default": ["${HOME}/Pictures"],
            }
        },
        "compatibility": {
            "platforms": ["darwin", "win32", "linux"],
            "runtimes": {"python": ">=3.10,<3.15"},
        },
        "keywords": ["lithophane", "3d-printing", "stl", "photo"],
        "license": "MIT",
    }


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        build = Path(folder)
        uv = ["uv", "--quiet"]
        subprocess.run(
            [*uv, "build", "--wheel", "--out-dir", build, ROOT],
            check=True,
        )
        wheel = next(build.glob("*.whl")).name
        (build / "pyproject.toml").write_text(
            PYPROJECT.format(version=__version__, wheel=wheel), encoding="utf-8"
        )
        subprocess.run([*uv, "lock", "--directory", build], check=True)
        manifest = json.dumps(make_manifest(), indent=2, ensure_ascii=False)
        (build / "manifest.json").write_text(manifest, encoding="utf-8")
        shutil.copy(HERE / "server.py", build)
        shutil.copy(ROOT / "src" / "lumina" / "gui" / "icon.png", build)
        shutil.copy(ROOT / "LICENSE", build)

        names = ("manifest.json", "pyproject.toml", "uv.lock", "server.py")
        OUTPUT.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as package:
            for name in (*names, wheel, "icon.png", "LICENSE"):
                package.write(build / name, name)
    print(f"Built {OUTPUT} ({OUTPUT.stat().st_size / 1e3:.0f} kB)")


if __name__ == "__main__":
    main()
