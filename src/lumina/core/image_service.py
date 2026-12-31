import math
import os

import cv2
import numpy as np

# Largest lithophane (width, height) made when no size is given.
DEFAULT_SIZE_MM = (100.0, 150.0)


def read_image(path: str, is_grayscale: bool) -> np.ndarray:
    """
    Reads the image at the given path and returns it as a numpy array.

    When `is_grayscale=True`, this function will read PNGs with
    IMREAD_UNCHANGED to detect an alpha channel. If present, fully-transparent
    pixels (alpha==0) are treated as white (255) in the returned grayscale
    image. This prevents transparent black from being interpreted as black and
    producing a full/solid lithophane plate.
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Image not found or is not a regular file: {path}")

    if is_grayscale:
        # Read unchanged so we can detect alpha channel for PNGs
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if img is None:
            raise ValueError(
                f"The image file is corrupted or in an unsupported format: {path}"
            )

        # If PNG has alpha channel (BGRA)
        if img.ndim == 3 and img.shape[2] == 4:
            bgr = img[:, :, :3]
            alpha = img[:, :, 3]
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            gray = gray.astype(np.uint8)
            # Treat fully transparent pixels as white (minimum thickness)
            gray[alpha == 0] = 255
            return gray

        # IMREAD_UNCHANGED ignores EXIF rotation, so photos without alpha are
        # read again with it applied. Otherwise phone portraits come out sideways.
        img = cv2.imread(path, cv2.IMREAD_ANYCOLOR | cv2.IMREAD_ANYDEPTH)

        # Regular BGR color image
        if img.ndim == 3 and img.shape[2] == 3:
            return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Already grayscale
        if img.ndim == 2:
            return img

        raise ValueError(f"Unsupported image format for grayscale read: {path}")

    # Fallback: color read (no alpha preservation)
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(
            f"The image file is corrupted or in an unsupported format: {path}"
        )
    return img


def normalize_image(image: np.ndarray) -> np.ndarray:
    """Normalize image to 0-1 range using min-max scaling.
    Args:
        image (np.ndarray): Image

    Returns:
        np.ndarray: Normalized image
    """
    min_val = np.min(image)
    max_val = np.max(image)

    if max_val == min_val:
        raise ValueError("Image has no contrast.")

    img = (image - min_val) / (max_val - min_val)
    return (img * 255).astype(np.uint8)


def invert_image(image: np.ndarray) -> np.ndarray:
    """Inverts the image.

    Args:
        image (np.ndarray): Input image.

    Returns:
        np.ndarray: Inverted image.
    """
    return 1 - np.double(image)


def resize_image(
    img: np.ndarray, width: float, height: float, resolution: int = 10
) -> np.ndarray:
    """
    Resizes the image to the specified width and height in mm.

    Args:
        img (np.ndarray): Input image.
        width (float): Target width in mm.
        height (float): Target height in mm.
        resolution (int): Pixels per mm resolution.

    Returns:
        np.ndarray: Resized image.
    """
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive numbers.")
    if resolution <= 0:
        raise ValueError("resolution must be a positive integer.")

    target_w = int(width * resolution)
    target_h = int(height * resolution)
    if target_w <= 0 or target_h <= 0:
        raise ValueError(
            f"Calculated dimensions ({target_w}x{target_h}) must be greater than zero."
        )

    z_dim = img.shape[2] if len(img.shape) == 3 else 1
    new_shape = (target_w, target_h, z_dim) if z_dim > 1 else (target_w, target_h)
    img = cv2.resize(img, new_shape, interpolation=cv2.INTER_AREA)
    return img


def fit_dimensions(
    photo_width: int,
    photo_height: int,
    width_mm: float | None,
    height_mm: float | None,
    frame_mm: float = 0.0,
    side_frames: bool = True,
) -> tuple[float, float]:
    """Fills in missing outer dimensions so the photo keeps its proportions.

    The frame takes the same width on every side, so proportions are matched
    on the area inside it.

    Args:
        photo_width (int): Photo width in pixels.
        photo_height (int): Photo height in pixels.
        width_mm (float | None): Outer width, or None to derive it.
        height_mm (float | None): Outer height, or None to derive it.
        frame_mm (float): Frame width on each side in mm.
        side_frames (bool): False if only the top and bottom have a frame, as on a cylinder.

    Returns:
        tuple[float, float]: Outer width and height in mm. With neither given,
        the largest size that fits within DEFAULT_SIZE_MM.
    """
    if width_mm is not None and height_mm is not None:
        return width_mm, height_mm

    border = 2 * frame_mm
    side = border if side_frames else 0.0
    if width_mm is not None:
        return width_mm, (width_mm - side) * photo_height / photo_width + border
    if height_mm is not None:
        return (height_mm - border) * photo_width / photo_height + side, height_mm

    max_width, max_height = DEFAULT_SIZE_MM
    scale = min((max_width - side) / photo_width, (max_height - border) / photo_height)
    return photo_width * scale + side, photo_height * scale + border


def crop_to_aspect(img: np.ndarray, width: float, height: float) -> np.ndarray:
    """Crops the image around its center to the proportions of width x height.

    Args:
        img (np.ndarray): Input image.
        width (float): Target width, in any unit.
        height (float): Target height, in the same unit.

    Returns:
        np.ndarray: Cropped view of the image.
    """
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive numbers.")

    h, w = img.shape[:2]
    crop_w = min(w, max(1, round(h * width / height)))
    crop_h = min(h, max(1, round(w * height / width)))
    left = (w - crop_w) // 2
    top = (h - crop_h) // 2
    return img[top : top + crop_h, left : left + crop_w]


def scale_image(
    img: np.ndarray, width_mm: int = 100, resolution: int = 10
) -> np.ndarray:
    """
    Scales image to given width in mm with given resolution in pixel/mm.

    Args:
        img (np.ndarray): Image to scale
        width_mm (int, optional): Width of image in mm. Defaults to 100.
        resolution (int, optional): Resolution in pixels per mm. Defaults to 10.

    Returns:
        np.ndarray: Scaled image
    """
    y_dim = img.shape[0]
    x_dim = img.shape[1]
    z_dim = img.shape[2] if len(img.shape) == 3 else 1
    scale = width_mm * resolution / x_dim
    new_shape = (
        (int(y_dim * scale), int(x_dim * scale), z_dim)
        if z_dim > 1
        else (int(y_dim * scale), int(x_dim * scale))
    )
    img = cv2.resize(img, new_shape, interpolation=cv2.INTER_AREA)
    return img


def enhance_contrast(img: np.ndarray) -> np.ndarray:
    """Enhances the contrast of a grayscale image using CLAHE.
    Args:
        img (np.ndarray): Grayscale input image.
    Returns:
        np.ndarray: Contrast-enhanced image.
    """
    # 1. Grayscale force
    if len(img.shape) == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 2. Normalize to uint8
    if img.dtype != np.uint8:
        img = normalize_image(img)

    # 3. CLAHE uygula
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img = clahe.apply(img)

    # 4. tekrar float 0–1 aralığına al
    return img.astype(np.float32) / 255.0


def show_image_window(window_name: str, img: np.ndarray) -> None:
    """Displays the image in a window for debugging purposes.

    Args:
        window_name (str): Name of the window.
        img (np.ndarray): Image to display.
    """
    cv2.imshow(window_name, img)
    cv2.waitKey(0)
    cv2.destroyAllWindows()


def to_spiral(img, lines=60, angle_step=0.05) -> np.ndarray:
    """Creates a spiral image from an image.

    Args:
        img (np.ndarray): Input image.
        lines (int): Number of lines in the spiral. Defaults to 60.
        angle_step (float): Angle step for the spiral. Defaults to 0.05.

    Returns:
        np.ndarray: Spiral image.
    """
    if lines <= 0:
        raise ValueError("lines must be a positive integer.")
    if angle_step <= 0:
        raise ValueError("angle_step must be a positive number.")

    h, w = img.shape
    center = (w // 2, h // 2)
    max_r = min(center)

    canvas = np.zeros((h, w, 4), dtype=np.uint8)

    theta = 0
    prev_pt = None
    black_pixel = (0, 0, 0, 255)

    while True:
        # r = (theta / 2pi) * (max_r / count of lines)
        r = (theta / (2 * math.pi)) * (max_r / lines)
        if r >= max_r:
            break

        x = int(center[0] + r * math.cos(theta))
        y = int(center[1] + r * math.sin(theta))

        if x < 0 or x >= w or y < 0 or y >= h:
            theta += angle_step
            continue

        thickness = int((255 - img[y, x]) / 50) + 1

        if prev_pt:
            cv2.line(canvas, prev_pt, (x, y), black_pixel, thickness, cv2.LINE_AA)

        prev_pt = (x, y)
        theta += angle_step

    return canvas
