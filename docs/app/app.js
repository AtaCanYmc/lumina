const $ = (id) => document.getElementById(id);
const fields = $("fields");
const statusLine = $("status");

let photo = null; // { file, name, width, height }
let outline = null; // { file, width, height }
let photoInWorker = false;
let outlineInWorker = false;

function say(message, isError = false) {
  statusLine.textContent = message;
  statusLine.classList.toggle("error", isError);
}

// Worker requests

let worker = null;
let lastId = 0;
const waiting = new Map();

function dropWorker() {
  worker?.terminate();
  worker = null;
  photoInWorker = false;
  outlineInWorker = false;
  for (const { reject } of waiting.values()) {
    reject(new Error("Something went wrong in the mesh engine. Check your connection and try again."));
  }
  waiting.clear();
}

function ask(name, request = {}) {
  if (!worker) {
    worker = new Worker("worker.js", { type: "module" });
    worker.onerror = dropWorker;
    worker.onmessage = ({ data }) => {
      if (data.crashed) return dropWorker();
      const { resolve, reject } = waiting.get(data.id);
      waiting.delete(data.id);
      if (data.error) reject(new Error(data.error));
      else resolve(data);
    };
  }
  return new Promise((resolve, reject) => {
    const id = ++lastId;
    waiting.set(id, { resolve, reject });
    worker.postMessage({ id, name, ...request });
  });
}

async function sendFile(name, path, file) {
  const input = { path, bytes: await file.arrayBuffer() };
  return (await ask(name, { args: [path], input })).result;
}

// Photos

/** Lets the browser decode formats that Lumina cannot, such as HEIC in Safari. */
async function convert(file) {
  const bitmap = await createImageBitmap(file);
  const canvas = document.createElement("canvas");
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  canvas.getContext("2d").drawImage(bitmap, 0, 0);
  const png = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
  if (!png) throw new Error("too large");
  return png;
}

async function loadImage(name, path, file) {
  try {
    return { file, ...(await sendFile(name, path, file)) };
  } catch (error) {
    if (!worker) throw error;
    let png;
    try {
      png = await convert(file);
    } catch {
      throw new Error(
        "This browser cannot open that file. Save it as JPG or PNG, or use the desktop app, which also opens HEIC."
      );
    }
    return { file: png, ...(await sendFile(name, path, png)) };
  }
}

async function openPhoto(file) {
  if (!file) return;
  clearResult();
  $("stage").setAttribute("aria-busy", "true");
  say(worker && photoInWorker ? "Opening the photo..." : "Loading the mesh engine. The first time takes a moment...");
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
};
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
    mirror: $("mirror").checked,
    outline_path: "/tmp/outline",
  };
}

/** Returns what to fix, or an empty string. */
function findProblem() {
  if ($("shape").value === "outline" && !outline) return "Choose a picture of the shape.";
  for (const input of fields.querySelectorAll('input[type="number"]')) {
    if (input.closest("[hidden]")) continue;
    const optional = input.id === "height" && $("shape").value !== "cylinder";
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
    $("facts").textContent =
      `${result.size_mm.join(" × ")} mm, about ${Math.round(result.grams)} g of PLA. ` +
      `The STL is ${megabytes(result.stl_bytes)}. A 3MF is smaller and takes longer to prepare.`;
    $("result").hidden = false;
    $("result").focus({ preventScroll: true });
    $("result").scrollIntoView({ block: "nearest" });
  });
});

async function save(extension, type) {
  const path = `/tmp/model.${extension}`;
  const { bytes } = await ask("save", { args: [path], output: path });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([bytes], { type }));
  link.download = `${photo.name}.${extension}`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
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
$("sample").addEventListener("click", async () => {
  const response = await fetch("../assets/example_input_1200.jpg");
  openPhoto(new File([await response.blob()], "sample.jpg"));
});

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
