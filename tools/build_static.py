"""Baut die statische Version für GitHub Pages nach ./site.

Der Python-Rechenkern (model.py, params.py, report.py) läuft im Browser über Pyodide
(app/static/py-worker.js). Lokal bleibt die Flask-Version unverändert: ./start.sh
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
FE = ROOT / "app" / "frontend"
BE = ROOT / "app" / "backend"

LOADER = '''<div id="pyLoad" style="position:fixed;inset:0;z-index:200;display:grid;place-items:center;background:rgba(244,246,248,.92);font:14px Inter,system-ui,sans-serif;color:#0f1b2a">
  <div style="text-align:center;max-width:420px;padding:24px">
    <div style="width:34px;height:34px;margin:0 auto 14px;border:3px solid #e3e8ee;border-top-color:#0e7c66;border-radius:50%;animation:spin .8s linear infinite"></div>
    <b>E-Baustellen-Planer wird gestartet</b>
    <p id="pyLoadMsg" style="color:#5d6b7c;margin:6px 0 0">Python wird geladen …</p>
    <p style="color:#5d6b7c;font-size:12px;margin:10px 0 0">Der Rechenkern läuft vollständig in Ihrem Browser (Pyodide). Der erste Start dauert 10–20 Sekunden.</p>
  </div></div>
<script>window.EBS_STATIC = true;</script>
'''


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    for item in ["app.js", "style.css"]:
        shutil.copy(FE / item, SITE / item)
    shutil.copytree(FE / "vendor", SITE / "vendor")
    shutil.copytree(FE / "img", SITE / "img")
    shutil.copy(ROOT / "app" / "static" / "py-worker.js", SITE / "py-worker.js")
    (SITE / "py").mkdir()
    for f in ["params.py", "model.py", "report.py"]:
        shutil.copy(BE / f, SITE / "py" / f)
    (SITE / "docs").mkdir()
    for f in ["Anleitung.html", "Methodik.html", "Produkt.html", "Marktrecherche.html"]:
        shutil.copy(ROOT / "docs" / f, SITE / "docs" / f)
    shutil.copytree(ROOT / "docs" / "img", SITE / "docs" / "img",
                    ignore=shutil.ignore_patterns("tour"))

    html = (FE / "index.html").read_text(encoding="utf-8")
    html = html.replace('"/static/', '"').replace('"/docs/', '"docs/')
    html = html.replace('<script src="vendor/chart.umd.min.js"></script>', LOADER + '<script src="vendor/chart.umd.min.js"></script>')
    # Link «Start» im Footer: lokale Pfadangaben entfernen
    html = re.sub(r'href="/"', 'href="./"', html)
    (SITE / "index.html").write_text(html, encoding="utf-8")
    (SITE / ".nojekyll").write_text("")
    n = sum(1 for _ in SITE.rglob("*") if _.is_file())
    print(f"site/ gebaut: {n} Dateien")


if __name__ == "__main__":
    main()
