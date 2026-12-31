from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QMainWindow,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from lumina import __version__
from lumina.gui.settings import get_value, restore_values, save_values, set_value
from lumina.gui.widgets.lithophane_tab import LithophaneTab
from lumina.gui.widgets.parts_tab import PartsTab
from lumina.gui.widgets.spiral_tab import SpiralTab

ASSETS = Path(__file__).parent.as_posix()

DARK_STYLESHEET = """
QMainWindow {
    background-color: #0d1117;
}

QWidget {
    background-color: #0d1117;
    color: #e6edf3;
    font-size: 13px;
}

QTabWidget::pane {
    border: 1px solid #30363d;
    background-color: #0d1117;
    border-radius: 8px;
    top: -1px;
}

QTabBar::tab {
    background: #161b22;
    color: #8b949e;
    border: 1px solid #30363d;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 10px 24px;
    margin-right: 4px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background: #0d1117;
    color: #58a6ff;
    border-color: #58a6ff;
    border-bottom: 2px solid #58a6ff;
}

QTabBar::tab:hover:!selected {
    background: #21262d;
    color: #e6edf3;
}

QGroupBox {
    border: 1px solid #30363d;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 14px;
    font-weight: 600;
    color: #c9d1d9;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 8px;
    color: #58a6ff;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

QDoubleSpinBox, QSpinBox, QComboBox {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 5px 8px;
    color: #e6edf3;
}

QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
    border-color: #58a6ff;
}

QComboBox::drop-down {
    border: none;
    width: 26px;
}

QComboBox::down-arrow {
    image: url("ASSETS/arrow_down.png");
    width: 14px;
    height: 14px;
}

QDoubleSpinBox, QSpinBox {
    padding-right: 20px;
}

QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {
    subcontrol-origin: border;
    width: 20px;
    border: none;
    background: transparent;
}

QAbstractSpinBox::up-button {
    subcontrol-position: top right;
}

QAbstractSpinBox::down-button {
    subcontrol-position: bottom right;
}

QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {
    background: #30363d;
}

QAbstractSpinBox::up-arrow {
    image: url("ASSETS/arrow_up.png");
    width: 12px;
    height: 12px;
}

QAbstractSpinBox::down-arrow {
    image: url("ASSETS/arrow_down.png");
    width: 12px;
    height: 12px;
}

QLineEdit, QPlainTextEdit {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 5px 8px;
}
QLineEdit:disabled, QAbstractSpinBox:disabled, QCheckBox:disabled {
    color: #6e7681;
}

QPushButton {
    background: #21262d;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover, QPushButton:focus {
    background: #30363d;
    border-color: #58a6ff;
}

QPushButton:disabled {
    color: #6e7681;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #21262d;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #58a6ff;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #ffffff;
    border: 1px solid #30363d;
    width: 14px;
    height: 14px;
    margin-top: -4px;
    margin-bottom: -4px;
    border-radius: 7px;
}

QProgressBar {
    border: 1px solid #30363d;
    border-radius: 6px;
    text-align: center;
    background-color: #161b22;
    color: #ffffff;
    height: 16px;
}

QProgressBar::chunk {
    background-color: #2ea043;
    border-radius: 5px;
}

QCheckBox {
    color: #c9d1d9;
    spacing: 6px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #30363d;
    border-radius: 4px;
    background: #161b22;
}

QCheckBox::indicator:checked {
    background: #1f6feb;
    border-color: #58a6ff;
}

QStatusBar {
    background: #161b22;
    border-top: 1px solid #30363d;
    color: #8b949e;
    font-size: 11px;
}
""".replace("ASSETS", ASSETS)


class MainWindow(QMainWindow):
    """Lumina Studio Desktop Application Main Window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Lumina Studio • v{__version__}")
        self.resize(1040, 800)
        self.setMinimumSize(880, 620)
        self.setStyleSheet(DARK_STYLESHEET)

        self.setup_ui()
        self.setup_menu()
        self.default_values = {
            name: get_value(widget)
            for name, widget in self.remembered_widgets().items()
        }

    def setup_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(16, 16, 16, 16)

        self.tabs = QTabWidget()
        self.litho_tab = LithophaneTab(self)
        self.spiral_tab = SpiralTab(self)
        self.parts_tab = PartsTab(self)

        # Chaining signal: Spiral -> Lithophane
        self.spiral_tab.send_to_lithophane.connect(self.on_spiral_chained)

        self.parts_tab.absorption_measured.connect(self.litho_tab.use_absorption)
        self.parts_tab.color_absorption_measured.connect(
            self.litho_tab.use_color_absorption
        )

        self.tabs.addTab(self.litho_tab, "Lithophane")
        self.tabs.addTab(self.spiral_tab, "Spiral Betty")
        self.tabs.addTab(self.parts_tab, "Parts")

        layout.addWidget(self.tabs)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready. Drag and drop any photograph to begin.")

    def setup_menu(self):
        menu_bar = self.menuBar()

        # File Menu
        file_menu = menu_bar.addMenu("&File")

        open_action = QAction("&Open Image...", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self.open_image_dialog)
        file_menu.addAction(open_action)

        batch_action = QAction("&Convert a Folder...", self)
        batch_action.triggered.connect(self.litho_tab.open_batch_dialog)
        file_menu.addAction(batch_action)

        reset_action = QAction("&Reset Settings", self)
        reset_action.triggered.connect(self.reset_settings)
        file_menu.addAction(reset_action)

        file_menu.addSeparator()

        quit_action = QAction("&Quit", self)
        quit_action.setShortcut(QKeySequence.Quit)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        # View Menu
        view_menu = menu_bar.addMenu("&View")

        switch_litho = QAction("Lithophane Tab", self)
        switch_litho.setShortcut("Ctrl+1")
        switch_litho.triggered.connect(lambda: self.tabs.setCurrentIndex(0))
        view_menu.addAction(switch_litho)

        switch_spiral = QAction("Spiral Betty Tab", self)
        switch_spiral.setShortcut("Ctrl+2")
        switch_spiral.triggered.connect(lambda: self.tabs.setCurrentIndex(1))
        view_menu.addAction(switch_spiral)

        switch_parts = QAction("Parts Tab", self)
        switch_parts.setShortcut("Ctrl+3")
        switch_parts.triggered.connect(lambda: self.tabs.setCurrentIndex(2))
        view_menu.addAction(switch_parts)

    def remembered_widgets(self) -> dict[str, QWidget]:
        return {
            f"{group}/{name}": widget
            for group, tab in (
                ("lithophane", self.litho_tab),
                ("spiral", self.spiral_tab),
                ("parts", self.parts_tab),
            )
            for name, widget in tab.remembered_widgets().items()
        }

    def restore_settings(self, store: QSettings) -> None:
        restore_values(store, self.remembered_widgets())

    def save_settings(self, store: QSettings) -> None:
        save_values(store, self.remembered_widgets())

    def reset_settings(self) -> None:
        for name, widget in self.remembered_widgets().items():
            set_value(widget, self.default_values[name])
        self.litho_tab.chk_enhance.setChecked(False)
        self.litho_tab.chk_normalize.setChecked(False)
        self.litho_tab.reset_photo_edits()

    def open_image_dialog(self):
        if self.tabs.currentWidget() is self.spiral_tab:
            self.spiral_tab.drop_zone.browse_file()
        else:
            self.tabs.setCurrentWidget(self.litho_tab)
            self.litho_tab.drop_zone.browse_file()

    def on_spiral_chained(self, spiral_png_path: str):
        # Switch to Lithophane tab
        self.tabs.setCurrentIndex(0)
        # Load generated spiral image as source
        self.litho_tab.drop_zone.set_image(spiral_png_path)
        # Select circle shape automatically for circular spiral
        self.litho_tab.combo_shape.setCurrentIndex(1)  # Circle
        self.status_bar.showMessage(
            "Spiral Betty raster chained into 3D Lithophane. Ready to generate STL.",
            5000,
        )
