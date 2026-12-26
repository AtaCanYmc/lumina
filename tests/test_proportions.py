import struct

import cv2
import numpy as np
import pytest
from click.testing import CliRunner

from lumina import flat_lithophane, get_mesh_stats
from lumina.cli import cli
from lumina.core.image_service import crop_to_aspect, fit_dimensions, read_image


@pytest.fixture
def wide_photo(tmp_path):
    """200x100 photo with dark outer quarters and a white middle."""
    img = np.zeros((100, 200), dtype=np.uint8)
    img[:, 50:150] = 255
    path = str(tmp_path / "wide.png")
    cv2.imwrite(path, img)
    return path


def mesh_size(mesh):
    stats = get_mesh_stats(mesh)
    return stats["width_mm"], stats["height_mm"]


@pytest.mark.parametrize(
    ("photo", "width", "height", "frame", "expected"),
    [
        ((200, 100), 50, None, 0, (50, 25)),
        ((200, 100), None, 50, 0, (100, 50)),
        ((200, 100), 50, 50, 0, (50, 50)),
        # The photo area is 40 x 20 inside a 5 mm frame.
        ((200, 100), 50, None, 5, (50, 30)),
        ((200, 100), None, 30, 5, (50, 30)),
        # Neither given: fit within 100 x 150.
        ((200, 100), None, None, 0, (100, 50)),
        ((200, 300), None, None, 0, (100, 150)),
        ((100, 300), None, None, 0, (50, 150)),
    ],
)
def test_fit_dimensions(photo, width, height, frame, expected):
    assert fit_dimensions(*photo, width, height, frame) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("target", "shape"),
    [((1, 1), (100, 100)), ((2, 1), (100, 200)), ((4, 1), (50, 200))],
)
def test_crop_to_aspect(target, shape):
    assert crop_to_aspect(np.zeros((100, 200)), *target).shape == shape


def test_crop_to_aspect_keeps_center():
    img = np.arange(200)[None, :].repeat(100, axis=0)
    cropped = crop_to_aspect(img, 1, 1)
    assert cropped[0, 0] == 50
    assert cropped[0, -1] == 149


def test_missing_dimension_follows_photo(wide_photo):
    options = {"frame_thick_mm": 0, "resolution": 2}
    assert mesh_size(
        flat_lithophane(wide_photo, width_mm=40, **options)
    ) == pytest.approx((40, 20), abs=1)
    assert mesh_size(
        flat_lithophane(wide_photo, height_mm=20, **options)
    ) == pytest.approx((40, 20), abs=1)


def test_both_dimensions_stretch_unless_cropped(wide_photo):
    options = {
        "width_mm": 20,
        "height_mm": 20,
        "frame_thick_mm": 0,
        "resolution": 2,
        "max_thickness": 3.0,
    }
    stretched = flat_lithophane(wide_photo, **options)
    cropped = flat_lithophane(wide_photo, crop=True, **options)

    assert mesh_size(stretched) == mesh_size(cropped)
    assert stretched.z.max() == pytest.approx(3.0)
    # Only the white middle survives the crop, so nothing is thick.
    assert cropped.z.max() == pytest.approx(0.5)


@pytest.mark.parametrize("size", [{"width_mm": 0}, {"height_mm": -5}])
def test_invalid_single_dimension(wide_photo, size):
    with pytest.raises(ValueError, match="positive"):
        flat_lithophane(wide_photo, **size)


def test_frame_too_large_for_derived_height(wide_photo):
    with pytest.raises(ValueError, match="too large"):
        flat_lithophane(wide_photo, width_mm=10, frame_thick_mm=6)


def test_read_image_applies_exif_rotation(tmp_path):
    jpeg = cv2.imencode(".jpg", np.zeros((20, 40, 3), np.uint8))[1].tobytes()
    # Minimal EXIF block with Orientation = 6 (rotate 90 degrees clockwise).
    exif = b"Exif\0\0MM\0*\0\0\0\x08" + struct.pack(
        ">HHHIHHI", 1, 0x0112, 3, 1, 6, 0, 0
    )
    segment = b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif
    path = tmp_path / "phone.jpg"
    path.write_bytes(jpeg[:2] + segment + jpeg[2:])

    assert read_image(str(path), is_grayscale=True).shape == (40, 20)


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["-w", "40"], "40.5 × 20.5 mm"),
        (["-w", "20", "-h", "20", "--crop"], "20.5 × 20.5 mm"),
    ],
)
def test_cli_reports_final_size(wide_photo, args, expected):
    base = ["flat", wide_photo, "--frame-thick", "0", "-r", "4"]
    result = CliRunner().invoke(cli, base + args)
    assert result.exit_code == 0, result.output
    assert expected in result.output
