"""Uses every page of the browser app in a real browser.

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

from lumina.core.filament_service import TILE_STEPS_MM  # noqa: E402
from lumina.core.image_service import GAMMA  # noqa: E402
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


def shown_picture(page: Page, folder: Path) -> Path:
    data = page.evaluate("""async () => {
        const response = await fetch(document.getElementById("preview").src);
        return [...new Uint8Array(await response.arrayBuffer())];
    }""")
    path = folder / "shown.png"
    path.write_bytes(bytes(data))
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

    # In color, with four filaments in one 3MF
    page.get_by_label("Shape", exact=True).select_option("color")
    expect(status).to_have_text("")
    expect(page.get_by_label("Black parts (mm)")).to_have_value("2.4")
    page.get_by_role("button", name="Make the model").click()
    expect(page.locator("#facts")).to_contain_text("white, yellow, magenta, cyan")
    expect(page.locator("#save-stl")).to_be_hidden()
    with zipfile.ZipFile(download(page, "Download 3MF", folder)) as package:
        assert package.read("3D/3dmodel.model").count(b"<component ") == 5
    colorful = cv2.imread(str(shown_picture(page, folder)))
    assert np.ptp(colorful.astype(int), axis=2).max() > 100
    page.get_by_label("Shape", exact=True).select_option("outline")
    expect(page.get_by_label("Black parts (mm)")).to_have_value("3")
    expect(status).to_have_text("")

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


def check_spiral(page: Page, folder: Path) -> None:
    preview = page.locator("#preview")
    page.locator("#photo").set_input_files(ROOT / "assets/images/example_input.jpg")
    expect(preview).to_be_visible(timeout=LOADING_MS)
    drawn = preview.get_attribute("src")
    page.get_by_label("Turns of the spiral").fill("20")
    # Pressed at once, it still saves the drawing with the new setting.
    path = str(download(page, "Download PNG", folder))
    expect(preview).not_to_have_attribute("src", drawn)
    picture = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    assert picture.shape == (1000, 1000, 4), picture.shape
    page.get_by_label("Brightness").fill("60")
    brighter = cv2.imread(
        str(download(page, "Download PNG", folder)), cv2.IMREAD_UNCHANGED
    )
    assert brighter[:, :, 3].mean() < picture[:, :, 3].mean()
    # The line crosses the way from the middle to the edge once per turn.
    line = picture[500, 500:, 3] > 127
    assert abs(np.count_nonzero(np.diff(line.astype(int)) == 1) - 20) <= 1


def check_parts(page: Page, folder: Path) -> None:
    status = page.locator("#status")
    page.get_by_label("Inside diameter of the shade").fill("90")
    with page.expect_download(timeout=LOADING_MS) as event:
        page.get_by_role("button", name="Download base").click()
    event.value.save_as(folder / "base.stl")
    model = mesh.Mesh.from_file(str(folder / "base.stl"))
    assert is_closed(model) and np.ptp(model.x) > 90
    for button in ("Download clip", "Download tile"):
        assert is_closed(mesh.Mesh.from_file(str(download(page, button, folder))))

    # Light fades by exp(-1.2) per mm in this photo of the tile.
    light = 0.9 * np.exp(-1.2 * np.array(TILE_STEPS_MM))
    levels = np.repeat(255 * light ** (1 / GAMMA), 60).astype(np.uint8)
    cv2.imwrite(str(folder / "tile.png"), np.tile(levels, (120, 1)))
    page.locator("#tile-photo").set_input_files(folder / "tile.png")
    expect(page.locator("#measured")).to_contain_text("1.2 per mm")
    page.locator("#tile-photo").set_input_files(
        ROOT / "assets/images/example_input.jpg"
    )
    expect(status).to_contain_text("steps")
    expect(page.locator("#measured")).to_be_hidden()

    # The number is filled in on the lithophane page.
    page.locator("#tile-photo").set_input_files(folder / "tile.png")
    page.get_by_role("link", name="Make a lithophane with it").click()
    expect(page.get_by_label("Filament (per mm)")).to_have_value("1.2")

    # The same for the color chart
    page.go_back()
    with page.expect_download(timeout=LOADING_MS) as event:
        page.get_by_role("button", name="Download chart").click()
    assert event.value.suggested_filename.endswith(".3mf")
    chart = np.full((3, 6, 3), 0.9)
    for row, channel in enumerate([2, 1, 0]):
        chart[row, :, channel] *= np.exp(-3 * 0.12 * np.arange(6))
    chart = np.rint(255 * chart ** (1 / GAMMA)).astype(np.uint8)
    chart = cv2.resize(chart, (600, 300), interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(str(folder / "chart.png"), chart)
    page.locator("#chart-photo").set_input_files(folder / "chart.png")
    expect(page.locator("#measured-colors")).to_contain_text("Cyan 3")
    page.locator("#measured-colors a").click()
    expect(page.get_by_label("Shape", exact=True)).to_have_value("color")
    assert abs(float(page.get_by_label("Yellow (per mm)").input_value()) - 3) < 0.1


CHECKS = {"app/": check, "app/spiral-betty/": check_spiral, "app/parts/": check_parts}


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
        try:
            for path, check_page in CHECKS.items():
                page = context.new_page()
                page.on("pageerror", lambda error: problems.append(str(error)))
                page.goto(address + path)
                try:
                    check_page(page, Path(folder))
                except Exception:
                    print("Status line:", page.locator("#status").text_content())
                    raise
                page.close()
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
