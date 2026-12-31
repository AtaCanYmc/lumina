import os
import sys
from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import QApplication

from lumina.gui.app import MainWindow


def dark_palette() -> QPalette:
    """Colors for what the stylesheet leaves to Qt, such as arrows and scroll bars."""
    palette = QPalette(QColor("#21262d"), QColor("#0d1117"))
    palette.setColor(QPalette.Base, QColor("#161b22"))
    palette.setColor(QPalette.Highlight, QColor("#1f6feb"))
    return palette


def create_app() -> QApplication:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Lumina Studio")
    app.setDesktopFileName("lumina")
    if sys.platform != "darwin":  # macOS has its own style and app bundle icon
        app.setStyle("Fusion")
        app.setPalette(dark_palette())
        app.setWindowIcon(QIcon(str(Path(__file__).with_name("icon.png"))))
    return app


def restore_library_path() -> None:
    """Undoes a change of the packaged Linux app before other programs start.

    The packaged app points LD_LIBRARY_PATH to its own libraries. A web browser
    that inherits this can fail to start.
    """
    if not (getattr(sys, "frozen", False) and sys.platform == "linux"):
        return
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    os.environ.pop("LD_LIBRARY_PATH", None)
    if original:
        os.environ["LD_LIBRARY_PATH"] = original


def launch_gui(photo: str | None = None) -> int:
    """Initializes and runs the Lumina Studio PySide6 GUI desktop application."""
    app = create_app()
    window = MainWindow()
    store = QSettings("Lumina", "Lumina Studio")
    window.restore_settings(store)
    app.aboutToQuit.connect(lambda: window.save_settings(store))
    if photo:
        window.litho_tab.drop_zone.set_image(photo)
    window.show()

    return app.exec()


def main(args: list[str]) -> int:
    """Entry point of the packaged app: Lumina [PHOTO]."""
    restore_library_path()
    if args[:1] == ["--self-test"]:
        from lumina.gui.self_test import run_self_test

        return run_self_test(create_app(), *args[1:])
    photo = next((arg for arg in args if os.path.isfile(arg)), None)
    return launch_gui(photo)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
