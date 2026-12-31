"""Checks that a packaged app works: Lumina --self-test PHOTO FOLDER.

The build runs this on every system, because a package can miss a library that
is there when Lumina runs from source.
"""

import time
import traceback
from pathlib import Path

from PySide6.QtWidgets import QApplication

from lumina import open_viewer
from lumina.gui.app import MainWindow

TIMEOUT_SECONDS = 60


def run_self_test(app: QApplication, photo: str, folder: str) -> int:
    """Makes a lithophane and a Spiral Betty in the window. Returns the exit code.

    Writes screenshots and result.txt to the folder, because a Windows app has
    no console to print to.
    """
    output = Path(folder)
    output.mkdir(parents=True, exist_ok=True)
    try:
        result = f"OK on {app.platformName()}"
        check(app, photo, output)
    except Exception:
        result = traceback.format_exc()
    (output / "result.txt").write_text(result, encoding="utf-8")
    return 0 if result.startswith("OK") else 1


def check(app: QApplication, photo: str, output: Path) -> None:
    def wait_for(is_done, what: str) -> None:
        deadline = time.monotonic() + TIMEOUT_SECONDS
        while not is_done():
            if time.monotonic() > deadline:
                raise TimeoutError(f"{what} did not finish.")
            app.processEvents()
            time.sleep(0.01)

    window = MainWindow()
    window.show()

    litho = window.litho_tab
    litho.drop_zone.set_image(photo)
    if not litho.drop_zone.image_path:
        raise ValueError(litho.drop_zone.text_label.text())
    litho.start_generation()
    wait_for(lambda: litho.mesh_obj is not None, "The lithophane")
    open_viewer(litho.temp_stl_path, str(output / "viewer.html"), open_browser=False)
    window.grab().save(str(output / "lithophane.png"))

    window.tabs.setCurrentWidget(window.spiral_tab)
    spiral = window.spiral_tab
    spiral.drop_zone.set_image(photo)
    spiral.start_generation()
    wait_for(lambda: spiral.result_img is not None, "The Spiral Betty")
    window.grab().save(str(output / "spiral.png"))
    window.close()
