import os
import shutil
import time
import zipfile

import cv2
import numpy as np
import pytest
from click.testing import CliRunner

from lumina.cli import cli

# Skip GUI tests if PySide6 is not available
pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QSettings
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from lumina.gui.app import MainWindow
from lumina.gui.widgets.batch_dialog import BatchDialog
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
    assert win.tabs.count() == 3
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
    monkeypatch.setattr(
        "lumina.gui.widgets.lithophane_tab.confirm_large_file",
        lambda _, size: asked.append(size),
    )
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
    assert all(image.pixelColor(x, top).lightness() > 200 for x in (left, right))
    assert all(image.pixelColor(x, bottom).lightness() < 100 for x in (left, right))


def wait_for(qapp, is_done):
    deadline = time.monotonic() + 20
    while not is_done() and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    assert is_done()


def test_crop_can_be_moved(qapp, tmp_path):
    path = str(tmp_path / "wide.png")
    cv2.imwrite(path, np.tile(np.arange(200, dtype=np.uint8), (100, 1)))
    tab = LithophaneTab()
    tab.drop_zone.set_image(path)
    assert not tab.label_preview.is_movable()

    tab.combo_fit.setCurrentIndex(1)
    tab.spin_height.setValue(100)
    assert tab.label_preview.is_movable()
    before = tab.label_preview.pixmap().toImage()
    # Half of the photo shows, so moving it by a quarter of that shifts the crop.
    tab.label_preview.moved.emit(0.25, 0.25)
    assert tab.crop_position == [0.25, 0.5]
    assert tab.label_preview.pixmap().toImage() != before
    tab.chk_mirror.setChecked(True)
    tab.label_preview.moved.emit(0.25, 0)
    assert tab.crop_position == [0.5, 0.5]
    tab.label_preview.moved.emit(-9, 0)
    assert tab.crop_position == [0.0, 0.5]
    assert tab.get_settings()[1]["crop_x"] == 0.0

    # Another photo starts from the middle again.
    tab.slider_brightness.setValue(30)
    tab.drop_zone.set_image("assets/images/example_input.jpg")
    assert tab.crop_position == [0.5, 0.5]
    assert tab.slider_brightness.value() == 0


def test_preview_follows_the_settings(qapp):
    tab = LithophaneTab()
    tab.drop_zone.set_image("assets/images/example_input.jpg")

    def picture():
        return tab.label_preview.pixmap().toImage()

    for change in (
        lambda: tab.slider_brightness.setValue(40),
        lambda: tab.slider_contrast.setValue(-40),
        lambda: tab.chk_filament.setChecked(True),
        lambda: tab.spin_absorption.setValue(3),
        lambda: tab.spin_max_thick.setValue(5),
    ):
        before = picture()
        change()
        assert picture() != before
    tab.spin_max_thick.setValue(1)
    tab.spin_min_thick.setValue(2)
    assert "min_thickness" in tab.label_preview.text()


def test_settings_are_remembered(qapp, tmp_path):
    store = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow()
    win.litho_tab.combo_fit.setCurrentIndex(2)
    win.litho_tab.spin_height.setValue(77.5)
    win.litho_tab.combo_shape.setCurrentIndex(4)
    win.litho_tab.chk_mirror.setChecked(True)
    win.litho_tab.color_spins[1].setValue(5.5)
    win.spiral_tab.slider_lines.setValue(50)
    win.parts_tab.spin_shade.setValue(81)
    win.save_settings(store)
    store.sync()

    store = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    other = MainWindow()
    other.restore_settings(store)
    assert other.litho_tab.get_selected_fit() == "stretch"
    assert other.litho_tab.spin_height.value() == 77.5
    assert other.litho_tab.get_selected_shape() == "cylinder"
    assert other.litho_tab.chk_mirror.isChecked()
    assert other.litho_tab.color_spins[1].value() == 5.5
    assert other.spiral_tab.slider_lines.value() == 50
    assert other.parts_tab.spin_shade.value() == 81

    other.reset_settings()
    assert other.litho_tab.spin_height.value() == 150
    assert other.litho_tab.get_selected_shape() == "rect"
    assert other.parts_tab.spin_shade.value() == 60


def test_parts_tab_saves_every_part(qapp, tmp_path, monkeypatch):
    win = MainWindow()
    tab = win.parts_tab
    for name, save in (
        ("base.3mf", tab.save_base),
        ("clip.stl", tab.save_clip),
        ("tile", tab.save_tile),
        ("chart", tab.save_chart),
    ):
        answer = (str(tmp_path / name), "3MF Files (*.3mf)")
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_, a=answer: a)
        save()
    assert {p.name for p in tmp_path.iterdir()} == {
        "base.3mf",
        "clip.stl",
        "tile.3mf",
        "chart.3mf",
    }

    tab.spin_shade.setValue(30)
    tab.save_base()
    assert "needs a shade" in tab.label_status.text()

    tab.absorption_measured.emit(1.75)
    assert win.litho_tab.get_settings()[1]["absorption_per_mm"] == 1.75


def test_color_lithophane(qapp, tmp_path, monkeypatch):
    path = str(tmp_path / "color.png")
    photo = np.zeros((60, 80, 3), dtype=np.uint8)
    photo[:, :40, 2] = photo[:, 40:, 0] = 255
    cv2.imwrite(path, photo)
    win = MainWindow()
    tab = win.litho_tab
    tab.drop_zone.set_image(path)
    tab.edit_caption.setText("Not in color")
    normal_size = tab.expected_stl_bytes()
    tab.combo_shape.setCurrentIndex(6)
    assert tab.get_selected_shape() == "color"
    assert tab.spin_max_thick.value() == 2.4 and tab.spin_frame_w.value() == 2
    assert not tab.color_group.isHidden() and tab.spin_loop.isHidden()
    assert tab.expected_stl_bytes() > normal_size
    picture = tab.label_preview.pixmap().toImage()
    left, right = (
        picture.pixelColor(picture.width() * x // 4, picture.height() // 2)
        for x in (1, 3)
    )
    assert left.red() > left.blue() + 50 and right.blue() > right.red() + 20

    # Folders are refused with a message.
    told = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: told.append(args))
    tab.open_batch_dialog()
    assert len(told) == 1

    # The parts tab passes on what it measured.
    monkeypatch.setattr(
        "lumina.gui.widgets.parts_tab.measure_color_absorption", lambda _: (3, 4.5, 2)
    )
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (path, ""))
    win.parts_tab.measure_chart()
    assert "magenta 4.5" in win.parts_tab.label_status.text()
    tab.spin_width.setValue(30)
    tab.start_generation()
    wait_for(qapp, lambda: tab.mesh_obj is not None)
    assert tab.worker.kwargs["color_absorption"] == (3, 4.5, 2)
    assert tab.lbl_stat_dims.text().startswith("30")
    assert tab.btn_view_3d.isHidden()

    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *_: (str(tmp_path / "model"), "")
    )
    tab.save_model()
    with zipfile.ZipFile(tmp_path / "model.3mf") as package:
        assert package.read("3D/3dmodel.model").count(b"<component ") == 5

    tab.combo_shape.setCurrentIndex(0)
    assert tab.spin_max_thick.value() == 3 and tab.btn_batch.isEnabled()
    assert tab.color_group.isHidden()


def test_batch_dialog(qapp, tmp_path, monkeypatch):
    shutil.copy("assets/images/example_input.jpg", tmp_path / "a.jpg")
    (tmp_path / "b.png").write_bytes(b"broken")
    tab = LithophaneTab()
    tab.spin_width.setValue(20)
    tab.slider_res.setValue(1)
    dialog = BatchDialog(tab, *tab.get_settings())
    assert not dialog.btn_start.isEnabled()
    dialog.edit_source.setText(str(tmp_path))
    dialog.start()
    wait_for(qapp, lambda: dialog.worker_thread is None)
    assert (tmp_path / "a.stl").exists()
    assert "saved: 1. Photos that failed: 1" in dialog.label_status.text()
    assert "b.png" in dialog.text_errors.toPlainText()

    # Existing files are only replaced after a yes.
    asked = []
    monkeypatch.setattr(dialog, "confirm_overwrite", asked.append)
    dialog.start()
    assert asked == [1]
    assert dialog.worker_thread is None


def test_closing_the_batch_dialog_stops_it(qapp, tmp_path):
    for number in range(20):
        shutil.copy("assets/images/example_input.jpg", tmp_path / f"{number}.jpg")
    tab = LithophaneTab()
    dialog = BatchDialog(tab, *tab.get_settings())
    dialog.edit_source.setText(str(tmp_path))
    dialog.start()
    dialog.reject()
    assert dialog.worker_thread is None
    assert len(list(tmp_path.glob("*.stl"))) < 20


def test_batch_asks_before_a_very_large_photo(qapp, tmp_path, monkeypatch):
    # 100 mm wide is a normal size, but this photo is 20 times as tall.
    cv2.imwrite(str(tmp_path / "tall.png"), np.zeros((400, 20), dtype=np.uint8))
    asked = []
    monkeypatch.setattr(
        "lumina.gui.widgets.batch_dialog.confirm_large_file",
        lambda _, size: asked.append(size),
    )
    dialog = BatchDialog(None, *LithophaneTab().get_settings())
    dialog.edit_source.setText(str(tmp_path))
    dialog.start()
    wait_for(qapp, lambda: dialog.worker_thread is None)
    assert asked[0] > 250 * 1024 * 1024
    assert not list(tmp_path.glob("*.stl"))
    assert "Not converted: 1" in dialog.label_status.text()


def test_folders_cannot_change_while_converting(qapp, tmp_path):
    shutil.copy("assets/images/example_input.jpg", tmp_path / "a.jpg")
    tab = LithophaneTab()
    tab.spin_width.setValue(20)
    dialog = BatchDialog(tab, *tab.get_settings())
    dialog.edit_source.setText(str(tmp_path))
    choices = [*dialog.folder_buttons, dialog.combo_format]
    dialog.start()
    assert not any(widget.isEnabled() for widget in choices)
    wait_for(qapp, lambda: dialog.worker_thread is None)
    assert all(widget.isEnabled() for widget in choices)
    # A second run in the same window works too.
    (tmp_path / "a.stl").unlink()
    dialog.start()
    wait_for(qapp, lambda: dialog.worker_thread is None)
    assert (tmp_path / "a.stl").exists()


def test_caption_outline_and_loop_in_lithophane_tab(qapp, tmp_path):
    outline = np.full((120, 220), 255, dtype=np.uint8)
    outline[10:110, 10:210] = 0  # 2:1
    path = str(tmp_path / "outline.png")
    cv2.imwrite(path, outline)

    tab = LithophaneTab()
    tab.drop_zone.set_image("assets/images/example_input.jpg")
    tab.spin_frame_w.setValue(0)
    before = tab.spin_height.value()
    tab.edit_caption.setText("Merhaba")
    assert tab.spin_height.value() == pytest.approx(before + 8, abs=0.01)
    assert not tab.crop_is_movable()

    # A custom outline has no caption and asks for its image first.
    tab.combo_shape.setCurrentText("Custom outline")
    assert tab.outline_is_missing()
    assert "outline" in tab.label_preview.text()
    assert tab.get_settings()[1]["caption"] == ""
    tab.edit_outline.setText(path)
    assert tab.btn_outline.text() == "outline.png"
    assert tab.spin_height.value() == 50.0
    assert tab.crop_is_movable()
    tab.spin_loop.setValue(4)
    assert not tab.label_preview.pixmap().isNull()

    tab.slider_res.setValue(2)
    tab.start_generation()
    wait_for(qapp, lambda: tab.mesh_obj is not None)
    assert tab.lbl_stat_dims.text().startswith("100.0 × 5")
    os.remove(tab.temp_stl_path)

    tab.edit_outline.setText(str(tmp_path / "gone.png"))
    assert tab.outline_is_missing()
    assert "not found" in tab.label_preview.text()

    tab.combo_shape.setCurrentText("Cylinder")
    assert tab.spin_loop.isHidden()
    assert "loop_mm" not in tab.get_settings()[1]
