/* Web Worker: loads Pyodide, then runs tracer / test-runner / benchmark requests. */
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
let pyodide = null;

self.onmessage = async (e) => {
  const m = e.data;
  if (m.type === "init") {
    try {
      importScripts(PYODIDE + "pyodide.js");
      pyodide = await loadPyodide({ indexURL: PYODIDE });
      const [tracer, runner] = await Promise.all([
        fetch(m.base + "py/tracer.py").then((r) => r.text()),
        fetch(m.base + "py/runner.py").then((r) => r.text()),
      ]);
      pyodide.runPython(tracer);
      pyodide.runPython(runner);
      postMessage({ type: "ready" });
    } catch (err) {
      postMessage({ type: "initerror", error: String(err) });
    }
    return;
  }
  try {
    const g = pyodide.globals;
    let data;
    if (m.type === "trace") {
      data = g.get("run_trace")(m.source, m.stdin || "", m.maxSteps || 3000, m.userLines == null ? null : m.userLines);
    } else if (m.type === "tests") {
      data = g.get("run_tests")(m.source, m.func, m.tests, m.mode || "plain", m.compare || "exact", true);
    } else if (m.type === "bench") {
      data = g.get("bench")(m.source, m.sizes, m.budget || 4000);
    }
    postMessage({ type: "result", id: m.id, data: data });
  } catch (err) {
    postMessage({ type: "result", id: m.id, error: String(err) });
  }
};
