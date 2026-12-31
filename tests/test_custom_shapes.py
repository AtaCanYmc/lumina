"""Captions, outlines from a picture, and hanging loops."""

import cv2
import numpy as np
import pytest

from lumina import curved_lithophane, flat_lithophane
from lumina.core.image_service import read_outline
from lumina.core.preview_service import render_backlit
from lumina.core.shapes import split_corner_contacts
from lumina.core.stl_service import expected_stl_bytes
from tests.helpers import is_closed

SETTINGS = {"width_mm": 60, "resolution": 3}


@pytest.fixture
def photo(tmp_path):
    path = str(tmp_path / "photo.png")
    cv2.imwrite(path, np.full((200, 300), 128, dtype=np.uint8))
    return path


@pytest.fixture
def save_outline(tmp_path):
    def save(img, name="outline.png"):
        path = str(tmp_path / name)
        cv2.imwrite(path, img)
        return path

    return save


def ring():
    """A ring twice as wide as it is tall, away from the center of the picture."""
    img = np.full((300, 500), 255, dtype=np.uint8)
    cv2.ellipse(img, (220, 120), (200, 100), 0, 0, 360, 0, -1)
    cv2.ellipse(img, (220, 120), (80, 40), 0, 0, 360, 255, -1)
    return img


def size(mesh):
    return np.ptp(mesh.vectors.reshape(-1, 3), axis=0)


def height_map(mesh):
    """Relief points as (x, y, z), without the flat back."""
    points = mesh.vectors.reshape(-1, 3)
    return points[points[:, 2] > 0]


def test_caption_adds_a_strip_below_the_photo(photo):
    plain = flat_lithophane(photo, **SETTINGS)
    mesh = flat_lithophane(photo, caption="Ayşe & Çağrı", **SETTINGS)
    assert is_closed(mesh)
    assert size(mesh)[1] == pytest.approx(size(plain)[1] + 8, abs=0.01)

    x, y, z = height_map(mesh).T
    strip = z[(y > 2) & (y < 8) & (x > 2) & (x < 58)]
    assert strip.min() == pytest.approx(0.5)  # light background
    assert strip.max() > 2.5  # dark letters
    photo_area = z[(y > 11) & (y < 45) & (x > 2) & (x < 58)]
    assert np.ptp(photo_area) < 0.01


def test_caption_reads_like_the_photo(photo):
    """The text runs the same way as the photo, mirrored or not."""

    def ink_on_the_left(**options):
        picture = render_backlit(photo, width_mm=100, caption="I......", **options)
        strip = picture[-60:, :, 0]
        dark = strip.min() + 30 > strip
        dark[:, :20] = dark[:, -20:] = False
        dark[-20:] = False
        middle = strip.shape[1] // 2
        return dark[:, :middle].sum() > dark[:, middle:].sum()

    assert ink_on_the_left()
    assert not ink_on_the_left(mirror=True)


def test_caption_on_a_cylinder(photo):
    mesh = curved_lithophane(
        photo, angle=360, diameter_mm=30, height_mm=50, caption="2026", resolution=3
    )
    assert is_closed(mesh)
    assert size(mesh)[2] == pytest.approx(50, abs=0.01)


def test_blank_caption_changes_nothing(photo):
    plain = flat_lithophane(photo, **SETTINGS)
    assert np.array_equal(
        plain.vectors, flat_lithophane(photo, caption="  ", **SETTINGS).vectors
    )


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ({"caption": "a", "shape": "heart"}, "rectangle"),
        ({"caption": "a", "caption_height_mm": 0}, "positive"),
        ({"caption": "a", "caption_height_mm": 30, "height_mm": 40}, "half"),
        ({"loop_mm": -1}, "negative"),
        ({"loop_mm": 0.5}, "too small"),
    ],
)
def test_mistakes_are_explained(photo, options, message):
    with pytest.raises(ValueError, match=message):
        flat_lithophane(photo, **{**SETTINGS, **options})
    if message != "too small":  # The preview has more pixels per mm
        with pytest.raises(ValueError, match=message):
            render_backlit(photo, width_mm=60, **options)


def test_outline_keeps_its_proportions_and_hole(photo, save_outline):
    path = save_outline(ring())
    mesh = flat_lithophane(photo, outline_path=path, frame_thick_mm=0, **SETTINGS)
    assert is_closed(mesh)
    assert size(mesh)[:2] == pytest.approx([60, 30], abs=0.3)
    x, y, _ = height_map(mesh).T
    assert np.hypot(x - 30, y - 15).min() > 5


def test_outline_is_the_right_way_up(photo, save_outline):
    triangle = np.full((200, 200), 255, dtype=np.uint8)
    cv2.fillPoly(triangle, [np.array([[100, 10], [10, 190], [190, 190]])], 0)
    path = save_outline(triangle)
    x, y, _ = height_map(flat_lithophane(photo, outline_path=path, **SETTINGS)).T
    assert np.ptp(x[y < 5]) > 3 * np.ptp(x[y > y.max() - 5])
    picture = render_backlit(photo, outline_path=path)
    lit = picture[:, :, 2] > 100
    assert lit[-len(lit) // 4 :].sum() > 3 * lit[: len(lit) // 4].sum()


def test_transparent_outline_ignores_the_color(save_outline):
    img = np.full((100, 100, 4), 255, dtype=np.uint8)
    img[:, :, 3] = 0
    img[20:60, 10:90, 3] = 255  # white, but solid
    assert read_outline(save_outline(img)).size == (80, 40)


def test_specks_do_not_change_the_outline(save_outline):
    img = np.full((400, 400), 255, dtype=np.uint8)
    img[100:300, 100:300] = 0
    img[5, 5] = 0
    assert read_outline(save_outline(img)).size == (200, 200)


def test_unusable_outlines_are_refused(photo, save_outline):
    with pytest.raises(ValueError, match="black shape"):
        read_outline(save_outline(np.full((50, 50), 255, dtype=np.uint8)))

    apart = np.full((100, 300), 255, dtype=np.uint8)
    apart[:, :100] = apart[:, 200:] = 0
    path = save_outline(apart)
    for build in (flat_lithophane, render_backlit):
        with pytest.raises(ValueError, match="2 separate parts"):
            build(photo, outline_path=path, width_mm=60)
        with pytest.raises(ValueError, match="not both"):
            build(photo, outline_path=path, shape="heart")


def test_preview_draws_a_hole_that_only_the_mesh_can_resolve(photo):
    options = {"width_mm": 250, "height_mm": 250, "loop_mm": 0.5}
    render_backlit(photo, **options)
    assert is_closed(flat_lithophane(photo, resolution=4, **options))


@pytest.mark.parametrize("bridge_px", range(2, 40, 3))
def test_thin_bridges_never_leave_a_gap(photo, save_outline, bridge_px):
    """The model is in one piece, or refused if the bridge is too thin to print."""
    img = np.full((400, 1000), 255, dtype=np.uint8)
    img[:, :400] = img[:, 600:] = 0
    img[200 : 200 + bridge_px] = 0
    options = {"outline_path": save_outline(img), "frame_thick_mm": 0}
    try:
        mesh = flat_lithophane(photo, width_mm=50, resolution=2, **options)
    except ValueError as e:
        assert "2 separate parts" in str(e)
        assert bridge_px < 25  # 1.25 mm, more than two pixels
        return
    assert bridge_px > 5
    assert is_closed(mesh)
    assert count_parts(mesh) == 1


def count_parts(mesh):
    points = np.round(mesh.vectors.reshape(-1, 3).astype(float), 3)
    index = np.unique(points, axis=0, return_inverse=True)[1].reshape(-1, 3)
    label = np.arange(index.max() + 1)
    while True:  # Every corner takes the lowest label of its triangles
        lowest = label.copy()
        np.minimum.at(lowest, index.ravel(), np.repeat(label[index].min(axis=1), 3))
        lowest = lowest[lowest]
        if np.array_equal(lowest, label):
            return len(np.unique(label))
        label = lowest


@pytest.mark.parametrize("shape", ["rect", "circle", "heart", "ring"])
@pytest.mark.parametrize("frame", [0, 1])
def test_loop_is_open_and_on_top(photo, save_outline, shape, frame):
    options = {"width_mm": 60, "height_mm": 60, "frame_thick_mm": frame}
    if shape == "ring":
        options["outline_path"] = save_outline(ring())
    else:
        options["shape"] = shape
    plain = flat_lithophane(photo, **options)
    mesh = flat_lithophane(photo, loop_mm=4, **options)
    assert is_closed(mesh)
    assert size(mesh)[0] == pytest.approx(60, abs=0.01)
    assert 0 < size(mesh)[1] - size(plain)[1] < 9

    # The hole is where a straight line through the loop meets no plastic.
    x, y, _ = height_map(mesh).T
    top = y.max()
    center = top - 4  # 2 mm of ring and half of the hole
    distance = np.hypot(x - 30, y - center)
    assert distance.min() == pytest.approx(2, abs=0.35)


def test_corner_contacts_are_split():
    mask = np.zeros((7, 7), dtype=bool)
    mask[1:4, 1:4] = mask[3:6, 3:6] = True
    result = split_corner_contacts(mask)
    assert not result[3, 3]
    assert result.sum() == mask.sum() - 1


def test_expected_size_follows_the_outline_and_caption(photo, save_outline):
    settings = {
        "width_mm": 80,
        "height_mm": None,
        "frame_thick_mm": 1.0,
        "resolution": 5,
        "caption": "Hello",
        "caption_height_mm": 8.0,
    }
    outline = {**settings, "caption": None, "outline_path": save_outline(ring())}
    for options in (settings, outline):
        mesh = flat_lithophane(photo, **options)
        actual = 84 + 50 * len(mesh.vectors)
        assert expected_stl_bytes(photo, options) == pytest.approx(actual, rel=0.12)
