"""Slices a model with Anycubic Slicer Next and the settings for lithophanes."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from stl import mesh

# Printers with a 0.4 mm nozzle that have a file in presets/anycubic-slicer-next.
PRINTERS = {
    "kobra-2": "Anycubic Kobra 2",
    "kobra-2-max": "Anycubic Kobra 2 Max",
    "kobra-2-neo": "Anycubic Kobra 2 Neo",
    "kobra-2-plus": "Anycubic Kobra 2 Plus",
    "kobra-2-pro": "Anycubic Kobra 2 Pro",
    "kobra-3": "Anycubic Kobra 3",
    "kobra-3-max": "Anycubic Kobra 3 Max",
    "kobra-3-v2": "Anycubic Kobra 3 V2",
    "kobra-4": "Anycubic Kobra 4",
    "kobra-s1": "Anycubic Kobra S1",
    "kobra-s1-max": "Anycubic Kobra S1 Max",
    "kobra-x": "Anycubic Kobra X",
}
# The same values as in those files.
LITHOPHANE_SETTINGS = {
    "layer_height": "0.12",
    "sparse_infill_density": "100%",
    "sparse_infill_pattern": "zig-zag",
}
DEFAULT_FILAMENT = "Anycubic PLA"
APP = "AnycubicSlicerNext"
TIMEOUT_SECONDS = 600


def slice_model(
    model_path: str,
    printer: str,
    output_path: str,
    filament: str = DEFAULT_FILAMENT,
    upright: bool | None = None,
    slicer_path: str | None = None,
) -> dict:
    """Slices an STL or 3MF model into a project for Anycubic Slicer Next.

    The project holds the model, the settings and the sliced plate. Nothing is sent
    to a printer. Needs Anycubic Slicer Next on this computer.

    Args:
        model_path: STL file, or 3MF file with one part, made by Lumina.
        printer: A key of PRINTERS, such as "kobra-s1".
        output_path: The .3mf project to write.
        filament: Name of a filament in the slicer's profiles for that printer.
        upright: Stand the model on its bottom edge. None does this for flat panels
            with a straight bottom edge.
        slicer_path: The slicer's program, if it is not where it is usually installed.

    Returns:
        The size on the bed, whether the model was stood up, and the slicer's
        estimates of time, filament and layers.
    """
    if printer not in PRINTERS:
        raise ValueError(
            f"Unknown printer '{printer}'. Choose from: {', '.join(PRINTERS)}"
        )
    if not output_path.lower().endswith(".3mf"):
        raise ValueError("The sliced project needs a .3mf file name.")
    if os.path.abspath(output_path) == os.path.abspath(model_path):
        raise ValueError(
            "The sliced project would replace the model. Use another name."
        )

    points = read_points(model_path)
    if upright is None:
        upright = is_standing_panel(points)
    size = np.ptp(points, axis=0)
    # Upright, the width runs along Y and the relief faces X.
    on_bed = (size[2], size[0], size[1]) if upright else tuple(size)

    program = find_slicer(slicer_path)
    machine, process, material = load_profiles(program, printer, filament)
    bed = bed_size(machine)
    # The slicer itself slices a model that is too large without an error.
    if any(side > limit for side, limit in zip(on_bed, bed)):
        raise ValueError(
            f"The model needs {describe(on_bed)} on the bed, but the "
            f"{PRINTERS[printer]} prints up to {describe(bed)}."
        )

    with tempfile.TemporaryDirectory() as folder:
        project = run_slicer(
            program, model_path, (machine, process), material, upright, folder
        )
        result = read_result(project, bed)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        shutil.copyfile(project, output_path)
    return {
        "printer": PRINTERS[printer],
        "filament": filament,
        "upright": upright,
        "size_mm": tuple(round(float(side), 2) for side in on_bed),
        **result,
    }


def describe(size) -> str:
    return " x ".join(f"{side:.0f}" for side in size) + " mm"


def read_points(path: str) -> np.ndarray:
    """Returns the corners of a model, one row per point."""
    suffix = os.path.splitext(path)[1].lower()
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Model not found: {path}")
    if suffix == ".stl":
        points = mesh.Mesh.from_file(path).vectors.reshape(-1, 3)
    elif suffix == ".3mf":
        points = read_3mf_points(path)
    else:
        raise ValueError("Only STL and 3MF models can be sliced.")
    if not len(points):
        raise ValueError(f"The model is empty: {path}")
    return points


def read_3mf_points(path: str) -> np.ndarray:
    try:
        with zipfile.ZipFile(path) as package:
            model = package.read("3D/3dmodel.model").decode("utf-8")
    except (zipfile.BadZipFile, KeyError, UnicodeDecodeError) as e:
        raise ValueError(f"Not a readable 3MF model: {path}") from e
    if "<basematerials" in model:
        raise ValueError(
            "A color lithophane needs four filaments. Open it in the slicer instead."
        )
    if '<metadata name="Application">Lumina</metadata>' not in model:
        raise ValueError("Only 3MF models made by Lumina can be sliced. Use an STL.")
    numbers = re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', model)
    return np.array(numbers, dtype=np.float64).reshape(-1, 3)


def is_standing_panel(points: np.ndarray) -> bool:
    """Tells whether a model is a flat panel that can stand on its bottom edge.

    The edge has to be straight over the whole width. Circles and hearts have no such
    edge. Cylinders, lamp bases and nightlight clips have none either, and are printed
    the way they are exported.
    """
    low = points.min(axis=0)
    width, height, depth = np.ptp(points, axis=0)
    if depth > height / 2:
        return False
    edge = points[points[:, 1] - low[1] < 0.01][:, 0]
    return bool(np.ptp(edge) > width * 0.95)


def find_slicer(path: str | None = None) -> Path:
    """Returns the slicer's program."""
    if path:
        program = Path(path)
        if program.suffix == ".app":
            program = program / "Contents" / "MacOS" / APP
        if not program.is_file():
            raise FileNotFoundError(f"Slicer not found: {path}")
        return program
    places = [shutil.which(APP)]
    if sys.platform == "darwin":
        for folder in ("/Applications", os.path.expanduser("~/Applications")):
            places.append(f"{folder}/{APP}.app/Contents/MacOS/{APP}")
    for place in places:
        if place and os.path.isfile(place):
            return Path(place)
    raise FileNotFoundError(
        "Anycubic Slicer Next was not found. Install it, or give the path of its "
        "program."
    )


def load_profiles(program: Path, printer: str, filament: str) -> tuple:
    """Returns the slicer's machine, process and filament profiles as settings."""
    program = program.resolve()
    folders = [
        program.parent.parent / "Resources" / "profiles" / "Anycubic",
        program.parent / "resources" / "profiles" / "Anycubic",
    ]
    root = next((folder for folder in folders if folder.is_dir()), None)
    if root is None:
        raise FileNotFoundError(f"No printer profiles were found next to {program}.")
    name = f"{PRINTERS[printer]} 0.4 nozzle"

    def load(kind: str, profile: str) -> dict:
        # The name comes from the caller, so look it up instead of building a path.
        for path in (root / kind).glob("*.json"):
            if path.stem == profile:
                return json.loads(path.read_text(encoding="utf-8"))
        raise ValueError(f"The slicer has no {kind} profile named '{profile}'.")

    machine = load("machine", name)
    process = load("process", f"0.12mm Standard @{name}")
    process.update(
        LITHOPHANE_SETTINGS,
        name=f"Lumina Lithophane @{name}",
        inherits=process["name"],
    )
    process["from"] = "User"
    return machine, process, load("filament", f"{filament} @{name}")


def bed_size(machine: dict) -> tuple[float, float, float]:
    corners = np.array(
        [[float(n) for n in corner.split("x")] for corner in machine["printable_area"]]
    )
    return (*np.ptp(corners, axis=0).tolist(), float(machine["printable_height"]))


def run_slicer(
    program: Path, model: str, settings, material: dict, upright: bool, folder: str
) -> str:
    """Runs the slicer in an empty folder, away from the user's own profiles."""
    files = []
    for name, profile in zip(("machine", "process", "filament"), (*settings, material)):
        path = os.path.join(folder, f"{name}.json")
        with open(path, "w", encoding="utf-8") as file:
            json.dump(profile, file)
        files.append(path)
    # A plain name, because the slicer reads the model's own name as an option.
    source = os.path.join(folder, "lithophane" + os.path.splitext(model)[1].lower())
    shutil.copyfile(model, source)
    data = os.path.join(folder, "data")
    os.makedirs(data)
    command = [str(program), "--datadir", data, "--debug", "1"]
    command += ["--load-settings", ";".join(files[:2]), "--load-filaments", files[2]]
    if upright:
        command += ["--rotate-x", "90", "--rotate", "90"]
    command += ["--arrange", "1", "--orient", "0", "--ensure-on-bed", "--slice", "0"]
    command += ["--outputdir", folder, "--export-3mf", "sliced.3mf", source]
    try:
        run = subprocess.run(
            command,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as e:
        raise RuntimeError("The slicer took too long. Try a smaller model.") from e
    project = os.path.join(folder, "sliced.3mf")
    if run.returncode or not os.path.isfile(project):
        lines = (run.stdout + run.stderr).strip().splitlines()
        raise RuntimeError("The slicer failed: " + " ".join(lines[-3:]))
    return project


def read_result(project: str, bed: tuple) -> dict:
    """Reads the slicer's estimates and checks that the model is on the bed."""
    with zipfile.ZipFile(project) as package:
        if "Metadata/plate_1.gcode" not in package.namelist():
            raise RuntimeError("The slicer made no toolpath for this model.")
        plate = json.loads(package.read("Metadata/plate_1.json"))
        gcode = package.read("Metadata/plate_1.gcode").decode("utf-8", "replace")
    left, front, right, back = plate["bbox_all"]
    if left < 0 or front < 0 or right > bed[0] or back > bed[1]:
        raise RuntimeError("The model does not fit on the bed next to its brim.")

    def value(label: str) -> str | None:
        found = re.search(rf"^; {re.escape(label)} *[:=] *(.+)$", gcode, re.MULTILINE)
        return found.group(1).strip() if found else None

    grams, layers = value("filament used [g]"), value("total layer number")
    return {
        "print_time": value("estimated printing time (normal mode)"),
        "filament_grams": float(grams) if grams else None,
        "layers": int(layers) if layers else None,
    }
