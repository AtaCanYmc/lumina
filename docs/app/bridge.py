"""Connects the web page to Lumina. Runs in the browser, inside worker.js."""

import json
import os

import cv2
import numpy as np

import lumina
from lumina.core.color_service import (
    COLOR_ABSORPTION_PER_MM,
    expected_color_bytes,
    render_color,
)
from lumina.core.image_service import (
    adjust_tones,
    crop_to_aspect,
    read_image,
    read_outline,
)
from lumina.core.preview_service import ABSORPTION_PER_MM, render_backlit
from lumina.core.stl_service import expected_stl_bytes

# WebAssembly has at most 4 GB, and building takes about seven times the file size.
PARTS = {
    "base": lumina.tealight_base,
    "clip": lumina.nightlight_mount,
    "tile": lumina.filament_test_tile,
    "color-tile": lumina.color_test_tile,
}
MAX_STL_BYTES = 150_000_000
PREVIEW_PHOTO_PX = 1600

state = {
    "photo": None,
    "small": None,
    "color": None,
    "small_color": None,
    "model": None,
}


def load_photo(path: str) -> dict:
    """Reads the photo once, because decoding a large one takes seconds here."""
    color = read_image(path, is_grayscale=False)
    photo = cv2.cvtColor(color, cv2.COLOR_BGR2GRAY)
    scale = min(1, PREVIEW_PHOTO_PX / max(photo.shape))
    for name, image in (("small", photo), ("small_color", color)):
        state[name] = cv2.resize(
            image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA
        )
    state["photo"], state["color"], state["model"] = photo, color, None
    return {"width": photo.shape[1], "height": photo.shape[0]}


def load_outline(path: str) -> dict:
    width, height = read_outline(path).size
    return {"width": width, "height": height}


def lithophane_options(settings: dict) -> dict:
    """Turns the form into arguments that the preview and the model share."""
    if settings["min_thickness"] >= settings["max_thickness"]:
        raise ValueError("White parts must be thinner than black parts.")
    shape = settings["shape"]
    width, height = settings["width_mm"], settings["height_mm"]
    if shape in ("circle", "heart"):
        height = width
    options = {
        "width_mm": width,
        "height_mm": height,
        "crop": width is not None and height is not None,
    }
    for name in (
        "min_thickness",
        "max_thickness",
        "frame_thick_mm",
        "crop_x",
        "crop_y",
        "brightness",
        "contrast",
        "mirror",
        "absorption_per_mm",
    ):
        options[name] = settings[name]
    if shape == "curved":
        options["angle"] = settings["angle"]
    elif shape == "cylinder":
        options.update(angle=360, width_mm=None, diameter_mm=width)
    else:
        options["loop_mm"] = settings["loop_mm"]
        if shape == "outline":
            options["outline_path"] = settings["outline_path"]
        else:
            options["shape"] = shape
    return options


def color_options(settings: dict) -> dict:
    """Turns the form into arguments for a color lithophane."""
    options = lithophane_options({**settings, "shape": "rect"})
    del options["loop_mm"], options["shape"]
    options["absorption_per_mm"] = settings["absorption_per_mm"] or ABSORPTION_PER_MM
    options["color_absorption"] = tuple(
        value or COLOR_ABSORPTION_PER_MM for value in settings["color_absorption"]
    )
    options["layer_mm"] = settings["layer_mm"]
    return options


def preview(settings: dict, path: str) -> dict:
    if settings["shape"] == "color":
        picture = render_color(state["small_color"], **color_options(settings))
    else:
        picture = render_backlit(state["small"], **lithophane_options(settings))
    cv2.imwrite(path, picture)
    return {}


def build(settings: dict) -> dict:
    in_color = settings["shape"] == "color"
    options = color_options(settings) if in_color else lithophane_options(settings)
    options["resolution"] = settings["resolution"]
    state["model"] = None  # Free the last one before the next is built
    if in_color:
        size = expected_color_bytes(state["color"], options)
    else:
        options["frame_height_mm"] = settings["frame_height_mm"]
        size = expected_stl_bytes(state["photo"], options)
    if size > MAX_STL_BYTES:
        raise ValueError(
            f"This model would be about {size / 1e6:.0f} MB, too large for a browser. "
            "Lower the size or the detail, or use the desktop app."
        )
    if in_color:
        parts = state["model"] = lumina.color_lithophane(state["color"], **options)
        points = np.concatenate(
            [part.vectors.reshape(-1, 3) for part in parts.values()]
        )
        return {
            "size_mm": [round(float(length), 1) for length in np.ptp(points, axis=0)],
            "grams": sum(
                lumina.get_mesh_stats(part)["weight_grams"] for part in parts.values()
            ),
            "filaments": [name for name in parts if name != "relief"],
        }
    make = lumina.curved_lithophane if "angle" in options else lumina.flat_lithophane
    model = state["model"] = make(state["photo"], **options)
    size_mm = np.ptp(model.vectors.reshape(-1, 3), axis=0)
    return {
        "size_mm": [round(float(length), 1) for length in size_mm],
        "grams": lumina.get_mesh_stats(model)["weight_grams"],
        "stl_bytes": 84 + 50 * len(model.vectors),
    }


def save(path: str) -> dict:
    save_model(state["model"], path)
    return {}


def save_model(model, path: str) -> None:
    """Color lithophanes are several meshes, everything else is one."""
    save = lumina.save_color_3mf if isinstance(model, dict) else lumina.save_mesh
    save(model, path)


def save_viewer(path: str) -> dict:
    stl_path = path + ".stl"
    lumina.save_mesh(state["model"], stl_path)
    html = lumina.generate_viewer_html(stl_path)
    os.remove(stl_path)
    with open(path, "w", encoding="utf-8") as file:
        file.write(html)
    return {}


def draw_spiral(settings: dict, path: str) -> dict:
    """Draws the middle or the chosen part of the photo, cropped to a square."""
    photo = crop_to_aspect(state["small"], 1, 1, settings["crop_x"], settings["crop_y"])
    photo = adjust_tones(photo, settings["brightness"], settings["contrast"])
    cv2.imwrite(path, lumina.generate_spiral_betty_png(photo, lines=settings["lines"]))
    return {}


def save_part(name: str, sizes: dict, path: str) -> dict:
    save_model(PARTS[name](**sizes), path)
    return {}


def measure_filament(path: str) -> dict:
    return {"absorption_per_mm": round(lumina.measure_absorption(path), 2)}


def measure_colors(path: str) -> dict:
    return {"color_absorption": lumina.measure_color_absorption(path)}


def call(name: str, arguments: str) -> str:
    """Runs one of the functions above with JSON arguments and a JSON result."""
    try:
        return json.dumps({"result": globals()[name](*json.loads(arguments))})
    except (ValueError, FileNotFoundError) as error:
        return json.dumps({"error": str(error)})
    except (MemoryError, cv2.error):
        return json.dumps(
            {
                "error": "The browser ran out of memory. Lower the size or the "
                "detail, or use the desktop app."
            }
        )
