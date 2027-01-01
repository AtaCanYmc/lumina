import json
import subprocess
import zipfile

import pytest
from click.testing import CliRunner

from lumina import (
    color_lithophane,
    curved_lithophane,
    flat_lithophane,
    nightlight_mount,
    save_color_3mf,
    save_mesh,
    tealight_base,
)
from lumina.cli import cli
from lumina.core import slicer_service
from lumina.core.slicer_service import (
    LITHOPHANE_SETTINGS,
    PRINTERS,
    is_standing_panel,
    read_points,
    slice_model,
)

PHOTO = "assets/images/example_input.jpg"
NAME = "Anycubic Kobra S1 0.4 nozzle"
GCODE = """; total layer number: 741
; filament used [g] = 11.74
; estimated printing time (normal mode) = 1h 53m 34s
"""


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    path = tmp_path_factory.mktemp("model") / "panel.stl"
    save_mesh(flat_lithophane(PHOTO, width_mm=40, resolution=1), path)
    return str(path)


@pytest.fixture
def slicer(tmp_path, monkeypatch):
    """Stands in for the slicer: real profiles are large and belong to Anycubic."""
    program = tmp_path / "app" / "AnycubicSlicerNext"
    profiles = program.parent / "resources" / "profiles" / "Anycubic"
    contents = {
        f"machine/{NAME}": {
            "printable_area": ["0x0", "250x0", "250x250", "0x250"],
            "printable_height": "250",
        },
        f"process/0.12mm Standard @{NAME}": {
            "name": f"0.12mm Standard @{NAME}",
            "outer_wall_speed": "150",
            "sparse_infill_density": "15%",
        },
        f"filament/Anycubic PLA @{NAME}": {"name": "PLA"},
    }
    for path, content in contents.items():
        file = profiles / f"{path}.json"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(content), encoding="utf-8")
    program.write_text("")

    calls = []
    state = {
        "path": str(program),
        "calls": calls,
        "code": 0,
        "box": [100, 90, 105, 130],
    }

    def run(command, **options):
        calls.append(command)
        process = command[command.index("--load-settings") + 1].split(";")[1]
        with open(process, encoding="utf-8") as file:
            state["process"] = json.load(file)
        if state["code"] == 0:
            folder = command[command.index("--outputdir") + 1]
            with zipfile.ZipFile(f"{folder}/sliced.3mf", "w") as package:
                package.writestr("Metadata/plate_1.gcode", GCODE)
                plate = json.dumps({"bbox_all": state["box"]})
                package.writestr("Metadata/plate_1.json", plate)
        return subprocess.CompletedProcess(command, state["code"], "", "no room\n")

    monkeypatch.setattr(slicer_service.subprocess, "run", run)
    return state


def test_printers_and_settings_match_the_presets():
    folder = slicer_service.Path("presets/anycubic-slicer-next")
    names = {}
    for path in folder.glob("*.json"):
        preset = json.loads(path.read_text(encoding="utf-8"))
        names[path.stem.removeprefix("lumina-lithophane-")] = preset["name"]
        for key, value in LITHOPHANE_SETTINGS.items():
            assert preset[key] == value
    assert names == {
        key: f"Lumina Lithophane @{name} 0.4 nozzle" for key, name in PRINTERS.items()
    }


def test_slices_a_panel_upright(panel, slicer, tmp_path):
    out = tmp_path / "new" / "sliced.3mf"
    result = slice_model(panel, "kobra-s1", str(out), slicer_path=slicer["path"])
    assert zipfile.is_zipfile(out)
    assert result["upright"]
    # Width along Y and height along Z.
    assert result["size_mm"][1] == pytest.approx(40, abs=0.01)
    assert result["size_mm"][2] > result["size_mm"][1] > result["size_mm"][0]
    assert result["print_time"] == "1h 53m 34s"
    assert (result["filament_grams"], result["layers"]) == (11.74, 741)
    command = slicer["calls"][0]
    assert command[command.index("--rotate-x") + 1] == "90"
    # The printer's own speeds stay.
    assert slicer["process"]["outer_wall_speed"] == "150"
    for key, value in LITHOPHANE_SETTINGS.items():
        assert slicer["process"][key] == value


def test_position_can_be_chosen(panel, slicer, tmp_path):
    out = str(tmp_path / "flat.3mf")
    result = slice_model(
        panel, "kobra-s1", out, upright=False, slicer_path=slicer["path"]
    )
    assert not result["upright"]
    assert "--rotate-x" not in slicer["calls"][0]


@pytest.mark.parametrize("width", [35, 60])
def test_lamp_parts_keep_their_position(width):
    clip = nightlight_mount(socket_diameter_mm=30, width_mm=width)
    for part in (clip, tealight_base(shade_diameter_mm=60)):
        assert not is_standing_panel(part.vectors.reshape(-1, 3))


@pytest.mark.parametrize(
    "options, upright",
    [({}, True), ({"loop_mm": 4}, True), ({"shape": "circle"}, False)],
)
def test_only_panels_with_a_straight_edge_stand_up(options, upright):
    panel = flat_lithophane(PHOTO, width_mm=40, resolution=2, **options)
    assert is_standing_panel(panel.vectors.reshape(-1, 3)) is upright


def test_cylinder_keeps_its_position():
    lamp = curved_lithophane(PHOTO, width_mm=90, angle=360, resolution=1)
    assert not is_standing_panel(lamp.vectors.reshape(-1, 3))


def test_3mf_has_the_same_size_as_stl(panel, tmp_path):
    path = tmp_path / "panel.3mf"
    save_mesh(flat_lithophane(PHOTO, width_mm=40, resolution=1), path)
    sizes = [
        points.max(axis=0) - points.min(axis=0)
        for points in (read_points(panel), read_points(str(path)))
    ]
    assert sizes[0] == pytest.approx(sizes[1], abs=0.002)


def test_color_needs_the_slicer_itself(tmp_path):
    path = tmp_path / "color.3mf"
    save_color_3mf(color_lithophane(PHOTO, width_mm=20, resolution=1), path)
    with pytest.raises(ValueError, match="four filaments"):
        read_points(str(path))


def test_too_large_for_the_bed(slicer, tmp_path):
    path = tmp_path / "large.stl"
    save_mesh(flat_lithophane(PHOTO, width_mm=260, height_mm=50, resolution=1), path)
    with pytest.raises(ValueError, match="250 x 250 x 250 mm"):
        slice_model(
            str(path), "kobra-s1", str(tmp_path / "o.3mf"), slicer_path=slicer["path"]
        )
    assert not slicer["calls"]


@pytest.mark.parametrize(
    "change, message",
    [({"code": 156}, "no room"), ({"box": [-3, 0, 20, 20]}, "does not fit")],
)
def test_failed_slicing_writes_nothing(panel, slicer, tmp_path, change, message):
    slicer.update(change)
    out = tmp_path / "o.3mf"
    with pytest.raises(RuntimeError, match=message):
        slice_model(panel, "kobra-s1", str(out), slicer_path=slicer["path"])
    assert not out.exists()


@pytest.mark.parametrize(
    "change, message",
    [
        ({"printer": "ender"}, "Unknown printer"),
        ({"output_path": "sliced.gcode"}, ".3mf file name"),
        ({"filament": "../../secret"}, "no filament profile"),
    ],
)
def test_bad_values(panel, slicer, tmp_path, change, message):
    values = {"printer": "kobra-s1", "output_path": str(tmp_path / "o.3mf")} | change
    with pytest.raises(ValueError, match=message):
        slice_model(panel, slicer_path=slicer["path"], **values)


def test_does_not_replace_the_model(tmp_path):
    path = str(tmp_path / "panel.3mf")
    save_mesh(flat_lithophane(PHOTO, width_mm=20, resolution=1), path)
    with pytest.raises(ValueError, match="replace the model"):
        slice_model(path, "kobra-s1", path)


def test_missing_slicer(panel, tmp_path, monkeypatch):
    monkeypatch.setattr(slicer_service.shutil, "which", lambda name: None)
    monkeypatch.setattr(slicer_service.sys, "platform", "linux")
    with pytest.raises(FileNotFoundError, match="was not found"):
        slice_model(panel, "kobra-s1", str(tmp_path / "o.3mf"))


def test_command(panel, slicer, tmp_path):
    model = tmp_path / "photo.stl"
    model.write_bytes(slicer_service.Path(panel).read_bytes())
    args = ["slice", str(model), "--printer", "kobra-s1", "--slicer", slicer["path"]]
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 0, result.output
    assert (tmp_path / "photo_kobra-s1.3mf").is_file()
    assert "Stood upright" in result.output and "11.74 g" in result.output
