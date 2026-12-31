"""Every supported photo format must give the same relief as a plain 8-bit file."""

import shutil
import sys

import numpy as np
import pytest

from lumina import flat_lithophane
from lumina.core.image_service import PHOTO_SUFFIXES, read_image, write_image

GRADIENT = np.tile(np.arange(256, dtype=np.uint8), (100, 1))
HEIC = "tests/data/dark_left.heic"


def save(path, img):
    write_image(str(path), img)
    return str(path)


def test_16_bit_photo_gives_the_same_mesh(tmp_path):
    options = {"width_mm": 40, "resolution": 2}
    plain = flat_lithophane(save(tmp_path / "8.png", GRADIENT), **options)
    deep = save(tmp_path / "16.png", GRADIENT.astype(np.uint16) * 257)
    np.testing.assert_array_equal(
        flat_lithophane(deep, **options).vectors, plain.vectors
    )


@pytest.mark.parametrize("depth", [np.uint8, np.uint16])
def test_partial_transparency_blends_into_white(tmp_path, depth):
    limit = np.iinfo(depth).max
    img = np.zeros((10, 256, 4), dtype=depth)  # black, fading in from the left
    img[:, :, 3] = np.arange(256) * (limit // 255)
    gray = read_image(save(tmp_path / "fade.png", img), is_grayscale=True)
    np.testing.assert_array_equal(gray[0], 255 - np.arange(256))


def test_float_tiff(tmp_path):
    path = save(tmp_path / "float.tiff", GRADIENT.astype(np.float32) / 255)
    np.testing.assert_array_equal(read_image(path, is_grayscale=True), GRADIENT)


@pytest.mark.parametrize("suffix", [".png", ".tiff", ".bmp"])
def test_grayscale_photo_reads_as_color(tmp_path, suffix):
    path = save(tmp_path / f"gray{suffix}", GRADIENT)
    assert read_image(path, is_grayscale=False).shape == (100, 256, 3)


def test_non_ascii_path(tmp_path):
    path = save(tmp_path / "çiçek ş 写真.png", GRADIENT)
    np.testing.assert_array_equal(read_image(path, is_grayscale=True), GRADIENT)


def test_heic_photo():
    pytest.importorskip("pi_heif")
    gray = read_image(HEIC, is_grayscale=True)
    assert gray.shape == (64, 96)
    assert gray[:, :40].mean() < 10 and gray[:, 56:].mean() > 245

    # Red on the top half only shows up in the right channel order.
    color = read_image(HEIC, is_grayscale=False)
    blue, _, red = color[5, 48].astype(int)
    assert red > blue + 100


def test_heic_without_the_extra_says_what_to_do(monkeypatch):
    monkeypatch.setitem(sys.modules, "pi_heif", None)
    with pytest.raises(ValueError, match=r"lumina-tools\[heic\].*JPG"):
        read_image(HEIC, is_grayscale=True)


def test_damaged_heic(tmp_path):
    pytest.importorskip("pi_heif")
    path = tmp_path / "damaged.heic"
    shutil.copy(HEIC, path)
    path.write_bytes(path.read_bytes()[:200])
    with pytest.raises(ValueError, match="corrupted"):
        read_image(str(path), is_grayscale=True)


def test_empty_file(tmp_path):
    path = tmp_path / "empty.jpg"
    path.touch()
    with pytest.raises(ValueError, match="corrupted"):
        read_image(str(path), is_grayscale=True)


def test_suffixes_are_lowercase():
    assert all(s == s.lower() and s.startswith(".") for s in PHOTO_SUFFIXES)
