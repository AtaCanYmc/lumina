import numpy as np
from stl import mesh

from .accessory_service import stepped_solid
from .image_service import GAMMA, read_image

TILE_STEPS_MM = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0)
TILE_STEP_WIDTH_MM = 10.0
TILE_HEIGHT_MM = 20.0


def filament_test_tile() -> mesh.Mesh:
    """Builds a strip of steps from 0.5 to 4 mm thick, to measure a filament with.

    It stands upright, like the lithophanes it stands for.

    Returns:
        mesh.Mesh: Closed mesh, ready to print.
    """
    # Seen from above: along the smooth side, then back over the steps
    outline = [(0.0, 0.0), (TILE_STEP_WIDTH_MM * len(TILE_STEPS_MM), 0.0)]
    for number, thickness in reversed(list(enumerate(TILE_STEPS_MM))):
        outline.append(((number + 1) * TILE_STEP_WIDTH_MM, thickness))
        outline.append((number * TILE_STEP_WIDTH_MM, thickness))
    return stepped_solid(
        tall=[outline], short=[], tall_mm=TILE_HEIGHT_MM, short_mm=TILE_HEIGHT_MM / 2
    )


def measure_absorption(photo_path: str) -> float:
    """Measures how strongly a filament dims light, from a photo of the test tile.

    Light falls exponentially with thickness, so the logarithm of the brightness
    falls in a straight line. Its slope is the absorption, whatever the exposure.

    Args:
        photo_path (str): Photo of the printed tile, lit evenly from behind and
            cropped to its edges, with the steps side by side.

    Returns:
        float: Absorption per mm, for the absorption_per_mm setting.
    """
    gray = read_image(photo_path, is_grayscale=True)
    height, width = gray.shape
    steps = len(TILE_STEPS_MM)
    if width < 10 * steps or height < 8:
        raise ValueError("The photo of the test tile is too small.")

    # The middle of each step, away from its edges
    middle = gray[height // 4 : -(height // 4)]
    edges = np.linspace(0, width, steps + 1)
    margin = width / steps / 4
    levels = np.array(
        [
            np.median(middle[:, int(left + margin) : int(right - margin)])
            for left, right in zip(edges[:-1], edges[1:])
        ]
    )
    # Overexposed and black steps no longer show how much light came through.
    usable = (levels > 8) & (levels < 248)
    if usable.sum() < 4:
        raise ValueError(
            "Fewer than 4 steps are neither white nor black in this photo. "
            "Change the exposure or the lamp and take it again."
        )
    thickness = np.array(TILE_STEPS_MM)[usable]
    light = np.log((levels[usable] / 255) ** GAMMA)
    slope = np.polyfit(thickness, light, 1)[0]
    if np.ptp(light) < 0.2 or np.corrcoef(thickness, light)[0, 1] ** 2 < 0.9:
        raise ValueError(
            "The steps do not get darker evenly. Crop the photo to the edges of the "
            "tile, with the steps side by side, and light it evenly from behind."
        )
    return round(abs(float(slope)), 2)
