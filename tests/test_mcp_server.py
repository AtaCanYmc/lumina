"""Talks to the MCP server through a real client."""

import asyncio
import base64
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
from click.testing import CliRunner

from lumina.cli import cli
from tests.helpers import is_closed

pytest.importorskip("mcp.server.mcpserver")

from mcp import Client, StdioServerParameters, stdio_client
from stl import mesh

from lumina.mcp_server import create_server, photo_advice


@pytest.fixture
def folder(tmp_path):
    folder = tmp_path.resolve() / "photos"
    folder.mkdir()
    photo = np.tile(np.linspace(0, 255, 300).astype(np.uint8), (400, 1))
    cv2.imwrite(str(folder / "photo.png"), photo)
    cv2.imwrite(str(tmp_path / "secret.png"), photo)
    outline = np.full((100, 100), 255, dtype=np.uint8)
    outline[20:80, 10:90] = 0
    cv2.imwrite(str(folder / "outline.png"), outline)
    return folder


def call(server, tool, **arguments):
    async def run():
        async with Client(server) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(run())


def text(result):
    return " ".join(block.text for block in result.content if block.type == "text")


def test_tools_are_described(folder):
    async def run():
        async with Client(create_server([folder])) as client:
            return (await client.list_tools()).tools, client.instructions

    tools, instructions = asyncio.run(run())
    assert {tool.name for tool in tools} == {
        "inspect_photo",
        "preview_lithophane",
        "create_lithophane",
        "preview_color_lithophane",
        "create_color_lithophane",
        "create_spiral_betty",
        "create_tealight_base",
        "create_nightlight_clip",
        "create_viewer_page",
    }
    assert "LED" in instructions and str(folder) in instructions
    for tool in tools:
        assert tool.description
        assert tool.annotations.read_only_hint == (not tool.name.startswith("create"))
        for name, schema in tool.input_schema["properties"].items():
            assert name == "shape" or "description" in schema, (tool.name, name)


def test_reference_lists_every_parameter(folder):
    async def run():
        async with Client(create_server([folder])) as client:
            return (await client.list_tools()).tools

    reference = (Path(__file__).parents[1] / "docs" / "MCP.md").read_text("utf-8")
    for tool in asyncio.run(run()):
        section = reference.split(f"### `{tool.name}`\n")[1].split("\n##")[0]
        if tool.name.startswith("preview"):
            continue  # Refers to the tool that creates it
        for name in tool.input_schema["properties"]:
            assert f"| `{name}` |" in section, (tool.name, name)


def test_color(folder):
    photo = np.zeros((60, 80, 3), dtype=np.uint8)
    photo[:, :40, 2] = photo[:, 40:, 0] = 255
    cv2.imwrite(str(folder / "color.png"), photo)
    server = create_server([folder])
    arguments = {"photo_path": "color.png", "width_mm": 30}

    shown = call(server, "preview_color_lithophane", **arguments)
    assert not shown.is_error, text(shown)
    assert base64.b64decode(shown.content[0].data).startswith(b"\x89PNG")

    result = call(
        server,
        "create_color_lithophane",
        output_path="a.3mf",
        color_absorption=[3, 4, 5],
        **arguments,
    )
    assert not result.is_error, text(result)
    report = result.structured_content
    assert report["filaments"] == ["white", "yellow", "magenta", "cyan"]
    assert report["width_mm"] == 30 and os.path.getsize(report["path"])

    for bad in (
        {"output_path": "a.stl"},
        {"output_path": "a.3mf"},
        {"output_path": "../b.3mf"},
        {"output_path": "b.3mf", "width_mm": 400, "resolution": 10},
        {"output_path": "b.3mf", "color_absorption": [3, 4]},
        {"output_path": "b.3mf", "color_absorption": [3, 0, 4]},
    ):
        refused = call(server, "create_color_lithophane", **{**arguments, **bad})
        assert refused.is_error, bad


def test_photo_to_viewer_page(folder):
    server = create_server([folder])
    report = call(server, "inspect_photo", photo_path="photo.png").structured_content
    assert (report["width_px"], report["height_px"]) == (300, 400)
    assert report["advice"] == []

    arguments = {"photo_path": "photo.png", "width_mm": 30, "resolution": 2}
    result = call(server, "create_lithophane", output_path="out/a.stl", **arguments)
    assert not result.is_error, text(result)
    model = result.structured_content
    assert model["width_mm"] == 30
    assert model["path"] == str(folder / "out" / "a.stl")
    assert is_closed(mesh.Mesh.from_file(model["path"]))

    page = call(
        server, "create_viewer_page", stl_path="out/a.stl", output_path="a.html"
    )
    assert os.path.getsize(page.structured_content["path"]) > 10_000


@pytest.mark.parametrize(
    "options",
    [
        {"shape": "heart", "width_mm": 40, "height_mm": 40, "crop": True},
        {"shape": "curved", "width_mm": 40, "angle": 90},
        {"shape": "cylinder", "diameter_mm": 20, "height_mm": 30},
        {"width_mm": 40, "caption": "Hello", "caption_height_mm": 6},
        {"width_mm": 40, "outline_path": "outline.png", "loop_mm": 4},
    ],
)
def test_same_settings_for_preview_and_model(folder, options):
    server = create_server([folder])
    preview = call(server, "preview_lithophane", photo_path="photo.png", **options)
    assert not preview.is_error, text(preview)
    model = call(
        server,
        "create_lithophane",
        photo_path="photo.png",
        output_path="a.stl",
        resolution=2,
        **options,
    )
    assert not model.is_error, text(model)


@pytest.mark.parametrize("mirror", [False, True])
def test_preview_is_bright_where_the_photo_is(folder, mirror):
    server = create_server([folder])
    result = call(server, "preview_lithophane", photo_path="photo.png", mirror=mirror)
    (block,) = result.content
    assert block.mime_type == "image/png"
    data = np.frombuffer(base64.b64decode(block.data), np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE).astype(int)
    height, width = image.shape
    left, right = image[height // 2, width // 5], image[height // 2, width * 4 // 5]
    assert (left - right > 50) if mirror else (right - left > 50)
    assert sorted(os.listdir(folder)) == ["outline.png", "photo.png"]


def test_accessories_and_spiral(folder):
    server = create_server([folder])
    for tool, arguments in {
        "create_tealight_base": {"output_path": "b.stl", "shade_diameter_mm": 80},
        "create_nightlight_clip": {"output_path": "c.stl", "socket_diameter_mm": 30},
        "create_spiral_betty": {
            "output_path": "s.png",
            "photo_path": "photo.png",
            "radius_mm": 20,
            "lines": 10,
        },
    }.items():
        result = call(server, tool, **arguments)
        assert not result.is_error, text(result)
        assert (folder / arguments["output_path"]).exists()


def test_files_outside_the_folder_are_refused(folder):
    (folder / "link.png").symlink_to(folder.parent / "secret.png")
    (folder / "door").symlink_to(folder.parent, target_is_directory=True)
    server = create_server([folder])
    for path in (
        "../secret.png",
        str(folder.parent / "secret.png"),
        "link.png",
        "door/secret.png",
    ):
        result = call(server, "inspect_photo", photo_path=path)
        assert result.is_error
        assert "outside the allowed folders" in text(result)

    for path in ("../out.stl", "door/out.stl"):
        result = call(
            server, "create_tealight_base", output_path=path, shade_diameter_mm=80
        )
        assert result.is_error
        assert "outside the allowed folders" in text(result)
    assert not (folder.parent / "out.stl").exists()


def test_existing_files_are_kept_unless_asked(folder):
    (folder / "base.stl").write_text("mine")
    server = create_server([folder])
    arguments = {"output_path": "base.stl", "shade_diameter_mm": 80}
    result = call(server, "create_tealight_base", **arguments)
    assert result.is_error and "already exists" in text(result)
    assert (folder / "base.stl").read_text() == "mine"

    result = call(server, "create_tealight_base", overwrite=True, **arguments)
    assert not result.is_error
    assert (folder / "base.stl").stat().st_size > 1000


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"output_path": "photo.png", "overwrite": True}, "must end in .stl"),
        ({"photo_path": "missing.png"}, "File not found"),
        ({"photo_path": "notes.txt"}, "is not one of"),
        ({"diameter_mm": 50}, "curved shapes"),
        ({"shape": "curved", "loop_mm": 4}, "flat shapes only"),
        ({"outline_path": "../secret.png"}, "outside the allowed folders"),
        ({"min_thickness_mm": 4}, "min_thickness must be less"),
        ({"width_mm": 400, "resolution": 10}, "allow_large_file"),
    ],
)
def test_mistakes_are_explained(folder, arguments, message):
    settings = {"photo_path": "photo.png", "output_path": "a.stl", **arguments}
    result = call(create_server([folder]), "create_lithophane", **settings)
    assert result.is_error
    assert message in text(result)
    assert not (folder / "a.stl").exists()


@pytest.mark.parametrize(
    ("low", "high", "expected"),
    [(100, 105, "another photo"), (90, 180, "normalize"), (0, 255, None)],
)
def test_photo_advice(low, high, expected):
    gray = np.tile(np.linspace(low, high, 400).astype(np.uint8), (400, 1))
    advice = " ".join(photo_advice(gray))
    assert expected in advice if expected else advice == ""


def test_command_speaks_mcp_over_stdio(folder):
    async def run():
        command = StdioServerParameters(
            command=sys.executable, args=["-m", "lumina.cli", "mcp", str(folder)]
        )
        async with Client(stdio_client(command)) as client:
            return await client.call_tool("inspect_photo", {"photo_path": "photo.png"})

    assert asyncio.run(run()).structured_content["width_px"] == 300


def test_command_refuses_the_whole_disk():
    root = os.path.abspath(os.sep)
    result = CliRunner().invoke(cli, ["mcp", root])
    assert result.exit_code != 0
    assert "whole disk" in result.output


def test_command_without_the_extra(monkeypatch):
    monkeypatch.delitem(sys.modules, "lumina.mcp_server")
    monkeypatch.setitem(sys.modules, "mcp.server.mcpserver", None)
    result = CliRunner().invoke(cli, ["mcp", "."])
    assert result.exit_code != 0
    assert "lumina-tools[mcp]" in result.output


def test_cli_does_not_load_the_mcp_package():
    code = "import sys, lumina.cli; sys.exit('mcp' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
