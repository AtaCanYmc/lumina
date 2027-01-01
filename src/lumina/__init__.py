__version__ = "1.4.0"  # x-release-please-version

import math

import numpy as np
from stl import mesh

from .core.accessory_service import nightlight_mount, tealight_base
from .core.color_service import (
    color_lithophane,
    color_test_tile,
    measure_color_absorption,
)
from .core.curved_service import FULL_CIRCLE, image_to_curved_stl
from .core.filament_service import filament_test_tile, measure_absorption
from .core.image_service import (
    prepare_photo,
    read_image,
    read_outline,
    resize_image,
    to_spiral,
)
from .core.mesh_file import save_color_3mf, save_mesh
from .core.shapes import ShapeFactory
from .core.slicer_service import slice_model
from .core.stl_service import image_to_flat_stl
from .core.viewer import generate_viewer_html, get_mesh_stats, open_viewer

__all__ = [
    "__version__",
    "flat_lithophane",
    "curved_lithophane",
    "color_lithophane",
    "color_test_tile",
    "measure_color_absorption",
    "save_color_3mf",
    "tealight_base",
    "nightlight_mount",
    "filament_test_tile",
    "measure_absorption",
    "save_mesh",
    "slice_model",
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
    crop_x: float = 0.5,
    crop_y: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    absorption_per_mm: float | None = None,
    caption: str | None = None,
    caption_height_mm: float = 8.0,
    outline_path: str | None = None,
    loop_mm: float = 0.0,
) -> mesh.Mesh:
    """It processes the image, generates an STL file, and returns its path.

    The photo keeps its proportions unless both width_mm and height_mm are given.
    With both, it is stretched to fit, or cropped if crop is set.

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
        crop_x (float, optional): Part of the photo to keep when cropping its sides, from 0 (left) to 1 (right).
            Defaults to 0.5.
        crop_y (float, optional): Part to keep when cropping its top and bottom, from 0 (top) to 1 (bottom).
            Defaults to 0.5.
        brightness (float, optional): From -100 to 100. Defaults to 0.0.
        contrast (float, optional): From -100 to 100. Defaults to 0.0.
        absorption_per_mm (float, optional): How strongly the filament dims light. Bends the thickness so
            the lit tones match the photo. Measure it with filament_test_tile and measure_absorption.
            Defaults to None, where thickness follows brightness in a straight line.
        caption (str, optional): One line of text below the photo. Dark when lit. Defaults to None.
        caption_height_mm (float, optional): Height of the caption, taken from the outer height. Defaults to 8.0.
        outline_path (str, optional): Picture of the outline, black on white or transparent. Use it instead of
            shape. It keeps its proportions, and the photo is cropped to fill it. Defaults to None.
        loop_mm (float, optional): Adds a loop on top with a hole of this diameter. It comes on top of the
            requested height. Defaults to 0.0, no loop.

    Returns:
        mesh.Mesh: Generated STL mesh.
    """
    outline = ShapeFactory.get_strategy(shape)
    if outline_path is not None:
        if shape != "rect":
            raise ValueError("Set shape or outline_path, not both.")
        outline = shape = read_outline(outline_path)

    img, width_mm, height_mm = prepare_photo(
        photo=image_path,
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
        crop_x=crop_x,
        crop_y=crop_y,
        brightness=brightness,
        contrast=contrast,
        absorption_per_mm=absorption_per_mm,
        caption=caption,
        caption_height_mm=caption_height_mm,
        outline=outline,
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
        loop_mm=loop_mm,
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
    crop_x: float = 0.5,
    crop_y: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    absorption_per_mm: float | None = None,
    caption: str | None = None,
    caption_height_mm: float = 8.0,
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
        crop_x (float, optional): Part of the photo to keep when cropping its sides, from 0 (left) to 1 (right).
            Defaults to 0.5.
        crop_y (float, optional): Part to keep when cropping its top and bottom, from 0 (top) to 1 (bottom).
            Defaults to 0.5.
        brightness (float, optional): From -100 to 100. Defaults to 0.0.
        contrast (float, optional): From -100 to 100. Defaults to 0.0.
        absorption_per_mm (float, optional): How strongly the filament dims light. Bends the thickness so
            the lit tones match the photo. Measure it with filament_test_tile and measure_absorption.
            Defaults to None, where thickness follows brightness in a straight line.
        caption (str, optional): One line of text below the photo. Dark when lit. Defaults to None.
        caption_height_mm (float, optional): Height of the caption, taken from the outer height. Defaults to 8.0.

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

    img, width_mm, height_mm = prepare_photo(
        photo=image_path,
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
        crop_x=crop_x,
        crop_y=crop_y,
        brightness=brightness,
        contrast=contrast,
        absorption_per_mm=absorption_per_mm,
        caption=caption,
        caption_height_mm=caption_height_mm,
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


def generate_spiral_betty_png(
    image_path: str | np.ndarray,
    radius_mm: float = 100.0,
    resolution: int = 5,
    lines: int = 30,
    angle_step: float = 0.05,
) -> np.ndarray:
    """Generates a spiral betty from an image.

    Args:
        image_path (str | np.ndarray): Path to the input image, or a grayscale image
            that was already read, uint8 or float from 0 to 1.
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

    img = (
        image_path
        if isinstance(image_path, np.ndarray)
        else read_image(image_path, is_grayscale=True)
    )
    if img.dtype != np.uint8:
        img = np.round(img * 255).astype(np.uint8)

    img = resize_image(
        img=img, width=radius_mm * 2, height=radius_mm * 2, resolution=resolution
    )

    return to_spiral(img, lines=lines, angle_step=angle_step)
