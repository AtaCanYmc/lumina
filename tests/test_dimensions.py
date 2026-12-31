import os

import numpy as np
import pytest
from click.testing import CliRunner

from lumina import cli, curved_lithophane, flat_lithophane
from lumina.core.stl_service import estimate_stl_bytes, image_to_flat_stl
from lumina.core.viewer import mesh_volume
from tests.helpers import is_closed

PHOTO = "assets/images/example_input.jpg"


def size(mesh):
    return mesh.max_ - mesh.min_


@pytest.mark.parametrize("shape", ["rect", "circle", "heart"])
@pytest.mark.parametrize("frame", [0, 1, 2.5])
@pytest.mark.parametrize("resolution", [2, 3])
def test_flat_mesh_has_the_requested_size(shape, frame, resolution):
    mesh = flat_lithophane(
        PHOTO, 60, 45, shape=shape, frame_thick_mm=frame, resolution=resolution
    )
    np.testing.assert_allclose(size(mesh)[:2], (60, 45), atol=0.01)
    np.testing.assert_allclose(mesh.min_, 0, atol=0.01)
    assert is_closed(mesh)


def test_curved_mesh_has_the_requested_height():
    mesh = curved_lithophane(PHOTO, 60, 45, resolution=2)
    assert size(mesh)[2] == pytest.approx(45, abs=0.01)


def test_shape_too_small_for_the_resolution():
    with pytest.raises(ValueError, match="too small"):
        image_to_flat_stl(np.zeros((1, 1)), 3.0, 0.5, 0, resolution=1, shape="circle")


@pytest.mark.parametrize("shape", ["rect", "circle", "heart"])
def test_estimated_file_size(tmp_path, shape):
    path = tmp_path / "out.stl"
    flat_lithophane(PHOTO, 80, 80, shape=shape, resolution=4).save(str(path))
    estimate = estimate_stl_bytes(80, 80, 4, shape)
    assert estimate == pytest.approx(os.path.getsize(path), rel=0.06)


@pytest.fixture
def low_limit(monkeypatch):
    monkeypatch.setattr(cli, "LARGE_STL_BYTES", 1000)


def run(monkeypatch, *args, interactive=True, answer="n\n"):
    monkeypatch.setattr(cli, "is_interactive", lambda: interactive)
    return CliRunner().invoke(cli.cli, [str(a) for a in args], input=answer)


@pytest.mark.parametrize(
    ("options", "interactive", "answer", "written"),
    [
        ([], True, "n\n", False),
        ([], True, "y\n", True),
        (["--yes"], True, "", True),
        # Scripts have nobody to ask, so they only get the warning.
        ([], False, "", True),
    ],
)
def test_large_file_asks_first(
    low_limit, monkeypatch, tmp_path, options, interactive, answer, written
):
    out = tmp_path / "out.stl"
    args = ["flat", PHOTO, "-w", 20, "-r", 1, "-o", out, *options]
    result = run(monkeypatch, *args, interactive=interactive, answer=answer)
    assert "very large STL" in result.output
    assert out.exists() is written
    assert (result.exit_code == 0) is written


def test_normal_file_does_not_ask(monkeypatch, tmp_path):
    args = ["flat", PHOTO, "-w", 20, "-r", 1, "-o", tmp_path / "out.stl"]
    result = run(monkeypatch, *args)
    assert result.exit_code == 0, result.output
    assert "Expected file size" in result.output
    assert "very large" not in result.output


def test_batch_asks_once(low_limit, monkeypatch, tmp_path):
    for name in ("a.jpg", "b.jpg"):
        (tmp_path / name).write_bytes(open(PHOTO, "rb").read())
    result = run(monkeypatch, "batch", tmp_path, "-w", 20, "-r", 1)
    assert result.exit_code != 0
    assert result.output.count("very large STL") == 1
    assert not list(tmp_path.glob("*.stl"))


def test_cylinder_estimate_uses_the_diameter():
    settings = {"width_mm": None, "height_mm": 50, "diameter_mm": 100 / np.pi}
    settings |= {"angle": 360, "resolution": 2, "frame_thick_mm": 1}
    assert cli.expected_stl_bytes(PHOTO, settings) == pytest.approx(
        estimate_stl_bytes(100, 50, 2), rel=1e-6
    )


@pytest.mark.parametrize("chunk", [1000, 1_000_000])
def test_mesh_volume_matches_numpy_stl(chunk):
    mesh = curved_lithophane(PHOTO, 60, 45, resolution=2)
    expected = mesh.get_mass_properties()[0]
    assert mesh_volume(mesh.vectors, chunk) == pytest.approx(expected, rel=1e-4)
