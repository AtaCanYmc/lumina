from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from lumina import (
    color_test_tile,
    filament_test_tile,
    measure_absorption,
    measure_color_absorption,
    nightlight_mount,
    tealight_base,
)
from lumina.core.image_service import PHOTO_SUFFIXES
from lumina.gui.widgets.export import export_mesh


class PartsTab(QWidget):
    """Parts to print next to a lithophane, and the filament tests."""

    absorption_measured = Signal(float)
    color_absorption_measured = Signal(object)  # cyan, magenta, yellow

    def __init__(self, parent=None):
        super().__init__(parent)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        warning = QLabel(
            "Use LED lights only. A flame or a hot bulb melts PLA. Print one part "
            "first to check the fit, and raise the gap if it is too tight."
        )
        warning.setWordWrap(True)
        warning.setStyleSheet("color: #d29922;")
        layout.addWidget(warning)

        # 1. Tea-light base
        grid = self.add_group(
            layout,
            "Tea-Light Base (mm)",
            "Holds an LED tea light inside a cylinder lampshade.",
        )
        self.spin_shade = self.add_number(grid, 1, "Cylinder diameter:", 60.0, 500.0)
        self.spin_light = self.add_number(grid, 2, "Light diameter:", 38.0, 200.0)
        self.spin_base_gap = self.add_number(grid, 3, "Gap on each side:", 0.3, 5.0)
        self.add_button(grid, 4, "Save Base...", self.save_base)

        # 2. Nightlight clip
        grid = self.add_group(
            layout,
            "Nightlight Clip (mm)",
            "Holds a flat panel in front of a nightlight. Measure its lamp holder first.",
        )
        self.spin_socket = self.add_number(grid, 1, "Holder diameter:", 26.0, 200.0)
        self.spin_panel = self.add_number(grid, 2, "Panel thickness:", 5.0, 50.0)
        self.spin_slot = self.add_number(grid, 3, "Slot width:", 40.0, 500.0)
        self.spin_clip_gap = self.add_number(grid, 4, "Gap on each side:", 0.3, 5.0)
        self.add_button(grid, 5, "Save Clip...", self.save_clip)

        # 3. Filament test tile
        grid = self.add_group(
            layout,
            "Filament Test Tile",
            "Print the tile, hold it in front of an even light and take a photo. Crop "
            "the photo to the edges of the tile, then measure it. The result is used "
            "to match the tones of your lithophanes to the photo.",
        )
        self.add_button(grid, 1, "Save Tile...", self.save_tile)
        self.add_button(grid, 2, "Measure Photo...", self.measure_photo)

        # 4. Color test chart
        grid = self.add_group(
            layout,
            "Color Test Chart",
            "Measures cyan, magenta and yellow filament for color lithophanes. Print "
            "the chart lying flat, with 0.2 mm for the first layer and 0.12 mm for the "
            "others. Photograph the smooth side against an even light, with cyan at "
            "the top and the clear fields on the left. Crop the photo to the edges of "
            "the chart.",
        )
        self.add_button(grid, 1, "Save Chart...", self.save_chart)
        self.add_button(grid, 2, "Measure Chart...", self.measure_chart)

        self.label_status = QLabel()
        self.label_status.setWordWrap(True)
        layout.addWidget(self.label_status)
        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def add_group(self, layout: QVBoxLayout, title: str, text: str) -> QGridLayout:
        group = QGroupBox(title)
        grid = QGridLayout(group)
        grid.setSpacing(8)
        grid.setColumnStretch(2, 1)
        label = QLabel(text)
        label.setWordWrap(True)
        grid.addWidget(label, 0, 0, 1, 3)
        layout.addWidget(group)
        return grid

    def add_number(self, grid, row: int, text: str, value: float, highest: float):
        grid.addWidget(QLabel(text), row, 0)
        spin = QDoubleSpinBox()
        spin.setRange(0.0 if value < 1 else 1.0, highest)
        spin.setSingleStep(0.1 if value < 1 else 1.0)
        spin.setValue(value)
        spin.setMinimumWidth(110)
        grid.addWidget(spin, row, 1)
        return spin

    def add_button(self, grid, row: int, text: str, action) -> None:
        button = QPushButton(text)
        button.clicked.connect(action)
        grid.addWidget(button, row, 0, 1, 2, alignment=Qt.AlignLeft)

    def remembered_widgets(self) -> dict[str, QWidget]:
        return {
            "shade_diameter": self.spin_shade,
            "light_diameter": self.spin_light,
            "base_gap": self.spin_base_gap,
            "holder_diameter": self.spin_socket,
            "panel_thickness": self.spin_panel,
            "slot_width": self.spin_slot,
            "clip_gap": self.spin_clip_gap,
        }

    def save_base(self):
        self.save_part(
            "tealight_base",
            tealight_base,
            self.spin_shade.value(),
            self.spin_light.value(),
            self.spin_base_gap.value(),
        )

    def save_clip(self):
        self.save_part(
            "nightlight_mount",
            nightlight_mount,
            self.spin_socket.value(),
            self.spin_panel.value(),
            self.spin_slot.value(),
            self.spin_clip_gap.value(),
        )

    def save_tile(self):
        self.save_part("test_tile", filament_test_tile)

    def save_chart(self):
        self.save_part("color_test_chart", color_test_tile)

    def save_part(self, name: str, build, *sizes: float) -> None:
        try:
            part = build(*sizes)
        except ValueError as e:
            self.show_status(str(e), failed=True)
            return
        if export_mesh(self, part, "Save Part", name):
            self.show_status("The part was saved.")

    def measure_photo(self):
        absorption = self.measure("Photo of the Test Tile", measure_absorption)
        if absorption is not None:
            self.absorption_measured.emit(absorption)
            self.show_status(
                f"Absorption: {absorption:g} per mm. The Lithophane tab now uses it."
            )

    def measure_chart(self):
        colors = self.measure("Photo of the Color Chart", measure_color_absorption)
        if colors is not None:
            self.color_absorption_measured.emit(colors)
            cyan, magenta, yellow = colors
            self.show_status(
                f"Cyan {cyan:g}, magenta {magenta:g}, yellow {yellow:g} per mm. The "
                "Lithophane tab now uses them for the shape Rectangle in color."
            )

    def measure(self, title: str, read):
        """Asks for a photo and measures it. Returns None if that did not work."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            title,
            "",
            f"Image Files ({' '.join(f'*{s}' for s in PHOTO_SUFFIXES)})",
        )
        if not path:
            return None
        try:
            return read(path)
        except (OSError, ValueError) as e:
            self.show_status(str(e), failed=True)
            return None

    def show_status(self, text: str, failed: bool = False) -> None:
        self.label_status.setStyleSheet(f"color: {'#f85149' if failed else '#3fb950'};")
        self.label_status.setText(text)
