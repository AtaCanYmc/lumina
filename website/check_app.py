"""Makes a model with the browser app in a real browser.

python website/check_app.py site            # Google Chrome
python website/check_app.py site webkit     # or firefox, chromium
"""

import sys
import tempfile
import threading
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np
from playwright.sync_api import Page, expect, sync_playwright
from stl import mesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.helpers import is_closed  # noqa: E402

LOADING_MS = 60_000
WORKING_MS = 30_000


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def download(page: Page, button: str, folder: Path) -> Path:
    with page.expect_download(timeout=WORKING_MS) as event:
        page.get_by_role("button", name=button).click()
    path = folder / event.value.suggested_filename
    event.value.save_as(path)
    return path


def check(page: Page, folder: Path) -> None:
    status = page.locator("#status")
    preview = page.locator("#preview")
    expect.set_options(timeout=WORKING_MS)

    # Photo and preview
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Choose a photo").click()
    chooser.value.set_files(ROOT / "assets/images/example_input.jpg")
    expect(preview).to_be_visible(timeout=LOADING_MS)
    first = preview.get_attribute("src")

    # A flat panel
    page.get_by_role("button", name="Make the model").click()
    expect(page.locator("#facts")).to_contain_text("100 ×")
    model = mesh.Mesh.from_file(str(download(page, "Download STL", folder)))
    width, height, _ = np.ptp(model.vectors.reshape(-1, 3), axis=0)
    assert abs(width - 100) < 0.01 and 145 < height < 155, (width, height)
    assert is_closed(model)
    with zipfile.ZipFile(download(page, "Download 3MF", folder)) as package:
        assert "3D/3dmodel.model" in package.namelist()
    with page.expect_popup() as popup:
        page.get_by_role("button", name="View in 3D").click()
    popup.value.wait_for_selector("canvas", timeout=WORKING_MS)
    popup.value.close()

    # A lampshade
    page.get_by_label("Shape", exact=True).select_option("cylinder")
    expect(page.locator("#result")).to_be_hidden()
    expect(preview).not_to_have_attribute("src", first)
    page.get_by_role("button", name="Make the model").click()
    model = mesh.Mesh.from_file(str(download(page, "Download STL", folder)))
    assert is_closed(model)
    assert abs(np.ptp(model.z) - 100) < 0.01

    # A star, from a picture with a transparent background
    star = np.zeros((300, 300, 4), dtype=np.uint8)
    turn = np.arange(10) * np.pi / 5 - np.pi / 2
    radius = np.where(np.arange(10) % 2, 70, 145)
    corners = np.stack([np.cos(turn), np.sin(turn)], axis=1) * radius[:, None] + 150
    cv2.fillPoly(star, [corners.astype(np.int32)], (0, 0, 0, 255))
    cv2.imwrite(str(folder / "star.png"), star)
    tall = np.tile(np.linspace(0, 255, 480, dtype=np.uint8), (1000, 1))
    cv2.imwrite(str(folder / "tall.png"), tall)
    page.get_by_label("Shape", exact=True).select_option("outline")
    expect(status).to_have_text("Choose a picture of the shape.")
    page.get_by_label("Picture of the shape").set_input_files(folder / "star.png")
    expect(status).to_have_text("")
    page.get_by_text("Thickness, frame and detail").click()
    page.get_by_label("Loop hole (mm)").fill("4")
    page.get_by_role("button", name="Make the model").click()
    model = mesh.Mesh.from_file(str(download(page, "Download STL", folder)))
    assert is_closed(model)
    assert abs(np.ptp(model.x) - 100) < 0.01

    # A crashed engine is replaced and gets both files again
    page.evaluate("workers.at(-1).dispatchEvent(new Event('error'))")
    drawn = preview.get_attribute("src")
    page.locator("#photo").set_input_files(folder / "tall.png")
    expect(preview).not_to_have_attribute("src", drawn)
    expect(status).to_have_text("")
    assert page.evaluate("workers.length") == 2

    # The frame changes which side of this photo is cut off
    page.get_by_label("Shape", exact=True).select_option("rect")
    page.get_by_label("Height (mm)", exact=True).fill("200")
    expect(page.locator("#crop-label")).to_have_text("Move the photo up or down")
    page.get_by_label("Frame width (mm)").fill("10")
    expect(page.locator("#crop-label")).to_have_text("Move the photo sideways")

    # Mistakes
    page.get_by_label("Shape", exact=True).select_option("cylinder")
    page.get_by_label("Height (mm)", exact=True).fill("5000")
    expect(status).to_have_text("Height (mm): enter a number from 10 to 500.")
    page.get_by_label("Height (mm)", exact=True).fill("500")
    page.get_by_label("Inside diameter (mm)").fill("300")
    expect(status).to_have_text("")
    page.get_by_role("button", name="Make the model").click()
    expect(status).to_contain_text("too large for a browser")


def main(site: str, browser_name: str = "chrome") -> None:
    handler = partial(QuietHandler, directory=site)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}/"
    problems = []

    with sync_playwright() as playwright, tempfile.TemporaryDirectory() as folder:
        if browser_name == "chrome":
            browser = playwright.chromium.launch(channel="chrome")
        else:
            browser = getattr(playwright, browser_name).launch()
        context = browser.new_context()
        context.on(
            "request",
            lambda request: (
                None
                if request.url.startswith((address, "blob:", "data:"))
                else problems.append(f"Request to {request.url}")
            ),
        )
        context.add_init_script("""
            window.workers = [];
            window.Worker = class extends Worker {
                constructor(...args) { super(...args); workers.push(this); }
            };""")
        page = context.new_page()
        page.on("pageerror", lambda error: problems.append(str(error)))
        page.goto(address + "app/")
        try:
            check(page, Path(folder))
        except Exception:
            print("Status line:", page.locator("#status").text_content())
            raise
        finally:
            print("\n".join(problems))
            browser.close()
    if problems:
        sys.exit("The page raised errors or contacted another website.")
    print(f"The app works in {browser_name}.")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("Usage: python website/check_app.py SITE_FOLDER [BROWSER]")
    main(*sys.argv[1:])
