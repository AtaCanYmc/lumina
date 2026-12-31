import cv2
import numpy as np
import pytest

from lumina import filament_test_tile, flat_lithophane, measure_absorption
from lumina.core.filament_service import TILE_STEPS_MM
from lumina.core.image_service import adjust_tones, crop_to_aspect, match_filament
from lumina.core.preview_service import render_backlit
from tests.helpers import is_closed

RAMP = np.tile(np.arange(256, dtype=np.uint8), (64, 1))


@pytest.mark.parametrize("x, expected", [(0, 0), (0.5, 50), (1, 100)])
def test_crop_position(x, expected):
    img = np.tile(np.arange(200), (100, 1))
    assert crop_to_aspect(img, 1, 1, x=x)[0, 0] == expected
    assert crop_to_aspect(img.T, 1, 1, y=x)[0, 0] == expected


def test_crop_position_reaches_the_model(tmp_path):
    path = str(tmp_path / "half.png")
    half = np.zeros((50, 100), dtype=np.uint8)
    half[:, 50:] = 255  # black on the left, white on the right
    cv2.imwrite(path, half)
    size = {"width_mm": 20, "height_mm": 20, "crop": True, "frame_thick_mm": 0}
    left = flat_lithophane(path, crop_x=0, **size)
    right = flat_lithophane(path, crop_x=1, **size)
    assert left.max_[2] == pytest.approx(3.0)
    assert right.max_[2] == pytest.approx(0.5)


def test_brightness_and_contrast():
    assert adjust_tones(RAMP, 0, 0) is RAMP
    assert adjust_tones(RAMP, 40, 0).mean() > RAMP.mean() / 255
    assert adjust_tones(RAMP, 0, 50).std() > RAMP.std() / 255
    assert np.allclose(adjust_tones(RAMP, 0, -100), 0.5)
    changed = adjust_tones(RAMP / 255, 100, 100)
    assert changed.min() >= 0 and changed.max() <= 1


@pytest.mark.parametrize("absorption", [0.4, 1.2, 3.0])
def test_filament_makes_light_follow_the_photo(absorption):
    relief = (1 - match_filament(RAMP, absorption, 2.5)) * 2.5
    assert relief[0, 0] == pytest.approx(2.5)
    assert relief[0, 255] == pytest.approx(0)
    light = np.exp(-absorption * relief[0])
    # Straight line between the light of the thickest and the thinnest part
    scaled = (light - light[0]) / (light[-1] - light[0])
    assert np.allclose(scaled, (RAMP[0] / 255) ** 2.2, atol=1e-9)


@pytest.mark.parametrize(
    "option",
    [
        {"crop_x": 1.5, "crop": True},
        {"brightness": 101},
        {"contrast": -101},
        {"absorption_per_mm": 0},
    ],
)
def test_edits_out_of_range_are_refused(option):
    with pytest.raises(ValueError):
        render_backlit(RAMP, **option)


def test_tile_has_the_steps_it_names():
    tile = filament_test_tile()
    assert is_closed(tile)
    assert set(np.unique(tile.y.round(3))) == {0.0, *TILE_STEPS_MM}
    assert tile.min_[2] == 0


def tile_photo(path, absorption, exposure=0.95, flip=False):
    """Draws what a camera sees of a lit tile, with a little noise."""
    light = exposure * np.exp(-absorption * (np.array(TILE_STEPS_MM) - 0.5))
    levels = np.repeat(255 * light ** (1 / 2.2), 60)
    noise = np.random.default_rng(1).normal(0, 2, (120, levels.size))
    photo = np.clip(levels + noise, 0, 255).astype(np.uint8)
    cv2.imwrite(str(path), photo[:, ::-1] if flip else photo)
    return str(path)


@pytest.mark.parametrize("absorption", [0.4, 1.2, 2.5])
@pytest.mark.parametrize("exposure, flip", [(0.95, False), (0.6, True)])
def test_measured_absorption(tmp_path, absorption, exposure, flip):
    path = tile_photo(tmp_path / "tile.png", absorption, exposure, flip)
    assert measure_absorption(path) == pytest.approx(absorption, rel=0.07)


@pytest.mark.parametrize(
    "photo, message",
    [
        (np.full((60, 400), 255, np.uint8), "Fewer than 4"),
        (np.full((60, 400), 120, np.uint8), "evenly"),
        (np.full((4, 40), 120, np.uint8), "too small"),
    ],
)
def test_unusable_tile_photos_are_refused(tmp_path, photo, message):
    path = str(tmp_path / "tile.png")
    cv2.imwrite(path, photo)
    with pytest.raises(ValueError, match=message):
        measure_absorption(path)
