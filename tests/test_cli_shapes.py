import shutil

import pytest
from click.testing import CliRunner
from stl import mesh

from lumina.cli import cli

PHOTO = "assets/images/example_input.jpg"


def run(*args):
    return CliRunner().invoke(cli, [str(arg) for arg in args])


def test_flat_mirror(tmp_path):
    plain, mirrored = tmp_path / "plain.stl", tmp_path / "mirrored.stl"
    for path, extra in ((plain, []), (mirrored, ["--mirror"])):
        result = run("flat", PHOTO, "-w", 30, "-r", 1, "-o", path, *extra)
        assert result.exit_code == 0, result.output
    assert plain.read_bytes()[84:] != mirrored.read_bytes()[84:]


def test_curved_cylinder(tmp_path):
    out = tmp_path / "lamp.stl"
    result = run(
        *("curved", PHOTO, "-a", 360, "-d", 50, "-h", 40, "--crop", "-r", 1, "-o", out)
    )
    assert result.exit_code == 0, result.output
    assert "cylinder" in result.output
    assert mesh.Mesh.from_file(str(out)).z.max() == pytest.approx(40)


def test_curved_rejects_width_with_diameter(tmp_path):
    result = run("curved", PHOTO, "-w", 50, "-d", 50, "-o", tmp_path / "x.stl")
    assert result.exit_code != 0
    assert "not both" in result.output


def test_batch_converts_every_photo(tmp_path):
    photos, out = tmp_path / "photos", tmp_path / "stl"
    (photos / "nested").mkdir(parents=True)
    shutil.copy(PHOTO, photos / "a.jpg")
    shutil.copy(PHOTO, photos / "B.JPG")
    (photos / "notes.txt").write_text("not a photo")

    result = run("batch", photos, "-o", out, "-w", 20, "-r", 1)
    assert result.exit_code == 0, result.output
    assert sorted(p.name for p in out.iterdir()) == ["B.stl", "a.stl"]


def test_batch_keeps_photos_that_share_a_name_apart(tmp_path):
    shutil.copy(PHOTO, tmp_path / "a.jpg")
    shutil.copy(PHOTO, tmp_path / "a.jpeg")
    shutil.copy(PHOTO, tmp_path / "a.jpg.png")
    result = run("batch", tmp_path, "-w", 20, "-r", 1)
    assert result.exit_code == 0, result.output
    assert {p.name for p in tmp_path.glob("*.stl")} == {
        "a.jpg.stl",
        "a.jpeg.stl",
        "a.jpg.png.stl",
    }


def test_batch_reports_failures_and_continues(tmp_path):
    (tmp_path / "a_broken.png").write_bytes(b"nope")
    shutil.copy(PHOTO, tmp_path / "b.jpg")
    result = run("batch", tmp_path, "-w", 20, "-r", 1)
    assert result.exit_code != 0
    assert "1 of 2 photos failed" in result.output
    assert (tmp_path / "b.stl").exists()


def test_batch_without_photos(tmp_path):
    result = run("batch", tmp_path)
    assert result.exit_code != 0
    assert "No photos found" in result.output


def test_accessory_commands(tmp_path):
    base, mount = tmp_path / "parts" / "base.stl", tmp_path / "mount.stl"
    assert run("base", "-d", 80, "-t", 0.4, "-o", base).exit_code == 0
    assert run("mount", "-d", 30, "-o", mount).exit_code == 0
    assert base.exists() and mount.exists()

    result = run("base", "-d", 30, "-o", tmp_path / "small.stl")
    assert result.exit_code != 0
    assert "at least" in result.output


def test_3mf_output_and_photo_edits(tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr("lumina.cli.open_viewer", shown.append)
    path = tmp_path / "a.3mf"
    options = (
        "--brightness 10 --contrast 5 --absorption 1.4 -w 20 -h 20 --crop --crop-y 0 -p"
    )
    result = CliRunner().invoke(cli, ["flat", PHOTO, "-o", str(path), *options.split()])
    assert result.exit_code == 0, result.output
    assert "3MF saved" in result.output
    assert path.read_bytes().startswith(b"PK")
    assert shown[0].endswith("a.stl")  # The viewer cannot read 3MF.


def test_batch_as_3mf(tmp_path):
    shutil.copy(PHOTO, tmp_path / "a.jpg")
    result = CliRunner().invoke(
        cli, ["batch", str(tmp_path), "--format", "3mf", "-w", "20"]
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "a.3mf").exists()


def test_tile_commands(tmp_path):
    runner = CliRunner()
    path = tmp_path / "tile.stl"
    assert runner.invoke(cli, ["test-tile", "-o", str(path)]).exit_code == 0
    assert path.exists()
    result = runner.invoke(cli, ["read-tile", PHOTO])
    assert result.exit_code == 1
    assert "Crop the photo" in result.output
