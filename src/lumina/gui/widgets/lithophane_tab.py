import math
import os
import tempfile
import time
from collections.abc import Callable

import cv2
import numpy as np
from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from stl import mesh

from lumina import (
    color_lithophane,
    curved_lithophane,
    flat_lithophane,
    get_mesh_stats,
    open_viewer,
)
from lumina.core.caption_service import DEFAULT_CAPTION_MM, clean_caption
from lumina.core.color_service import (
    COLOR_ABSORPTION_PER_MM,
    expected_color_bytes,
    render_color,
)
from lumina.core.image_service import fit_dimensions, read_outline
from lumina.core.preview_service import ABSORPTION_PER_MM, render_backlit
from lumina.core.shapes import ImageShape
from lumina.core.stl_service import LARGE_STL_BYTES, estimate_stl_bytes
from lumina.gui.widgets.batch_dialog import BatchDialog
from lumina.gui.widgets.crop_preview import CropPreview
from lumina.gui.widgets.dropzone import ImageDropZone
from lumina.gui.widgets.export import confirm_large_file, export_mesh
from lumina.utils.common_utils import format_bytes

PREVIEW_MAX_PX = 1000  # longest side of the photo that the preview works on
PREVIEW_PX = 900
MIN_SIZE_MM, MAX_SIZE_MM = 10.0, 500.0

# Label and internal name, in the order shown
SHAPES = [
    ("Rectangle", "rect"),
    ("Circle", "circle"),
    ("Heart", "heart"),
    ("Curved panel", "curved"),
    ("Cylinder", "cylinder"),
    ("Custom outline", "custom"),
    ("Rectangle in color", "color"),
]
CURVED_SHAPES = ("curved", "cylinder")
CAPTION_SHAPES = ("rect", *CURVED_SHAPES)
LOOP_SHAPES = ("rect", "circle", "heart", "custom")
# Thinnest and thickest relief and frame width in mm. Color layers come on top.
THICKNESS, COLOR_THICKNESS = (0.5, 3.0, 1.0), (0.4, 2.4, 2.0)


class LithophaneWorker(QObject):
    finished = Signal(object, float)  # mesh, or a dict of meshes in color; seconds
    error = Signal(str)

    def __init__(self, build, photo_path, kwargs):
        super().__init__()
        self.build = build
        self.photo_path = photo_path
        self.kwargs = kwargs

    def run(self):
        try:
            start = time.perf_counter()
            mesh_obj = self.build(self.photo_path, **self.kwargs)
            elapsed = time.perf_counter() - start
            self.finished.emit(mesh_obj, elapsed)
        except Exception as e:
            self.error.emit(str(e))


class LithophaneTab(QWidget):
    """Interactive GUI Tab for Flat & Shaped 3D Lithophane generation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.mesh_obj = None
        self.temp_stl_path: str | None = None
        self.worker_thread = None
        self.photo_size: tuple[int, int] | None = None  # width, height in px
        self.preview_source: np.ndarray | None = None  # BGR
        self.preview_gray: np.ndarray | None = None
        self.in_color = False
        self.crop_position = [0.5, 0.5]
        self.outline: ImageShape | None = None
        self.outline_error = ""

        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(20)

        # Left Column: Controls (Width 380px)
        left_panel = QWidget()
        left_panel.setFixedWidth(380)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)

        # 1. Drop Zone
        self.drop_zone = ImageDropZone(self, "Drop photo here for 3D Lithophane")
        self.drop_zone.image_selected.connect(self.on_image_selected)
        left_layout.addWidget(self.drop_zone)

        # 2. Dimensions Group
        dim_group = QGroupBox("Dimensions (mm)")
        dim_layout = QGridLayout(dim_group)
        dim_layout.setSpacing(8)

        dim_layout.addWidget(QLabel("Width:"), 0, 0)
        self.spin_width = QDoubleSpinBox()
        self.spin_width.setRange(MIN_SIZE_MM, MAX_SIZE_MM)
        self.spin_width.setValue(100.0)
        dim_layout.addWidget(self.spin_width, 0, 1)

        dim_layout.addWidget(QLabel("Height:"), 0, 2)
        self.spin_height = QDoubleSpinBox()
        self.spin_height.setRange(MIN_SIZE_MM, MAX_SIZE_MM)
        self.spin_height.setValue(150.0)
        dim_layout.addWidget(self.spin_height, 0, 3)

        dim_layout.addWidget(QLabel("Photo:"), 1, 0)
        self.combo_fit = QComboBox()
        self.combo_fit.addItems(["Keep proportions", "Crop to fit", "Stretch to fit"])
        dim_layout.addWidget(self.combo_fit, 1, 1, 1, 3)

        left_layout.addWidget(dim_group)

        # 3. Photo Group
        photo_group = QGroupBox("Photo")
        photo_layout = QGridLayout(photo_group)
        photo_layout.setSpacing(8)
        self.slider_brightness = self.add_tone_slider(photo_layout, 0, "Brightness:")
        self.slider_contrast = self.add_tone_slider(photo_layout, 1, "Contrast:")

        opt_box = QHBoxLayout()
        self.chk_enhance = QCheckBox("Enhance")
        self.chk_normalize = QCheckBox("Normalize")
        self.chk_enhance.setToolTip("Raises the contrast of small details.")
        self.chk_normalize.setToolTip("Uses the full range from black to white.")
        self.chk_mirror = QCheckBox("Mirror")
        self.chk_mirror.setToolTip(
            "Flat shapes read correctly from the flat side, curved shapes from the "
            "outside. Mirror the image to view it from the other side."
        )
        for box in (self.chk_enhance, self.chk_normalize, self.chk_mirror):
            box.toggled.connect(self.update_2d_preview)
            opt_box.addWidget(box)
        photo_layout.addLayout(opt_box, 2, 0, 1, 3)

        self.chk_filament = QCheckBox("Match filament (dimming per mm):")
        self.chk_filament.setToolTip(
            "Bends the thickness so the lit tones match the photo. Measure your "
            "filament with the test tile in the Parts tab."
        )
        self.spin_absorption = QDoubleSpinBox()
        self.spin_absorption.setRange(0.05, 10.0)
        self.spin_absorption.setSingleStep(0.1)
        self.spin_absorption.setValue(ABSORPTION_PER_MM)
        self.spin_absorption.setEnabled(False)
        self.chk_filament.toggled.connect(self.spin_absorption.setEnabled)
        self.chk_filament.toggled.connect(self.update_2d_preview)
        self.spin_absorption.valueChanged.connect(self.update_2d_preview)
        photo_layout.addWidget(self.chk_filament, 3, 0, 1, 2)
        photo_layout.addWidget(self.spin_absorption, 3, 2)

        photo_layout.addWidget(QLabel("Caption:"), 4, 0)
        self.edit_caption = QLineEdit()
        self.edit_caption.setPlaceholderText("Text below the photo")
        self.edit_caption.textChanged.connect(self.on_size_changed)
        photo_layout.addWidget(self.edit_caption, 4, 1, 1, 2)
        left_layout.addWidget(photo_group)

        # 4. Thickness & Frame Group
        thick_group = QGroupBox("Relief && Frame (mm)")
        thick_layout = QGridLayout(thick_group)
        thick_layout.setSpacing(8)

        thick_layout.addWidget(QLabel("Min Thick:"), 0, 0)
        self.spin_min_thick = QDoubleSpinBox()
        self.spin_min_thick.setRange(0.2, 5.0)
        self.spin_min_thick.setSingleStep(0.1)
        self.spin_min_thick.setValue(0.5)
        thick_layout.addWidget(self.spin_min_thick, 0, 1)

        thick_layout.addWidget(QLabel("Max Thick:"), 0, 2)
        self.spin_max_thick = QDoubleSpinBox()
        self.spin_max_thick.setRange(1.0, 10.0)
        self.spin_max_thick.setSingleStep(0.2)
        self.spin_max_thick.setValue(3.0)
        thick_layout.addWidget(self.spin_max_thick, 0, 3)

        thick_layout.addWidget(QLabel("Frame Width:"), 1, 0)
        self.spin_frame_w = QDoubleSpinBox()
        self.spin_frame_w.setRange(0.0, 20.0)
        self.spin_frame_w.setValue(1.0)
        thick_layout.addWidget(self.spin_frame_w, 1, 1)

        thick_layout.addWidget(QLabel("Frame Height:"), 1, 2)
        self.spin_frame_h = QDoubleSpinBox()
        self.spin_frame_h.setRange(0.0, 20.0)
        self.spin_frame_h.setValue(2.0)
        thick_layout.addWidget(self.spin_frame_h, 1, 3)

        left_layout.addWidget(thick_group)

        self.spin_height.setEnabled(False)
        self.combo_fit.currentIndexChanged.connect(self.on_fit_changed)
        self.spin_width.valueChanged.connect(self.on_size_changed)
        self.spin_height.valueChanged.connect(self.on_size_changed)
        self.spin_frame_w.valueChanged.connect(self.on_size_changed)

        self.spin_min_thick.valueChanged.connect(self.update_2d_preview)
        self.spin_max_thick.valueChanged.connect(self.update_2d_preview)

        # 5. Shape & Resolution
        shape_group = QGroupBox("Geometry && Resolution")
        shape_layout = QGridLayout(shape_group)
        shape_layout.setSpacing(8)

        shape_layout.addWidget(QLabel("Shape:"), 0, 0)
        self.combo_shape = QComboBox()
        self.combo_shape.addItems([label for label, _ in SHAPES])
        self.combo_shape.currentIndexChanged.connect(self.on_shape_changed)
        shape_layout.addWidget(self.combo_shape, 0, 1)

        self.label_curve = QLabel()
        shape_layout.addWidget(self.label_curve, 1, 0)
        self.spin_angle = QDoubleSpinBox()
        self.spin_angle.setRange(10.0, 350.0)
        self.spin_angle.setDecimals(0)
        self.spin_angle.setSingleStep(10.0)
        self.spin_angle.setValue(120.0)
        self.spin_angle.setSuffix("°")
        shape_layout.addWidget(self.spin_angle, 1, 1)
        self.label_diameter = QLabel()
        shape_layout.addWidget(self.label_diameter, 1, 1)

        self.edit_outline = QLineEdit()  # Path, kept with the other settings
        self.edit_outline.textChanged.connect(self.load_outline)
        self.btn_outline = QPushButton("Choose Image...")
        self.btn_outline.setToolTip(
            "A black shape on a white or transparent background. The photo is "
            "cropped to fill it."
        )
        self.btn_outline.clicked.connect(self.choose_outline)
        shape_layout.addWidget(self.btn_outline, 1, 1)

        self.label_loop = QLabel("Loop hole:")
        shape_layout.addWidget(self.label_loop, 2, 0)
        self.spin_loop = QDoubleSpinBox()
        self.spin_loop.setRange(0.0, 20.0)
        self.spin_loop.setSingleStep(0.5)
        self.spin_loop.setSuffix(" mm")
        self.spin_loop.setSpecialValueText("No loop")
        self.spin_loop.setToolTip(
            "Adds a loop on top to hang the lithophane from. 4 mm suits string."
        )
        self.spin_loop.valueChanged.connect(self.update_2d_preview)
        shape_layout.addWidget(self.spin_loop, 2, 1)

        shape_layout.addWidget(QLabel("Resolution:"), 3, 0)
        res_box = QHBoxLayout()
        self.slider_res = QSlider(Qt.Horizontal)
        self.slider_res.setRange(1, 8)
        self.slider_res.setValue(4)
        self.label_res = QLabel("4 px/mm")
        self.slider_res.valueChanged.connect(
            lambda v: self.label_res.setText(f"{v} px/mm")
        )
        res_box.addWidget(self.slider_res)
        res_box.addWidget(self.label_res)
        shape_layout.addLayout(res_box, 3, 1)

        shape_layout.addWidget(QLabel("File size:"), 4, 0)
        self.label_file_size = QLabel()
        shape_layout.addWidget(self.label_file_size, 4, 1)
        self.slider_res.valueChanged.connect(self.update_file_size)

        left_layout.addWidget(shape_group)

        # 6. Color, only shown for a color lithophane
        self.color_group = QGroupBox("Colored Filament (dimming per mm)")
        self.color_group.setToolTip(
            "How much more each color dims the light than white. Measure your "
            "filaments with the color test chart in the Parts tab."
        )
        color_layout = QGridLayout(self.color_group)
        color_layout.setSpacing(8)
        # Fixed line breaks, because wrapped text is cut off in this scroll area
        hint = QLabel(
            "For printers that change between white, yellow,\n"
            "magenta and cyan by themselves. Print it lying\n"
            "flat, with a first layer of 0.2 mm. Not test\n"
            "printed yet, so start small."
        )
        color_layout.addWidget(hint, 0, 0, 1, 4)
        self.color_spins = []  # Cyan, magenta, yellow
        for index, name in enumerate(["Cyan:", "Magenta:", "Yellow:", "Layer height:"]):
            row, col = 1 + index // 2, index % 2 * 2
            spin = QDoubleSpinBox()
            if name == "Layer height:":
                spin.setRange(0.04, 0.4)
                spin.setSingleStep(0.01)
                spin.setValue(0.12)
                spin.setSuffix(" mm")
                self.spin_layer = spin
            else:
                spin.setRange(0.1, 50.0)
                spin.setSingleStep(0.1)
                spin.setValue(COLOR_ABSORPTION_PER_MM)
                self.color_spins.append(spin)
            spin.valueChanged.connect(self.update_2d_preview)
            color_layout.addWidget(QLabel(name), row, col)
            color_layout.addWidget(spin, row, col + 1)
        left_layout.addWidget(self.color_group)

        # 7. Action Buttons & Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.hide()
        left_layout.addWidget(self.progress_bar)

        self.btn_generate = QPushButton("Generate Lithophane")
        self.btn_generate.setStyleSheet("""
            QPushButton {
                background: #238636;
                color: white;
                font-size: 13px;
                font-weight: 700;
                padding: 10px;
                border-radius: 8px;
                border: 1px solid rgba(255,255,255,0.1);
            }
            QPushButton:hover {
                background: #2ea043;
            }
            QPushButton:disabled {
                background: #21262d;
                color: #8b949e;
            }
        """)
        self.btn_generate.clicked.connect(self.start_generation)
        self.btn_generate.setEnabled(False)
        left_layout.addWidget(self.btn_generate)

        self.btn_batch = QPushButton("Convert a Folder...")
        self.btn_batch.clicked.connect(self.open_batch_dialog)
        left_layout.addWidget(self.btn_batch)

        left_layout.addStretch()

        # Scroll in short windows instead of squeezing the controls
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(left_panel)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFixedWidth(
            left_panel.minimumWidth() + scroll.verticalScrollBar().sizeHint().width()
        )
        main_layout.addWidget(scroll)

        # Right Column: Preview & Results
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)

        preview_group = QGroupBox("Preview, Lit From Behind")
        preview_layout = QVBoxLayout(preview_group)
        self.label_preview = CropPreview("Choose a photo to see it as a lithophane")
        self.label_preview.setWordWrap(True)
        self.label_preview.moved.connect(self.move_crop)
        self.label_preview.setAlignment(Qt.AlignCenter)
        self.label_preview.setMinimumHeight(240)
        self.label_preview.setStyleSheet("""
            background-color: #0d1117;
            border: 1px solid #30363d;
            border-radius: 8px;
            color: #8b949e;
        """)
        preview_layout.addWidget(self.label_preview, 1)
        self.label_crop_hint = QLabel(
            "Drag the picture, or click it and use the arrow keys, to choose what to keep."
        )
        self.label_crop_hint.setWordWrap(True)
        self.label_crop_hint.hide()
        preview_layout.addWidget(self.label_crop_hint)
        right_layout.addWidget(preview_group, 1)

        # Mesh Statistics Box
        self.stats_group = QGroupBox("Generated Mesh Statistics")
        stats_layout = QGridLayout(self.stats_group)
        stats_layout.setSpacing(8)

        self.lbl_stat_dims = QLabel("-")
        self.lbl_stat_thick = QLabel("-")
        self.lbl_stat_facets = QLabel("-")
        self.lbl_stat_weight = QLabel("-")

        stats_layout.addWidget(QLabel("Dimensions:"), 0, 0)
        stats_layout.addWidget(self.lbl_stat_dims, 0, 1)
        stats_layout.addWidget(QLabel("Relief Range:"), 0, 2)
        stats_layout.addWidget(self.lbl_stat_thick, 0, 3)
        stats_layout.addWidget(QLabel("Facets (Triangles):"), 1, 0)
        stats_layout.addWidget(self.lbl_stat_facets, 1, 1)
        stats_layout.addWidget(QLabel("Est. PLA Weight:"), 1, 2)
        stats_layout.addWidget(self.lbl_stat_weight, 1, 3)

        right_layout.addWidget(self.stats_group)
        self.stats_group.hide()

        # Output Actions
        self.btn_box = QHBoxLayout()
        self.btn_save = QPushButton("Save STL or 3MF...")
        self.btn_save.setStyleSheet("""
            QPushButton {
                background: #1f6feb;
                color: white;
                font-weight: 600;
                padding: 10px;
                border-radius: 8px;
            }
            QPushButton:hover { background: #388bfd; }
        """)
        self.btn_save.clicked.connect(self.save_model)
        self.btn_save.hide()

        self.btn_view_3d = QPushButton("Open 3D Viewer")
        self.btn_view_3d.setStyleSheet("""
            QPushButton {
                background: #8957e5;
                color: white;
                font-weight: 600;
                padding: 10px;
                border-radius: 8px;
            }
            QPushButton:hover { background: #a371f7; }
        """)
        self.btn_view_3d.clicked.connect(self.open_3d_preview)
        self.btn_view_3d.hide()

        self.btn_box.addWidget(self.btn_save)
        self.btn_box.addWidget(self.btn_view_3d)
        right_layout.addLayout(self.btn_box)

        main_layout.addWidget(right_panel)

        self.on_shape_changed()

    def add_tone_slider(self, layout: QGridLayout, row: int, text: str) -> QSlider:
        slider = QSlider(Qt.Horizontal)
        slider.setRange(-100, 100)
        slider.setPageStep(10)
        value = QLabel("0")
        value.setMinimumWidth(32)
        value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        slider.valueChanged.connect(lambda v: value.setText(f"{v:+d}" if v else "0"))
        slider.valueChanged.connect(self.update_2d_preview)
        layout.addWidget(QLabel(text), row, 0)
        layout.addWidget(slider, row, 1)
        layout.addWidget(value, row, 2)
        return slider

    def remembered_widgets(self) -> dict[str, QWidget]:
        """Settings to keep between starts. Those that depend on the photo are left out."""
        return {
            "outline": self.edit_outline,
            "loop": self.spin_loop,
            "shape": self.combo_shape,
            "fit": self.combo_fit,
            "width": self.spin_width,
            "height": self.spin_height,
            "min_thickness": self.spin_min_thick,
            "max_thickness": self.spin_max_thick,
            "frame_width": self.spin_frame_w,
            "frame_height": self.spin_frame_h,
            "angle": self.spin_angle,
            "resolution": self.slider_res,
            "mirror": self.chk_mirror,
            "match_filament": self.chk_filament,
            "absorption": self.spin_absorption,
            "cyan": self.color_spins[0],
            "magenta": self.color_spins[1],
            "yellow": self.color_spins[2],
            "layer_height": self.spin_layer,
        }

    def use_absorption(self, absorption: float) -> None:
        self.spin_absorption.setValue(absorption)
        self.chk_filament.setChecked(True)

    def use_color_absorption(self, absorption: tuple[float, float, float]) -> None:
        for spin, value in zip(self.color_spins, absorption):
            spin.setValue(value)

    def on_image_selected(self, path: str):
        self.btn_generate.setEnabled(True)
        photo = self.drop_zone.photo
        h, w = photo.shape[:2]
        self.photo_size = (w, h)
        scale = min(1.0, PREVIEW_MAX_PX / max(w, h))
        size = (max(1, round(w * scale)), max(1, round(h * scale)))
        self.preview_source = cv2.resize(photo, size, interpolation=cv2.INTER_AREA)
        self.preview_gray = cv2.cvtColor(self.preview_source, cv2.COLOR_BGR2GRAY)
        self.reset_photo_edits()
        self.on_size_changed()

    def reset_photo_edits(self):
        """Undoes the changes that were made for the photo before."""
        self.crop_position = [0.5, 0.5]
        self.slider_brightness.setValue(0)
        self.slider_contrast.setValue(0)
        self.update_2d_preview()

    def get_selected_fit(self) -> str:
        return ["keep", "crop", "stretch"][self.combo_fit.currentIndex()]

    def crop_is_movable(self) -> bool:
        fit = self.get_selected_fit()
        # A custom outline keeps its own proportions, so the photo is cropped to it.
        return fit == "crop" or (
            fit == "keep" and self.get_selected_shape() == "custom"
        )

    def choose_outline(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose an Outline", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)"
        )
        if path:
            self.edit_outline.setText(path)

    def load_outline(self):
        path = self.edit_outline.text()
        self.outline, self.outline_error = None, ""
        if path:
            try:
                self.outline = read_outline(path)
            except (OSError, ValueError) as e:
                self.outline_error = str(e)
        self.btn_outline.setText(os.path.basename(path) or "Choose Image...")
        self.on_size_changed()

    def outline_is_missing(self) -> bool:
        return self.get_selected_shape() == "custom" and self.outline is None

    def get_caption(self) -> str:
        if self.get_selected_shape() not in CAPTION_SHAPES:
            return ""
        return clean_caption(self.edit_caption.text())

    def on_fit_changed(self):
        # The height follows the photo when proportions are kept.
        keep = self.get_selected_fit() == "keep"
        self.spin_height.setEnabled(not keep)
        if not keep:
            self.spin_height.setRange(MIN_SIZE_MM, MAX_SIZE_MM)
        self.on_size_changed()

    def on_size_changed(self):
        movable = self.crop_is_movable()
        self.label_preview.set_movable(movable)
        self.label_crop_hint.setVisible(movable)
        fitted_size = self.photo_size
        if self.get_selected_shape() == "custom" and self.outline:
            fitted_size = self.outline.size
        if self.get_selected_fit() == "keep" and fitted_size:
            _, height = fit_dimensions(
                *fitted_size,
                width_mm=self.spin_width.value(),
                height_mm=None,
                frame_mm=self.spin_frame_w.value(),
                side_frames=self.get_selected_shape() != "cylinder",
                caption_mm=DEFAULT_CAPTION_MM if self.get_caption() else 0.0,
            )
            self.spin_height.blockSignals(True)
            # A derived height may exceed the limits for manual input. Widen the
            # range so the field shows the size that will be generated.
            self.spin_height.setRange(
                min(MIN_SIZE_MM, height), max(MAX_SIZE_MM, height)
            )
            self.spin_height.setValue(height)
            self.spin_height.blockSignals(False)
        # A full circle, so the width along the inner wall is its circumference
        diameter = self.spin_width.value() / math.pi
        self.label_diameter.setText(f"{diameter:.1f} mm inside")
        self.update_file_size()
        self.update_2d_preview()

    def expected_stl_bytes(self) -> int:
        shape = self.get_selected_shape()
        if shape == "color":
            settings = {
                "width_mm": self.spin_width.value(),
                "height_mm": self.spin_height.value(),
                "frame_thick_mm": self.spin_frame_w.value(),
                "resolution": self.slider_res.value(),
            }
            # With both sizes given, the photo makes no difference.
            return expected_color_bytes(np.zeros((1, 1)), settings)
        if shape == "custom":
            shape = self.outline or "rect"
        return estimate_stl_bytes(
            self.spin_width.value(),
            self.spin_height.value(),
            self.slider_res.value(),
            "rect" if shape in CURVED_SHAPES else shape,
        )

    def update_file_size(self):
        size = self.expected_stl_bytes()
        self.label_file_size.setText(f"About {format_bytes(size)}")
        self.label_file_size.setStyleSheet(
            "color: #d29922;" if size > LARGE_STL_BYTES else ""
        )

    def on_shape_changed(self):
        shape = self.get_selected_shape()
        labels = {"curved": "Arc:", "cylinder": "Diameter:", "custom": "Outline:"}
        self.label_curve.setVisible(shape in labels)
        self.label_curve.setText(labels.get(shape, ""))
        self.spin_angle.setVisible(shape == "curved")
        self.label_diameter.setVisible(shape == "cylinder")
        self.btn_outline.setVisible(shape == "custom")
        self.label_loop.setVisible(shape in LOOP_SHAPES)
        self.spin_loop.setVisible(shape in LOOP_SHAPES)
        self.set_color_mode(shape == "color")
        self.edit_caption.setEnabled(shape in CAPTION_SHAPES)
        self.edit_caption.setToolTip(
            "" if shape in CAPTION_SHAPES else "For rectangles, panels and cylinders."
        )
        # A cylinder has no side frames, so its height can change too.
        self.on_size_changed()

    def set_color_mode(self, in_color: bool):
        self.color_group.setVisible(in_color)
        for widget in (
            self.chk_enhance,
            self.chk_normalize,
            self.spin_frame_h,
            self.btn_batch,
        ):
            widget.setEnabled(not in_color)
        if in_color != self.in_color:
            self.in_color = in_color
            thickness = COLOR_THICKNESS if in_color else THICKNESS
            spins = (self.spin_min_thick, self.spin_max_thick, self.spin_frame_w)
            for spin, value in zip(spins, thickness):
                spin.setValue(value)

    def get_selected_shape(self) -> str:
        return SHAPES[self.combo_shape.currentIndex()][1]

    def move_crop(self, right: float, down: float):
        """Moves the photo behind the crop by a fraction of the visible part."""
        photo_w, photo_h = self.photo_size
        frame = 2 * self.spin_frame_w.value()
        side_frame = 0 if self.get_selected_shape() == "cylinder" else frame
        inner_w = self.spin_width.value() - side_frame
        inner_h = self.spin_height.value() - frame
        if self.get_caption():
            inner_h -= DEFAULT_CAPTION_MM
        if inner_w <= 0 or inner_h <= 0:
            return
        visible_w = min(photo_w, photo_h * inner_w / inner_h)
        visible_h = min(photo_h, photo_w * inner_h / inner_w)
        if self.chk_mirror.isChecked():
            right = -right
        for axis, change, visible, full in (
            (0, right, visible_w, photo_w),
            (1, down, visible_h, photo_h),
        ):
            if full - visible >= 1:
                position = self.crop_position[axis] - change * visible / (
                    full - visible
                )
                self.crop_position[axis] = min(1.0, max(0.0, position))
        self.update_2d_preview()

    def get_settings(self) -> tuple[Callable, dict]:
        """Picks the function for the shape, with its arguments except the photo."""
        fit = self.get_selected_fit()
        settings = {
            "width_mm": self.spin_width.value(),
            "height_mm": None if fit == "keep" else self.spin_height.value(),
            "crop": fit == "crop",
            "crop_x": self.crop_position[0],
            "crop_y": self.crop_position[1],
            "max_thickness": self.spin_max_thick.value(),
            "min_thickness": self.spin_min_thick.value(),
            "frame_thick_mm": self.spin_frame_w.value(),
            "resolution": self.slider_res.value(),
            "brightness": self.slider_brightness.value(),
            "contrast": self.slider_contrast.value(),
            "mirror": self.chk_mirror.isChecked(),
        }
        match_filament = self.chk_filament.isChecked()
        absorption = self.spin_absorption.value() if match_filament else None
        shape = self.get_selected_shape()
        if shape == "color":
            settings["absorption_per_mm"] = absorption or ABSORPTION_PER_MM
            settings["color_absorption"] = tuple(s.value() for s in self.color_spins)
            settings["layer_mm"] = self.spin_layer.value()
            return color_lithophane, settings
        settings |= {
            "absorption_per_mm": absorption,
            "frame_height_mm": self.spin_frame_h.value(),
            "enhance": self.chk_enhance.isChecked(),
            "normalize": self.chk_normalize.isChecked(),
            "caption": self.get_caption(),
            "caption_height_mm": DEFAULT_CAPTION_MM,
        }
        if shape in CURVED_SHAPES:
            settings["angle"] = (
                360.0 if shape == "cylinder" else self.spin_angle.value()
            )
            return curved_lithophane, settings
        settings["loop_mm"] = self.spin_loop.value()
        if shape == "custom":
            settings["outline_path"] = self.edit_outline.text()
        else:
            settings["shape"] = shape
        return flat_lithophane, settings

    def update_2d_preview(self):
        if self.preview_source is None or not self.drop_zone.image_path:
            return
        if self.outline_is_missing():
            self.label_preview.show_message(
                self.outline_error or "Choose an image for the outline."
            )
            return
        _, settings = self.get_settings()
        if settings.pop("outline_path", None):
            settings["shape"] = self.outline  # Already read
        # Neither changes the picture.
        settings.pop("frame_height_mm", None)
        del settings["resolution"]
        if self.in_color:
            render, photo = render_color, self.preview_source
        else:
            render, photo = render_backlit, self.preview_gray
        try:
            picture = render(photo, **settings, size_px=PREVIEW_PX)
        except ValueError as e:
            self.label_preview.show_message(str(e))
            return
        h, w = picture.shape[:2]
        image = QImage(picture.data, w, h, 3 * w, QImage.Format_BGR888)
        self.label_preview.show_picture(QPixmap.fromImage(image))

    def open_batch_dialog(self):
        if self.in_color:
            QMessageBox.information(
                self,
                "Convert a Folder",
                "Folders cannot be converted in color yet. Choose another shape first.",
            )
            return
        if self.outline_is_missing():
            self.choose_outline()
        if self.outline_is_missing():
            return
        BatchDialog(self, *self.get_settings()).exec()

    def start_generation(self):
        if not self.drop_zone.image_path:
            return
        if self.outline_is_missing():
            self.choose_outline()
        if self.outline_is_missing():
            return
        size = self.expected_stl_bytes()
        if size > LARGE_STL_BYTES and not confirm_large_file(self, size):
            return

        self.btn_generate.setEnabled(False)
        self.progress_bar.show()

        build, settings = self.get_settings()

        self.worker_thread = QThread()
        self.worker = LithophaneWorker(build, self.drop_zone.image_path, settings)
        self.worker.moveToThread(self.worker_thread)

        self.worker_thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.on_generation_finished)
        self.worker.error.connect(self.on_generation_error)

        self.worker_thread.start()

    def on_generation_finished(self, mesh_obj, elapsed):
        self.mesh_obj = mesh_obj
        self.progress_bar.hide()
        self.btn_generate.setEnabled(True)

        in_color = isinstance(mesh_obj, dict)
        if in_color:
            self.temp_stl_path = None
            parts = [part.data for part in mesh_obj.values()]
            mesh_obj = mesh.Mesh(np.concatenate(parts))
        else:
            # Save to temp file for 3D viewer
            fd, self.temp_stl_path = tempfile.mkstemp(
                prefix="lumina_temp_", suffix=".stl"
            )
            os.close(fd)
            mesh_obj.save(self.temp_stl_path)

        # Update stats
        stats = get_mesh_stats(mesh_obj)
        size = f"{stats['width_mm']} × {stats['height_mm']}"
        relief = f"{stats['min_z']} .. {stats['max_z']}"
        if self.worker.build is curved_lithophane:
            # A curved mesh stands upright, so z is its height
            size += f" × {stats['depth_mm']}"
            settings = self.worker.kwargs
            relief = f"{settings['min_thickness']} .. {settings['max_thickness']}"
        self.lbl_stat_dims.setText(f"{size} mm")
        self.lbl_stat_thick.setText(f"{relief} mm")
        self.lbl_stat_facets.setText(f"{stats['facets']:,} facets")
        self.lbl_stat_weight.setText(f"{stats['weight_grams']} g (PLA)")

        self.stats_group.show()
        self.btn_save.show()
        self.btn_save.setText("Save 3MF..." if in_color else "Save STL or 3MF...")
        self.btn_view_3d.setVisible(not in_color)  # It shows one material only

        self.worker_thread.quit()
        self.worker_thread.wait()

    def on_generation_error(self, err_msg):
        self.progress_bar.hide()
        self.btn_generate.setEnabled(True)
        self.label_preview.show_message(f"Error: {err_msg}")
        if self.worker_thread:
            self.worker_thread.quit()
            self.worker_thread.wait()

    def save_model(self):
        if self.mesh_obj:
            export_mesh(self, self.mesh_obj, "Save Lithophane", "lithophane")

    def open_3d_preview(self):
        if self.temp_stl_path and os.path.exists(self.temp_stl_path):
            open_viewer(self.temp_stl_path)
