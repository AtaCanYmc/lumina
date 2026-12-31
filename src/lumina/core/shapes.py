from abc import ABC, abstractmethod

import cv2
import numpy as np


class ShapeStrategy(ABC):
    @abstractmethod
    def create_mask(self, height: int, width: int) -> np.ndarray:
        pass


class RectShape(ShapeStrategy):
    def create_mask(self, height: int, width: int) -> np.ndarray:
        return np.ones((height, width), dtype=bool)


class CircleShape(ShapeStrategy):
    def create_mask(self, height: int, width: int) -> np.ndarray:
        ny, nx = np.ogrid[-1 : 1 : height * 1j, -1 : 1 : width * 1j]
        return nx**2 + ny**2 <= 1


class HeartShape(ShapeStrategy):
    # Bounding box of the curve below, so the heart fills the requested size
    HALF_WIDTH = 1.1390
    BOTTOM, TOP = -1.0, 1.2361

    def create_mask(self, height: int, width: int) -> np.ndarray:
        ny, nx = np.ogrid[
            self.BOTTOM : self.TOP : height * 1j,
            -self.HALF_WIDTH : self.HALF_WIDTH : width * 1j,
        ]

        # Classic implicit heart equation
        heart = (nx**2 + ny**2 - 1) ** 3 - nx**2 * ny**3
        return heart <= 0


class ShapeFactory:
    @staticmethod
    def get_strategy(shape: str | ShapeStrategy) -> ShapeStrategy:
        if isinstance(shape, ShapeStrategy):
            return shape
        elif shape == "circle":
            return CircleShape()
        elif shape == "heart":
            return HeartShape()
        elif shape == "rect":
            return RectShape()
        else:
            raise ValueError(f"Unsupported shape: {shape}")


class ImageShape(ShapeStrategy):
    """Outline taken from a picture, trimmed so that it fills the requested size."""

    MAX_PX = 2000

    def __init__(self, outline: np.ndarray):
        mask = drop_specks(outline, 0.001)
        if not mask.any() or mask.all():
            raise ValueError(
                "The outline image needs a black shape on a white or transparent "
                "background."
            )
        rows = np.flatnonzero(mask.any(axis=1))
        cols = np.flatnonzero(mask.any(axis=0))
        mask = mask[rows[0] : rows[-1] + 1, cols[0] : cols[-1] + 1]
        self.size = mask.shape[::-1]  # width and height in pixels
        scale = min(1.0, self.MAX_PX / max(self.size))
        small = [max(1, round(side * scale)) for side in self.size]
        self.picture = cv2.resize(
            np.flipud(mask).astype(np.float32), small, interpolation=cv2.INTER_AREA
        )

    def create_mask(self, height: int, width: int) -> np.ndarray:
        shrinks = height < self.picture.shape[0]
        method = cv2.INTER_AREA if shrinks else cv2.INTER_LINEAR
        return cv2.resize(self.picture, (width, height), interpolation=method) >= 0.5


def drop_specks(mask: np.ndarray, share: float) -> np.ndarray:
    """Removes parts that are smaller than a share of the whole."""
    _, labels, stats, _ = cv2.connectedComponentsWithStats(
        mask.astype(np.uint8), connectivity=4
    )
    area = stats[:, cv2.CC_STAT_AREA]
    keep = area >= share * area[1:].sum()
    keep[0] = False  # The background
    return keep[labels]


def add_frame(mask: np.ndarray, frame_px: int, shape: ShapeStrategy) -> np.ndarray:
    """Grows the outline by the frame and checks that it is in one piece."""
    if frame_px > 0:
        size = 2 * frame_px + 1
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
        mask = cv2.dilate(mask.astype(np.uint8), kernel).astype(bool)
    if not isinstance(shape, ImageShape):
        return mask

    return keep_one_piece(split_corner_contacts(mask))


def valid_cells(mask: np.ndarray) -> np.ndarray:
    """Marks the cells (quads) that have all 4 corners inside the mask."""
    return mask[:-1, :-1] & mask[:-1, 1:] & mask[1:, :-1] & mask[1:, 1:]


def keep_one_piece(mask: np.ndarray) -> np.ndarray:
    """Drops crumbs and refuses an outline that would print as several parts.

    Looks at the cells, because a line of single points has none and leaves a gap.
    """
    cells = drop_specks(valid_cells(mask), 0.01)
    parts = cv2.connectedComponents(cells.astype(np.uint8), connectivity=4)[0] - 1
    if parts > 1:
        raise ValueError(
            f"The outline has {parts} separate parts at this size. Join them in the "
            "outline image, or use a wider frame or a higher resolution."
        )
    # Keep the 4 corners of every cell that is left.
    kept = np.zeros_like(mask)
    for rows in (slice(None, -1), slice(1, None)):
        for cols in (slice(None, -1), slice(1, None)):
            kept[rows, cols] |= cells
    return kept


def make_loop(mask: np.ndarray, hole_px: float, wall_px: float) -> np.ndarray:
    """Marks a loop to hang the outline from, above its center of gravity.

    Args:
        mask (np.ndarray): Outline whose last row is the top, with room above it.
        hole_px (float): Diameter of the hole.
        wall_px (float): Width of the ring around it.

    Returns:
        np.ndarray: Mask of the loop, without the outline itself.
    """
    if hole_px < 2:
        raise ValueError("The loop is too small for this resolution.")
    outer = hole_px / 2 + wall_px
    middle = round(np.nonzero(mask)[1].mean())
    rows, cols = np.ogrid[: mask.shape[0], : mask.shape[1]]
    under_loop = np.abs(cols - middle) <= outer

    # Highest point of the outline in each column, or -1
    top = np.where(mask.any(axis=0), len(mask) - 1 - mask[::-1].argmax(axis=0), -1)
    center = top[under_loop[0]].max() + hole_px / 2 + 0.4 * wall_px
    distance = np.hypot(rows - center, cols - middle)
    # The tab below the ring closes the gap to a round or notched outline.
    tab = under_loop & (rows <= center) & (top >= 0)
    hole = distance <= (hole_px - 1) / 2  # Cells that touch the hole are left out too
    return (rows > top) & ((distance <= outer) | tab) & ~hole


def split_corner_contacts(mask: np.ndarray) -> np.ndarray:
    """Removes points where two cells only touch at a corner.

    Such a mesh would have edges that belong to four walls, which slicers may refuse.
    """
    mask = mask.copy()
    while True:
        cells = np.pad(valid_cells(mask), 1)
        a, b, c, d = cells[:-1, :-1], cells[:-1, 1:], cells[1:, :-1], cells[1:, 1:]
        contacts = (a & d & ~b & ~c) | (b & c & ~a & ~d)
        if not contacts.any():
            return mask
        mask[contacts] = False
