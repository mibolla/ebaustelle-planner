"""Erzeugt docs/Anleitung.html: eigenständige Kurzanleitung (Bilder eingebettet)."""
import base64
import io
from pathlib import Path

from PIL import Image

D = Path(__file__).parent
IMG = D / "img" / "tour"


def img(name, w=1100):
    im = Image.open(IMG / f"{name}.png").convert("RGB")
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=78, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


APP = "https://mibolla.github.io/ebaustelle-planner/"
hslu = "data:image/png;base64," + base64.b64encode((D.parent / "app/frontend/img/hslu.png").read_bytes()).decode()

STEPS = [
    ("t1_start", "Projekt anlegen",
     "Oben links stehen Projekt, Szenario und Bauphase. Mit Klick auf die Zeile (✎) lassen sich Namen ändern und die Bauphase wählen. "
     "Heute berechnet: <b>Tiefbau – Aushub</b>. Standard ist voll-elektrisch; über die Vorlagen lädt man fertige Varianten, z.B. die Diesel-Referenz."),
    ("t2_flotte", "Flotte zusammenstellen",
     "Bagger und LKW werden einzeln aus einem Katalog gewählt – elektrisch oder Diesel, auch gemischt. "
     "Mit ⚙ passt man Batterie, Ladeleistung, Verbrauch oder Kostensatz pro Fahrzeug an. Die LKW-Zahl kann automatisch optimal oder fix gesetzt werden."),
    ("t3_route", "Route und Logistik prüfen",
     "Distanz zur Deponie, Geschwindigkeit, Kipp- und Rangierzeiten ergeben den Umlauf pro LKW. "
     "Daraus folgt, wie stark die Bagger ausgelastet sind – und damit ihr Energiebedarf."),
    ("t4_energie", "Energie gestalten",
     "Netzanschluss, EMS (Lastmanagement), mobile PV, Batteriespeicher und Aggregat lassen sich ein- und ausschalten. "
     "Der Lastgang in 15-Minuten-Schritten zeigt, wann geladen wird und wie hoch die Netzspitze ist."),
    ("t5_kosten", "Kosten sehen und anpassen",
     "Das Kostenblatt zeigt alle Eingaben nach Thema: Strom, Treibstoff, Bagger mit Maschinist und Antransport, LKW mit LSVA, Anlagen. "
     "Jede Summe ist mit dem Thema verknüpft. Vergleich immer gegen den Diesel-Zwilling: gleiche Baustelle und Flotte, alles Diesel."),
    ("t6_szen", "Varianten vergleichen",
     "Der Tab «Szenarien» vergleicht beim Öffnen automatisch die aktuelle Konfiguration, alle Vorlagen und gespeicherte Szenarien: "
     "Kosten, CO₂, Netzanschluss und Netzspitze. Alle Prozentwerte beziehen sich auf dieselbe Diesel-Referenz."),
    ("t7_konfig", "Ganze Baustelle auf einen Blick",
     "Die Konfiguration zeigt die Baustelle als Systembild. Ein Klick auf ein Element öffnet links die passenden Parameter; "
     "was links gewählt ist, wird rechts orange markiert. Als HTML oder PDF exportierbar."),
]

EVID = [
    ("125 A statt 630 A", "Netzanschluss für 2 E-Bagger mit EMS (Lastmanagement). Ungesteuert entstünde eine Spitze von 312 kW, gesteuert sind es 38 kW."),
    ("233 kWh", "Energiebedarf pro E-Bagger und Arbeitstag. Die LKW-Kette begrenzt die Auslastung auf 48 % – der Bagger wartet oft."),
    ("−98 % CO₂", "Voll-elektrisch mit E-Bagger und E-Sattelkippern: 1.5 t statt 63.5 t CO₂e – bei nur +4 % Kosten (CHF 505k statt 485k)."),
    ("332 CHF/t", "CO₂-Vermeidungskosten voll-elektrisch. Nur E-Bagger: 2'789 CHF/t – der Hebel liegt beim Abtransport."),
    ("CHF 41k", "LSVA für 8 Diesel-Sattelkipper über 6 Wochen. E-LKW sind bis 2030 befreit."),
    ("100 %", "der 20 Wetter- und Lastszenarien ohne Stillstand oder Überlast – die Auslegung wird auf Robustheit geprüft."),
]


steps_html = "".join(f'''
<section class="step">
  <div class="st-txt"><div class="nr">{i + 1}</div><h3>{t}</h3><p>{txt}</p></div>
  <figure><img src="{img(n)}" alt="{t}" loading="lazy"></figure>
</section>''' for i, (n, t, txt) in enumerate(STEPS))
evid_html = "".join(f'<div class="ev"><div class="ev-n">{a}</div><p>{b}</p></div>' for a, b in EVID)

HTML = f'''<!doctype html>
<html lang="de-CH"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>E-Baustellen-Planer – Kurzanleitung</title>
<style>
:root{{--bg:#f4f6f8;--s:#fff;--s2:#f8fafb;--line:#e3e8ee;--t:#0f1b2a;--m:#5d6b7c;--a:#0e7c66;--as:#e3f4ef;--o:#c2410c;color-scheme:light}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#0d1218;--s:#151c24;--s2:#1a232d;--line:#26313d;--t:#e6edf3;--m:#93a1b0;--a:#2bb894;--as:#123a31;--o:#fb923c;color-scheme:dark}}
  .logo-hslu{{filter:invert(1)}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--t);font:15px/1.6 Inter,system-ui,-apple-system,"Segoe UI",Arial,sans-serif}}
.wrap{{max-width:1040px;margin:0 auto;padding:0 20px}}
header{{background:var(--s);border-bottom:1px solid var(--line)}}
header .wrap{{display:flex;justify-content:space-between;align-items:center;padding-top:14px;padding-bottom:14px;gap:12px}}
.brand{{display:flex;align-items:center;gap:12px;font-weight:700;font-size:17px;color:inherit;text-decoration:none}}.brand:hover .brand-t{{color:var(--a)}}
.brand-t{{display:flex;flex-direction:column;line-height:1.2}}.brand-t small{{font-weight:500;font-size:12.5px;color:var(--m)}}
.mark{{width:36px;height:36px;border-radius:10px;background:var(--a);display:grid;place-items:center;flex:none}}
.mark svg{{width:20px;height:20px;fill:#fff}}
.org-logo{{display:flex;align-items:center;padding-left:14px;border-left:1px solid var(--line);height:28px}}.org-logo img{{height:22px;width:auto;display:block}}
a{{color:var(--a)}}
.hero{{padding:44px 0 26px}}.hero h1{{font-size:34px;line-height:1.15;margin:0 0 10px;letter-spacing:-.02em}}
.hero p{{font-size:17px;color:var(--m);max-width:720px;margin:0}}
.pills{{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}}.pill{{background:var(--as);color:var(--a);border-radius:999px;padding:4px 12px;font-size:13px;font-weight:600}}
h2{{font-size:22px;margin:40px 0 6px;letter-spacing:-.01em}}.sub{{color:var(--m);margin:0 0 16px}}
.evid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}
.ev{{background:var(--s);border:1px solid var(--line);border-radius:14px;padding:16px}}.ev-n{{font-size:26px;font-weight:700;color:var(--a);letter-spacing:-.02em}}
.ev:nth-child(4) .ev-n{{color:var(--o)}}.ev p{{margin:4px 0 0;font-size:13.5px;color:var(--m)}}
.step{{display:grid;grid-template-columns:300px 1fr;gap:22px;align-items:start;background:var(--s);border:1px solid var(--line);border-radius:16px;padding:18px;margin-bottom:14px}}
.nr{{width:32px;height:32px;border-radius:50%;background:var(--a);color:#fff;font-weight:700;display:grid;place-items:center}}
.step h3{{margin:10px 0 6px;font-size:18px}}.step p{{margin:0;font-size:14.5px;color:var(--m)}}
.step figure{{margin:0}}.step img{{width:100%;border-radius:10px;border:1px solid var(--line);display:block}}
.start{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}.box{{background:var(--s);border:1px solid var(--line);border-radius:14px;padding:16px}}
code{{background:var(--s2);border:1px solid var(--line);border-radius:6px;padding:1px 6px;font-size:13px}}
.note{{font-size:13px;color:var(--m);margin-top:14px}}
footer{{margin-top:40px;padding:22px 16px 30px;border-top:1px solid var(--line);text-align:center;color:var(--m);font-size:12.5px}}
footer p{{margin:4px 0}}.org-small{{display:inline-block;margin-bottom:8px}}.org-small img{{height:18px;width:auto;display:block}}.footer-src{{font-size:11.5px}}
@media(max-width:820px){{.evid,.start{{grid-template-columns:1fr}}.step{{grid-template-columns:1fr}}.hero h1{{font-size:27px}}}}
@media print{{.step{{break-inside:avoid}}}}
</style></head><body>
<header><div class="wrap">
  <a class="brand" href="{APP}" title="E-Baustellen-Planer öffnen"><span class="mark"><svg viewBox="0 0 24 24"><path d="M13.5 2 4 14h6.5L9 22l11-13h-7z"/></svg></span><span class="brand-t">E-Baustellen-Planer<small>Kurzanleitung</small></span></a>
  <a class="org-logo" href="https://www.hslu.ch" target="_blank" rel="noopener" title="Hochschule Luzern"><img class="logo-hslu" src="{hslu}" alt="HSLU Hochschule Luzern" width="144" height="22"></a>
</div></header>
<main class="wrap">
<section class="hero">
  <h1>Die elektrische Baustelle planen,<br>bevor der erste Bagger kommt.</h1>
  <p>Der E-Baustellen-Planer berechnet für eine Aushubbaustelle den Strombedarf in 15-Minuten-Schritten und empfiehlt Netzanschluss, Speicher und Ladeinfrastruktur. Er vergleicht Kosten und CO₂ jeder Variante mit Diesel – am Beispiel «Bsp. Wankdorf», einem Aushub in Bern.</p>
  <div class="pills"><span class="pill">Netzanschluss</span><span class="pill">Flotte E/Diesel</span><span class="pill">Speicher &amp; PV</span><span class="pill">Kosten inkl. LSVA</span><span class="pill">CO₂ &amp; Vermeidungskosten</span><span class="pill">Robustheit</span></div>
</section>

<h2>Was das Tool zeigt – Bsp. Wankdorf</h2>
<p class="sub">18'000 m³ Aushub in 6 Wochen, 2 Bagger, Abtransport 15 km. Alle Zahlen direkt aus dem Tool.</p>
<div class="evid">{evid_html}</div>

<h2>In sieben Schritten zum Energiekonzept</h2>
<p class="sub">Links konfigurieren, rechts Ergebnisse lesen. Alles wird sofort neu berechnet.</p>
{steps_html}

<h2>Loslegen</h2>
<div class="start">
  <div class="box"><b>Starten</b><p style="margin:6px 0 0;font-size:14px;color:var(--m)">Online ohne Installation: <a href="https://mibolla.github.io/ebaustelle-planner/">mibolla.github.io/ebaustelle-planner</a> (erster Start ca. 5–20 s). Lokal: im Projektordner <code>./start.sh</code>, dann <code>http://127.0.0.1:8050</code>.</p></div>
  <div class="box"><b>Tipps</b><p style="margin:6px 0 0;font-size:14px;color:var(--m)">Mit einer Vorlage beginnen, dann nur die Hauptparameter (grün markiert) ändern. «Speichern» legt Varianten ab, «Export» liefert den Bericht als PDF.</p></div>
</div>
</main>
<footer>
  <a class="org-small" href="https://www.hslu.ch" target="_blank" rel="noopener" title="Hochschule Luzern"><img class="logo-hslu" src="{hslu}" alt="HSLU Hochschule Luzern" width="118" height="18"></a>
  <p><b>E-Baustellen-Planer</b> · Energie, Flotte, Kosten und CO₂ für elektrische Baustellen · Hochschule Luzern</p>
  <p class="footer-src">Daten: synthetisch und repräsentativ · Quellen: HSLU-Praxisbericht 2026, BFE, BAZG, ewb, Herstellerangaben ·
    <a href="{APP}">Tool öffnen</a> · <a href="{APP}docs/Methodik.html">Methodik und Quellen</a> · <a href="{APP}docs/Marktrecherche.html">Marktrecherche</a> · Prototyp, Stand 30.11.2026</p>
</footer>
</body></html>'''

(D / "Anleitung.html").write_text(HTML, encoding="utf-8")
print("Anleitung.html", round(len(HTML) / 1e6, 2), "MB")
