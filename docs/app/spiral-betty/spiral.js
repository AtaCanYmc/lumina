import { $, ask, download, loadImage, onEngineLost, say, sendFile, useSample } from "../engine.js";

const PHOTO_PATH = "/tmp/photo";
let photo = null; // { file, name, width, height }
let photoInWorker = false;
let picture = null; // The latest drawing, as PNG bytes
let drawing = false;
let outdated = false;
let downloadWanted = false; // Pressed while a newer drawing is on its way

onEngineLost(() => {
  photoInWorker = false;
});

async function openPhoto(file) {
  if (!file) return;
  $("stage").setAttribute("aria-busy", "true");
  say(photoInWorker ? "Opening the photo..." : "Loading the drawing engine. The first time takes a moment...");
  try {
    const opened = await loadImage("load_photo", PHOTO_PATH, file);
    photo = { ...opened, name: (file.name || "photo").replace(/\.[^.]*$/, "") };
    photoInWorker = true;
    $("fields").disabled = false;
    $("empty").hidden = true;
    $("change").hidden = false;
    $("crop").value = 50;
    draw();
  } catch (error) {
    $("stage").removeAttribute("aria-busy");
    say(error.message, true);
  }
}

// One drawing at a time, always followed by the latest settings.
async function draw() {
  $("lines-value").textContent = $("lines").value;
  if (!photo) return;
  const wide = photo.width > photo.height;
  $("crop-field").hidden = photo.width === photo.height;
  $("crop-label").textContent = wide ? "Move the photo sideways" : "Move the photo up or down";
  if (drawing) {
    outdated = true;
    return;
  }
  drawing = true;
  try {
    if (!photoInWorker) await sendFile("load_photo", PHOTO_PATH, photo.file);
    photoInWorker = true;
    const crop = $("crop").valueAsNumber / 100;
    const settings = {
      lines: $("lines").valueAsNumber,
      brightness: $("brightness").valueAsNumber,
      contrast: $("contrast").valueAsNumber,
      crop_x: wide ? crop : 0.5,
      crop_y: wide ? 0.5 : crop,
    };
    const path = "/tmp/spiral.png";
    picture = (await ask("draw_spiral", { args: [settings, path], output: path })).bytes;
    const image = $("preview");
    URL.revokeObjectURL(image.src);
    image.src = URL.createObjectURL(new Blob([picture], { type: "image/png" }));
    image.hidden = false;
    if (!outdated) say("");
  } catch (error) {
    picture = null;
    say(error.message, true);
  }
  drawing = false;
  $("stage").removeAttribute("aria-busy");
  if (outdated) {
    outdated = false;
    draw();
  } else if (downloadWanted) {
    save();
  }
}

function save() {
  downloadWanted = false;
  if (picture) download(picture, `${photo.name}_spiral.png`, "image/png");
}

function choosePhoto() {
  ask("start").catch(() => {}); // Load while the person picks a file
  $("photo").click();
}

$("choose").addEventListener("click", choosePhoto);
$("change").addEventListener("click", choosePhoto);
$("sample").addEventListener("click", async () => openPhoto(await useSample()));
$("photo").addEventListener("change", (event) => {
  openPhoto(event.target.files[0]);
  event.target.value = ""; // The same file can be chosen again
});
$("stage").addEventListener("dragover", (event) => {
  event.preventDefault();
  $("stage").classList.add("over");
});
$("stage").addEventListener("dragleave", () => $("stage").classList.remove("over"));
$("stage").addEventListener("drop", (event) => {
  event.preventDefault();
  $("stage").classList.remove("over");
  openPhoto(event.dataTransfer.files[0]);
});
$("settings").addEventListener("input", draw);
$("settings").addEventListener("submit", (event) => {
  event.preventDefault();
  if (drawing) downloadWanted = true;
  else save();
});
