"""Color lithophanes for printers that change filament within a layer.

A thin flat stack of cyan, magenta and yellow layers colors the light, and an
ordinary white relief on top of it sets the brightness:

    white relief
    cyan layers       the rest of each layer is filled with white
    white layer       keeps the white parts of two colors from touching at an edge
    magenta layers
    white layer
    yellow layers
    white base        printed first, this is the smooth side
"""

import math

import cv2
import numpy as np
from stl import Mesh, mesh

from .image_service import (
    GAMMA,
    fit_dimensions,
    match_filament,
    prepare_photo,
    read_image,
    to_unit_range,
)
from .preview_service import ABSORPTION_PER_MM, BACKGROUND_BGR, LAMP_BGR
from .stl_service import estimate_stl_bytes, image_to_flat_stl, mesh_from_faces

# The channel of a BGR image that each filament blocks, in printing order.
FILAMENTS = {"yellow": 0, "magenta": 1, "cyan": 2}

# How much more a colored filament dims the light it should block than white does,
# per mm. Every colored layer takes the place of a white one, so only the difference
# shows. An estimate, not measured. The other two channels are dimmed a bit too.
COLOR_ABSORPTION_PER_MM = 4.0
SIDE_ABSORPTION = 0.1

# Height of the first printed layer in the slicer presets
BASE_MM = 0.2
# About the width of one printed line, the smallest spot of color a 0.4 mm nozzle makes
CELL_MM = 0.5

TILE_CELL_MM = 10.0
# White layers on top of the test tile, which spread the light
TILE_COVER_LAYERS = 3

# Bytes of STL per cell for the color layers of a detailed photo, about 20 triangles
STACK_BYTES_PER_CELL = 1000

ColorAbsorption = float | tuple[float, float, float]


def absorption_matrix(color_absorption: ColorAbsorption) -> np.ndarray:
    """Extra absorption per mm of each filament (columns) for each BGR channel (rows).

    The setting is one number, or one each for cyan, magenta and yellow.
    """
    values = np.broadcast_to(np.asarray(color_absorption, dtype=float), 3)
    if not np.all(np.isfinite(values)) or (values <= 0).any():
        raise ValueError("color_absorption must be positive.")
    cyan, magenta, yellow = values
    main = np.array([yellow, magenta, cyan])
    return main * np.where(np.eye(3, dtype=bool), 1.0, SIDE_ABSORPTION)


def check_layers(color_layers: int, layer_mm: float) -> None:
    if int(color_layers) != color_layers or not 1 <= color_layers <= 20:
        raise ValueError("color_layers must be a whole number from 1 to 20.")
    if not 0.04 <= layer_mm <= 0.4:
        raise ValueError("layer_mm must be between 0.04 and 0.4.")


def plan_colors(
    photo: np.ndarray,
    darkest: float,
    absorption: np.ndarray,
    color_layers: int,
    layer_mm: float,
) -> np.ndarray:
    """Chooses how many layers of each filament every cell gets.

    Only the difference between the channels needs color. What they have in common
    is brightness, which the white relief takes care of.

    Args:
        photo (np.ndarray): BGR float image from 0 to 1, one pixel per cell.
        darkest (float): Share of the light that the thickest relief lets through.
            Black cannot get darker than that, which keeps noise in it colorless.

    Returns:
        np.ndarray: Number of layers, uint8 of shape (h, w, 3) in printing order.
    """
    density = -np.log(darkest + (1 - darkest) * photo**GAMMA)
    amount = density @ np.linalg.inv(absorption).T
    # The mix of filaments that dims every channel the same. The filaments differ in
    # strength, so it is not the same amount of each.
    neutral = np.linalg.inv(absorption).sum(axis=1)
    amount -= neutral * (amount / neutral).min(axis=2, keepdims=True)
    amount /= layer_mm
    # A single cell of another color would hardly show and is hard to print.
    amount = cv2.medianBlur(amount.astype(np.float32), 3)
    # Alternate rows round up and down between two numbers of layers. The eye mixes
    # them, which halves the steps, and rows print better than single dots.
    amount[::2] += 0.25
    amount[1::2] -= 0.25
    layers = np.clip(np.rint(amount), 0, color_layers).astype(np.uint8)
    return join_corner_contacts(layers)


def join_corner_contacts(layers: np.ndarray) -> np.ndarray:
    """Adds color where two cells of the same height only touch at a corner.

    Such a part would have edges that belong to four walls, which slicers may refuse.
    """
    layers = layers.copy()
    # Views of the four cells around every inner corner
    a, b = layers[:-1, :-1], layers[:-1, 1:]
    c, d = layers[1:, :-1], layers[1:, 1:]
    while True:
        down, up = np.minimum(a, d), np.minimum(b, c)
        first, second = down > np.maximum(b, c), up > np.maximum(a, d)
        if not first.any() and not second.any():
            return layers
        b[first] = down[first]
        a[second] = up[second]


def color_light(
    layers: np.ndarray, absorption: np.ndarray, layer_mm: float
) -> np.ndarray:
    """Share of the light in each BGR channel that comes through the color layers."""
    return np.exp(-(layers * layer_mm) @ absorption.T)


def brightness_of(light: np.ndarray) -> np.ndarray:
    return light @ np.array([0.0722, 0.7152, 0.2126])


def split_photo(
    photo: str | np.ndarray,
    width_mm: float | None,
    height_mm: float | None,
    max_thickness: float,
    min_thickness: float,
    frame_mm: float,
    resolution: float,
    crop: bool,
    mirror: bool,
    crop_x: float,
    crop_y: float,
    brightness: float,
    contrast: float,
    absorption_per_mm: float,
    color_absorption: ColorAbsorption,
    color_layers: int,
    layer_mm: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:
    """Splits a photo into color layers and the relief that sets the brightness.

    Returns:
        The layers per cell, the light they let through per relief pixel, the
        grayscale image for the relief, and the outer width and height in mm.
    """
    check_layers(color_layers, layer_mm)
    absorption = absorption_matrix(color_absorption)
    if absorption_per_mm <= 0:
        raise ValueError("absorption_per_mm must be a positive number.")
    image = photo if isinstance(photo, np.ndarray) else read_image(photo, False)
    channels = [
        prepare_photo(
            photo=np.ascontiguousarray(image[:, :, channel]),
            width_mm=width_mm,
            height_mm=height_mm,
            max_thickness=max_thickness,
            min_thickness=min_thickness,
            frame_mm=frame_mm,
            resolution=resolution,
            enhance=False,
            normalize=False,
            crop=crop,
            mirror=mirror,
            crop_x=crop_x,
            crop_y=crop_y,
            brightness=brightness,
            contrast=contrast,
        )
        for channel in range(3)
    ]
    _, width_mm, height_mm = channels[0]
    pixels = np.dstack([to_unit_range(channel) for channel, _, _ in channels])

    cells = (
        max(1, round((width_mm - 2 * frame_mm) / CELL_MM)),
        max(1, round((height_mm - 2 * frame_mm) / CELL_MM)),
    )
    small = np.clip(cv2.resize(pixels, cells, interpolation=cv2.INTER_AREA), 0, 1)
    darkest = math.exp(-absorption_per_mm * (max_thickness - min_thickness))
    layers = plan_colors(small, darkest, absorption, color_layers, layer_mm)

    size = (pixels.shape[1], pixels.shape[0])
    light = color_light(
        cv2.resize(layers, size, interpolation=cv2.INTER_NEAREST), absorption, layer_mm
    )
    # The colors already take away some light. The relief only adds what is missing.
    missing = brightness_of(pixels**GAMMA) / brightness_of(light)
    relief = match_filament(
        np.clip(missing, 0, 1) ** (1 / GAMMA),
        absorption_per_mm,
        max_thickness - min_thickness,
    )
    return layers, light, relief, width_mm, height_mm


def expected_color_bytes(photo: str | np.ndarray, settings: dict) -> int:
    """Estimates the size as STL for the arguments of color_lithophane.

    The memory it takes to build follows from this, as for other lithophanes.
    """
    image = photo if isinstance(photo, np.ndarray) else read_image(photo, True)
    width, height = fit_dimensions(
        image.shape[1],
        image.shape[0],
        settings["width_mm"],
        settings["height_mm"],
        frame_mm=settings["frame_thick_mm"],
    )
    relief = estimate_stl_bytes(width, height, settings["resolution"])
    return relief + int(width * height / CELL_MM**2 * STACK_BYTES_PER_CELL)


def color_lithophane(
    image_path: str,
    width_mm: float | None = None,
    height_mm: float | None = None,
    max_thickness: float = 2.4,
    min_thickness: float = 0.4,
    frame_thick_mm: float = 2.0,
    frame_height_mm: float = 0.0,
    resolution: int = 5,
    crop: bool = False,
    mirror: bool = False,
    crop_x: float = 0.5,
    crop_y: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    absorption_per_mm: float = ABSORPTION_PER_MM,
    color_absorption: ColorAbsorption = COLOR_ABSORPTION_PER_MM,
    color_layers: int = 5,
    layer_mm: float = 0.12,
) -> dict[str, mesh.Mesh]:
    """Turns a photo into the four parts of a flat color lithophane.

    Print it lying flat, on a printer that changes between white, cyan, magenta and
    yellow filament. Save the parts together with save_color_3mf.

    Size, crop, frame and tone arguments work as in flat_lithophane.

    Args:
        max_thickness (float, optional): Largest thickness of the white relief in mm.
            The color layers below it come on top of that. Defaults to 2.4.
        min_thickness (float, optional): Smallest thickness of the relief. Defaults to 0.4.
        absorption_per_mm (float, optional): How strongly the white filament dims
            light. Defaults to 1.2, typical for white PLA.
        color_absorption (float | tuple, optional): How much more the colored filaments
            dim the light they block than the white one, per mm. One number, or one each for cyan, magenta
            and yellow, as measure_color_absorption returns. Defaults to 4.0, an estimate.
        color_layers (int, optional): Most layers of each color. Defaults to 5.
        layer_mm (float, optional): Layer height to print with. The first layer must
            be 0.2 mm. Defaults to 0.12.

    Returns:
        dict[str, mesh.Mesh]: Closed meshes for the white filling, yellow, magenta, cyan
            and the relief, which is white too. A color that the photo does not need is
            left out.
    """
    layers, _, relief, width_mm, height_mm = split_photo(
        photo=image_path,
        width_mm=width_mm,
        height_mm=height_mm,
        max_thickness=max_thickness,
        min_thickness=min_thickness,
        frame_mm=frame_thick_mm,
        resolution=resolution,
        crop=crop,
        mirror=mirror,
        crop_x=crop_x,
        crop_y=crop_y,
        brightness=brightness,
        contrast=contrast,
        absorption_per_mm=absorption_per_mm,
        color_absorption=color_absorption,
        color_layers=color_layers,
        layer_mm=layer_mm,
    )
    top = image_to_flat_stl(
        image=relief,
        max_th=max_thickness,
        min_th=min_thickness,
        frame_thick_mm=frame_thick_mm,
        frame_height_mm=frame_height_mm,
        resolution=resolution,
        width_mm=width_mm,
        height_mm=height_mm,
    )
    parts = color_stack(
        layers, width_mm, height_mm, frame_thick_mm, color_layers, layer_mm
    )
    top.vectors[:, :, 2] += stack_height(color_layers, layer_mm)
    parts["relief"] = top
    return parts


def stack_layers(color_layers: int) -> int:
    """Printed layers below the relief: the base, three colors and white between them."""
    return 1 + 3 * color_layers + 2


def stack_height(color_layers: int, layer_mm: float) -> float:
    return BASE_MM + layer_mm * (stack_layers(color_layers) - 1)


def color_stack(
    layers: np.ndarray,
    width_mm: float,
    height_mm: float,
    frame_mm: float,
    color_layers: int,
    layer_mm: float,
    cover_layers: int = 0,
) -> dict[str, mesh.Mesh]:
    """Builds the flat block of color layers, with white wherever there is no color."""
    rows, cols = layers.shape[:2]
    # 0 is white, the rest are the filaments in order.
    parts = np.zeros((stack_layers(color_layers), rows, cols), dtype=np.uint8)
    for number in range(3):
        for step in range(color_layers):
            colored = layers[:, :, number] > step
            parts[1 + number * (color_layers + 1) + step][colored] = number + 1
    # Seen from the smooth side, x runs to the left. Photos start at the top.
    parts = parts[:, ::-1, ::-1]

    x = np.linspace(frame_mm, width_mm - frame_mm, cols + 1)
    y = np.linspace(frame_mm, height_mm - frame_mm, rows + 1)
    parts = np.pad(parts, ((0, cover_layers), (0, 0), (0, 0)))
    if frame_mm:
        parts = np.pad(parts, ((0, 0), (1, 1), (1, 1)))
        x = np.concatenate([[0], x, [width_mm]])
        y = np.concatenate([[0], y, [height_mm]])
    z = np.concatenate([[0], BASE_MM + layer_mm * np.arange(len(parts))])
    return {
        name: block_mesh(parts == number, x, y, z)
        for number, name in enumerate(["white", *FILAMENTS])
        if (parts == number).any()
    }


def block_mesh(filled: np.ndarray, x, y, z) -> Mesh:
    """Builds the closed surface around the filled blocks of a grid.

    Args:
        filled (np.ndarray): Boolean array of shape (layers, rows, columns).
        x, y, z: Positions of the grid lines, one more than there are blocks.
    """
    counts = np.array([len(z), len(y), len(x)])
    steps = np.array([counts[1] * counts[2], counts[2], 1])
    faces = []
    for axis in range(3):
        # Surfaces lie where a filled block meets an empty one along this axis.
        edges = [(0, 0)] * 3
        edges[axis] = (1, 1)
        change = np.diff(np.pad(filled, edges).astype(np.int8), axis=axis)
        second, third = steps[(axis + 1) % 3], steps[(axis + 2) % 3]
        for direction in (1, -1):
            corner = np.argwhere(change == direction) @ steps
            quad = [corner, corner + second, corner + second + third, corner + third]
            if direction == -1:
                quad.reverse()
            a, b, c, d = quad
            faces += [np.stack([a, b, c], axis=1), np.stack([a, c, d], axis=1)]
    grid_z, grid_y, grid_x = np.meshgrid(z, y, x, indexing="ij")
    points = np.stack([grid_x, grid_y, grid_z], axis=-1).reshape(-1, 3)
    return mesh_from_faces(points, np.concatenate(faces))


def render_color(
    photo: str | np.ndarray,
    width_mm: float | None = None,
    height_mm: float | None = None,
    max_thickness: float = 2.4,
    min_thickness: float = 0.4,
    frame_thick_mm: float = 2.0,
    crop: bool = False,
    mirror: bool = False,
    crop_x: float = 0.5,
    crop_y: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    absorption_per_mm: float = ABSORPTION_PER_MM,
    color_absorption: ColorAbsorption = COLOR_ABSORPTION_PER_MM,
    color_layers: int = 5,
    layer_mm: float = 0.12,
    size_px: int = 800,
) -> np.ndarray:
    """Draws a color lithophane as it would look with a lamp behind it.

    The photo is a path, or a BGR image that was already read.

    Returns:
        np.ndarray: BGR uint8 image whose longest side is about size_px.
    """
    options = {
        "photo": photo if isinstance(photo, np.ndarray) else read_image(photo, False),
        "width_mm": width_mm,
        "height_mm": height_mm,
        "max_thickness": max_thickness,
        "min_thickness": min_thickness,
        "frame_mm": frame_thick_mm,
        "crop": crop,
        "mirror": mirror,
        "crop_x": crop_x,
        "crop_y": crop_y,
        "brightness": brightness,
        "contrast": contrast,
        "absorption_per_mm": absorption_per_mm,
        "color_absorption": color_absorption,
        "color_layers": color_layers,
        "layer_mm": layer_mm,
    }
    # The first pass at 1 pixel per mm only finds the outer size.
    *_, width_mm, height_mm = split_photo(resolution=1, **options)
    resolution = size_px / max(width_mm, height_mm)
    _, light, relief, _, _ = split_photo(resolution=resolution, **options)
    depth = (1 - relief) * (max_thickness - min_thickness)
    light = light * np.exp(-absorption_per_mm * depth)[:, :, None]
    picture = np.rint(light ** (1 / GAMMA) * LAMP_BGR).astype(np.uint8)
    margin = max(8, int(frame_thick_mm * resolution))
    return cv2.copyMakeBorder(
        picture, *[margin] * 4, cv2.BORDER_CONSTANT, value=BACKGROUND_BGR
    )


def color_test_tile(
    color_layers: int = 5, layer_mm: float = 0.12
) -> dict[str, mesh.Mesh]:
    """Builds a chart of every color in every number of layers.

    Rows are cyan, magenta and yellow from the top, seen from the smooth side.
    Columns go from no color on the left to color_layers on the right.
    """
    check_layers(color_layers, layer_mm)
    layers = np.zeros((3, color_layers + 1, 3), dtype=np.uint8)
    for row, name in enumerate(["cyan", "magenta", "yellow"]):
        layers[row, :, list(FILAMENTS).index(name)] = np.arange(color_layers + 1)
    width, height = (color_layers + 1) * TILE_CELL_MM, 3 * TILE_CELL_MM
    return color_stack(
        layers, width, height, 0.0, color_layers, layer_mm, TILE_COVER_LAYERS
    )


def measure_color_absorption(
    photo_path: str, color_layers: int = 5, layer_mm: float = 0.12
) -> tuple[float, float, float]:
    """Measures the colored filaments from a photo of the color test tile.

    Args:
        photo_path (str): Photo of the smooth side, lit evenly from behind and cropped
            to the edges of the tile, with cyan at the top and the clear end on the left.
        color_layers (int, optional): As the tile was made. Defaults to 5.
        layer_mm (float, optional): As the tile was made. Defaults to 0.12.

    Returns:
        tuple[float, float, float]: How much more cyan, magenta and yellow dim the light
            than white, per mm, for the color_absorption setting. The fields differ only
            in how much white the color replaces, so this is what their steps show.
    """
    check_layers(color_layers, layer_mm)
    if color_layers < 2:
        raise ValueError("Measuring needs a tile with at least 2 color layers.")
    photo = read_image(photo_path, is_grayscale=False)
    rows, cols = 3, color_layers + 1
    height, width = photo.shape[:2]
    if width < 10 * cols or height < 10 * rows:
        raise ValueError("The photo of the color test tile is too small.")
    result = []
    for row, name in enumerate(["cyan", "magenta", "yellow"]):
        levels = []
        for col in range(cols):
            # The middle of each field, away from its edges
            field = photo[
                int((row + 0.25) * height / rows) : int((row + 0.75) * height / rows),
                int((col + 0.25) * width / cols) : int((col + 0.75) * width / cols),
                FILAMENTS[name],
            ]
            levels.append(np.median(field))
        levels = np.array(levels)
        usable = (levels > 8) & (levels < 248)
        if usable.sum() < 3:
            raise ValueError(
                f"Fewer than 3 {name} fields are neither too bright nor too dark in "
                "this photo. Change the exposure or the lamp and take it again."
            )
        thickness = np.arange(cols)[usable] * layer_mm
        light = np.log((levels[usable] / 255) ** GAMMA)
        slope = np.polyfit(thickness, light, 1)[0]
        if (
            slope >= 0
            or np.ptp(light) < 0.1
            or np.corrcoef(thickness, light)[0, 1] ** 2 < 0.8
        ):
            raise ValueError(
                f"The {name} fields do not get darker evenly. Crop the photo to the "
                "edges of the tile, with cyan at the top and the clear end on the left."
            )
        result.append(round(-float(slope), 2))
    return tuple(result)
