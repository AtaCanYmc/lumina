import { $, ask, download, engineRunning, loadImage, onEngineLost, say, sendFile, useSample } from "./engine.js";

const fields = $("fields");

let photo = null; // { file, name, width, height }
let outline = null; // { file, width, height }
let photoInWorker = false;
let outlineInWorker = false;

onEngineLost(() => {
  photoInWorker = false;
  outlineInWorker = false;
});

// Photos

async function openPhoto(file) {
  if (!file) return;
  clearResult();
  $("stage").setAttribute("aria-busy", "true");
  say(engineRunning() && photoInWorker ? "Opening the photo..." : "Loading the mesh engine. The first time takes a moment...");
  try {
    const opened = await loadImage("load_photo", "/tmp/photo", file);
    photo = { ...opened, name: (file.name || "lithophane").replace(/\.[^.]*$/, "") };
    photoInWorker = true;
    fields.disabled = false;
    $("empty").hidden = true;
    $("change").hidden = false;
    refresh();
  } catch (error) {
    $("stage").removeAttribute("aria-busy");
    say(error.message, true);
  }
}

/** Sends the files again if the worker had to be replaced. */
async function restoreFiles() {
  if (!photoInWorker) await sendFile("load_photo", "/tmp/photo", photo.file);
  photoInWorker = true;
  if (outline && !outlineInWorker) await sendFile("load_outline", "/tmp/outline", outline.file);
  outlineInWorker = Boolean(outline);
}

// Settings

const DEFAULT_SIZES = {
  rect: [100, ""], circle: [100, ""], heart: [100, ""], outline: [100, ""], curved: [120, ""], cylinder: [80, 100],
  color: [80, ""],
};
// White parts, black parts and frame width in mm. Color layers add their own thickness.
const THICKNESS = { normal: [0.5, 3, 1], color: [0.4, 2.4, 2] };
const OPTIONAL = ["absorption", "cyan", "magenta", "yellow"];
let inColor = false;
const WIDTH_LABELS = { circle: "Diameter (mm)", cylinder: "Inside diameter (mm)" };

function showShapeFields() {
  const shape = $("shape").value;
  for (const element of document.querySelectorAll("[data-for]")) {
    element.hidden = !element.dataset.for.split(" ").includes(shape);
  }
  $("width-label").textContent = WIDTH_LABELS[shape] ?? "Width (mm)";
}

/** Which side of the photo is cut off: "x", "y" or none. */
function cropAxis() {
  const shape = $("shape").value;
  // The photo fills the area inside the frame. A cylinder has no side frames.
  const frame = 2 * $("frame-width").valueAsNumber;
  let width = $("width").valueAsNumber;
  width = shape === "cylinder" ? width * Math.PI : width - frame;
  const height = $("height").valueAsNumber - frame;
  let target = width / height;
  if (shape === "circle" || shape === "heart") target = 1;
  if (shape === "outline" && outline && !height) target = outline.width / outline.height;
  if (!photo || !(target > 0)) return null;
  const ratio = photo.width / photo.height / target;
  if (Math.abs(ratio - 1) < 0.01) return null;
  return ratio > 1 ? "x" : "y";
}

function readSettings() {
  const number = (id) => ($(id).value === "" ? null : $(id).valueAsNumber);
  const axis = cropAxis();
  const crop = number("crop") / 100;
  return {
    shape: $("shape").value,
    width_mm: number("width"),
    height_mm: number("height"),
    angle: number("angle"),
    crop_x: axis === "x" ? crop : 0.5,
    crop_y: axis === "y" ? crop : 0.5,
    brightness: number("brightness"),
    contrast: number("contrast"),
    min_thickness: number("min-thick"),
    max_thickness: number("max-thick"),
    frame_thick_mm: number("frame-width"),
    frame_height_mm: number("frame-height"),
    loop_mm: number("loop"),
    resolution: number("resolution"),
    absorption_per_mm: number("absorption"),
    color_absorption: [number("cyan"), number("magenta"), number("yellow")],
    layer_mm: number("layer"),
    mirror: $("mirror").checked,
    outline_path: "/tmp/outline",
  };
}

/** Returns what to fix, or an empty string. */
function findProblem() {
  if ($("shape").value === "outline" && !outline) return "Choose a picture of the shape.";
  for (const input of fields.querySelectorAll('input[type="number"]')) {
    if (input.closest("[hidden]")) continue;
    const optional =
      OPTIONAL.includes(input.id) || (input.id === "height" && $("shape").value !== "cylinder");
    if (input.validity.badInput || !input.checkValidity() || (!optional && input.value === "")) {
      const label = input.labels[0].textContent;
      const step = input.id === "resolution" ? "a whole number" : "a number";
      if (input.validity.stepMismatch && input.id !== "resolution") continue;
      return `${label}: enter ${step} from ${input.min} to ${input.max}.`;
    }
  }
  return "";
}

// Preview. One request at a time, always followed by the latest settings.

let drawing = false;
let outdated = false;

async function refresh() {
  if (!photo) return;
  const axis = cropAxis();
  $("crop-field").hidden = !axis;
  $("crop-label").textContent = axis === "x" ? "Move the photo sideways" : "Move the photo up or down";
  const problem = findProblem();
  $("make").disabled = Boolean(problem);
  if (problem) {
    $("stage").removeAttribute("aria-busy");
    return say(problem, true);
  }
  if (drawing) {
    outdated = true;
    return;
  }
  drawing = true;
  try {
    await restoreFiles();
    const path = "/tmp/preview.png";
    const { bytes } = await ask("preview", { args: [readSettings(), path], output: path });
    const image = $("preview");
    URL.revokeObjectURL(image.src);
    image.src = URL.createObjectURL(new Blob([bytes], { type: "image/png" }));
    image.hidden = false;
    if (!outdated) say("");
  } catch (error) {
    say(`No preview: ${error.message}`, true); // The model has its own checks
  }
  drawing = false;
  $("stage").removeAttribute("aria-busy");
  if (outdated) {
    outdated = false;
    refresh();
  }
}

// Model

let building = false;

function clearResult() {
  $("result").hidden = true;
}

async function busy(message, work) {
  building = true;
  fields.disabled = true;
  for (const button of $("result").querySelectorAll("button")) button.disabled = true;
  $("change").disabled = true;
  say(message);
  try {
    await work();
    say("");
  } catch (error) {
    clearResult();
    say(error.message, true);
  }
  building = false;
  fields.disabled = false;
  for (const button of $("result").querySelectorAll("button")) button.disabled = false;
  $("change").disabled = false;
}

const megabytes = (bytes) => `${(bytes / 1e6).toFixed(bytes < 1e7 ? 1 : 0)} MB`;

$("settings").addEventListener("submit", (event) => {
  event.preventDefault();
  if (building || !photo || findProblem()) return;
  clearResult();
  busy("Making the model...", async () => {
    await restoreFiles();
    const { result } = await ask("build", { args: [readSettings()] });
    const size = `${result.size_mm.join(" × ")} mm, about ${Math.round(result.grams)} g of PLA. `;
    $("facts").textContent = result.filaments
      ? `${size}Filaments: ${result.filaments.join(", ")}.`
      : `${size}The STL is ${megabytes(result.stl_bytes)}. A 3MF is smaller and takes longer to prepare.`;
    for (const id of ["save-stl", "view", "next"]) $(id).hidden = Boolean(result.filaments);
    $("next-color").hidden = !result.filaments;
    $("result").hidden = false;
    $("result").focus({ preventScroll: true });
    $("result").scrollIntoView({ block: "nearest" });
  });
});

async function save(extension, type) {
  const path = `/tmp/model.${extension}`;
  const { bytes } = await ask("save", { args: [path], output: path });
  download(bytes, `${photo.name}.${extension}`, type);
}

$("save-stl").addEventListener("click", () => busy("Preparing the STL...", () => save("stl", "model/stl")));
$("save-3mf").addEventListener("click", () => busy("Preparing the 3MF...", () => save("3mf", "model/3mf")));
$("view").addEventListener("click", () => {
  const tab = window.open("", "_blank"); // Opened now, or the popup blocker stops it
  busy("Preparing the 3D view...", async () => {
    try {
      const path = "/tmp/viewer.html";
      const { bytes } = await ask("save_viewer", { args: [path], output: path });
      if (!tab) throw new Error("The browser blocked the new tab. Allow pop-ups for this page and try again.");
      tab.location = URL.createObjectURL(new Blob([bytes], { type: "text/html" }));
    } catch (error) {
      tab?.close();
      throw error;
    }
  });
});

// Events

function choosePhoto() {
  ask("start").catch(() => {}); // Load while the person picks a file
  $("photo").click();
}

$("choose").addEventListener("click", choosePhoto);
$("change").addEventListener("click", choosePhoto);
$("photo").addEventListener("change", (event) => {
  openPhoto(event.target.files[0]);
  event.target.value = ""; // The same file can be chosen again
});
$("sample").addEventListener("click", async () => openPhoto(await useSample()));

$("stage").addEventListener("dragover", (event) => {
  event.preventDefault();
  $("stage").classList.add("over");
});
$("stage").addEventListener("dragleave", () => $("stage").classList.remove("over"));
$("stage").addEventListener("drop", (event) => {
  event.preventDefault();
  $("stage").classList.remove("over");
  if (!building) openPhoto(event.dataTransfer.files[0]);
});

// "input" events reach these two before the form, which then draws the preview.
$("shape").addEventListener("input", () => {
  [$("width").value, $("height").value] = DEFAULT_SIZES[$("shape").value];
  $("crop").value = 50;
  if (inColor !== ($("shape").value === "color")) {
    inColor = !inColor;
    [$("min-thick").value, $("max-thick").value, $("frame-width").value] = THICKNESS[inColor ? "color" : "normal"];
  }
  showShapeFields();
});
$("outline").addEventListener("input", async (event) => {
  event.stopPropagation(); // Refreshed below, once the file is read
  clearResult();
  outline = null;
  const file = event.target.files[0];
  try {
    await restoreFiles();
    if (file) outline = await loadImage("load_outline", "/tmp/outline", file);
    outlineInWorker = Boolean(outline);
    refresh();
  } catch (error) {
    $("make").disabled = true;
    say(error.message, true);
  }
});
$("settings").addEventListener("input", () => {
  clearResult();
  refresh();
});

showShapeFields();

// The filament page links here with the numbers it measured.
const measured = new URLSearchParams(location.search);
const absorption = measured.get("absorption");
if (absorption) {
  $("absorption").value = absorption;
  $("absorption").closest("details").open = true;
}
const colors = measured.get("colors")?.split(",");
if (colors?.length === 3) {
  $("shape").value = "color";
  $("shape").dispatchEvent(new Event("input", { bubbles: true }));
  ["cyan", "magenta", "yellow"].forEach((id, index) => ($(id).value = colors[index]));
  $("cyan").closest("details").open = true;
}
