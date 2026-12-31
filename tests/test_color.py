import zipfile
from xml.etree import ElementTree

import cv2
import numpy as np
import pytest
from click.testing import CliRunner

from lumina import (
    color_lithophane,
    color_test_tile,
    measure_color_absorption,
    save_color_3mf,
)
from lumina.cli import cli
from lumina.core.color_service import (
    BASE_MM,
    TILE_CELL_MM,
    absorption_matrix,
    color_light,
    expected_color_bytes,
    plan_colors,
    render_color,
)
from tests.helpers import is_manifold, volume

PHOTO = "assets/images/example_input.jpg"
STACK_MM = BASE_MM + 17 * 0.12
CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
BGR = {
    "red": (0, 0, 255),
    "green": (0, 255, 0),
    "blue": (255, 0, 0),
    "gray": (128, 128, 128),
    "white": (255, 255, 255),
    "black": (0, 0, 0),
}


def layers_for(color):
    """Layers of yellow, magenta and cyan for an evenly colored photo."""
    photo = np.full((5, 5, 3), BGR[color]) / 255
    return plan_colors(photo, 0.09, absorption_matrix(4.0), 5, 0.12)[2, 2].tolist()


@pytest.fixture
def halves(tmp_path):
    """A photo with red on the left and blue on the right."""
    photo = np.zeros((60, 80, 3), dtype=np.uint8)
    photo[:, :40] = BGR["red"]
    photo[:, 40:] = BGR["blue"]
    path = tmp_path / "halves.png"
    cv2.imwrite(str(path), photo)
    return str(path)


def test_every_part_is_closed_and_in_its_place():
    parts = color_lithophane(PHOTO, width_mm=30, resolution=3)
    assert list(parts) == ["white", "yellow", "magenta", "cyan", "relief"]
    assert all(is_manifold(part) for part in parts.values())

    white = parts["white"].vectors
    low, high = white.min(axis=(0, 1)), white.max(axis=(0, 1))
    assert low == pytest.approx([0, 0, 0], abs=1e-4)
    assert high[0] == pytest.approx(30, abs=1e-3)
    assert high[2] == pytest.approx(STACK_MM, abs=1e-3)
    relief = parts["relief"].vectors[:, :, 2]
    assert relief.min() == pytest.approx(STACK_MM, abs=1e-3)
    assert relief.max() == pytest.approx(STACK_MM + 2.4, abs=1e-3)

    # The colors stay between the base and the relief, in their own layers.
    for number, name in enumerate(["yellow", "magenta", "cyan"]):
        z = parts[name].vectors[:, :, 2]
        start = BASE_MM + number * 6 * 0.12
        assert z.min() == pytest.approx(start, abs=1e-4)
        assert z.max() <= start + 5 * 0.12 + 1e-4


def test_the_tile_is_a_full_block():
    parts = color_test_tile()
    total = sum(volume(part) for part in parts.values())
    size = parts["white"].vectors.max(axis=(0, 1))
    assert size == pytest.approx([60, 30, STACK_MM + 0.36], abs=1e-3)
    assert total == pytest.approx(np.prod(size), rel=1e-4)
    # 0 to 5 layers in six fields
    expected = 15 * 0.12 * TILE_CELL_MM**2
    for name in ("yellow", "magenta", "cyan"):
        assert volume(parts[name]) == pytest.approx(expected, rel=1e-3)


@pytest.mark.parametrize(
    "color, used",
    [
        ("red", [True, True, False]),
        ("green", [True, False, True]),
        ("blue", [False, True, True]),
        ("gray", [False, False, False]),
        ("white", [False, False, False]),
        ("black", [False, False, False]),
    ],
)
def test_colors_use_the_right_filaments(color, used):
    assert [count > 0 for count in layers_for(color)] == used


def test_gray_needs_no_color_when_filaments_differ_in_strength():
    gray = np.linspace(0, 1, 36).reshape(6, 6, 1).repeat(3, axis=2)
    assert not plan_colors(
        gray, 0.09, absorption_matrix((3.0, 4.5, 2.0)), 5, 0.12
    ).any()


def test_parts_never_touch_at_an_edge_only(tmp_path):
    # Quadrants meet at a corner. The noise makes every other kind of contact.
    photo = np.random.default_rng(1).integers(0, 256, (80, 80, 3), dtype=np.uint8)
    photo[:40, :40] = photo[40:, 40:] = BGR["red"]
    photo[:20, 40:60] = photo[20:40, 60:] = BGR["white"]
    path = tmp_path / "quadrants.png"
    cv2.imwrite(str(path), photo)
    parts = color_lithophane(str(path), width_mm=42, resolution=2, frame_thick_mm=1)
    assert len(parts) == 5
    assert all(is_manifold(part) for part in parts.values())


def test_size_estimate(monkeypatch, halves):
    settings = {
        "width_mm": 60,
        "height_mm": None,
        "frame_thick_mm": 2.0,
        "resolution": 5,
    }
    parts = color_lithophane(PHOTO, **settings)
    size = sum(50 * len(part) for part in parts.values())
    assert size < expected_color_bytes(PHOTO, settings) < 1.6 * size

    monkeypatch.setattr("lumina.cli.is_interactive", lambda: True)
    command = ["color", halves, "-w", "300", "-r", "10"]
    result = CliRunner().invoke(cli, command, input="n\n")
    assert result.exit_code == 1 and "very large STL" in result.output


def test_noise_in_the_shadows_stays_colorless():
    noise = np.random.default_rng(1).uniform(0, 0.08, (40, 40, 3))
    assert not plan_colors(noise, 0.09, absorption_matrix(4.0), 5, 0.12).any()


def test_rows_mix_the_colors_between_two_steps():
    # 1.5 layers of yellow
    absorption = absorption_matrix(4.0)
    light = color_light(np.array([1.5, 0, 0]), absorption, 0.12)
    photo = np.tile(light ** (1 / 2.2), (6, 6, 1))
    yellow = plan_colors(photo, 0.0, absorption, 5, 0.12)[:, :, 0]
    assert yellow.mean() == 1.5
    assert (yellow == yellow[:, :1]).all()


def test_colors_are_on_the_side_of_the_photo_they_came_from(halves):
    def middle(part):
        return part.vectors[:, :, 0].mean()

    # Read from the smooth side, the left of the photo is at large x.
    parts = color_lithophane(halves, width_mm=40, resolution=3)
    assert middle(parts["yellow"]) > 20 > middle(parts["cyan"])
    mirrored = color_lithophane(halves, width_mm=40, resolution=3, mirror=True)
    assert middle(mirrored["yellow"]) < 20 < middle(mirrored["cyan"])


def test_the_picture_shows_the_colors(halves):
    picture = render_color(halves, size_px=200)
    height, width = picture.shape[:2]
    left = picture[height // 2, width // 4].astype(int)
    right = picture[height // 2, 3 * width // 4].astype(int)
    assert left[2] > 2 * left[0]
    assert right[0] > 1.5 * right[2]


def test_a_gray_photo_needs_only_white(tmp_path):
    path = tmp_path / "gray.png"
    cv2.imwrite(str(path), np.full((40, 40), 120, dtype=np.uint8))
    parts = color_lithophane(str(path), width_mm=20, resolution=2)
    assert list(parts) == ["white", "relief"]


def test_no_frame(halves):
    parts = color_lithophane(halves, width_mm=20, resolution=3, frame_thick_mm=0)
    assert all(is_manifold(part) for part in parts.values())
    assert parts["white"].vectors[:, :, 0].max() == pytest.approx(20, abs=1e-3)


def test_3mf_gives_each_part_its_filament(tmp_path, halves):
    parts = color_lithophane(halves, width_mm=20, resolution=2)
    del parts["yellow"]
    path = tmp_path / "color.3mf"
    save_color_3mf(parts, path)
    with zipfile.ZipFile(path) as package:
        model = ElementTree.fromstring(package.read("3D/3dmodel.model"))
        table = ElementTree.fromstring(package.read("Metadata/model_settings.config"))

    objects = {item.get("id"): item for item in model.iter(f"{CORE}object")}
    whole = model.find(f"{CORE}build/{CORE}item").get("objectid")
    joined = [c.get("objectid") for c in objects[whole].iter(f"{CORE}component")]
    assert [objects[id].get("name") for id in joined] == [
        "white",
        "magenta",
        "cyan",
        "relief",
    ]

    # Slots do not move up when a color is missing.
    slots = {
        part.get("id"): part.find("metadata[@key='extruder']").get("value")
        for part in table.iter("part")
    }
    assert [slots[id] for id in joined] == ["1", "3", "4", "1"]

    # Parts keep their place relative to each other.
    for id, name in zip(joined, parts):
        lowest = min(float(v.get("z")) for v in objects[id].iter(f"{CORE}vertex"))
        assert lowest == pytest.approx(parts[name].vectors[:, :, 2].min(), abs=1e-3)


def test_color_needs_3mf(tmp_path):
    with pytest.raises(ValueError, match="3mf"):
        save_color_3mf(color_test_tile(), tmp_path / "tile.stl")


@pytest.mark.parametrize(
    "setting",
    [
        {"color_layers": 0},
        {"color_layers": 2.5},
        {"layer_mm": 1},
        {"color_absorption": 0},
        {"absorption_per_mm": -1},
    ],
)
def test_bad_settings_are_refused(setting):
    with pytest.raises(ValueError):
        color_lithophane(PHOTO, width_mm=20, resolution=1, **setting)


WHITE = 1.2


def tile_photo(path, absorption, exposure):
    """Draws the lit tile as a camera would see it."""
    color_mm = np.arange(6) * 0.12
    light = np.ones((3, 6, 3))
    for row, (channel, strength) in enumerate(zip([2, 1, 0], absorption)):
        # A colored layer takes the place of a white one.
        light[row, :, channel] = np.exp(-(strength - WHITE) * color_mm)
    light *= exposure
    pixels = np.rint(np.clip(light, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    pixels = cv2.resize(pixels, (600, 300), interpolation=cv2.INTER_NEAREST)
    noise = np.random.default_rng(1).normal(0, 3, pixels.shape)
    cv2.imwrite(str(path), np.clip(pixels + noise, 0, 255).astype(np.uint8))


@pytest.mark.parametrize("exposure", [0.5, 0.9])
def test_reading_the_tile_finds_each_filament(tmp_path, exposure):
    path = tmp_path / "tile.png"
    tile_photo(path, (3.0 + WHITE, 4.5 + WHITE, 2.0 + WHITE), exposure)
    measured = measure_color_absorption(str(path))
    assert measured == pytest.approx((3.0, 4.5, 2.0), rel=0.1)


def test_reading_an_upside_down_tile_fails(tmp_path):
    path = tmp_path / "tile.png"
    tile_photo(path, (4.0, 4.0, 4.0), 0.9)
    cv2.imwrite(str(path), cv2.rotate(cv2.imread(str(path)), cv2.ROTATE_180))
    with pytest.raises(ValueError, match="cyan"):
        measure_color_absorption(str(path))


def test_commands(tmp_path, halves):
    runner = CliRunner()
    output, picture = tmp_path / "a.3mf", tmp_path / "a.png"
    result = runner.invoke(
        cli,
        ["color", halves, "-w", "20", "-r", "2", "-o", str(output)]
        + ["--picture", str(picture), "--color-absorption", "3", "4", "5"],
    )
    assert result.exit_code == 0, result.output
    assert "white, yellow, magenta, cyan" in result.output
    assert output.exists() and picture.exists()

    refused = runner.invoke(cli, ["color", halves, "-o", str(tmp_path / "a.stl")])
    assert refused.exit_code == 1 and "3mf" in refused.output

    tile = tmp_path / "tile.3mf"
    assert runner.invoke(cli, ["color-tile", "-o", str(tile)]).exit_code == 0
    assert tile.exists()

    photo = tmp_path / "tile.png"
    tile_photo(photo, (4.0, 4.0, 4.0), 0.9)
    result = runner.invoke(cli, ["read-color-tile", str(photo)])
    assert result.exit_code == 0 and "--color-absorption" in result.output
