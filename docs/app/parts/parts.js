import { $, ask, download, loadImage, say } from "../engine.js";

const FILE_NAMES = { base: "tealight_base.stl", clip: "nightlight_clip.stl", tile: "filament_test_tile.stl", "color-tile": "color_test_chart.3mf" };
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
    const extension = FILE_NAMES[part].split(".").at(-1);
    const path = `/tmp/part.${extension}`;
    busy(async () => {
      const { bytes } = await ask("save_part", { args: [part, sizes, path], output: path });
      download(bytes, FILE_NAMES[part], `model/${extension}`);
    });
  });
}

/** Lets the person pick a photo, measures it and links to the lithophane page with the result. */
function measureWith(button, picker, output, read) {
  $(button).addEventListener("click", () => {
    ask("start").catch(() => {}); // Load while the person picks a file
    $(picker).click();
  });
  $(picker).addEventListener("change", (event) => {
    const file = event.target.files[0];
    event.target.value = ""; // The same file can be chosen again
    if (!file) return;
    $(output).hidden = true;
    busy(async () => {
      const { text, query } = await read(file);
      const link = document.createElement("a");
      link.href = `../?${query}`;
      link.textContent = "Make a lithophane with it";
      $(output).replaceChildren(`${text} Write it down. `, link, ".");
      $(output).hidden = false;
    });
  });
}

measureWith("measure", "tile-photo", "measured", async (file) => {
  const { absorption_per_mm: absorption } = await loadImage("measure_filament", "/tmp/tile", file);
  return { text: `Your filament: ${absorption} per mm.`, query: `absorption=${absorption}` };
});
measureWith("measure-colors", "chart-photo", "measured-colors", async (file) => {
  const { color_absorption: colors } = await loadImage("measure_colors", "/tmp/chart", file);
  const [cyan, magenta, yellow] = colors;
  return { text: `Cyan ${cyan}, magenta ${magenta}, yellow ${yellow} per mm.`, query: `colors=${colors.join(",")}` };
});
