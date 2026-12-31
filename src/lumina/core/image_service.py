import math
import os

import cv2
import numpy as np

from .caption_service import DEFAULT_CAPTION_MM, clean_caption, draw_caption
from .shapes import ImageShape, RectShape, ShapeStrategy

# Largest lithophane (width, height) made when no size is given.
DEFAULT_SIZE_MM = (100.0, 150.0)

# Converts between pixel values and amounts of light.
GAMMA = 2.2

PHOTO_SUFFIXES = (
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
    ".heic",
    ".heif",
)


def read_image(path: str, is_grayscale: bool) -> np.ndarray:
    """Reads a photo as 8-bit pixels, the right way up.

    16-bit photos are scaled down to 8 bits. Transparent pixels are blended into
    white, the thinnest part of a lithophane, in proportion to their transparency.

    Args:
        path (str): Path to the photo. HEIC needs the optional pi-heif package.
        is_grayscale (bool): True for one channel, False for BGR.

    Returns:
        np.ndarray: uint8 image of shape (h, w) or (h, w, 3).
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Image not found or is not a regular file: {path}")

    # cv2.imread cannot open paths with non-ASCII characters on Windows.
    data = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_UNCHANGED) if data.size else None
    if img is None and data[4:8].tobytes() == b"ftyp":
        img = decode_heic(data.tobytes(), path)
    elif img is not None and not has_alpha(img):
        # IMREAD_UNCHANGED ignores EXIF rotation, so photos without alpha are
        # read again with it applied. Otherwise phone portraits come out sideways.
        img = cv2.imdecode(data, cv2.IMREAD_ANYCOLOR | cv2.IMREAD_ANYDEPTH)
    if img is None:
        raise ValueError(
            f"The image file is corrupted or in an unsupported format: {path}"
        )

    img = to_8_bit(img)
    if has_alpha(img):
        alpha = img[:, :, 3:].astype(np.float32) / 255
        img = np.rint(img[:, :, :3] * alpha + 255 * (1 - alpha)).astype(np.uint8)

    if is_grayscale:
        return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return img if img.ndim == 3 else cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)


def read_outline(path: str) -> ImageShape:
    """Reads a black shape on a white or transparent background as an outline.

    In a picture with transparent areas, every solid pixel belongs to the shape,
    whatever its color.
    """
    gray = read_image(path, is_grayscale=True)  # Also reports unreadable files
    img = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    if img is not None and has_alpha(img):
        alpha = to_8_bit(img)[:, :, 3]
        if alpha.min() < 128:
            return ImageShape(alpha >= 128)
    return ImageShape(gray < 128)


def has_alpha(img: np.ndarray) -> bool:
    return img.ndim == 3 and img.shape[2] == 4


def to_8_bit(img: np.ndarray) -> np.ndarray:
    """Scales 16-bit pixels, or floats from 0 to 1, to 8 bits."""
    if img.dtype == np.uint8:
        return img
    if img.dtype == np.uint16:
        return np.rint(img / 257).astype(np.uint8)
    if np.issubdtype(img.dtype, np.floating):
        return np.rint(np.clip(np.nan_to_num(img), 0, 1) * 255).astype(np.uint8)
    raise ValueError(f"Unsupported pixel type: {img.dtype}")


def decode_heic(data: bytes, path: str) -> np.ndarray:
    """Decodes an iPhone photo to 8-bit BGR or BGRA. The rotation is already applied."""
    try:
        import pi_heif
    except ImportError as e:
        raise ValueError(
            f"HEIC photos need an extra package: {path}. Install it with "
            'pip install "lumina-tools[heic]", or export the photo as JPG.'
        ) from e

    try:
        # A copy, because the pixels are freed together with the HeifFile object.
        img = np.array(pi_heif.open_heif(data, convert_hdr_to_8bit=True))
    except Exception as e:
        raise ValueError(
            f"The image file is corrupted or in an unsupported format: {path}"
        ) from e
    if img.ndim == 2:
        return img
    code = cv2.COLOR_RGBA2BGRA if has_alpha(img) else cv2.COLOR_RGB2BGR
    return cv2.cvtColor(img, code)


def write_image(path: str, img: np.ndarray) -> None:
    """Saves an image in the format of the file extension, PNG by default.

    Unlike cv2.imwrite, this accepts non-ASCII paths on Windows and raises an
    error if the file cannot be written.
    """
    _, encoded = cv2.imencode(os.path.splitext(path)[1] or ".png", img)
    encoded.tofile(path)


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
    caption_mm: float = 0.0,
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
        caption_mm (float): Height of a caption below the photo.

    Returns:
        tuple[float, float]: Outer width and height in mm. With neither given,
        the largest size that fits within DEFAULT_SIZE_MM.
    """
    if width_mm is not None and height_mm is not None:
        return width_mm, height_mm

    border = 2 * frame_mm
    side = border if side_frames else 0.0
    border += caption_mm
    if width_mm is not None:
        return width_mm, (width_mm - side) * photo_height / photo_width + border
    if height_mm is not None:
        return (height_mm - border) * photo_width / photo_height + side, height_mm

    max_width, max_height = DEFAULT_SIZE_MM
    scale = min((max_width - side) / photo_width, (max_height - border) / photo_height)
    return photo_width * scale + side, photo_height * scale + border


def crop_to_aspect(
    img: np.ndarray, width: float, height: float, x: float = 0.5, y: float = 0.5
) -> np.ndarray:
    """Crops the image to the proportions of width x height.

    Args:
        img (np.ndarray): Input image.
        width (float): Target width, in any unit.
        height (float): Target height, in the same unit.
        x (float): Which part to keep if the image is too wide, from 0 (left) to 1 (right).
        y (float): Which part to keep if the image is too tall, from 0 (top) to 1 (bottom).

    Returns:
        np.ndarray: Cropped view of the image.
    """
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive numbers.")
    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise ValueError("The crop position must be between 0 and 1.")

    h, w = img.shape[:2]
    crop_w = min(w, max(1, round(h * width / height)))
    crop_h = min(h, max(1, round(w * height / width)))
    left = int((w - crop_w) * x)
    top = int((h - crop_h) * y)
    return img[top : top + crop_h, left : left + crop_w]


def adjust_tones(img: np.ndarray, brightness: float, contrast: float) -> np.ndarray:
    """Changes brightness and contrast, each from -100 to 100. 0 changes nothing.

    Args:
        img (np.ndarray): Grayscale image, uint8 or float from 0 to 1.

    Returns:
        np.ndarray: The same image if both are 0, or a float image from 0 to 1.
    """
    if not (-100 <= brightness <= 100 and -100 <= contrast <= 100):
        raise ValueError("brightness and contrast must be between -100 and 100.")
    if not brightness and not contrast:
        return img
    changed = (to_unit_range(img) - 0.5) * (1 + contrast / 100) + 0.5 + brightness / 200
    return np.clip(changed, 0, 1)


def to_unit_range(img: np.ndarray) -> np.ndarray:
    """Converts uint8 pixels to floats from 0 to 1. Floats keep their values."""
    return img / 255 if img.dtype == np.uint8 else img.astype(np.float64)


def match_filament(
    img: np.ndarray, absorption_per_mm: float, relief_mm: float
) -> np.ndarray:
    """Changes the tones so the light that comes through matches the photo.

    Thickness follows brightness in a straight line, but plastic dims light
    exponentially. This bends the brightness to cancel that out. Black still gets
    the full relief, white none.

    Args:
        img (np.ndarray): Grayscale image, uint8 or float from 0 to 1.
        absorption_per_mm (float): How strongly the filament dims light.
        relief_mm (float): Difference between the largest and smallest thickness.

    Returns:
        np.ndarray: Float image from 0 to 1.
    """
    if absorption_per_mm <= 0:
        raise ValueError("absorption_per_mm must be a positive number.")
    darkest = np.exp(-absorption_per_mm * relief_mm)
    light = darkest + (1 - darkest) * to_unit_range(img) ** GAMMA
    return np.clip(1 + np.log(light) / (absorption_per_mm * relief_mm), 0, 1)


def prepare_photo(
    photo: str | np.ndarray,
    width_mm: float | None,
    height_mm: float | None,
    max_thickness: float,
    min_thickness: float,
    frame_mm: float,
    resolution: float,
    enhance: bool,
    normalize: bool,
    crop: bool,
    mirror: bool,
    side_frames: bool = True,
    crop_x: float = 0.5,
    crop_y: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    absorption_per_mm: float | None = None,
    caption: str | None = None,
    caption_height_mm: float = DEFAULT_CAPTION_MM,
    outline: ShapeStrategy | None = None,
) -> tuple[np.ndarray, float, float]:
    """Validates the settings and resizes the photo to the area inside the frame.

    The photo is a path, or a grayscale image that was already read. An outline from
    a picture keeps its own proportions, and the photo is cropped to fill it.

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

    img = photo if isinstance(photo, np.ndarray) else read_image(photo, True)
    caption = clean_caption(caption)
    if caption and not isinstance(outline, RectShape | None):
        raise ValueError("A caption needs a rectangle, a curved panel or a cylinder.")
    if caption and caption_height_mm <= 0:
        raise ValueError("caption_height_mm must be a positive number.")
    caption_mm = caption_height_mm if caption else 0.0

    fitted_width, fitted_height = img.shape[1], img.shape[0]
    if isinstance(outline, ImageShape) and (width_mm is None or height_mm is None):
        fitted_width, fitted_height = outline.size
        crop = True
    width_mm, height_mm = fit_dimensions(
        photo_width=fitted_width,
        photo_height=fitted_height,
        width_mm=width_mm,
        height_mm=height_mm,
        frame_mm=frame_mm,
        side_frames=side_frames,
        caption_mm=caption_mm,
    )

    inner_width = width_mm - (2 * frame_mm if side_frames else 0)
    inner_height = height_mm - 2 * frame_mm
    if inner_width <= 0 or inner_height <= 0:
        raise ValueError(
            f"Frame thickness ({frame_mm} mm) is too large for image dimensions "
            f"({width_mm:g}x{height_mm:g} mm). Inner area must be greater than zero."
        )

    photo_height = inner_height - caption_mm
    if photo_height < caption_mm:
        raise ValueError(
            f"The caption ({caption_mm:g} mm) takes more than half of the height. "
            "Use a lower caption or a taller lithophane."
        )

    if crop:
        img = crop_to_aspect(img, inner_width, photo_height, crop_x, crop_y)

    if normalize:
        img = normalize_image(img)

    if enhance:
        img = enhance_contrast(img)

    img = adjust_tones(img, brightness, contrast)
    img = resize_image(
        img=img, width=inner_width, height=photo_height, resolution=resolution
    )
    if absorption_per_mm is not None:
        img = match_filament(img, absorption_per_mm, max_thickness - min_thickness)
    if caption:
        strip_px = int(inner_height * resolution) - img.shape[0]
        strip = draw_caption(caption, img.shape[1], strip_px)
        img = np.concatenate([to_unit_range(img), strip])
    if mirror:
        img = np.fliplr(img)
    return img, width_mm, height_mm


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
