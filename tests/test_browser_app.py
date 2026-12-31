"""Tests the Python side of the browser app. website/check_app.py tests the page."""

import importlib.util
import json
import zipfile

import cv2
import numpy as np
import pytest
from stl import mesh

from lumina import (
    color_lithophane,
    curved_lithophane,
    flat_lithophane,
    generate_spiral_betty_png,
    save_color_3mf,
    tealight_base,
)
from tests.helpers import is_closed

PHOTO = "assets/images/example_input.jpg"
SETTINGS = {
    "shape": "rect",
    "width_mm": 60,
    "height_mm": None,
    "angle": 120,
    "crop_x": 0.5,
    "crop_y": 0.5,
    "brightness": 0,
    "contrast": 0,
    "min_thickness": 0.5,
    "max_thickness": 3,
    "frame_thick_mm": 1,
    "frame_height_mm": 2,
    "loop_mm": 0,
    "resolution": 2,
    "mirror": False,
    "outline_path": None,
    "absorption_per_mm": None,
    "color_absorption": [None, None, None],
    "layer_mm": 0.12,
}


@pytest.fixture
def bridge():
    spec = importlib.util.spec_from_file_location("bridge", "docs/app/bridge.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call(bridge, name, *arguments):
    answer = json.loads(bridge.call(name, json.dumps(arguments)))
    assert "error" not in answer, answer
    return answer["result"]


@pytest.fixture
def outline(tmp_path):
    picture = np.full((200, 300), 255, dtype=np.uint8)
    cv2.ellipse(picture, (150, 100), (140, 90), 0, 0, 360, 0, -1)
    path = str(tmp_path / "outline.png")
    cv2.imwrite(path, picture)
    return path


@pytest.mark.parametrize(
    "form, make, expected",
    [
        ({}, flat_lithophane, {"width_mm": 60}),
        (
            {"height_mm": 50, "crop_y": 0.2, "loop_mm": 4, "mirror": True},
            flat_lithophane,
            {
                "width_mm": 60,
                "height_mm": 50,
                "crop": True,
                "crop_y": 0.2,
                "loop_mm": 4,
                "mirror": True,
            },
        ),
        (
            {"shape": "heart", "brightness": 10, "contrast": 20},
            flat_lithophane,
            {
                "shape": "heart",
                "width_mm": 60,
                "height_mm": 60,
                "crop": True,
                "brightness": 10,
                "contrast": 20,
            },
        ),
        ({"shape": "curved"}, curved_lithophane, {"width_mm": 60}),
        (
            {"absorption_per_mm": 1.4},
            flat_lithophane,
            {"width_mm": 60, "absorption_per_mm": 1.4},
        ),
        (
            {"shape": "cylinder", "height_mm": 40},
            curved_lithophane,
            {"diameter_mm": 60, "height_mm": 40, "angle": 360, "crop": True},
        ),
    ],
)
def test_form_makes_the_same_model_as_the_library(
    bridge, tmp_path, form, make, expected
):
    path = str(tmp_path / "model.stl")
    call(bridge, "load_photo", PHOTO)
    facts = call(bridge, "build", {**SETTINGS, **form})
    call(bridge, "save", path)

    model = mesh.Mesh.from_file(path)
    np.testing.assert_array_equal(
        model.vectors, make(PHOTO, resolution=2, **expected).vectors
    )
    assert facts["stl_bytes"] == (tmp_path / "model.stl").stat().st_size
    assert facts["grams"] > 0


def test_color(bridge, tmp_path):
    settings = {
        **SETTINGS,
        "shape": "color",
        "width_mm": 30,
        "min_thickness": 0.4,
        "max_thickness": 2.4,
        "frame_thick_mm": 2,
        "color_absorption": [3, None, 2],
    }
    call(bridge, "load_photo", PHOTO)
    facts = call(bridge, "build", settings)
    assert facts["filaments"] == ["white", "yellow", "magenta", "cyan"]
    made, expected = tmp_path / "made.3mf", tmp_path / "expected.3mf"
    call(bridge, "save", str(made))
    parts = color_lithophane(
        PHOTO, width_mm=30, resolution=2, color_absorption=(3, 4, 2)
    )
    save_color_3mf(parts, expected)
    with zipfile.ZipFile(made) as a, zipfile.ZipFile(expected) as b:
        assert a.read("3D/3dmodel.model") == b.read("3D/3dmodel.model")

    call(bridge, "preview", settings, str(tmp_path / "preview.png"))
    assert np.ptp(cv2.imread(str(tmp_path / "preview.png")).astype(int), axis=2).max()
    chart = tmp_path / "chart.3mf"
    call(bridge, "save_part", "color-tile", {}, str(chart))
    assert chart.exists()


def test_outline(bridge, tmp_path, outline):
    size = call(bridge, "load_outline", outline)
    assert size["width"] / size["height"] == pytest.approx(140 / 90, abs=0.02)
    call(bridge, "load_photo", PHOTO)
    settings = {**SETTINGS, "shape": "outline", "outline_path": outline}
    call(bridge, "build", settings)
    path = str(tmp_path / "model.stl")
    call(bridge, "save", path)
    assert is_closed(mesh.Mesh.from_file(path))


def test_preview_and_viewer(bridge, tmp_path):
    assert call(bridge, "load_photo", PHOTO) == {"width": 4000, "height": 6000}
    picture = str(tmp_path / "preview.png")
    call(bridge, "preview", SETTINGS, picture)
    assert max(cv2.imread(picture).shape) == pytest.approx(800, abs=40)

    call(bridge, "build", SETTINGS)
    page = tmp_path / "viewer.html"
    call(bridge, "save_viewer", str(page))
    assert "lumina" in page.read_text(encoding="utf-8").lower()
    assert page.stat().st_size > 1e6  # The model is inside the page
    assert not (tmp_path / "viewer.html.stl").exists()


@pytest.mark.parametrize(
    "form, message",
    [
        ({"min_thickness": 3}, "White parts must be thinner"),
        ({"frame_thick_mm": 40}, "Frame thickness"),
        ({"width_mm": 500, "resolution": 10}, "too large for a browser"),
    ],
)
def test_mistakes_are_explained(bridge, form, message):
    call(bridge, "load_photo", PHOTO)
    answer = json.loads(bridge.call("build", json.dumps([{**SETTINGS, **form}])))
    assert message in answer["error"]


def test_unreadable_photo(bridge, tmp_path):
    path = tmp_path / "photo"
    path.write_bytes(b"not a photo")
    answer = json.loads(bridge.call("load_photo", json.dumps([str(path)])))
    assert "unsupported format" in answer["error"]


def test_spiral_uses_the_chosen_part_of_the_photo(bridge, tmp_path):
    # Black on the left, white on the right
    photo = np.repeat([[0, 255]], 300, axis=1).astype(np.uint8).repeat(300, axis=0)
    cv2.imwrite(str(tmp_path / "photo.png"), photo)
    call(bridge, "load_photo", str(tmp_path / "photo.png"))
    settings = {"lines": 20, "brightness": 0, "contrast": 0, "crop_y": 0.5}
    ink = []
    for crop_x in (0, 1):
        path = str(tmp_path / "spiral.png")
        call(bridge, "draw_spiral", {**settings, "crop_x": crop_x}, path)
        picture = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        same = generate_spiral_betty_png(
            np.full((300, 300), 255 * crop_x, np.uint8), lines=20
        )
        np.testing.assert_array_equal(picture, same)
        ink.append(picture[:, :, 3].mean())
    assert ink[0] > 2 * ink[1]


def test_parts_and_filament(bridge, tmp_path):
    path = str(tmp_path / "part.stl")
    sizes = {"shade_diameter_mm": 90, "light_diameter_mm": 38, "tolerance_mm": 0.3}
    call(bridge, "save_part", "base", sizes, path)
    np.testing.assert_array_equal(
        mesh.Mesh.from_file(path).vectors, tealight_base(90).vectors
    )
    call(bridge, "save_part", "tile", {}, path)
    assert is_closed(mesh.Mesh.from_file(path))
    wrong = json.dumps(["base", {**sizes, "light_diameter_mm": 100}, path])
    assert "error" in json.loads(bridge.call("save_part", wrong))


def test_spiral_keeps_the_tones_after_an_adjustment(bridge, tmp_path):
    # Dark on the left, light on the right
    photo = np.tile(np.linspace(20, 235, 300).astype(np.uint8), (300, 1))
    cv2.imwrite(str(tmp_path / "photo.png"), photo)
    call(bridge, "load_photo", str(tmp_path / "photo.png"))
    settings = {"lines": 20, "contrast": 0, "crop_x": 0.5, "crop_y": 0.5}
    ink = {}
    for brightness in (-20, 0, 20):
        path = str(tmp_path / "spiral.png")
        call(bridge, "draw_spiral", {**settings, "brightness": brightness}, path)
        line = cv2.imread(path, cv2.IMREAD_UNCHANGED)[:, :, 3]
        assert line[:, :500].mean() > 1.3 * line[:, 500:].mean()
        ink[brightness] = line.mean()
    assert ink[-20] > ink[0] > ink[20]
