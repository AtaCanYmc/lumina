"""Installs dist/Lumina.mcpb the way Claude Desktop does and makes a model.

python packaging/claude/check_extension.py
"""

import asyncio
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

from mcp import Client, StdioServerParameters, stdio_client
from stl import mesh

ROOT = Path(__file__).resolve().parent.parent.parent


def server_command(extension: Path, folders: list[str]) -> StdioServerParameters:
    """Fills in the variables of the manifest."""
    config = json.loads((extension / "manifest.json").read_text(encoding="utf-8"))
    config = config["server"]["mcp_config"]
    arguments = []
    for argument in config["args"]:
        if argument == "${user_config.folders}":
            arguments += folders
        else:
            arguments.append(argument.replace("${__dirname}", str(extension)))
    return StdioServerParameters(command=config["command"], args=arguments)


async def check(extension: Path, photos: Path, other: Path) -> None:
    command = server_command(extension, [str(photos), str(other)])
    async with Client(stdio_client(command)) as client:
        manifest = json.loads((extension / "manifest.json").read_text("utf-8"))
        tools = (await client.list_tools()).tools
        assert [tool["name"] for tool in manifest["tools"]] == [
            tool.name for tool in tools
        ]
        result = await client.call_tool(
            "create_lithophane",
            {
                "photo_path": "photo.heic",
                "output_path": str(other / "photo.stl"),
                "width_mm": 60,
            },
        )
        assert not result.is_error, result.content
        result = await client.call_tool(
            "inspect_photo",
            {"photo_path": str(ROOT / "assets/images/example_input.jpg")},
        )
        assert result.is_error, "A photo outside the chosen folders was opened."


def main() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        # Spaces and other letters are common in the names of home folders.
        root = Path(folder).resolve() / "Ayşe Yılmaz"
        extension, photos, other = root / "extension", root / "Pictures", root / "3D"
        for path in (extension, photos, other):
            path.mkdir(parents=True)
        with zipfile.ZipFile(ROOT / "dist" / "Lumina.mcpb") as package:
            package.extractall(extension)
        shutil.copy(ROOT / "tests" / "data" / "dark_left.heic", photos / "photo.heic")
        asyncio.run(check(extension, photos, other))
        model = mesh.Mesh.from_file(str(other / "photo.stl"))
        assert abs(model.x.max() - model.x.min() - 60) < 0.01
    print("The extension works.")


if __name__ == "__main__":
    main()
