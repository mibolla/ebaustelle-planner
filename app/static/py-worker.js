/* E-Baustellen-Planer – Python-Rechenkern im Browser (Pyodide, Web Worker).
   Lädt model.py, params.py und report.py und beantwortet die Anfragen des Frontends. */
importScripts("https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js");

const GLUE = `
import json, sys
sys.path.insert(0, "/home/pyodide/ebs")
import numpy as np
import model, report

def _default(o):
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    if isinstance(o, np.ndarray): return o.tolist()
    if isinstance(o, np.bool_): return bool(o)
    return str(o)

def _dump(x):
    return json.dumps(x, default=_default, ensure_ascii=False)

def api_meta(a):
    return _dump(model.meta())

def api_run(a):
    return _dump(model.run(a.get("params") or {}, robust=a.get("robust", True)))

def api_sweep(a):
    return _dump(model.sweep(a.get("params") or {}))

def api_report(a):
    res = model.run(a.get("params") or {}, robust=True)
    return report.build_html(res, name=a.get("name") or "Aktuelle Konfiguration",
                             project=(a.get("project") or None))
`;

async function boot() {
  postMessage({ type: "progress", text: "Python wird geladen …" });
  const py = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/" });
  postMessage({ type: "progress", text: "NumPy wird geladen …" });
  await py.loadPackage("numpy");
  postMessage({ type: "progress", text: "Rechenkern wird geladen …" });
  py.FS.mkdirTree("/home/pyodide/ebs");
  for (const f of ["params.py", "model.py", "report.py"]) {
    const src = await (await fetch("py/" + f)).text();
    py.FS.writeFile("/home/pyodide/ebs/" + f, src);
  }
  py.runPython(GLUE);
  postMessage({ type: "ready" });
  return py;
}
const ready = boot().catch(err => { postMessage({ type: "progress", text: "Fehler beim Start: " + (err && err.message || err) }); throw err; });

onmessage = async e => {
  const { id, fn, args } = e.data;
  try {
    const py = await ready;
    const f = py.globals.get("api_" + fn);
    const pa = py.toPy(args || {});
    const result = f(pa);
    pa.destroy(); f.destroy();
    postMessage({ id, result });
  } catch (err) {
    postMessage({ id, error: String(err && err.message || err) });
  }
};
