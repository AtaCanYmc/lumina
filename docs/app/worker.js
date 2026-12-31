// Runs Lumina's Python code away from the page, so the page stays responsive.
// website/build_app.py puts the files in engine/.
import { loadPyodide } from "./engine/pyodide.mjs";

const base = new URL("engine/", self.location.href).href;

async function start() {
  const [python, wheels, code] = await Promise.all([
    loadPyodide({ indexURL: base }),
    fetch(base + "wheels.json").then((response) => response.json()),
    fetch(new URL("bridge.py", self.location.href)).then((response) => response.text()),
  ]);
  await python.loadPackage([
    "numpy",
    "opencv-python",
    "typing-extensions",
    ...wheels.map((name) => base + name),
  ]);
  python.FS.writeFile("/tmp/bridge.py", code);
  python.runPython("import sys; sys.path.insert(0, '/tmp'); import bridge");
  return python;
}

let engine;

self.onmessage = async ({ data }) => {
  const { id, name, args = [], input, output } = data;
  try {
    engine ??= start();
    const python = await engine;
    if (name === "start") return self.postMessage({ id, result: {} });
    if (input) python.FS.writeFile(input.path, new Uint8Array(input.bytes));
    const bridge = python.pyimport("bridge");
    const answer = JSON.parse(bridge.call(name, JSON.stringify(args)));
    if (output && !answer.error) {
      answer.bytes = python.FS.readFile(output).buffer;
      python.FS.unlink(output);
    }
    self.postMessage({ id, ...answer }, answer.bytes ? [answer.bytes] : []);
  } catch (error) {
    console.error(error);
    self.postMessage({ id, error: String(error), crashed: true });
  }
};
