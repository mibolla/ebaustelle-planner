# E-Baustellen-Planer – Prototyp Losinger Marazzi (Wankdorf City Neubau)

**Live:** https://mibolla.github.io/ebaustelle-planner/ · **Kurzanleitung:** [docs/Anleitung.html](docs/Anleitung.html)

Interaktives Planungstool für die Energieversorgung elektrifizierter Baustellen:
15-min-Lastprofil, Netzanschluss- und Speicherdimensionierung, PV, Off-Grid,
Baulogistik, Kosten, CO₂, Normenprüfung (ArG/LMV/BAFU) und Szenarienvergleich.

## Start

**Online (ohne Installation):** https://mibolla.github.io/ebaustelle-planner/ – der Python-Rechenkern
läuft über [Pyodide](https://pyodide.org) direkt im Browser (erster Start ca. 5–20 s). Szenarien
werden im Browser gespeichert, PDF-Export über den Druckdialog.

**Lokal (Flask):**
```
pip install -r requirements.txt
./start.sh            # oder: python3 app/backend/server.py
```
→ http://127.0.0.1:8050

**Statische Version bauen:** `python3 tools/build_static.py` → `site/` (wird bei jedem Push auf
`main` per GitHub Actions auf GitHub Pages veröffentlicht).

Deep-Links: `?preset=e_pv_bess&tab=kosten&group=energie&day=max`

## Struktur
| Pfad | Inhalt |
|---|---|
| `app/backend/params.py` | Parameterschema (Gruppen, Haupt/Standard, Quellen), Vorlagen |
| `app/backend/model.py` | Simulationskern: Logistik, Tagesplan, Energy Hub, Kosten, CO₂, Monte-Carlo, Sweeps |
| `app/backend/server.py` | Flask-API (`/api/run`, `/api/sweep`, `/api/scenarios`, `/api/meta`) |
| `app/backend/report.py` | Konfigurationsbericht (HTML/PDF) |
| `app/frontend/` | Weboberfläche (HTML/JS/CSS, Chart.js lokal) |
| `app/static/py-worker.js` | Pyodide-Worker für die Browser-Version |
| `tools/build_static.py` | Build der statischen GitHub-Pages-Version |
| `scenarios/` | gespeicherte Szenarien (JSON) |
| `docs/Anleitung.html` | Kurzanleitung (geführte Tour) |
| `docs/Methodik.html` | Methodik und Datenbasis |
| `docs/Produkt.html` | Produktbeschreibung |
| `docs/Marktrecherche.html` | Marktrecherche CH/DE/AT + Forschung |
| `presentations/` | Management- und Detailpräsentation (.pptx), Generator in `src/` |

Alle Daten sind synthetisch, aber repräsentativ; Annahmen sind im Tool unter
«Annahmen & Normen» und in `docs/Methodik.html` mit Quellen dokumentiert.

Projektunterlagen (Briefing, Pläne) sind bewusst nicht im Repository.

Hochschule Luzern (HSLU)
