import math

import cv2
import numpy as np

from .image_service import GAMMA, prepare_photo, to_unit_range
from .shapes import ShapeFactory

# How strongly plastic dims light per mm. Typical for white PLA, not measured.
ABSORPTION_PER_MM = 1.2
LAMP_BGR = np.array([190, 225, 255])  # warm white
BACKGROUND_BGR = (40, 31, 26)


def render_backlit(
    photo: str | np.ndarray,
    width_mm: float | None = None,
    height_mm: float | None = None,
    frame_thick_mm: float = 1.0,
    min_thickness: float = 0.5,
    max_thickness: float = 3.0,
    shape: str = "rect",
    angle: float | None = None,
    diameter_mm: float | None = None,
    crop: bool = False,
    normalize: bool = False,
    enhance: bool = False,
    mirror: bool = False,
    crop_x: float = 0.5,
    crop_y: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    absorption_per_mm: float | None = None,
    size_px: int = 800,
) -> np.ndarray:
    """Draws a lithophane as it would look with a lamp behind it.

    Uses the same image steps as the mesh, without building one. Curved shapes
    are drawn unrolled. The photo is a path, or a grayscale image that was already
    read. Without absorption_per_mm, the light is that of a typical white PLA.

    Returns:
        np.ndarray: BGR uint8 image whose longest side is about size_px.
    """
    # Refuse what curved_lithophane refuses, so a preview never shows a model that
    # cannot be made.
    if angle is not None and min_thickness <= 0:
        raise ValueError("min_thickness must be positive for a curved lithophane.")
    if diameter_mm is not None:
        if width_mm is not None:
            raise ValueError("Set width_mm or diameter_mm, not both.")
        if diameter_mm <= 0:
            raise ValueError("diameter_mm must be a positive number.")
        width_mm = math.pi * diameter_mm * angle / 360
    options = {
        "photo": photo,
        "width_mm": width_mm,
        "height_mm": height_mm,
        "min_thickness": min_thickness,
        "max_thickness": max_thickness,
        "frame_mm": frame_thick_mm,
        "normalize": normalize,
        "enhance": enhance,
        "crop": crop,
        "mirror": mirror,
        "crop_x": crop_x,
        "crop_y": crop_y,
        "brightness": brightness,
        "contrast": contrast,
        "absorption_per_mm": absorption_per_mm,
        "side_frames": angle != 360,
    }
    # The first pass at 1 pixel per mm only finds the outer size.
    _, width_mm, height_mm = prepare_photo(resolution=1, **options)
    resolution = size_px / max(width_mm, height_mm)
    image, _, _ = prepare_photo(resolution=resolution, **options)

    relief = (1 - to_unit_range(image)) * (max_thickness - min_thickness)
    absorption = absorption_per_mm or ABSORPTION_PER_MM
    # Light falls exponentially with thickness. The root converts it to pixels.
    light = np.exp(-absorption * relief) ** (1 / GAMMA)
    picture = np.rint(light[:, :, None] * LAMP_BGR).astype(np.uint8)

    outline = ShapeFactory.get_strategy(shape).create_mask(*image.shape)
    picture[~np.flipud(outline)] = BACKGROUND_BGR
    margin = max(8, int(frame_thick_mm * resolution))
    return cv2.copyMakeBorder(
        picture, *[margin] * 4, cv2.BORDER_CONSTANT, value=BACKGROUND_BGR
    )
