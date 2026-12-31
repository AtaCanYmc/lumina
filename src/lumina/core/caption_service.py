import cv2
import numpy as np

DEFAULT_CAPTION_MM = 8.0

# The text is drawn once at this size, then scaled to the caption.
FONT_PX = 100
LINE_PX, BASELINE_PX = 140, 105  # leaves room for accents and descenders


def clean_caption(text: str | None) -> str:
    """Puts the caption on one line. Returns an empty string for no caption."""
    return " ".join((text or "").split())


def draw_caption(text: str, width: int, height: int) -> np.ndarray:
    """Draws black text on a white strip, as large as fits.

    Args:
        text (str): One line of text.
        width (int): Width of the strip in pixels.
        height (int): Height of the strip in pixels.

    Returns:
        np.ndarray: Float image from 0 to 1.
    """
    if not hasattr(cv2, "FontFace"):
        raise ValueError(
            "Captions need OpenCV 5 or later. Install it with "
            "pip install --upgrade opencv-python"
        )
    font = cv2.FontFace("sans")
    text_width = cv2.getTextSize((0, 0), text, (0, 0), font, FONT_PX, 600)[2]
    line = np.full((LINE_PX, text_width + 40), 255, dtype=np.uint8)
    cv2.putText(line, text, (20, BASELINE_PX), (0, 0, 0), font, FONT_PX, 600)
    ink = np.flatnonzero((line < 255).any(axis=0))
    line = line[:, ink[0] : ink[-1] + 1]

    scale = min(0.95 * width / line.shape[1], height / LINE_PX)
    size = [max(1, round(side * scale)) for side in line.shape[::-1]]
    line = cv2.resize(line, size, interpolation=cv2.INTER_AREA)
    strip = np.ones((height, width))
    top, left = (height - size[1]) // 2, (width - size[0]) // 2
    strip[top : top + size[1], left : left + size[0]] = line / 255
    return strip
