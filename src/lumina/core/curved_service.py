import numpy as np
from stl import mesh

from .stl_service import grid_points, jpg_to_stl, mesh_from_faces

FULL_CIRCLE = 360.0

# Written into the STL header, so the viewer can tell wall thickness from
# distance to the axis. A slicer or editor that saves the file again drops it.
CURVED_NAME = "lumina-curved r={radius:.3f}"


def image_to_curved_stl(
    image: np.ndarray,
    width_mm: float,
    height_mm: float,
    angle: float,
    max_th: float,
    min_th: float,
    frame_thick_mm: float,
    frame_height_mm: float = 0.0,
    resolution: int = 5,
) -> mesh.Mesh:
    """Wraps an image around a vertical cylinder, with the relief on the outside.

    The mesh stands on z = 0 with the cylinder axis at x = y = 0. The middle of
    the image faces -y, the front in most slicers. At 360 degrees the first and
    last columns share an edge, so there is no gap or wall at the seam.

    Args:
        image (np.ndarray): Grayscale image, already resized to the area inside the frame.
        width_mm (float): Outer width, frame included, along the smooth inner wall.
        height_mm (float): Outer height, frame included.
        angle (float): Arc in degrees. 360 makes a closed cylinder with top and bottom rims only.
        max_th (float): Maximum thickness in mm.
        min_th (float): Minimum thickness in mm.
        frame_thick_mm (float): Frame width in mm.
        frame_height_mm (float): Extra frame thickness on top of the thickest image point.
        resolution (int): Image resolution in pixels per mm.

    Returns:
        mesh.Mesh
    """
    closed = angle == FULL_CIRCLE
    arc = np.radians(angle)
    radius = width_mm / arc

    _, _, z = jpg_to_stl(
        image, max_thick=max_th, min_thick=min_th, resolution=resolution
    )
    thickness = z[1:-1, 1:-1]  # drop the border that flat panels use
    frame_px = int(frame_thick_mm * resolution)
    thickness = np.pad(
        thickness,
        ((frame_px, frame_px), (0, 0) if closed else (frame_px, frame_px)),
        constant_values=thickness.max() + frame_height_mm,
    )

    rows, cols = thickness.shape
    if rows < 2 or cols < 3:
        raise ValueError("The curved lithophane is too small for this resolution.")

    phi = np.linspace(-arc / 2, arc / 2, cols, endpoint=not closed)
    heights = np.linspace(0, height_mm, rows)
    phi, heights = np.meshgrid(phi, heights)

    def wall(distance):
        return grid_points(distance * np.sin(phi), -distance * np.cos(phi), heights)

    vertices = np.concatenate(
        [wall(radius + thickness), wall(np.full_like(phi, radius))]
    )
    faces = curved_faces(rows, cols, closed)
    return mesh_from_faces(vertices, faces, name=CURVED_NAME.format(radius=radius))


def curved_faces(rows: int, cols: int, closed: bool) -> np.ndarray:
    """Connects an outer and an inner grid into a closed shell.

    The inner wall is straight from bottom to top, so each column needs only one
    quad. The open ends of an arc keep every inner point to match the end walls.
    """
    index = np.arange(rows * cols).reshape(rows, cols)
    if closed:
        index = np.column_stack([index, index[:, 0]])
    outer, inner = index, index + rows * cols

    def quads(a, b, c, d):
        a, b, c, d = (np.ravel(v) for v in (a, b, c, d))
        return [np.column_stack([a, b, c]), np.column_stack([a, c, d])]

    faces = quads(outer[:-1, :-1], outer[:-1, 1:], outer[1:, 1:], outer[1:, :-1])
    # Bottom and top rims
    faces += quads(inner[0, :-1], inner[0, 1:], outer[0, 1:], outer[0, :-1])
    faces += quads(outer[-1, :-1], outer[-1, 1:], inner[-1, 1:], inner[-1, :-1])

    plain = inner if closed else inner[:, 1:-1]
    faces += quads(plain[0, 1:], plain[0, :-1], plain[-1, :-1], plain[-1, 1:])

    if not closed:
        first, last = inner[:, 0], inner[:, -1]
        faces += quads(inner[:-1, 0], outer[:-1, 0], outer[1:, 0], inner[1:, 0])
        faces += quads(outer[:-1, -1], inner[:-1, -1], inner[1:, -1], outer[1:, -1])
        near, far = inner[:, 1], inner[:, -2]
        faces.append(fan(near[0], first))
        faces.append([[near[0], first[-1], near[-1]]])
        faces.append(fan(far[0], last[::-1]))
        faces.append([[far[0], far[-1], last[-1]]])

    return np.concatenate(faces)


def fan(center: int, line: np.ndarray) -> np.ndarray:
    """Joins one point to every segment of a line of points."""
    return np.column_stack([np.full(len(line) - 1, center), line[:-1], line[1:]])
