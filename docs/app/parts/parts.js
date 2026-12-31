import { $, ask, download, loadImage, say } from "../engine.js";

const FILE_NAMES = { base: "tealight_base.stl", clip: "nightlight_clip.stl", tile: "filament_test_tile.stl" };
const buttons = document.querySelectorAll(".part button");

async function busy(work) {
  for (const button of buttons) button.disabled = true;
  say("Working. The first time takes a moment, because the page loads its engine...");
  try {
    await work();
    say("");
  } catch (error) {
    say(error.message, true);
    $("status").scrollIntoView({ block: "center" });
  }
  for (const button of buttons) button.disabled = false;
}

for (const form of document.querySelectorAll(".part")) {
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const { part } = form.dataset;
    const sizes = {};
    for (const input of form.querySelectorAll('input[type="number"]')) sizes[input.name] = input.valueAsNumber;
    const path = "/tmp/part.stl";
    busy(async () => {
      const { bytes } = await ask("save_part", { args: [part, sizes, path], output: path });
      download(bytes, FILE_NAMES[part], "model/stl");
    });
  });
}

$("measure").addEventListener("click", () => {
  ask("start").catch(() => {}); // Load while the person picks a file
  $("tile-photo").click();
});
$("tile-photo").addEventListener("change", (event) => {
  const file = event.target.files[0];
  event.target.value = ""; // The same file can be chosen again
  if (!file) return;
  $("measured").hidden = true;
  busy(async () => {
    const { absorption_per_mm: absorption } = await loadImage("measure_filament", "/tmp/tile", file);
    const link = document.createElement("a");
    link.href = `../?absorption=${absorption}`;
    link.textContent = "Make a lithophane with it";
    $("measured").replaceChildren(`Your filament: ${absorption} per mm. Write it down. `, link, ".");
    $("measured").hidden = false;
  });
});
