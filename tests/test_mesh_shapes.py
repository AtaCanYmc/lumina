import cv2
import numpy as np
import pytest

from lumina import (
    curved_lithophane,
    flat_lithophane,
    nightlight_mount,
    tealight_base,
)
from lumina.core.stl_service import create_solid_lithophane
from tests.helpers import is_closed, volume

PHOTO = "assets/images/example_input.jpg"


@pytest.fixture
def half_dark(tmp_path):
    """A photo that is black on the left and white on the right."""
    image = np.full((40, 80), 255, dtype=np.uint8)
    image[:, :40] = 0
    path = str(tmp_path / "half.png")
    cv2.imwrite(path, image)
    return path


def points_of(mesh):
    return mesh.vectors.reshape(-1, 3)


# --- Flat back -------------------------------------------------------------


@pytest.mark.parametrize("shape", ["rect", "circle", "heart"])
@pytest.mark.parametrize("frame", [0, 2])
def test_flat_mesh_is_closed_with_a_light_back(shape, frame):
    mesh = flat_lithophane(
        PHOTO, 40, 40, shape=shape, frame_thick_mm=frame, resolution=3
    )
    assert is_closed(mesh)
    assert volume(mesh) > 0

    on_back = (mesh.vectors[:, :, 2] == 0).all(axis=1).sum()
    assert on_back < len(mesh.vectors) * 0.1


def test_flat_back_covers_the_whole_outline():
    mesh = flat_lithophane(PHOTO, 30, 30, shape="heart", resolution=3)
    a, b, c = (mesh.vectors[:, i].astype(float) for i in range(3))
    # Signed area seen from above: the back must cancel out the front.
    ab, ac = b - a, c - a
    area = (ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) / 2
    on_back = (mesh.vectors[:, :, 2] == 0).all(axis=1)
    assert (area[on_back] < 0).all()
    assert -area[on_back].sum() == pytest.approx(area[~on_back].sum(), rel=1e-4)


def test_mesh_with_a_hole_and_separate_parts_is_closed():
    mask = np.ones((12, 20), dtype=bool)
    mask[4:7, 4:7] = False  # hole
    mask[:, 12] = False  # two parts
    x, y = np.meshgrid(np.arange(20.0), np.arange(12.0))
    mesh = create_solid_lithophane(np.fliplr(x), y, np.full(mask.shape, 2.0), mask)
    assert is_closed(mesh)


# --- Mirror ----------------------------------------------------------------


@pytest.mark.parametrize("mirror, dark_on_left", [(False, False), (True, True)])
def test_mirror_makes_the_relief_side_read_correctly(half_dark, mirror, dark_on_left):
    mesh = flat_lithophane(
        half_dark, 40, 20, frame_thick_mm=0, resolution=2, mirror=mirror
    )
    points = points_of(mesh)
    thick = points[points[:, 2] > 2.9]  # dark areas, seen from above
    assert (thick[:, 0].mean() < 20) == dark_on_left


@pytest.mark.parametrize("mirror, dark_on_left", [(False, True), (True, False)])
def test_curved_reads_correctly_from_the_outside(half_dark, mirror, dark_on_left):
    mesh = curved_lithophane(
        half_dark, 40, 20, frame_thick_mm=0, resolution=2, mirror=mirror
    )
    points = points_of(mesh)
    radius = 40 / np.radians(120)
    thick = points[np.hypot(points[:, 0], points[:, 1]) > radius + 2.9]
    assert (thick[:, 0].mean() < 0) == dark_on_left  # seen from -y, x runs right


# --- Curved ----------------------------------------------------------------


@pytest.mark.parametrize("angle", [10, 120, 270, 359, 360])
@pytest.mark.parametrize("frame", [0, 1.5])
def test_curved_mesh_is_closed(angle, frame):
    mesh = curved_lithophane(
        PHOTO, 60, 40, angle=angle, frame_thick_mm=frame, resolution=2
    )
    assert is_closed(mesh)
    assert volume(mesh) > 0


def test_curved_size_and_wall():
    mesh = curved_lithophane(
        PHOTO, angle=360, diameter_mm=50, height_mm=40, resolution=2
    )
    points = points_of(mesh)
    distance = np.hypot(points[:, 0], points[:, 1])
    assert distance.min() == pytest.approx(25, abs=1e-3)
    assert points[:, 2].min() == 0
    assert points[:, 2].max() == pytest.approx(40)
    # Image up to 3 mm thick, plus a 2 mm rim
    assert distance.max() == pytest.approx(25 + 3 + 2, abs=0.1)


def test_cylinder_has_rims_but_no_strip_at_the_seam(tmp_path):
    path = str(tmp_path / "white.png")
    cv2.imwrite(path, np.full((40, 80), 255, dtype=np.uint8))
    mesh = curved_lithophane(path, 100, 30, angle=360, resolution=2)
    points = points_of(mesh)
    middle = points[np.abs(points[:, 2] - 15) < 5]
    thickness = np.hypot(middle[:, 0], middle[:, 1]) - 100 / (2 * np.pi)
    assert thickness.max() == pytest.approx(0.5, abs=1e-3)


def test_curved_keeps_photo_proportions(half_dark):
    cylinder = curved_lithophane(half_dark, 100, angle=360, resolution=1)
    assert points_of(cylinder)[:, 2].max() == pytest.approx(52)  # 100 / 2 + rims
    panel = curved_lithophane(half_dark, 100, resolution=1)
    assert points_of(panel)[:, 2].max() == pytest.approx(51)  # 98 / 2 + frame


@pytest.mark.parametrize(
    "settings",
    [
        {"angle": 5},
        {"angle": 361},
        {"width_mm": 50, "diameter_mm": 50},
        {"diameter_mm": 0},
        {"min_thickness": 0},
        {"frame_height_mm": -1},
        {"width_mm": 50, "height_mm": 2},  # no room inside the frame
        {"width_mm": 1, "height_mm": 20, "frame_thick_mm": 0, "resolution": 1},
    ],
)
def test_curved_rejects_invalid_settings(settings):
    with pytest.raises(ValueError):
        curved_lithophane(PHOTO, **settings)


# --- Accessories -----------------------------------------------------------


def test_tealight_base_fits_the_shade_and_the_light():
    mesh = tealight_base(80, light_diameter_mm=38, tolerance_mm=0.4)
    assert is_closed(mesh)
    points = points_of(mesh)
    radius = np.round(np.hypot(points[:, 0], points[:, 1]), 3)
    # center, recess, plug, lip
    assert np.unique(radius).tolist() == pytest.approx([0, 19.4, 39.6, 46])
    assert volume(mesh) > 0


def test_tealight_base_rejects_a_shade_that_is_too_small():
    # 38 mm light, 0.3 mm gaps and 2 mm walls: 43.2 mm
    with pytest.raises(ValueError, match="at least 43.2 mm"):
        tealight_base(43)
    assert is_closed(tealight_base(43.3))


@pytest.mark.parametrize("socket, width", [(15, 30), (30, 40), (45, 80)])
def test_nightlight_mount_is_closed(socket, width):
    mesh = nightlight_mount(socket, panel_thickness_mm=4, width_mm=width)
    assert is_closed(mesh)
    assert volume(mesh) > 0


def test_nightlight_mount_dimensions():
    mesh = nightlight_mount(30, panel_thickness_mm=5, tolerance_mm=0.5)
    points = points_of(mesh).astype(float)
    distance = np.hypot(points[:, 0], points[:, 1])
    assert distance.min() == pytest.approx(15.5, abs=1e-3)
    # The slot floor is the only surface at 2 mm: 5 mm panel plus 2 x 0.5 mm
    floor = mesh.vectors[(np.abs(mesh.vectors[:, :, 2] - 2) < 1e-6).all(axis=1)]
    assert np.ptp(floor[:, :, 1]) == pytest.approx(6, abs=1e-3)


@pytest.mark.parametrize(
    "build, settings",
    [
        (tealight_base, {"shade_diameter_mm": 0}),
        (tealight_base, {"shade_diameter_mm": 80, "tolerance_mm": -1}),
        (nightlight_mount, {"socket_diameter_mm": 0}),
        (nightlight_mount, {"socket_diameter_mm": 30, "tolerance_mm": -1}),
        (nightlight_mount, {"socket_diameter_mm": 30, "width_mm": 10}),
    ],
)
def test_accessories_reject_invalid_sizes(build, settings):
    with pytest.raises(ValueError):
        build(**settings)
