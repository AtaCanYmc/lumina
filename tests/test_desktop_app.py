"""Tests for starting the desktop app the way its packages do."""

import os
import sys

import pytest

pytest.importorskip("PySide6")

from lumina.gui import main as gui_main

PHOTO = "assets/images/example_input.jpg"


@pytest.fixture(autouse=True)
def offscreen(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")


def test_self_test_makes_both_kinds_of_art(tmp_path):
    assert gui_main.main(["--self-test", PHOTO, str(tmp_path)]) == 0
    assert (tmp_path / "result.txt").read_text() == "OK on offscreen"
    for name in ("lithophane.png", "spiral.png", "viewer.html"):
        assert (tmp_path / name).stat().st_size > 0


def test_self_test_reports_a_failure(tmp_path):
    assert gui_main.main(["--self-test", "missing.jpg", str(tmp_path)]) == 1
    assert "missing.jpg" in (tmp_path / "result.txt").read_text()


@pytest.mark.parametrize(
    "args, photo", [([], None), ([PHOTO], PHOTO), (["-psn_0_1"], None)]
)
def test_opens_the_photo_it_is_started_with(monkeypatch, args, photo):
    opened = []
    monkeypatch.setattr(gui_main, "launch_gui", lambda path: opened.append(path) or 0)
    assert gui_main.main(args) == 0
    assert opened == [photo]


def test_other_programs_do_not_inherit_the_bundled_libraries(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("LD_LIBRARY_PATH", "/bundled")
    monkeypatch.setenv("LD_LIBRARY_PATH_ORIG", "/system")
    gui_main.restore_library_path()
    assert os.environ["LD_LIBRARY_PATH"] == "/system"
    monkeypatch.delenv("LD_LIBRARY_PATH_ORIG", raising=False)
    gui_main.restore_library_path()
    assert "LD_LIBRARY_PATH" not in os.environ
