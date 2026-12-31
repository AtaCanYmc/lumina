import os
import time

import cv2
import numpy as np
import pytest
from click.testing import CliRunner

from lumina.cli import cli

# Skip GUI tests if PySide6 is not available
pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication

from lumina.gui.app import MainWindow
from lumina.gui.widgets.dropzone import ImageDropZone
from lumina.gui.widgets.lithophane_tab import LithophaneTab
from lumina.gui.widgets.spiral_tab import SpiralTab


@pytest.fixture(scope="session")
def qapp():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app
    # Delete windows while Qt is running. PySide destroys leftovers in arbitrary
    # order at interpreter exit, which can crash the test process.
    for widget in app.topLevelWidgets():
        widget.deleteLater()
    app.sendPostedEvents(None, QEvent.DeferredDelete)


def test_main_window_init(qapp):
    win = MainWindow()
    assert "Lumina Studio" in win.windowTitle()
    assert win.tabs.count() == 2
    assert isinstance(win.litho_tab, LithophaneTab)
    assert isinstance(win.spiral_tab, SpiralTab)


def test_dropzone_behavior(qapp):
    zone = ImageDropZone(title="Test Zone")
    assert zone.image_path is None

    test_image = "assets/images/example_input.jpg"
    zone.set_image(test_image)
    assert zone.image_path == test_image
    assert not zone.preview_label.isHidden()

    zone.clear_image()
    assert zone.image_path is None
    assert zone.preview_label.isHidden()


def test_lithophane_tab_params(qapp):
    tab = LithophaneTab()
    assert tab.spin_width.value() == 100.0
    assert tab.spin_height.value() == 150.0
    assert tab.get_selected_shape() == "rect"

    tab.combo_shape.setCurrentIndex(1)
    assert tab.get_selected_shape() == "circle"

    tab.combo_shape.setCurrentIndex(2)
    assert tab.get_selected_shape() == "heart"


def test_lithophane_tab_photo_fit(qapp, tmp_path):
    path = str(tmp_path / "wide.png")
    cv2.imwrite(path, np.tile(np.arange(200, dtype=np.uint8), (100, 1)))

    tab = LithophaneTab()
    tab.spin_frame_w.setValue(0)
    tab.drop_zone.set_image(path)

    # Proportions are kept by default: the height follows the width.
    assert tab.get_selected_fit() == "keep"
    assert not tab.spin_height.isEnabled()
    assert tab.spin_height.value() == 50.0
    tab.spin_width.setValue(60)
    assert tab.spin_height.value() == 30.0

    for index, fit in ((1, "crop"), (2, "stretch")):
        tab.combo_fit.setCurrentIndex(index)
        assert tab.get_selected_fit() == fit
        assert tab.spin_height.isEnabled()
        tab.spin_height.setValue(60)
        pixmap = tab.label_preview.pixmap()
        assert abs(pixmap.width() - pixmap.height()) <= 1


def test_derived_height_is_not_clamped(qapp, tmp_path):
    path = str(tmp_path / "tall.png")
    cv2.imwrite(path, np.zeros((200, 100), dtype=np.uint8))

    tab = LithophaneTab()
    tab.drop_zone.set_image(path)
    tab.spin_width.setValue(400)
    # (400 - 2) * 2 + 2: what flat_lithophane derives with a 1 mm frame.
    assert tab.spin_height.value() == 798.0

    # Heights set by hand keep the normal limits.
    tab.combo_fit.setCurrentIndex(1)
    assert tab.spin_height.maximum() == 500.0
    assert tab.spin_height.value() == 500.0


def test_spiral_tab_chaining(qapp):
    win = MainWindow()
    assert win.tabs.currentIndex() == 0

    test_image = "assets/images/example_input.jpg"
    # Emit chaining signal
    win.spiral_tab.send_to_lithophane.emit(test_image)

    # Should switch to Lithophane tab (index 0)
    assert win.tabs.currentIndex() == 0
    # Should automatically select circle shape
    assert win.litho_tab.get_selected_shape() == "circle"
    assert win.litho_tab.drop_zone.image_path == test_image


def test_cli_gui_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["gui", "--help"])
    assert result.exit_code == 0
    assert "Lumina Studio" in result.output


def test_curved_shapes_in_lithophane_tab(qapp, tmp_path):
    path = str(tmp_path / "wide.png")
    cv2.imwrite(path, np.tile(np.arange(200, dtype=np.uint8), (100, 1)))

    tab = LithophaneTab()
    tab.drop_zone.set_image(path)
    assert tab.spin_angle.isHidden()
    assert tab.spin_height.value() == 51.0  # (100 - 2) / 2 + 2

    tab.combo_shape.setCurrentIndex(3)
    assert tab.get_selected_shape() == "curved"
    assert not tab.spin_angle.isHidden()

    tab.combo_shape.setCurrentIndex(4)
    assert tab.get_selected_shape() == "cylinder"
    assert tab.spin_angle.isHidden()
    assert tab.label_diameter.text() == "31.8 mm inside"
    assert tab.spin_height.value() == 52.0  # no side frames: 100 / 2 + 2


@pytest.mark.parametrize("index", [0, 3, 4])
def test_lithophane_tab_generates_each_kind_of_shape(qapp, index):
    tab = LithophaneTab()
    tab.drop_zone.set_image("assets/images/example_input.jpg")
    tab.spin_width.setValue(40)
    tab.slider_res.setValue(1)
    tab.combo_shape.setCurrentIndex(index)
    tab.chk_mirror.setChecked(True)

    tab.start_generation()
    deadline = time.monotonic() + 20
    while tab.mesh_obj is None and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)

    assert tab.mesh_obj is not None, tab.label_preview.text()
    assert tab.worker.kwargs["mirror"] is True
    os.remove(tab.temp_stl_path)


def test_file_size_estimate_and_warning(qapp, monkeypatch):
    tab = LithophaneTab()
    tab.drop_zone.set_image("assets/images/example_input.jpg")
    before = tab.label_file_size.text()
    tab.slider_res.setValue(8)
    assert tab.label_file_size.text() != before

    tab.spin_width.setValue(500)
    asked = []
    monkeypatch.setattr(tab, "confirm_large_file", lambda size: asked.append(size))
    tab.start_generation()
    assert len(asked) == 1
    assert tab.worker_thread is None


def test_dropzone_reports_unreadable_file(qapp, tmp_path):
    path = tmp_path / "broken.png"
    path.write_bytes(b"nope")
    zone = ImageDropZone()
    zone.set_image(str(path))
    assert zone.image_path is None
    assert "corrupted" in zone.text_label.text()


def test_spiral_preview_shows_the_drawing(qapp):
    tab = SpiralTab()
    tab.drop_zone.set_image("assets/images/example_input.jpg")
    tab.slider_res.setValue(tab.slider_res.minimum())
    tab.start_generation()
    deadline = time.monotonic() + 20
    while tab.result_img is None and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)

    image = tab.label_preview.pixmap().toImage()
    # White paper in the corners, which the round drawing does not reach
    corner = image.pixelColor(2, 2)
    assert corner.lightness() > 250
    os.remove(tab.temp_png_path)


def test_heart_preview_points_down(qapp, tmp_path):
    path = str(tmp_path / "white.png")
    cv2.imwrite(path, np.full((100, 100), 255, dtype=np.uint8))
    tab = LithophaneTab()
    tab.combo_shape.setCurrentIndex(2)
    tab.drop_zone.set_image(path)

    image = tab.label_preview.pixmap().toImage()
    left, right = image.width() // 5, image.width() * 4 // 5
    top, bottom = image.height() // 5, image.height() * 4 // 5
    assert all(image.pixelColor(x, top).lightness() > 250 for x in (left, right))
    assert all(image.pixelColor(x, bottom).lightness() < 100 for x in (left, right))
