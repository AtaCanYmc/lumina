import math

import cv2
import numpy as np
from stl import Mesh, mesh

from .image_service import fit_dimensions, read_image
from .shapes import ShapeFactory

# Building a mesh takes about 7 times the memory of its STL file. Above this
# size, the command line and the desktop app ask before they start.
LARGE_STL_BYTES = 250 * 1024 * 1024


def estimate_stl_bytes(
    width_mm: float, height_mm: float, resolution: float, shape: str = "rect"
) -> int:
    """Estimates the STL file size of a lithophane without building it.

    Each grid cell of the relief has two triangles of 50 bytes. The rest of the
    mesh adds a few percent at most.
    """
    filled = ShapeFactory.get_strategy(shape).create_mask(200, 200).mean()
    return int(width_mm * height_mm * resolution**2 * filled * 100)


def expected_stl_bytes(photo_path: str, settings: dict) -> int:
    """Estimates the STL size for the arguments of a lithophane function."""
    width, height = settings["width_mm"], settings["height_mm"]
    angle = settings.get("angle")
    if settings.get("diameter_mm") is not None:
        width = math.pi * settings["diameter_mm"] * angle / 360
    if width is None or height is None:
        photo_height, photo_width = read_image(photo_path, is_grayscale=True).shape
        width, height = fit_dimensions(
            photo_width,
            photo_height,
            width,
            height,
            frame_mm=settings["frame_thick_mm"],
            side_frames=angle != 360,
        )
    return estimate_stl_bytes(
        width, height, settings["resolution"], settings.get("shape", "rect")
    )


def add_frame_to_z(
    z, frame_mm, resolution: float = 5, extra_height_mm: float = 0
) -> np.ndarray:
    """Adds a frame around the z matrix.

    Args:
        z (np.ndarray): Z matrix
        frame_mm (float): Frame size in mm
        resolution (int, optional): Image resolution in pixels per mm. Defaults to 5.
        extra_height_mm (int, optional): Extra height to add to frame. Defaults to 0.

    Returns:
        np.ndarray: Z matrix with frame
    """
    if frame_mm <= 0:
        return z

    frame_pxl = int(frame_mm * resolution)
    frame_height = np.max(z) + extra_height_mm
    new_shape = (z.shape[0] + 2 * frame_pxl, z.shape[1] + 2 * frame_pxl)
    z_framed = np.full(new_shape, frame_height)
    z_framed[frame_pxl:-frame_pxl, frame_pxl:-frame_pxl] = z
    return z_framed


def jpg_to_stl(
    image: np.ndarray,
    max_thick: float = 3.0,
    min_thick: float = 0.5,
    resolution: int = 5,
    invert: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Function to convert filename to stl with given width.

    Args:
        image (np.ndarray): Path to image file
        max_thick (float, optional): Maximum thickness in mm. Defaults to 3.0.
        min_thick (float, optional): Minimum thickness in mm. Defaults to 0.5.
        resolution (int, optional): Image resolution in pixels per mm. Defaults to 10.
        invert (bool, optional): Invert image. Defaults to True.

    Returns:
        tuple[np.ndarray, np.ndarray, np.ndarray]: x, y, z matrices
    """

    # Ensure image is a float array in 0..1 range. Accept either 0..255 uint8 or 0..1 floats.
    image = np.asarray(image)
    if image.dtype == np.uint8 or image.max() > 1.5:
        # likely 0..255
        image = image.astype(np.float64) / 255.0
    else:
        image = image.astype(np.float64)

    if len(image.shape) > 2:
        raise RuntimeError(
            f"Image shape {image.shape} is not supported. "
            f"Only grayscale images are supported."
        )

    if resolution <= 0:
        raise ValueError("Resolution must be a positive integer.")

    if min_thick >= max_thick:
        raise ValueError("min_thick must be less than max_thick.")

    # Flip image vertically
    image = np.flipud(image)

    # Invert threshold for z matrix
    if invert:
        image = 1 - image

    # Scale z matrix to desired max depth and add base height
    depth_mm = max_thick - min_thick
    offset_mm = min_thick
    z = image * depth_mm + offset_mm

    # Add a thin back plane
    z_with_back = np.zeros([z.shape[0] + 2, z.shape[1] + 2])
    z_with_back[1:-1, 1:-1] = z
    z = z_with_back

    x1 = np.linspace(0, z.shape[1] / resolution, z.shape[1])
    y1 = np.linspace(0, z.shape[0] / resolution, z.shape[0])
    x, y = np.meshgrid(x1, y1)
    x = np.fliplr(x)
    return x, y, z


def shape_mask(height, width, shape="circle"):
    """
    Deprecated: Use ShapeStrategy classes instead.
    Maintained for backward compatibility if needed, using the new strategies.
    """
    strategy = ShapeFactory.get_strategy(shape)
    return strategy.create_mask(height, width)


def create_solid_lithophane(x, y, z, mask=None) -> mesh.Mesh:
    """Creates a solid flat lithophane STL file.

    Args:
        x (np.ndarray): X matrix
        y (np.ndarray): Y matrix
        z (np.ndarray): Z matrix
        mask (np.ndarray, optional): Boolean mask for valid vertices. Defaults to None.

    Returns:
        mesh.Mesh
    """
    # Sanitize Z matrix: replace NaN/inf, ensure finite and within reasonable bounds.
    # This defends against earlier pipeline errors or corrupted inputs that
    # can produce extreme Z spikes (negative/positive).
    # We perform a conservative clamp using a robust estimate of the finite range.
    z = np.asarray(z, dtype=np.float64)
    # Replace NaN with minimum finite value (or 0 if no finite values)
    finite_mask = np.isfinite(z)
    if not np.any(finite_mask):
        # If nothing finite, fallback to zeros
        z[:] = 0.0
    else:
        finite_vals = z[finite_mask]
        finite_min = float(np.min(finite_vals))
        finite_max = float(np.max(finite_vals))
        # Replace non-finite entries
        z[~finite_mask] = finite_min
        # Clamp extremes to a slightly extended finite range
        margin = max(1.0, (finite_max - finite_min) * 0.1)
        z = np.clip(z, finite_min - margin, finite_max + margin)

    rows, cols = z.shape
    offset = rows * cols
    vertices = np.concatenate(
        [grid_points(x, y, z), grid_points(x, y, np.zeros_like(z))]
    )

    # The padding lets every cell look up its 4 neighbours.
    if mask is None:
        mask = np.ones(z.shape, dtype=bool)
    valid = np.pad(valid_cells(mask), 1)

    r, c = np.nonzero(valid[1:-1, 1:-1])
    lt = r * cols + c
    rt, lb, rb = lt + 1, lt + cols, lt + cols + 1

    # Front face (Z+ direction)
    faces = [np.column_stack([lt, lb, rt]), np.column_stack([rt, lb, rb])]

    # Walls, wherever the neighbouring cell is not part of the shape
    for neighbor, start, end in (
        (valid[1:-1, :-2], lt, lb),  # left
        (valid[1:-1, 2:], rb, rt),  # right
        (valid[:-2, 1:-1], rt, lt),  # top
        (valid[2:, 1:-1], lb, rb),  # bottom
    ):
        open_side = ~neighbor[r, c]
        start, end = start[open_side], end[open_side]
        faces.append(np.column_stack([start, start + offset, end]))
        faces.append(np.column_stack([end, start + offset, end + offset]))

    # Back face (Z- direction)
    faces.append(flat_back_faces(valid) + offset)

    return mesh_from_faces(vertices, np.concatenate(faces))


def valid_cells(mask: np.ndarray) -> np.ndarray:
    """Marks the cells (quads) that have all 4 corners inside the mask."""
    return mask[:-1, :-1] & mask[:-1, 1:] & mask[1:, :-1] & mask[1:, 1:]


def fit_to_size(used: np.ndarray, size_mm: float) -> np.ndarray:
    """Spaces grid lines so that the cells in use span exactly 0 to size_mm.

    Args:
        used (np.ndarray): For each cell along one axis, whether the outline covers it.
        size_mm (float): Outer size along that axis.

    Returns:
        np.ndarray: Position of each grid line in mm.
    """
    cells = np.flatnonzero(used)
    if not cells.size:
        raise ValueError("The lithophane is too small for this resolution.")
    first, last = cells[0], cells[-1] + 1
    return (np.arange(len(used) + 1) - first) * size_mm / (last - first)


def grid_points(x, y, z) -> np.ndarray:
    """Stacks coordinate grids into an (n, 3) array of points."""
    return np.column_stack([np.ravel(x), np.ravel(y), np.ravel(z)])


def mesh_from_faces(vertices: np.ndarray, faces: np.ndarray, name: str = "") -> Mesh:
    """Builds a mesh from (n, 3) vertices and (m, 3) vertex indices."""
    data = np.zeros(len(faces), dtype=mesh.Mesh.dtype)
    data["vectors"] = vertices[faces]
    return mesh.Mesh(data, name=name)


def flat_back_faces(valid: np.ndarray) -> np.ndarray:
    """Covers the flat back with one strip of triangles per run of cells in a row.

    A grid point is only needed where the outline passes through it. Points with
    valid cells on all four sides are left out, in both rows that share them, so
    neighbouring strips still meet edge to edge and the mesh stays closed.

    Args:
        valid (np.ndarray): Valid cells, with a border of invalid cells around them.

    Returns:
        np.ndarray: Triangles as (n, 3) grid point indices.
    """
    cols = valid.shape[1] - 1
    interior = valid[:-1, :-1] & valid[:-1, 1:] & valid[1:, :-1] & valid[1:, 1:]
    faces = []
    for row, cells in enumerate(valid[1:-1]):
        changes = np.flatnonzero(cells[1:] != cells[:-1])
        for start, end in zip(changes[::2], changes[1::2]):
            top, bottom = (
                line * cols + start + np.flatnonzero(~interior[line, start : end + 1])
                for line in (row, row + 1)
            )
            # Fan along each edge. The two fans meet at a shared diagonal.
            faces += [(a, b, bottom[0]) for a, b in zip(top[:-1], top[1:])]
            faces += [(top[-1], b, a) for a, b in zip(bottom[:-1], bottom[1:])]
    return np.array(faces, dtype=np.int64).reshape(-1, 3)


def image_to_flat_stl(
    image: np.ndarray,
    max_th: float,
    min_th: float,
    frame_thick_mm: float,
    frame_height_mm: float = 0.0,
    resolution: int = 5,
    shape: str = "rect",
    width_mm: float | None = None,
    height_mm: float | None = None,
) -> Mesh:
    """Converts an image to an STL file path.

    Supported shapes:
        rect
        circle
        heart

    Args:
        image (np.ndarray): Input image
        max_th (float): Maximum thickness in mm
        min_th (float): Minimum thickness in mm
        frame_thick_mm (float): Frame size in mm
        frame_height_mm (float): Frame height in mm
        resolution (int): Image resolution in pixels per mm
        shape (str): Image shape
        width_mm (float | None): Outer width, frame included. Follows from the number of pixels if omitted.
        height_mm (float | None): Outer height, frame included. Follows from the number of pixels if omitted.

    Returns:
        Mesh
    """
    # 1. Generate base Z matrix (tight, only backplane border)
    _, _, z = jpg_to_stl(
        image=image,
        max_thick=max_th,
        min_thick=min_th,
        resolution=resolution,
    )

    # 2. Add Frame Padding (Physical Space)
    # We add the frame space to Z. This creates a high-Z border around the image.
    # For Rect shape, this is the final frame.
    # For Shapes, this provides the canvas for the shaped frame, and the corners will be cut.
    z = add_frame_to_z(
        z=z,
        frame_mm=frame_thick_mm,
        resolution=resolution,
        extra_height_mm=frame_height_mm,
    )

    # Sanity clamp: ensure Z values stay within expected physical bounds.
    # This protects against corrupted inputs or earlier bugs that create
    # extremely large/small Z values (seen as long spikes / "sopa").
    # Allow a tiny epsilon margin.
    eps = 1e-6
    z_min_allowed = min_th - eps
    z_max_allowed = max_th + frame_height_mm + eps
    z = np.clip(z, z_min_allowed, z_max_allowed)

    # 3. Generate Mask and Fix Z-Levels

    # Calculate dimensions of the inner content (Image + Backplane)
    # The frame padding was added to all sides.
    frame_pxl = int(frame_thick_mm * resolution)

    # Total Z shape is (H_img + 2 + 2*frame_pxl, W_img + 2 + 2*frame_pxl)
    # The "Content" (Image+Backplane) is in the middle.
    h_total, w_total = z.shape
    h_inner = h_total - 2 * frame_pxl
    w_inner = w_total - 2 * frame_pxl

    if shape == "rect":
        # Rect: Valid everywhere.
        mask = np.ones(z.shape, dtype=bool)
    else:
        # Shapes: We need to mask the content and dilate for frame.

        # Inner Mask: covers the Content area.
        # Note: The content itself has a 1px backplane border from jpg_to_stl.
        # We usually want the shape to apply to the IMAGE, essentially cutting the backplane corners too.
        # If we use h_inner, w_inner, we are masking the "Image + Backplane".
        strategy = ShapeFactory.get_strategy(shape)
        # Create mask for the inner content
        inner_content_mask = strategy.create_mask(h_inner, w_inner)

        # Place inner mask into full-size array
        full_mask_uint8 = np.zeros(z.shape, dtype=np.uint8)
        full_mask_uint8[
            frame_pxl : frame_pxl + h_inner, frame_pxl : frame_pxl + w_inner
        ] = inner_content_mask.astype(np.uint8)

        # Dilate to create Frame
        if frame_thick_mm > 0:
            k_size = 2 * frame_pxl + 1
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_size, k_size))
            outer_mask = cv2.dilate(full_mask_uint8, kernel)
            mask = outer_mask.astype(bool)

            # Fix Z-levels for the actual shaped frame
            # The frame is the region between the inner mask and the outer mask.
            inner_placed_mask = full_mask_uint8.astype(bool)
            frame_region = mask & (~inner_placed_mask)

            # Force Z to frame_height in the frame region.
            # This handles the case where the shaped frame overlaps the low-Z image corners.
            # Calculate desired frame height: Max Z (which includes the high border from add_frame_to_z)
            # strictly speaking, add_frame_to_z set the border to (max(image) + extra).
            # So np.max(z) is correct.
            frame_height = np.max(z)
            z[frame_region] = frame_height

        else:
            mask = full_mask_uint8.astype(bool)

    # 4. Space the X, Y grid so the outline has the requested size. The border
    # around the image adds pixels, so pixel counts alone come out too large.
    if width_mm is None:
        width_mm = w_total / resolution
    if height_mm is None:
        height_mm = h_total / resolution
    cells = valid_cells(mask)
    x1 = fit_to_size(cells.any(axis=0), width_mm)
    y1 = fit_to_size(cells.any(axis=1), height_mm)
    x, y = np.meshgrid(width_mm - x1, y1)

    stl = create_solid_lithophane(x, y, z, mask=mask)
    return stl


def apply_shape_to_heightmap(heightmap, shape="circle", min_thickness=0.8):
    h, w = heightmap.shape
    # Use Factory/Strategy to get mask
    strategy = ShapeFactory.get_strategy(shape)
    mask = strategy.create_mask(h, w)

    shaped = heightmap.copy()
    shaped[~mask] = min_thickness

    return shaped, mask
