import configparser
import json
import zipfile
from pathlib import Path

import pytest

PRESETS = Path("presets")


@pytest.mark.parametrize(
    "path", sorted((PRESETS / "bambu-studio").glob("*.json")), ids=lambda p: p.stem
)
def test_bambu_preset(path):
    preset = json.loads(path.read_text(encoding="utf-8"))
    # Bambu Studio skips a file without these when it imports it.
    assert preset["version"] and preset["print_settings_id"] == preset["name"]
    assert preset["inherits"].startswith("0.12mm Fine @BBL ")
    assert preset["layer_height"] == "0.12"
    assert preset["sparse_infill_density"] == "100%"


@pytest.mark.parametrize(
    "path",
    sorted((PRESETS / "anycubic-slicer-next").glob("*.json")),
    ids=lambda p: p.stem,
)
def test_anycubic_preset(path):
    preset = json.loads(path.read_text(encoding="utf-8"))
    printer = preset["name"].removeprefix("Lumina Lithophane ")
    assert printer.startswith("@Anycubic Kobra ") and printer.endswith(" 0.4 nozzle")
    assert preset["version"] and preset["print_settings_id"] == preset["name"]
    assert preset["inherits"] == f"0.12mm Standard {printer}"
    assert preset["layer_height"] == "0.12"
    assert preset["sparse_infill_density"] == "100%"


def test_prusaslicer_preset():
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(PRESETS / "prusaslicer" / "lumina-lithophane.ini", encoding="utf-8")
    values = parser["print:Lumina Lithophane"]
    assert values["layer_height"] == "0.12"
    assert values["fill_density"] == "100%"


def test_cura_preset():
    path = PRESETS / "cura" / "lumina-lithophane.curaprofile"
    with zipfile.ZipFile(path) as archive:
        (name,) = archive.namelist()
        text = archive.read(name).decode("utf-8")
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(text)
    assert parser["metadata"]["type"] == "quality_changes"
    assert parser["values"]["layer_height"] == "0.12"
    assert parser["values"]["infill_sparse_density"] == "100"
