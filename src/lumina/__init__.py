__version__ = "1.3.0"  # x-release-please-version

import math

import numpy as np
from stl import mesh

from .core.accessory_service import nightlight_mount, tealight_base
from .core.curved_service import FULL_CIRCLE, image_to_curved_stl
from .core.image_service import (
    crop_to_aspect,
    enhance_contrast,
    fit_dimensions,
    normalize_image,
    read_image,
    resize_image,
    to_spiral,
)
from .core.stl_service import image_to_flat_stl
from .core.viewer import generate_viewer_html, get_mesh_stats, open_viewer

__all__ = [
    "__version__",
    "flat_lithophane",
    "curved_lithophane",
    "tealight_base",
    "nightlight_mount",
    "generate_spiral_betty_png",
    "generate_viewer_html",
    "get_mesh_stats",
    "open_viewer",
]


def flat_lithophane(
    image_path: str,
    width_mm: float | None = None,
    height_mm: float | None = None,
    max_thickness: float = 3.0,
    min_thickness: float = 0.5,
    frame_thick_mm: float = 1.0,
    frame_height_mm: float = 2.0,
    resolution: int = 5,
    enhance: bool = False,
    normalize: bool = False,
    shape: str = "rect",
    crop: bool = False,
    mirror: bool = False,
) -> mesh.Mesh:
    """It processes the image, generates an STL file, and returns its path.

    The photo keeps its proportions unless both width_mm and height_mm are given.
    With both, it is stretched to fit, or cropped around its center if crop is set.

    Supported shapes:
        rect
        circle
        heart

    Args:
        image_path (str): Path to the input image.
        width_mm (float, optional): Target width in mm. Derived from height_mm if omitted.
        height_mm (float, optional): Target height in mm. Derived from width_mm if omitted.
            With both omitted, the result fits within 100 x 150 mm.
        max_thickness (float, optional): Maximum thickness in mm (black areas). Defaults to 3.0.
        min_thickness (float, optional): Minimum thickness in mm (white areas). Defaults to 0.5.
        frame_thick_mm (float, optional): Frame thickness in mm. Defaults to 1.0.
        frame_height_mm (float, optional): Frame height in mm (0 for same height as images max point). Defaults to 2.0.
        resolution (int, optional): Image resolution in pixels per mm. Defaults to 5.
        enhance (bool, optional): Enhance image. Defaults to False.
        normalize (bool, optional): Normalize image. Defaults to False.
        shape   (str, optional): Mesh shape Defaults to rect.
        crop (bool, optional): Crop instead of stretching when both dimensions are given. Defaults to False.
        mirror (bool, optional): Mirror the image, so it reads correctly from the relief side
            instead of the flat side. Defaults to False.

    Returns:
        mesh.Mesh: Generated STL mesh.
    """
    img, width_mm, height_mm = _prepare_photo(
        image_path=image_path,
        width_mm=width_mm,
        height_mm=height_mm,
        max_thickness=max_thickness,
        min_thickness=min_thickness,
        frame_mm=frame_thick_mm,
        resolution=resolution,
        enhance=enhance,
        normalize=normalize,
        crop=crop,
        mirror=mirror,
    )

    return image_to_flat_stl(
        image=img,
        max_th=max_thickness,
        min_th=min_thickness,
        frame_thick_mm=frame_thick_mm,
        frame_height_mm=frame_height_mm,
        resolution=resolution,
        shape=shape,
        width_mm=width_mm,
        height_mm=height_mm,
    )


def curved_lithophane(
    image_path: str,
    width_mm: float | None = None,
    height_mm: float | None = None,
    angle: float = 120.0,
    diameter_mm: float | None = None,
    max_thickness: float = 3.0,
    min_thickness: float = 0.5,
    frame_thick_mm: float = 1.0,
    frame_height_mm: float = 2.0,
    resolution: int = 5,
    enhance: bool = False,
    normalize: bool = False,
    crop: bool = False,
    mirror: bool = False,
) -> mesh.Mesh:
    """Generates a curved panel that stands on its own, or a full cylinder lampshade.

    The relief is on the outside and the image reads correctly from there. Sizes
    follow the same rules as flat_lithophane. The mesh stands upright on z = 0.

    Args:
        image_path (str): Path to the input image.
        width_mm (float, optional): Width in mm along the smooth inner wall.
        height_mm (float, optional): Height in mm.
        angle (float, optional): Arc in degrees, from 10 to 360. 360 makes a closed cylinder. Defaults to 120.0.
        diameter_mm (float, optional): Inner diameter in mm. Use it instead of width_mm.
        max_thickness (float, optional): Maximum thickness in mm (black areas). Defaults to 3.0.
        min_thickness (float, optional): Minimum thickness in mm (white areas). Defaults to 0.5.
        frame_thick_mm (float, optional): Frame thickness in mm. A cylinder has a top and bottom rim only.
            Defaults to 1.0.
        frame_height_mm (float, optional): Frame height in mm above the thickest image point. Defaults to 2.0.
        resolution (int, optional): Image resolution in pixels per mm. Defaults to 5.
        enhance (bool, optional): Enhance image. Defaults to False.
        normalize (bool, optional): Normalize image. Defaults to False.
        crop (bool, optional): Crop instead of stretching when both dimensions are given. Defaults to False.
        mirror (bool, optional): Mirror the image, so it reads correctly from the inside. Defaults to False.

    Returns:
        mesh.Mesh: Generated STL mesh.
    """
    if not 10 <= angle <= FULL_CIRCLE:
        raise ValueError("angle must be between 10 and 360 degrees.")
    if min_thickness <= 0:
        raise ValueError("min_thickness must be positive for a curved lithophane.")
    if frame_height_mm < 0:
        raise ValueError("frame_height_mm cannot be negative.")
    if diameter_mm is not None:
        if width_mm is not None:
            raise ValueError("Set width_mm or diameter_mm, not both.")
        if diameter_mm <= 0:
            raise ValueError("diameter_mm must be a positive number.")
        width_mm = math.pi * diameter_mm * angle / FULL_CIRCLE

    img, width_mm, height_mm = _prepare_photo(
        image_path=image_path,
        width_mm=width_mm,
        height_mm=height_mm,
        max_thickness=max_thickness,
        min_thickness=min_thickness,
        frame_mm=frame_thick_mm,
        resolution=resolution,
        enhance=enhance,
        normalize=normalize,
        crop=crop,
        mirror=mirror,
        side_frames=angle < FULL_CIRCLE,
    )

    return image_to_curved_stl(
        image=img,
        width_mm=width_mm,
        height_mm=height_mm,
        angle=angle,
        max_th=max_thickness,
        min_th=min_thickness,
        frame_thick_mm=frame_thick_mm,
        frame_height_mm=frame_height_mm,
        resolution=resolution,
    )


def _prepare_photo(
    image_path: str,
    width_mm: float | None,
    height_mm: float | None,
    max_thickness: float,
    min_thickness: float,
    frame_mm: float,
    resolution: int,
    enhance: bool,
    normalize: bool,
    crop: bool,
    mirror: bool,
    side_frames: bool = True,
) -> tuple[np.ndarray, float, float]:
    """Validates the settings and resizes the photo to the area inside the frame.

    Returns:
        tuple[np.ndarray, float, float]: Grayscale image, and the outer width and height in mm.
    """
    if any(size is not None and size <= 0 for size in (width_mm, height_mm)):
        raise ValueError("width_mm and height_mm must be positive numbers.")
    if resolution <= 0:
        raise ValueError("resolution must be a positive number.")
    if frame_mm < 0:
        raise ValueError("frame_thick_mm cannot be negative.")
    if min_thickness < 0:
        raise ValueError("min_thickness cannot be negative.")
    if min_thickness >= max_thickness:
        raise ValueError("min_thickness must be less than max_thickness.")

    img = read_image(image_path, is_grayscale=True)
    width_mm, height_mm = fit_dimensions(
        photo_width=img.shape[1],
        photo_height=img.shape[0],
        width_mm=width_mm,
        height_mm=height_mm,
        frame_mm=frame_mm,
        side_frames=side_frames,
    )

    inner_width = width_mm - (2 * frame_mm if side_frames else 0)
    inner_height = height_mm - 2 * frame_mm
    if inner_width <= 0 or inner_height <= 0:
        raise ValueError(
            f"Frame thickness ({frame_mm} mm) is too large for image dimensions "
            f"({width_mm:g}x{height_mm:g} mm). Inner area must be greater than zero."
        )

    if crop:
        img = crop_to_aspect(img, inner_width, inner_height)

    if normalize:
        img = normalize_image(img)

    if enhance:
        img = enhance_contrast(img)

    img = resize_image(
        img=img, width=inner_width, height=inner_height, resolution=resolution
    )
    if mirror:
        img = np.fliplr(img)
    return img, width_mm, height_mm


def generate_spiral_betty_png(
    image_path: str,
    radius_mm: float = 100.0,
    resolution: int = 5,
    lines: int = 30,
    angle_step: float = 0.05,
) -> np.ndarray:
    """Generates a spiral betty from an image.

    Args:
        image_path (str): Path to the input image.
        radius_mm (float, optional): Target radius in mm. Defaults to 100.0.
        resolution (int, optional): Image resolution in pixels per mm. Defaults to 5.
        lines (int, optional): Number of lines. Defaults to 30.
        angle_step (float, optional): Angle step. Defaults to 0.05.

    Returns:
        np.ndarray: Generated spiral betty.
    """
    if radius_mm <= 0:
        raise ValueError("radius_mm must be a positive number.")
    if resolution <= 0:
        raise ValueError("resolution must be a positive number.")
    if lines <= 0:
        raise ValueError("lines must be a positive integer.")
    if angle_step <= 0:
        raise ValueError("angle_step must be a positive number.")

    img = read_image(image_path, is_grayscale=True)

    img = resize_image(
        img=img, width=radius_mm * 2, height=radius_mm * 2, resolution=resolution
    )

    return to_spiral(img, lines=lines, angle_step=angle_step)
