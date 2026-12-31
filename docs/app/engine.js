// Shared by the pages of the browser app.

export const $ = (id) => document.getElementById(id);

export function say(message, isError = false) {
  $("status").textContent = message;
  $("status").classList.toggle("error", isError);
}

// Worker requests

let worker = null;
let lastId = 0;
const waiting = new Map();
let lostEngine = () => {};

export const engineRunning = () => worker !== null;

/** Calls back when the worker is gone, and the files that were sent to it. */
export function onEngineLost(callback) {
  lostEngine = callback;
}

function dropWorker() {
  worker?.terminate();
  worker = null;
  lostEngine();
  for (const { reject } of waiting.values()) {
    reject(new Error("Something went wrong in the mesh engine. Check your connection and try again."));
  }
  waiting.clear();
}

export function ask(name, request = {}) {
  if (!worker) {
    worker = new Worker(new URL("worker.js", import.meta.url), { type: "module" });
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

export async function sendFile(name, path, file) {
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

export async function loadImage(name, path, file) {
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

export async function useSample() {
  const response = await fetch(new URL("../assets/example_input_1200.jpg", import.meta.url));
  return new File([await response.blob()], "sample.jpg");
}

export function download(bytes, name, type) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([bytes], { type }));
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
}
