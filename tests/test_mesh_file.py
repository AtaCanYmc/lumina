import numpy as np
import pytest

from lumina import (
    curved_lithophane,
    filament_test_tile,
    flat_lithophane,
    generate_viewer_html,
    save_mesh,
    tealight_base,
)
from tests.helpers import is_closed, read_3mf, volume

PHOTO = "assets/images/example_input.jpg"


@pytest.mark.parametrize(
    "build",
    [
        lambda: flat_lithophane(PHOTO, width_mm=40, resolution=3, shape="heart"),
        lambda: curved_lithophane(PHOTO, width_mm=120, angle=360, resolution=2),
        lambda: tealight_base(60),
        filament_test_tile,
    ],
    ids=["heart", "cylinder", "base", "tile"],
)
def test_3mf_holds_the_same_model(tmp_path, build):
    mesh = build()
    path = tmp_path / "new" / "model.3mf"
    save_mesh(mesh, str(path))
    result, unit = read_3mf(path)

    assert unit == "millimeter"
    assert is_closed(result)
    assert volume(result) == pytest.approx(volume(mesh), rel=1e-3)
    assert np.allclose(result.max_ - result.min_, mesh.max_ - mesh.min_, atol=0.002)
    assert np.allclose(result.min_, 0)


def test_3mf_is_much_smaller(tmp_path):
    mesh = flat_lithophane(PHOTO, width_mm=60)
    for name in ("a.stl", "a.3MF"):
        save_mesh(mesh, str(tmp_path / name))
    stl, small = ((tmp_path / n).stat().st_size for n in ("a.stl", "a.3MF"))
    assert small < stl / 3


def test_viewer_explains_that_it_needs_an_stl(tmp_path):
    path = str(tmp_path / "a.3mf")
    save_mesh(tealight_base(60), path)
    with pytest.raises(ValueError, match="STL files only"):
        generate_viewer_html(path)
