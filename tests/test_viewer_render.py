"""Renders the viewer page in headless Chrome. Skipped where Chrome is missing."""

import base64
import re
import shutil
import subprocess

import cv2
import numpy as np
import pytest

from lumina import curved_lithophane, flat_lithophane, generate_viewer_html

PHOTO = "assets/images/example_input.jpg"
MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CHROME = next(
    filter(None, map(shutil.which, ("google-chrome", "chromium", MAC_CHROME))), None
)

pytestmark = pytest.mark.skipif(CHROME is None, reason="needs Chrome")

# Headless Chrome fires no animation frames under --dump-dom, so use timers.
CAPTURE_SCRIPT = """<script>
window.requestAnimationFrame = f => setTimeout(f, 20);
window.addEventListener('load', async () => {
  for (const view of ['front', 'back']) {
    document.getElementById('view-' + view).click();
    await new Promise(done => setTimeout(done, 200));
    const shot = document.createElement('pre');
    shot.className = 'shot';
    shot.textContent = document.querySelector('canvas').toDataURL('image/png');
    document.body.append(shot);
  }
});
</script></body>"""


def render(mesh, tmp_path):
    """Returns the front view, the back view and the thickness range shown."""
    stl_path = tmp_path / "model.stl"
    page = tmp_path / "page.html"
    mesh.save(str(stl_path))
    html = generate_viewer_html(str(stl_path))
    page.write_text(html.replace("</body>", CAPTURE_SCRIPT), encoding="utf-8")
    result = subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--no-sandbox",
            "--no-first-run",
            "--enable-unsafe-swiftshader",
            f"--user-data-dir={tmp_path / 'profile'}",
            "--window-size=600,600",
            "--virtual-time-budget=3000",
            "--dump-dom",
            page.as_uri(),
        ],
        capture_output=True,
        encoding="utf-8",
        timeout=120,
    )
    shots = re.findall(
        r'class="shot">data:image/png;base64,([^<]+)', result.stdout or ""
    )
    assert len(shots) == 2, result.stderr[-2000:]
    front, back = (
        cv2.imdecode(np.frombuffer(base64.b64decode(s), np.uint8), cv2.IMREAD_GRAYSCALE)
        for s in shots
    )
    thickness = re.search(r'id="stat-thick">([^<]*)', result.stdout).group(1)
    return front, back, thickness


def panel_pixels(view):
    """Crops a view to the panel, which is brighter than the page background."""
    rows, cols = np.where(view > view[0, 0] + 10)
    return view[rows.min() : rows.max() + 1, cols.min() : cols.max() + 1]


def similarity(view, photo):
    panel = cv2.resize(panel_pixels(view), (100, 150), interpolation=cv2.INTER_AREA)
    photo = cv2.resize(photo, (100, 150), interpolation=cv2.INTER_AREA)
    return np.corrcoef(panel.ravel(), photo.ravel())[0, 1]


@pytest.mark.parametrize("mirror", [False, True])
def test_flat_panel_shows_the_photo_from_both_sides(tmp_path, mirror):
    mesh = flat_lithophane(
        PHOTO, width_mm=100, height_mm=150, resolution=2, mirror=mirror
    )
    front, back, thickness = render(mesh, tmp_path)

    photo = cv2.imread(PHOTO, cv2.IMREAD_GRAYSCALE)
    # The photo reads correctly from the flat back, or from the relief if mirrored
    readable, reversed_side = (front, back) if mirror else (back, front)
    # A view in the wrong orientation scores about 0.2
    assert similarity(readable, photo) > 0.6
    assert similarity(reversed_side, np.fliplr(photo)) > 0.6
    for view in (front, back):
        assert np.percentile(panel_pixels(view), 95) > 120
    assert thickness == f"0.00 .. {np.ptp(mesh.z):.2f} mm"


def test_curved_panel_is_lit(tmp_path):
    mesh = curved_lithophane(PHOTO, height_mm=60, resolution=2)
    front, _, thickness = render(mesh, tmp_path)
    assert np.percentile(panel_pixels(front), 95) > 120
    assert thickness.startswith("0.00 .. ")
