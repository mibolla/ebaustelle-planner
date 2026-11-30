"""
E-Baustellen-Planer — Flask-Server.

Start:  python app/backend/server.py   →  http://127.0.0.1:8050
"""
import json
import os
import re
import sys
import time
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory, abort

sys.path.insert(0, str(Path(__file__).parent))
import model  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "app" / "frontend"
DOCS = ROOT / "docs"
SCEN = ROOT / "scenarios"
SCEN.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=None)


def _json(obj):
    return app.response_class(json.dumps(obj, default=_default, ensure_ascii=False), mimetype="application/json")


def _default(o):
    try:
        import numpy as np
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, np.bool_):
            return bool(o)
    except ImportError:
        pass
    return str(o)


@app.get("/")
def index():
    return send_from_directory(FRONTEND, "index.html")


@app.get("/static/<path:fn>")
def static_files(fn):
    return send_from_directory(FRONTEND, fn)


@app.get("/docs/<path:fn>")
def docs(fn):
    return send_from_directory(DOCS, fn)


@app.get("/api/meta")
def meta():
    return _json(model.meta())


@app.post("/api/run")
def run():
    body = request.get_json(force=True, silent=True) or {}
    t = time.time()
    res = model.run(body.get("params") or {}, robust=body.get("robust", True))
    res["rechenzeit_s"] = round(time.time() - t, 2)
    return _json(res)


@app.post("/api/sweep")
def sweep():
    body = request.get_json(force=True, silent=True) or {}
    return _json(model.sweep(body.get("params") or {}))


@app.post("/api/report")
def report():
    import report as rep
    body = request.get_json(force=True, silent=True) or {}
    fmt = body.get("format", "html")
    name = body.get("name") or "Aktuelle Konfiguration"
    res = model.run(body.get("params") or {}, robust=True)
    project = (body.get("project") or "").strip()[:80] or None
    html_text = rep.build_html(res, name=name, pdf=(fmt == "pdf"), project=project)
    if fmt == "pdf":
        try:
            data = rep.build_pdf(html_text)
        except Exception as e:  # Chrome fehlt oder Fehler beim Rendern
            return _json(dict(error=str(e))), 501
        return app.response_class(data, mimetype="application/pdf",
                                  headers={"Content-Disposition": 'attachment; filename="Konfigurationsbericht.pdf"'})
    return app.response_class(html_text, mimetype="text/html; charset=utf-8")


def _slug(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip())[:60]
    return s or "szenario"


@app.get("/api/scenarios")
def list_scenarios():
    out = []
    for f in sorted(SCEN.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            out.append(dict(id=f.stem, name=d.get("name", f.stem), saved=d.get("saved"), params=d.get("params", {}),
                            summary=d.get("summary")))
        except (OSError, json.JSONDecodeError):
            continue
    return _json(out)


@app.post("/api/scenarios")
def save_scenario():
    d = request.get_json(force=True, silent=True) or {}
    name = d.get("name") or "Szenario"
    sid = _slug(name)
    d["saved"] = time.strftime("%Y-%m-%d %H:%M")
    (SCEN / f"{sid}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1, default=_default), encoding="utf-8")
    return _json(dict(id=sid))


@app.delete("/api/scenarios/<sid>")
def delete_scenario(sid):
    f = SCEN / f"{_slug(sid)}.json"
    if not f.exists():
        abort(404)
    f.unlink()
    return _json(dict(ok=True))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8050))
    print(f"E-Baustellen-Planer läuft auf http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False)
