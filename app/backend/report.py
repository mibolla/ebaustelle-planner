"""
Konfigurationsbericht: visuelle Übersicht der gesamten Konfiguration als
eigenständige HTML-Datei (inline CSS/SVG, keine externen Abhängigkeiten)
und als PDF (headless Chrome/Chromium).
"""
from __future__ import annotations

import datetime as dt
import html
import math
import os
import shutil
import subprocess
import tempfile

from params import GROUPS, PARAMS, SUBGROUPS, BAGGER_PRESETS

E = html.escape

COL = dict(accent="#0e7c66", accent_soft="#e3f4ef", text="#0f1b2a", muted="#5d6b7c", line="#e3e8ee",
           s2="#f4f6f8", blue="#3b82f6", violet="#8b5cf6", amber="#f59e0b", green="#10b981", red="#ef4444",
           slate="#475569", grey="#94a3b8", cyan="#67e8f9", orange="#f97316")

ICONS = {
    "site": '<path d="M3 20h18M5 20V9l7-5 7 5v11M9 20v-6h6v6"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "excavator": '<path d="M3 18h11M4 18v-3h8l1-4h3M16 11l4-6 1 1-3 7M6 21a2 2 0 1 0 0-4h6a2 2 0 1 0 0 4z"/>',
    "truck": '<path d="M2 7h11v9H2zM13 10h4l4 4v2h-8M6 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM17 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z"/>',
    "bolt": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "chf": '<rect x="3" y="6" width="18" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M7 9v6M17 9v6"/>',
    "leaf": '<path d="M5 19c8 0 14-6 14-14C11 5 5 11 5 19zM5 19l7-7"/>',
}


# ------------------------------------------------------------------ Format
def f(v, d=0):
    try:
        s = f"{float(v):,.{d}f}"
    except (TypeError, ValueError):
        return E(str(v))
    return s.replace(",", "'")


def hhmm(h):
    return f"{int(h):02d}:{int(round((h % 1) * 60)):02d}"


def icon(name, size=20, color="currentColor"):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS.get(name, "")}</svg>')


def show_value(p, v):
    if p["type"] == "bool":
        return "Ja" if v else "Nein"
    if p["type"] == "select":
        o = next((o for o in p["options"] if str(o["value"]) == str(v)), None)
        return E(str(o["label"] if o else v))
    if p["type"] == "table":
        return ", ".join(f"{k} A: {f(x)}" for k, x in v.items())
    if p["type"] == "custom":
        return f"{len(v or [])} Position(en)"
    if p["type"] in ("fleet_bagger", "fleet_lkw"):
        from params import BAGGER_KATALOG, LKW_KATALOG
        kat = BAGGER_KATALOG if p["type"] == "fleet_bagger" else LKW_KATALOG
        return "<br>".join(f'{int(r.get("anzahl", 0))} × {E(kat.get(r.get("typ"), {}).get("label", r.get("typ")))}'
                           + (" (angepasst)" if any(k not in ("typ", "anzahl") for k in r) else "") for r in (v or []))
    d = 2 if (p.get("step") or 1) < 1 else 0
    return f"{f(v, d)} {E(p['unit'])}".strip()


# ------------------------------------------------------------------ SVG-Bausteine
def svg_hbar_segments(segs, w=520, h=34, total=None, label_min=0.08, unit="", dec=0):
    """Horizontaler Balken aus Segmenten [(label, wert, farbe)] mit Hover-Tooltips."""
    ssum = sum(s[1] for s in segs) or 1
    total = total or ssum
    x = 0.0
    out = [f'<svg viewBox="0 0 {w} {h + 30}" width="100%" role="img">']
    for lab, val, col in segs:
        ww = w * val / total
        if ww <= 0:
            continue
        tip = f"<b>{E(lab)}</b><br>{f(val, dec)} {unit} · {f(val / ssum * 100)} %"
        out.append(f'<rect class="hv" x="{x:.1f}" y="0" width="{ww:.1f}" height="{h}" fill="{col}" data-tip="{E(tip)}"/>')
        if val / total >= label_min:
            out.append(f'<text x="{x + ww / 2:.1f}" y="{h / 2 + 4}" text-anchor="middle" font-size="12.5" fill="#fff" font-weight="600" pointer-events="none">{f(val, dec)}</text>')
        x += ww
    lx = 0
    for lab, val, col in segs:
        if val <= 0:
            continue
        out.append(f'<rect x="{lx}" y="{h + 11}" width="11" height="11" rx="2" fill="{col}"/>'
                   f'<text x="{lx + 15}" y="{h + 21}" font-size="12" fill="{COL["text"]}">{E(lab)}</text>')
        lx += 24 + 6.6 * len(lab)
    out.append("</svg>")
    return "".join(out)


def svg_compare(segs, ref_total, unit, dec=0, ref_label="Diesel-Referenz", ref_segs=None):
    """Zwei Balken auf gemeinsamer Skala: Szenario (gestapelt) und Referenz."""
    W, LBL, BH = 560, 132, 30
    tot = sum(v for _, v, _ in segs)
    mx = max(tot, ref_total, 1e-9) * 1.12
    sc = (W - LBL - 92) / max(tot, ref_total, 1e-9)
    out = [f'<svg viewBox="0 0 {W} 150" width="100%" role="img">']

    def row(y, label, parts, total):
        o = [f'<text x="0" y="{y + BH / 2 + 5}" font-size="13.4" fill="{COL["text"]}">{label}</text>']
        x = LBL
        for lab, val, col in parts:
            ww = val * sc
            if ww <= 0:
                continue
            tip = f"<b>{E(label)} · {E(lab)}</b><br>{f(val, dec)} {unit} · {f(val / (total or 1) * 100)} %"
            o.append(f'<rect class="hv" x="{x:.1f}" y="{y}" width="{ww:.1f}" height="{BH}" fill="{col}" data-tip="{E(tip)}"/>')
            if ww > 34:
                o.append(f'<text x="{x + ww / 2:.1f}" y="{y + BH / 2 + 5}" font-size="13" fill="#fff" font-weight="600" text-anchor="middle" pointer-events="none">{f(val, dec)}</text>')
            x += ww
        o.append(f'<text x="{x + 6:.1f}" y="{y + BH / 2 + 5}" font-size="13.4" font-weight="700" fill="{COL["text"]}">{f(total, dec)} {unit}</text>')
        return o
    out += row(4, "Szenario", segs, tot)
    out += row(44, ref_label, ref_segs or [("gesamt", ref_total, "#cbd5e1")], ref_total)
    lx, ly = 0, 96
    seen = set()
    for lab, val, col in list(segs) + [(f"{a} (Ref.)", v, c) for a, v, c in (ref_segs or [])]:
        if val <= 0 or lab in seen:
            continue
        seen.add(lab)
        wlab = 24 + 7.1 * len(lab)
        if lx + wlab > W:
            lx, ly = 0, ly + 20
        out.append(f'<rect x="{lx}" y="{ly}" width="11" height="11" rx="2" fill="{col}"/><text x="{lx + 15}" y="{ly + 10}" font-size="12.9" fill="{COL["text"]}">{E(lab)}</text>')
        lx += wlab
    out.append("</svg>")
    return "".join(out)


def svg_day_timeline(p, plan):
    """24-h-Band: Arbeit, Pausen, Ladefenster."""
    w, h = 560, 30
    xs = lambda hr: 20 + (w - 40) * hr / 24
    out = [f'<svg viewBox="0 0 {w} {h + 50}" width="100%" role="img">',
           f'<rect x="{xs(0)}" y="6" width="{xs(24) - xs(0)}" height="{h}" rx="5" fill="{COL["accent_soft"]}"/>']
    work = plan["work"]
    pause = plan["pause"]
    for i in range(96):
        hr = i / 4
        if work[i]:
            col = COL["blue"]
        elif pause[i] and p["arbeitsbeginn"] <= hr < p["arbeitsende"]:
            col = COL["amber"]
        elif p["arbeitsbeginn"] <= hr < p["arbeitsende"]:
            col = COL["grey"]
        else:
            continue
        lab = {COL["blue"]: "Bagger arbeitet", COL["amber"]: "Pause – Laden möglich", COL["grey"]: "Rüsten / Wartung"}[col]
        out.append(f'<rect class="hv" x="{xs(hr):.1f}" y="6" width="{(w - 40) / 96 + 0.3:.1f}" height="{h}" fill="{col}" '
                   f'data-tip="{E(f"<b>{hhmm(hr)}–{hhmm(hr + 0.25)}</b><br>{lab}")}"/>')
    for hr in range(0, 25, 3):
        out.append(f'<text x="{xs(hr):.1f}" y="{h + 23}" font-size="13.4" text-anchor="middle" fill="{COL["text"]}">{hr:02d}</text>')
    leg = [("Bagger arbeitet", COL["blue"]), ("Pause (Laden)", COL["amber"]), ("Rüsten", COL["grey"]), ("Nachtladen", COL["accent_soft"])]
    lx = 20
    for lab, col in leg:
        out.append(f'<rect x="{lx}" y="{h + 33}" width="11" height="11" rx="2" fill="{col}" stroke="{COL["line"]}"/>'
                   f'<text x="{lx + 15}" y="{h + 43}" font-size="12.9" fill="{COL["text"]}">{lab}</text>')
        lx += 26 + 7.1 * len(lab)
    out.append("</svg>")
    return "".join(out)


def svg_profile(res, day):
    """Lastgang eines Tages: gestapelte Verbraucher + Linien Netz/PV + Grenzen."""
    sr = res["sim"]["series"]
    sl = slice(day * 96, day * 96 + 96)
    g = sr["grund"][sl]; b = sr["bagger_laden"][sl]; l = sr["lkw_laden"][sl]; sc = sr["bess_laden"][sl]
    netz = sr["netz"][sl]; pv = sr["pv"][sl]; sd = sr["bess_entladen"][sl]; ag = sr["aggregat"][sl]
    tot = [g[i] + b[i] + l[i] + sc[i] for i in range(96)]
    G, T = res["sim"]["G"], res["sim"]["T"]
    off = res["params"]["netzmodus"] == "offgrid"
    ymax = max(max(tot), max(netz), max(pv), max(sd), max(ag), 1) * 1.2
    show_g = (not off) and G <= ymax * 1.6
    if show_g:
        ymax = max(ymax, G * 1.08)
    # runde Achsschritte
    raw = ymax / 5
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    ymax = step * math.ceil(ymax / step)
    nt = int(round(ymax / step))
    W, H, L, B, TOP = 640, 254, 52, 32, 28
    xs = lambda i: L + (W - L - 10) * i / 95
    ys = lambda v: TOP + (H - B - TOP) * (1 - v / ymax)
    out = [f'<svg viewBox="0 0 {W} {H + 56}" width="100%" role="img" aria-label="Lastgang">']
    for k in range(nt + 1):
        v = step * k
        out.append(f'<line x1="{L}" x2="{W - 10}" y1="{ys(v):.1f}" y2="{ys(v):.1f}" stroke="{COL["line"]}"/>'
                   f'<text x="{L - 7}" y="{ys(v) + 4.5:.1f}" font-size="15.4" text-anchor="end" fill="{COL["text"]}">{f(v)}</text>')
    for hr in range(0, 25, 3):
        i = min(95, hr * 4)
        out.append(f'<text x="{xs(i):.1f}" y="{H - 9}" font-size="15.4" text-anchor="middle" fill="{COL["text"]}">{hr:02d}</text>')
    base = [0.0] * 96
    for vals, col, lab in [(g, COL["grey"], "Grundlast"), (b, COL["blue"], "Bagger laden"), (l, COL["violet"], "E-LKW laden"), (sc, COL["cyan"], "Speicher laden")]:
        if max(vals) < 0.01:
            continue
        top = [base[i] + vals[i] for i in range(96)]
        pts = " ".join(f"{xs(i):.1f},{ys(top[i]):.1f}" for i in range(96)) + " " + \
              " ".join(f"{xs(i):.1f},{ys(base[i]):.1f}" for i in range(95, -1, -1))
        out.append(f'<polygon points="{pts}" fill="{col}" fill-opacity=".8"><title>{lab}</title></polygon>')
        base = top

    def line(vals, col, wdt=2, dash=""):
        if max(vals) < 0.01:
            return ""
        pts = " ".join(f"{xs(i):.1f},{ys(vals[i]):.1f}" for i in range(96))
        return f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{wdt}" {dash}/>'
    out.append(line(netz, COL["text"], 2.2))
    out.append(line(pv, COL["amber"], 1.8))
    out.append(line(sd, COL["green"], 1.8))
    out.append(line(ag, COL["red"], 1.8))
    if show_g:
        out.append(f'<line x1="{L}" x2="{W - 10}" y1="{ys(G):.1f}" y2="{ys(G):.1f}" stroke="{COL["red"]}" stroke-dasharray="6 4"/>'
                   f'<text x="{W - 12}" y="{ys(G) - 4:.1f}" font-size="14.8" font-weight="600" text-anchor="end" fill="{COL["red"]}">Anschluss {f(G)} kW</text>')
    if not off and T < G - 0.5:
        out.append(f'<line x1="{L}" x2="{W - 10}" y1="{ys(T):.1f}" y2="{ys(T):.1f}" stroke="{COL["orange"]}" stroke-dasharray="3 3"/>'
                   f'<text x="{L + 4}" y="{ys(T) - 4:.1f}" font-size="14.8" font-weight="600" fill="{COL["orange"]}">Steuerziel {f(T)} kW</text>')
    # unsichtbare Hover-Spalten mit allen Werten des Zeitschritts
    cw = (W - L - 10) / 95
    for i in range(96):
        vals = [("Netzbezug", netz[i]), ("Grundlast", g[i]), ("Bagger laden", b[i]), ("E-LKW laden", l[i]),
                ("Speicher laden", sc[i]), ("Speicher entladen", sd[i]), ("PV", pv[i]), ("Aggregat", ag[i])]
        tip = f"<b>{hhmm(i / 4)}</b><br>" + "<br>".join(f"{n}: {f(v, 1)} kW" for n, v in vals if v > 0.05 or n == "Netzbezug")
        out.append(f'<rect class="col" x="{xs(i) - cw / 2:.1f}" y="{TOP}" width="{cw:.1f}" height="{H - B - TOP}" data-tip="{E(tip)}"/>')
    leg = [("Grundlast", COL["grey"]), ("Bagger laden", COL["blue"]), ("E-LKW laden", COL["violet"]), ("Speicher laden", COL["cyan"]),
           ("Netzbezug", COL["text"]), ("PV", COL["amber"]), ("Speicher entl.", COL["green"]), ("Aggregat", COL["red"])]
    for j, (lab, col) in enumerate(leg):
        lx = 4 + (j % 4) * 159
        ly = H + 8 + (j // 4) * 22
        out.append(f'<rect x="{lx}" y="{ly}" width="13" height="13" rx="2" fill="{col}"/>'
                   f'<text x="{lx + 18}" y="{ly + 12}" font-size="14.8" fill="{COL["text"]}">{lab}</text>')
    out.append(f'<text x="{L - 7}" y="{TOP - 12}" font-size="14" text-anchor="end" fill="{COL["muted"]}">kW</text>'
               f'<text x="{L - 7}" y="{H - 9}" font-size="14" text-anchor="end" fill="{COL["muted"]}">Uhr</text></svg>')
    return "".join(out)


def svg_project_days(res):
    dd = res["sim"]["daily"]
    n = len(dd)
    W, H, L, B = 640, 200, 56, 40
    ymax = max(max(x["netz_kwh"] + x["pv_genutzt_kwh"] + x["aggregat_kwh"] for x in dd), 1) * 1.12
    bw = (W - L - 10) / n
    ys = lambda v: 8 + (H - B - 8) * (1 - v / ymax)
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img">']
    for k in range(4):
        v = ymax * k / 3
        out.append(f'<line x1="{L}" x2="{W - 10}" y1="{ys(v):.1f}" y2="{ys(v):.1f}" stroke="{COL["line"]}"/>'
                   f'<text x="{L - 6}" y="{ys(v) + 5:.1f}" font-size="15" text-anchor="end" fill="{COL["text"]}">{f(v)}</text>')
    wsym = {"sonnig": "☀", "bewoelkt": "☁", "regen": "☂"}
    for i, x in enumerate(dd):
        x0 = L + i * bw + bw * 0.12
        base = 0
        for key, col in [("netz_kwh", COL["slate"]), ("pv_genutzt_kwh", COL["amber"]), ("aggregat_kwh", COL["red"])]:
            v = x[key]
            if v > 0:
                out.append(f'<rect x="{x0:.1f}" y="{ys(base + v):.1f}" width="{bw * 0.76:.1f}" height="{ys(base) - ys(base + v):.1f}" fill="{col}">'
                           f'<title>Tag {i + 1}: {key.split("_")[0]} {f(v)} kWh</title></rect>')
                base += v
        wt = {"sonnig": "Sonnig", "bewoelkt": "Bewölkt", "regen": "Regen"}[x["wetter"]]
        wd_ = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"][x["wochentag"]]
        tip = (f'<b>Tag {i + 1} ({wd_}) · {wt}</b>{"" if x["arbeitstag"] else " · arbeitsfrei"}<br>Netz {f(x["netz_kwh"])} kWh · Spitze {f(x["netz_peak"])} kW'
               f'<br>PV genutzt {f(x["pv_genutzt_kwh"])} kWh<br>Aggregat {f(x["aggregat_kwh"])} kWh<br>Bagger-Energie {f(x["bagger_kwh"])} kWh')
        out.append(f'<rect class="col" x="{L + i * bw:.1f}" y="8" width="{bw:.1f}" height="{H - B - 8}" data-tip="{E(tip)}"/>')
        out.append(f'<text x="{x0 + bw * 0.38:.1f}" y="{H - B + 16}" font-size="12" text-anchor="middle" '
                   f'fill="{COL["muted"] if x["arbeitstag"] else "#cbd5e1"}">{wsym[x["wetter"]]}</text>')
    out.append(f'<text x="0" y="{H - 2}" font-size="13" fill="{COL["muted"]}">kWh pro Tag · Netz (grau), PV (gelb), Aggregat (rot) · Symbole: Wetter, hell = arbeitsfrei</text></svg>')
    return "".join(out)


def svg_system(res):
    """Systembild der Baustelle als Energy Hub."""
    p = res["params"]; log = res["logistik"]; k = res["kpi"]
    off = p["netzmodus"] == "offgrid"
    el = p["bagger_antrieb"] == "elektrisch"
    W, H = 960, 312
    o = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Systembild der Baustelle">',
         '<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         f'<path d="M0 0L10 5L0 10z" fill="{COL["slate"]}"/></marker></defs>']
    # Baugrube
    tip_grube = (f'<b>Baugrube</b><br>{f(p["volumen_m3"])} m³ fest · {f(log["masse_t"])} t<br>{nb_txt(p)}<br>'
                 f'Auslastung Bagger {f(log["bagger_auslastung"] * 100)} %<br>Energie Bagger total {f(k["bagger_kwh"])} kWh')
    o.append(f'<rect class="hv" data-goto="baustelle.grube" data-tip="{E(tip_grube)}" x="20" y="10" width="380" height="148" rx="14" fill="#f6efe6" stroke="#d6c3a5"/>'
             f'<text x="36" y="34" font-size="15" font-weight="700" fill="{COL["text"]}">Baugrube</text>'
             f'<text x="36" y="70" font-size="12" fill="{COL["muted"]}">{f(p["laenge_m"])} × {f(p["breite_m"])} × {f(p["tiefe_m"], 1)} m · {f(p["volumen_m3"])} m³ · {p["zufahrten"]} Zufahrt(en) · {p["lkw_warteplaetze"]} Ladeplätze</text>')
    nb = int(p["bagger_anzahl"])
    units = log["bagger"]
    for i, x in enumerate(units[:4]):
        ue = x["antrieb"] == "elektrisch"
        col = COL["blue"] if ue else COL["slate"]
        cx = 70 + i * 86
        tip = (f'<b>{E(x["label"])}</b><br>' + (f'Elektrisch · {f(x["batterie_kwh"])} kWh · Laden {f(x["ladeleistung_kw"])} kW'
               if ue else f'Diesel · {f(x["diesel_lh"], 1)} l/h') + f'<br>{f(x["m3h"])} m³/h · {f(x["miete_tag"])} CHF/Tag')
        short = x["label"].replace(" (Diesel)", "").split(" G8")[0]
        short = short if len(short) <= 13 else short[:12] + "…"
        o.append(f'<g transform="translate({cx - 22},80)"><rect class="hv" data-goto="bagger.flotte" data-tip="{E(tip)}" width="64" height="52" rx="11" fill="#fff" stroke="{col}" stroke-width="1.6" {"" if ue else 'stroke-dasharray="0"'}/>'
                 f'<g pointer-events="none" transform="translate(18,4) scale(1.2)" stroke="{col}" fill="none" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS["excavator"]}</g>'
                 f'<text x="32" y="46" font-size="10" font-weight="700" text-anchor="middle" fill="{col}">{"E" if ue else "Diesel"}</text>'
                 f'<text x="32" y="66" font-size="9.5" text-anchor="middle" fill="{COL["muted"]}">{E(short)}</text></g>')
    if nb > 4:
        o.append(f'<text x="{70 + 4 * 86 - 10}" y="112" font-size="13" fill="{COL["muted"]}">+{nb - 4}</text>')
    ne = sum(1 for x in units if x["antrieb"] == "elektrisch")
    mix = f"{nb} × Bagger · elektrisch" if ne == nb else (f"{nb} × Bagger · Diesel" if ne == 0 else f"{nb} × Bagger · {ne} E + {nb - ne} Diesel")
    o.append(f'<text x="36" y="53" font-size="12.5" fill="{COL["text"]}">{mix} · Auslastung {f(log["bagger_auslastung"] * 100)} %</text>')
    # Transport: Box mit einer Kachel pro LKW-Typ
    ty = 180
    o.append(f'<line x1="210" y1="160" x2="210" y2="{ty - 3}" stroke="{COL["slate"]}" stroke-width="2" marker-end="url(#ar)"/>'
             f'<rect class="hv" data-goto="lkw.flotte" data-tip="{E(tip_lkw(p, log))}" x="20" y="{ty}" width="380" height="122" rx="12" fill="#fff" stroke="{COL["line"]}"/>'
             f'<text x="36" y="{ty + 22}" font-size="13" font-weight="700" fill="{COL["text"]}">{log["lkw"]} LKW{" (" + str(log["lkw_e"]) + " E)" if log["lkw_e"] else ""} → Deponie {f(p["distanz_km"])} km</text>'
             f'<text x="36" y="{ty + 39}" font-size="12" fill="{COL["muted"]}">{f(log["fahrten"])} Fahrten · Umlauf {f(log["umlauf_min"])} min · {log["arbeitstage_eff"]} Arbeitstage</text>')
    tt = [t for t in log["typen"] if t["n"] > 0][:4]
    for i, t in enumerate(tt):
        te = t["antrieb"] == "elektrisch"
        col = COL["violet"] if te else COL["slate"]
        tx = 36 + i * 88
        tip = (f'<b>{t["n"]} × {E(t["label"])}</b><br>{f(t["last_t"], 1)} t pro Fahrt · Umlauf {f(t["umlauf_min"])} min<br>'
               + (f'{f(t["batterie_kwh"])} kWh · {f(t["verbrauch_kwh_km"], 2)} kWh/km · {f(t["e_tag"])} kWh/Tag' if te else f'{f(t["diesel_l100"])} l/100 km')
               + f'<br>{f(t["fahrten"])} Fahrten · {f(t["km"])} km · {f(t["chf_h"])} CHF/h')
        short = t["label"].replace("Mercedes ", "").replace(" Electric", " E")
        short = short if len(short) <= 14 else short[:13] + "…"
        o.append(f'<g transform="translate({tx},{ty + 48})"><rect class="hv" data-goto="lkw.flotte" data-tip="{E(tip)}" width="78" height="52" rx="10" fill="#fff" stroke="{col}" stroke-width="1.6"/>'
                 f'<g pointer-events="none" transform="translate(10,5) scale(1.1)" stroke="{col}" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONS["truck"]}</g>'
                 f'<text x="66" y="21" font-size="15" font-weight="700" text-anchor="end" fill="{COL["text"]}">{t["n"]}×</text>'
                 f'<text x="39" y="44" font-size="10" font-weight="700" text-anchor="middle" fill="{col}">{"E-LKW" if te else "Diesel"}</text>'
                 f'<text x="39" y="66" font-size="9.5" text-anchor="middle" fill="{COL["muted"]}">{E(short)}</text></g>')
    # ---------------- Energieseite: Quellen | Sammelschiene | Hub | Ladestationen | Verbraucher
    Y = 84                                   # Hauptachse (Mitte Hub, Lader, Einspeisung)
    hx, hy, hw, hh = 600, 39, 150, 90        # Baustromverteiler
    cx_, cw_ = 432, 136                       # Ladestationen
    sx, sw, sh = 790, 160, 58                 # Quellen
    bus = 772                                 # Sammelschiene
    ems = p["lademanagement"]

    def box(x, y, w, h, title, sub, on, col, tip, sub2="", goto=""):
        st = f'stroke="{col}"' if on else 'stroke="#cbd5e1" stroke-dasharray="5 4"'
        fill = "#fff" if on else COL["s2"]
        t = (f'<rect class="hv" data-goto="{goto}" data-tip="{E(tip)}" x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" {st} stroke-width="1.6"/>'
             f'<text x="{x + 12}" y="{y + 22}" font-size="12.5" font-weight="700" fill="{COL["text"] if on else COL["grey"]}">{title}</text>'
             f'<text x="{x + 12}" y="{y + 39}" font-size="11" fill="{COL["muted"] if on else COL["grey"]}">{sub}</text>')
        if sub2:
            t += f'<text x="{x + 12}" y="{y + 53}" font-size="10.5" fill="{COL["muted"] if on else COL["grey"]}">{sub2}</text>'
        return t

    def wire(d, col, on=True, arrow=True, w=2):
        dash = "" if on else 'stroke-dasharray="4 4"'
        return (f'<path d="{d}" fill="none" stroke="{col if on else "#cbd5e1"}" stroke-width="{w if on else 1.3}" {dash} '
                f'{"marker-end=" + chr(34) + "url(#ar)" + chr(34) if arrow else ""}/>')

    # Quellen rechts, gleichmässig gestapelt
    srcs = [
        ("Netzanschluss", "Off-Grid – kein Netz" if off else f'{p["anschluss_a"]} A · empf. {k["empf_anschluss_a"]} A',
         "" if off else f'Spitze {f(k["netz_peak"])} kW', not off, COL["text"],
         "<b>Netzanschluss</b><br>" + ("Off-Grid – kein Netz" if off else
            f'Gewählt {p["anschluss_a"]} A ≈ {f(k["anschluss_kw"])} kW<br>Empfohlen {k["empf_anschluss_a"]} A ≈ {f(k["empf_anschluss_kw"])} kW<br>Netzbezugsspitze {f(k["netz_peak"])} kW')),
        ("Mobile PV", f'{f(p["pv_kwp"])} kWp' if p["pv_kwp"] > 0 else "aus",
         f'{f(k["pv_genutzt"] / 1000, 1)} MWh genutzt' if p["pv_kwp"] > 0 else "", p["pv_kwp"] > 0, COL["amber"],
         f'<b>Mobile PV</b><br>{f(p["pv_kwp"])} kWp<br>Ertrag {f(k["pv_kwh"])} kWh · genutzt {f(k["pv_genutzt"])} kWh' if p["pv_kwp"] > 0 else "<b>Mobile PV</b><br>nicht eingesetzt"),
        ("Batteriespeicher", f'{f(p["bess_kwh"])} kWh / {f(p["bess_kw"])} kW' if p["bess_kwh"] > 0 else "aus",
         "Peak Shaving" if (p["bess_kwh"] > 0 and not off) else ("Hauptspeicher" if p["bess_kwh"] > 0 else ""), p["bess_kwh"] > 0, COL["green"],
         f'<b>Batteriespeicher</b><br>{f(p["bess_kwh"])} kWh / {f(p["bess_kw"])} kW · C-Rate {f(p["bess_kw"] / p["bess_kwh"], 2)}<br>Wirkungsgrad {f(p["bess_eta"] * 100)} %' if p["bess_kwh"] > 0 else "<b>Batteriespeicher</b><br>nicht eingesetzt"),
        ("Stromaggregat", f'{f(p["genset_kva"])} kVA · {p["genset_kraftstoff"].upper()}' if p["genset_kva"] > 0 else "aus",
         f'{f(k["aggregat_l"])} l Treibstoff' if p["genset_kva"] > 0 else "", p["genset_kva"] > 0, COL["red"],
         f'<b>Stromaggregat</b><br>{f(p["genset_kva"])} kVA · {p["genset_kraftstoff"].upper()}<br>{f(k["aggregat_kwh"])} kWh · {f(k["aggregat_l"])} l' if p["genset_kva"] > 0 else "<b>Stromaggregat</b><br>nicht eingesetzt"),
    ]
    gap = (H - 20 - 4 * sh) / 3
    centers = []
    gotos = ["energie.netz", "energie.pv", "energie.bess", "energie.gen"]
    for n, (t, s1, s2, on, col, tip) in enumerate(srcs):
        y = 10 + n * (sh + gap)
        cy = y + sh / 2
        centers.append(cy)
        o.append(box(sx, y, sw, sh, t, s1, on, col, tip, s2, gotos[n]))
        o.append(wire(f"M{sx} {cy:.1f} H{bus}", col, on, arrow=False))
    # Sammelschiene und Einspeisung in den Hub
    o.append(f'<line x1="{bus}" y1="{centers[0]:.1f}" x2="{bus}" y2="{centers[-1]:.1f}" stroke="{COL["slate"]}" stroke-width="2.4" stroke-linecap="round"/>')
    for cy in centers:
        o.append(f'<circle cx="{bus}" cy="{cy:.1f}" r="3" fill="{COL["slate"]}"/>')
    o.append(wire(f"M{bus} {Y} H{hx + hw + 2}", COL["slate"]))

    # Baustromverteiler
    tip_hub = (f'<b>Baustromverteiler / Energy Hub</b><br>EMS {"aktiv" if ems else "aus"} · Steuerziel {f(k["ziel_kw"])} kW'
               f'<br>Netzbezug total {f(k["netz_kwh"])} kWh<br>Grundlast {f(p["grundlast_tag_kw"])} / {f(p["grundlast_nacht_kw"])} kW')
    o.append(f'<rect class="hv" data-goto="energie.ems" data-tip="{E(tip_hub)}" x="{hx}" y="{hy}" width="{hw}" height="{hh}" rx="16" fill="{COL["accent"]}"/>'
             f'<text x="{hx + hw / 2}" y="{hy + 28}" font-size="13.5" font-weight="700" fill="#fff" text-anchor="middle">Baustromverteiler</text>'
             f'<text x="{hx + hw / 2}" y="{hy + 46}" font-size="10.5" fill="#d1fae5" text-anchor="middle">Grundlast {f(p["grundlast_tag_kw"])} / {f(p["grundlast_nacht_kw"])} kW</text>'
             f'<rect x="{hx + hw / 2 - 45}" y="{hy + 58}" width="90" height="20" rx="10" fill="{"#fff" if ems else "#0b5c4c"}"/>'
             f'<text x="{hx + hw / 2}" y="{hy + 72}" font-size="10.5" font-weight="700" fill="{COL["accent"] if ems else "#9fd8c8"}" text-anchor="middle">EMS {"aktiv" if ems else "aus"}</text>')

    # Ladestationen Bagger (eigenes Element zwischen Hub und Baugrube)
    lad_tip = (f'<b>Ladestationen Bagger</b><br>{p.get("bagger_anzahl_e", nb)} Ladepunkt(e) × {f(p["bagger_ladeleistung_kw"])} kW<br>'
               f'{"Lastmanagement steuert die Ladeleistung" if ems else "ungesteuertes Laden"}<br>'
               f'{"Zwischenladen in der Mittagspause" if p["laden_mittag"] else "nur Nachtladen"}<br>Ladeenergie total {f(k["bagger_laden"])} kWh'
               ) if el else "<b>Ladestationen</b><br>keine – Diesel-Bagger"
    o.append(box(cx_, Y - 30, cw_, 60, "Ladestationen", f'{p.get("bagger_anzahl_e", nb)} × {f(p["bagger_ladeleistung_kw"])} kW' if el else "keine (Diesel)",
                 el, COL["blue"], lad_tip, ("EMS-gesteuert" if ems else "ungesteuert") if el else "", goto="bagger.batterie"))
    o.append(wire(f"M{hx} {Y} H{cx_ + cw_ + 2}", COL["blue"], el))
    o.append(wire(f"M{cx_} {Y} H{402}", COL["blue"], el))

    # E-LKW-Ladepunkte (nur wenn E-LKW vorhanden)
    if True:  # E-LKW-Block immer zeigen (ausgegraut, wenn keine E-LKW oder Laden im Depot)
        ly = ty + 61
        has_e = log["lkw_e"] > 0
        site = has_e and p["elkw_ladeort"] == "baustelle"
        if not has_e:
            tip, sub1, sub2 = "<b>E-LKW-Laden</b><br>keine E-LKW im Einsatz (Anteil E-LKW 0 %)", "aus", "keine E-LKW"
        elif site:
            tip = f'<b>E-LKW-Ladepunkte</b><br>{p["elkw_ladepunkte"]} × {f(p["elkw_ladeleistung_kw"])} kW auf der Baustelle<br>Ladeenergie total {f(k["lkw_laden"])} kWh'
            sub1, sub2 = f'{p["elkw_ladepunkte"]} × {f(p["elkw_ladeleistung_kw"])} kW', "Zwischenladen"
        else:
            tip = f'<b>E-LKW</b><br>Laden im Depot (nicht auf der Baustelle)<br>{f(log["e_bedarf_elkw_tag"])} kWh pro LKW und Tag'
            sub1, sub2 = "im Depot", "nicht auf Baustelle"
        o.append(box(cx_, ly - 30, cw_, 60, "E-LKW-Laden", sub1, site, COL["violet"], tip, sub2, "lkw.elkw"))
        o.append(wire(f"M{hx + hw / 2} {hy + hh} V{ly} H{cx_ + cw_ + 2}", COL["violet"], site))
        o.append(wire(f"M{cx_} {ly} H{402}", COL["violet"], site))
    o.append("</svg>")
    return "".join(o).replace("<text ", '<text pointer-events="none" ')


def nb_txt(p):
    el = p["bagger_antrieb"] == "elektrisch"
    return E(p.get("bagger_label") or f'{p["bagger_anzahl"]} × Bagger')


def tip_lkw(p, log):
    return (f'<b>Abtransport</b><br>{log["lkw"]} LKW ({log["lkw_e"]} elektrisch) · {"manuell" if log["lkw_manuell"] else "automatisch"}'
            f'<br>{f(log["fahrten"])} Fahrten · Umlauf {f(log["umlauf_min"])} min<br>Engpass: {E(log["engpass"])} · LKW-Auslastung {f(log["lkw_auslastung"] * 100)} %')


# ------------------------------------------------------------------ Tabellen
def param_tables(group, params):
    subs = SUBGROUPS.get(group, [])
    rows = []
    for sg in subs or [{"id": None, "title": ""}]:
        ps = [p for p in PARAMS if p["group"] == group and not p.get("hidden") and (sg["id"] is None or p.get("sub") == sg["id"])]
        if not ps:
            continue
        rows.append(f'<tr class="sub"><td colspan="4">{E(sg.get("title") or sg.get("label", ""))}</td></tr>')
        for p in ps:
            v = params.get(p["key"], p["default"])
            ch = v != p["default"]
            rows.append(f'<tr class="{"ch" if ch else ""}"><td>{"● " if ch else ""}{E(p["label"])}'
                        f'{" <span class=tag>Haupt</span>" if p["primary"] else ""}</td>'
                        f'<td class="r"><b>{show_value(p, v)}</b></td><td class="r muted">{show_value(p, p["default"])}</td>'
                        f'<td class="muted small">{E(p.get("source") or p.get("help") or "")}</td></tr>')
    return ('<table class="t"><tr><th>Parameter</th><th class="r">Wert</th><th class="r">Standard</th><th>Quelle / Hinweis</th></tr>'
            + "".join(rows) + "</table>")


def kv(rows):
    return '<table class="t kv">' + "".join(f'<tr><td>{a}</td><td class="r"><b>{b}</b></td></tr>' for a, b in rows) + "</table>"


def stat(v, label):
    return f'<div class="st"><div class="sv">{v}</div><div class="sl">{label}</div></div>'


def topic(gid, title, subtitle, stats, visual, more_html, pdf):
    g = next(x for x in GROUPS if x["id"] == gid)
    return f'''<section class="topic" id="t-{gid}">
  <div class="th" data-goto="{gid}" data-tip="Im Editor bearbeiten"><span class="ic">{icon(g["icon"], 22, "#fff")}</span><div><h3>{E(title)}</h3><p>{E(subtitle)}</p></div></div>
  <div class="stats">{"".join(stats)}</div>
  <div class="vis">{visual}</div>
  <details class="more" {"open" if pdf else ""}><summary><span>Mehr zum Thema</span></summary><div class="more-body">{more_html}</div></details>
</section>'''


# ------------------------------------------------------------------ Bericht
def build_html(res: dict, name: str = "Aktuelle Konfiguration", pdf: bool = False, project: str | None = None) -> str:
    project = project or "Wankdorf City Neubau, Losinger Marazzi"
    p = res["params"]; k = res["kpi"]; log = res["logistik"]; eco = res["eco"]; plan = res["plan"]
    off = p["netzmodus"] == "offgrid"
    el = p["bagger_antrieb"] == "elektrisch"
    date = dt.date.today().strftime("%d.%m.%Y")
    ok = k["feasible"]
    n_norm = sum(1 for c in res["compliance"] if not c["ok"])

    # KPIs
    dk = eco["total"] - eco["ref"]["kosten"]
    kpis = [
        ("Versorgung" if off else "Empfohlener Anschluss", "Off-Grid" if off else f'{k["empf_anschluss_a"]} A',
         f'Aggregat {f(k["aggregat_l"])} l' if off else f'≈ {f(k["empf_anschluss_kw"])} kW · gewählt {p["anschluss_a"]} A'),
        ("Netzbezugsspitze", f'{f(k["netz_peak"])} kW', f'Steuerziel {f(k["ziel_kw"])} kW'),
        ("Ladeenergie / Arbeitstag", f'{f((k["bagger_laden"] + k["lkw_laden"]) / max(k["arbeitstage"], 1))} kWh', f'{k["arbeitstage"]} Arbeitstage'),
        ("LKW-Flotte", f'{log["lkw"]} LKW', f'{"manuell" if log["lkw_manuell"] else "automatisch"} · optimal {log["lkw_benoetigt"]}'),
        ("Gesamtkosten", f'CHF {f(eco["total"] / 1000)}k', f'{f(eco["chf_m3"], 1)} CHF/m³ · {"+" if dk >= 0 else "−"}{f(abs(dk) / 1000)}k vs. Diesel'),
        ("CO₂", f'{f(eco["co2_total"], 1)} t', f'−{f(eco["co2_reduktion"] * 100)} % vs. Diesel ({f(eco["ref"]["co2"], 1)} t)'),
        ("CO₂-Vermeidungskosten", "–" if eco["vermeidung_chf_t"] is None else f'{f(eco["vermeidung_chf_t"])} CHF/t',
         "keine Einsparung" if eco["vermeidung_chf_t"] is None else f'Mehrkosten ÷ {f(eco["co2_vermieden_t"], 1)} t vermieden'),
        ("Robustheit", f'{f(res["mc"]["anteil_ok"] * 100)} %' if res.get("mc") else "–", "Monte-Carlo-Läufe ohne Ausfall"),
        ("Status", "machbar" if ok else "nicht machbar", "ohne Stillstand/Überlast" if ok else "Hinweise beachten"),
    ]
    kpi_html = "".join(f'<div class="kpi {"bad" if (lab == "Status" and not ok) else ""}"><div class="kl">{lab}</div><div class="kv2">{v}</div><div class="ks">{s}</div></div>'
                       for lab, v, s in kpis)

    # --- Themen ---
    topics = []
    # Baustelle
    geo = p["laenge_m"] * p["breite_m"] * p["tiefe_m"]
    sc = 240 / max(p["laenge_m"], p["breite_m"])
    vis = (f'<svg viewBox="0 0 520 170" width="100%"><rect x="20" y="20" width="{p["laenge_m"] * sc:.0f}" height="{p["breite_m"] * sc:.0f}" rx="6" fill="#f6efe6" stroke="#d6c3a5" stroke-width="1.5"/>'
           f'<text x="{20 + p["laenge_m"] * sc / 2:.0f}" y="14" font-size="12.5" text-anchor="middle" fill="{COL["text"]}">{f(p["laenge_m"])} m</text>'
           f'<text x="{26 + p["laenge_m"] * sc:.0f}" y="{20 + p["breite_m"] * sc / 2:.0f}" font-size="12.5" fill="{COL["text"]}">{f(p["breite_m"])} m</text>'
           f'<text x="{20 + p["laenge_m"] * sc / 2:.0f}" y="{24 + p["breite_m"] * sc / 2:.0f}" font-size="13" text-anchor="middle" fill="{COL["text"]}">Tiefe {f(p["tiefe_m"], 1)} m</text>'
           + "".join(f'<rect x="{300 + i * 28}" y="40" width="22" height="34" rx="4" fill="{COL["violet"] if False else COL["slate"]}" opacity=".8"/>' for i in range(min(p["lkw_warteplaetze"], 6)))
           + f'<text x="300" y="92" font-size="12.5" fill="{COL["text"]}">{p["lkw_warteplaetze"]} Lade-/Warteplätze</text>'
           f'<text x="300" y="112" font-size="12.5" fill="{COL["text"]}">{p["zufahrten"]} Zufahrt(en) · max. {f(p["durchsatz_pro_zufahrt"])} LKW/h</text>'
           f'<text x="300" y="132" font-size="12.5" fill="{COL["text"]}">Installationsfläche {f(p["installationsflaeche_m2"])} m²</text></svg>')
    more = (kv([("Volumen aus Geometrie", f"{f(geo)} m³"), ("Masse", f'{f(log["masse_t"])} t'),
                ("Volumen lose", f'{f(p["volumen_m3"] * p["auflockerung"])} m³'), ("Ladung pro LKW", f'{f(log["last_t"], 1)} t (begrenzt durch {log["last_limit"]})'),
                ("Fahrten total", f(log["fahrten"]))])
            + "<h4>Alle Parameter</h4>" + param_tables("baustelle", p))
    topics.append(topic("baustelle", "Baustelle", "Baugrube, Material und Platzverhältnisse",
                        [stat(f'{f(p["volumen_m3"])} m³', "Aushub fest"), stat(f'{f(log["masse_t"])} t', "Masse"),
                         stat(f'{p["zufahrten"]} / {p["lkw_warteplaetze"]}', "Zufahrten / Ladeplätze")], vis, more, pdf))

    # Bauablauf
    comp_html = "".join(f'<div class="chk {"ok" if c["ok"] and not c.get("warn") else "warn" if c["ok"] else "bad"}"><b>{E(c["norm"])}</b><span>{E(c["text"])}</span></div>'
                        for c in res["compliance"])
    more = (f"<h4>Normenprüfung</h4>{comp_html}" + kv([("Produktive Baggerzeit", f'{f(plan["prod_h"], 2)} h/Tag'),
                                                        ("Präsenzzeit", f'{f(plan["praesenz_h"], 2)} h/Tag'),
                                                        ("Arbeitstage geplant / effektiv", f'{log["tage_geplant"]} / {log["arbeitstage_eff"]}')])
            + "<h4>Alle Parameter</h4>" + param_tables("ablauf", p))
    topics.append(topic("ablauf", "Bauablauf", "Bauzeit, Arbeitszeit und Pausen",
                        [stat(f'{p["dauer_wochen"]} Wo.', f'{p["tage_pro_woche"]} Tage/Woche'),
                         stat(f'{hhmm(p["arbeitsbeginn"])}–{hhmm(p["arbeitsende"])}', "Arbeitszeit"),
                         stat(f'{p["mittag_dauer_min"]}′', "Mittagspause" + (" + Znüni" if p["znueni"] else ""))],
                        svg_day_timeline(p, plan), more, pdf))

    # Bagger
    u = log["bagger_auslastung"]
    pm = p["bagger_p_leerlauf_kw"] + u * (p["bagger_p_arbeit_kw"] - p["bagger_p_leerlauf_kw"])
    e_tag = pm * plan["prod_h"]
    nutz = p["bagger_batterie_kwh"] * (1 - p["bagger_soc_min"])
    if el:
        mx = max(e_tag, nutz) * 1.1
        vis = (f'<svg viewBox="0 0 520 96" width="100%">'
               f'<text x="0" y="17" font-size="12.5" fill="{COL["text"]}">Tagesbedarf pro Bagger</text>'
               f'<rect class="hv" data-tip="{E(f"<b>Tagesbedarf pro Bagger</b><br>{f(e_tag)} kWh = {f(pm, 1)} kW × {f(plan[chr(112) + "rod_h"], 2)} h")}" x="150" y="4" width="{340 * e_tag / mx:.0f}" height="18" rx="4" fill="{COL["blue"]}"/><text x="{156 + 340 * e_tag / mx:.0f}" y="18" font-size="12.5" fill="{COL["text"]}">{f(e_tag)} kWh</text>'
               f'<text x="0" y="47" font-size="12.5" fill="{COL["text"]}">Nutzbare Batterie</text>'
               f'<rect class="hv" data-tip="{E(f"<b>Nutzbare Batterie</b><br>{f(p[chr(98) + "agger_batterie_kwh"])} kWh × (1 − {f(p[chr(98) + "agger_soc_min"] * 100)} % Reserve)")}" x="150" y="34" width="{340 * nutz / mx:.0f}" height="18" rx="4" fill="{COL["accent"]}"/><text x="{156 + 340 * nutz / mx:.0f}" y="48" font-size="12.5" fill="{COL["text"]}">{f(nutz)} kWh</text>'
               f'<text x="0" y="84" font-size="13" fill="{COL["accent"] if nutz >= e_tag else COL["orange"]}" font-weight="600">'
               f'{"Tag mit Nachtladen abgedeckt" if nutz >= e_tag else "Zwischenladen in der Mittagspause nötig"}</text></svg>')
    else:
        vis = f'<p class="muted">Diesel-Bagger: {f(p["bagger_diesel_leerlauf_lh"] + u * (p["bagger_diesel_arbeit_lh"] - p["bagger_diesel_leerlauf_lh"]), 1)} l/h im Mittel.</p>'
    btab = "".join(f'<tr><td>{E(x["label"])}</td><td>{"elektrisch" if x["antrieb"] == "elektrisch" else "Diesel"}</td>'
                   f'<td class="r">{f(x["batterie_kwh"]) + " kWh" if x["antrieb"] == "elektrisch" else f(x["diesel_lh"], 1) + " l/h"}</td>'
                   f'<td class="r">{f(x["m3h"])} m³/h</td><td class="r">{f(x["miete_tag"])} CHF/Tag</td></tr>' for x in log["bagger"])
    more = ('<h4>Flotte</h4><table class="t"><tr><th>Maschine</th><th>Antrieb</th><th class="r">Batterie / Diesel</th><th class="r">Leistung</th><th class="r">Kosten</th></tr>'
            + btab + '</table>' + kv([
                ("Mittlere Leistung im Arbeitsfenster", f"{f(pm, 1)} kW"), ("Auslastung (aus Logistik)", f"{f(u * 100)} %"),
                ("Energie aus Bagger-Batterien total", f'{f(k["bagger_kwh"])} kWh'), ("Stillstand wegen leerer Batterie", f'{f(k["stillstand_h"], 1)} h')])
            + "<h4>Alle Parameter</h4>" + param_tables("bagger", p))
    topics.append(topic("bagger", "Bagger", "Flotte, Batterie und Leistungsaufnahme",
                        [stat(f'{p["bagger_anzahl"]} ×', ("gemischt" if p.get("bagger_gemischt") else "elektrisch") if el else "Diesel"),
                         stat(f'{f(p["bagger_batterie_kwh"])} kWh' if el else "–", "Batterie pro Bagger"),
                         stat(f'{f(e_tag)} kWh', "Bedarf pro Bagger/Tag")], vis, more, pdf))

    # Transport
    fahr = log["fahr_min"] / 2
    vis = svg_hbar_segments([("Beladen", log["belade_min"], COL["blue"]), ("Rangieren", p["rangier_min"], COL["grey"]),
                             ("Fahrt beladen", fahr, COL["slate"]), ("Abkippen", p["entlade_min"], COL["amber"]),
                             ("Rückfahrt", fahr, "#94a3b8")], label_min=0.1, unit="min")
    ttab = "".join(f'<tr><td>{t["n"]} × {E(t["label"])}</td><td class="r">{f(t["last_t"], 1)} t</td><td class="r">{f(t["umlauf_min"])} min</td>'
                   f'<td class="r">{f(t["fahrten"])}</td><td class="r">{f(t["km"])} km</td>'
                   f'<td class="r">{(f(t["e_tag"]) + " kWh/Tag") if t["antrieb"] == "elektrisch" else (f(t["diesel_l100"]) + " l/100 km")}</td></tr>'
                   for t in log["typen"] if t["n"] > 0)
    more = ('<h4>Flotte</h4><table class="t"><tr><th>Typ</th><th class="r">Ladung</th><th class="r">Umlauf</th><th class="r">Fahrten</th>'
            '<th class="r">Strecke</th><th class="r">Energie</th></tr>' + ttab + '</table>' + kv([("Soll-Fahrten pro Stunde", f(log["fahrten_h_soll"], 1)), ("Kapazität Bagger/Ladestellen", f'{f(log["kap_bagger_h"], 1)} Fahrten/h'),
                ("Kapazität Zufahrten", f'{f(log["kap_zufahrt_h"], 1)} Fahrten/h'), ("Kapazität LKW-Flotte", f'{f(log["kap_lkw_h"], 1)} Fahrten/h'),
                ("Engpass", E(log["engpass"])), ("LKW-Auslastung", f'{f(log["lkw_auslastung"] * 100)} %'),
                ("km pro LKW und Tag", f(log["km_lkw_tag"])), ("Fahrleistung total", f'{f(eco["km_total"])} km'),
                ("Energiebedarf E-LKW pro Tag", f'{f(log["e_bedarf_elkw_tag"])} kWh' if log["lkw_e"] else "–")])
            + "<h4>Alle Parameter</h4>" + param_tables("lkw", p))
    topics.append(topic("lkw", "Transport", "Abtransport: Flotte, Route und Umlauf",
                        [stat(f'{log["lkw"]} LKW', f'{"manuell" if log["lkw_manuell"] else "automatisch"} · {log["lkw_e"]} elektrisch'),
                         stat(f'{f(log["umlauf_min"])} min', f'Umlauf · {f(p["distanz_km"])} km'),
                         stat(f'{log["arbeitstage_eff"]} T', f'Arbeitstage (geplant {log["tage_geplant"]})')],
                        '<div class="cap">LKW-Umlauf in Minuten</div>' + vis, more, pdf))

    # Energie
    chips = [("Netz", "Off-Grid" if off else f'{p["anschluss_a"]} A', not off), ("EMS", "aktiv" if p["lademanagement"] else "aus", p["lademanagement"]),
             ("PV", f'{f(p["pv_kwp"])} kWp' if p["pv_kwp"] else "aus", p["pv_kwp"] > 0),
             ("Batterie", f'{f(p["bess_kwh"])} kWh' if p["bess_kwh"] else "aus", p["bess_kwh"] > 0),
             ("Aggregat", f'{f(p["genset_kva"])} kVA' if p["genset_kva"] else "aus", p["genset_kva"] > 0)]
    chip_html = '<div class="chips">' + "".join(f'<span class="chip {"on" if on else "off"}"><b>{a}</b> {b}</span>' for a, b, on in chips) + "</div>"
    mc = res.get("mc")
    mc_html = ""
    if mc:
        mc_html = kv([("Monte-Carlo-Läufe", f'{mc["n"]}'), ("Läufe ohne Ausfall", f'{f(mc["anteil_ok"] * 100)} %'),
                      ("Netzspitze P5 / P50 / P95", " / ".join(f(x) for x in mc["peak"]) + " kW"),
                      ("Netzbezug P5 / P50 / P95", " / ".join(f(x) for x in mc["netz_kwh"]) + " kWh")])
    more = ("<h4>Energie pro Tag über die Bauzeit</h4>" + svg_project_days(res)
            + kv([("Netzbezug total", f'{f(k["netz_kwh"])} kWh'), ("PV genutzt", f'{f(k["pv_genutzt"])} kWh'),
                  ("Aggregat", f'{f(k["aggregat_kwh"])} kWh · {f(k["aggregat_l"])} l'), ("Autarkiegrad", f'{f(k["autarkie"] * 100)} %')])
            + "<h4>Robustheit</h4>" + mc_html + "<h4>Alle Parameter</h4>" + param_tables("energie", p))
    topics.append(topic("energie", "Energie", "Netz, EMS, PV, Batterie, Aggregat – Lastgang typischer Tag",
                        [stat("Off-Grid" if off else f'{k["empf_anschluss_a"]} A', "empfohlen" if not off else "Versorgung"),
                         stat(f'{f(k["netz_peak"])} kW', "Netzbezugsspitze"),
                         stat(f'{f(k["netz_kwh"] / 1000, 1)} MWh', "Netzbezug total")],
                        chip_html + svg_profile(res, res["sim"]["typ_tag"]), more, pdf))

    # Wetter
    ps_, pr_ = p["anteil_sonnig"], p["anteil_regen"]
    pb_ = max(0, 100 - ps_ - pr_)
    vis = svg_hbar_segments([("Sonnig", ps_, COL["amber"]), ("Bewölkt", pb_, COL["grey"]), ("Regen", pr_, COL["blue"])], total=100, unit="%")
    wd = res["sim"]["daily"]
    sym = {"sonnig": "☀", "bewoelkt": "☁", "regen": "☂"}
    wname = {"sonnig": "Sonnig", "bewoelkt": "Bewölkt", "regen": "Regen"}
    strip = '<div class="wstrip">' + "".join(
        f'<span class="{"" if x["arbeitstag"] else "free"}" data-tip="{E(f"<b>Tag {x[chr(116) + "ag"] + 1}</b> · {wname[x[chr(119) + "etter"]]}<br>{"Arbeitstag" if x["arbeitstag"] else "arbeitsfrei"} · PV {f(x["pv_kwh"])} kWh")}">{sym[x["wetter"]]}</span>'
        for x in wd) + "</div>"
    regen = sum(1 for x in wd if x["arbeitstag"] and x["wetter"] == "regen")
    more = (kv([("Regen-Arbeitstage in dieser Simulation", f"{regen}"), ("Bauzeit inkl. Wettereinfluss", f'{f(k["tage_mit_wetter"], 1)} Arbeitstage')])
            + "<h4>Alle Parameter</h4>" + param_tables("wetter", p))
    topics.append(topic("wetter", "Wetter", "Saison, Wettertypen und Robustheit",
                        [stat({"winter": "Winter", "fruehling": "Frühling", "sommer": "Sommer", "herbst": "Herbst"}[p["saison"]], "Saison"),
                         stat(f"{ps_} %", "sonnig"), stat(f"{pr_} %", "Regen")],
                        '<div class="cap">Anteile Wettertypen (%)</div>' + vis + '<div class="cap">Simulierte Wetterfolge</div>' + strip, more, pdf))

    # Kosten
    grp = [("Transport", ["Transport"], COL["slate"]), ("Maschinen", ["Maschinen"], COL["blue"]), ("Treibstoff", ["Treibstoff"], COL["red"]),
           ("Energie & Netz", ["Energie", "Leistung", "Netzanschluss"], COL["accent"]), ("Anlagen", ["Komponenten"], COL["amber"])]
    known = {x for g in grp for x in g[1]}
    extra = [c for c in eco["kategorien"] if c not in known]
    if extra:
        grp.append(("Eigene", extra, COL["violet"]))
    segs = [(n, sum(eco["kategorien"].get(c, 0) for c in ks) / 1000, col) for n, ks, col in grp]
    ref = eco["ref"]["kosten"] / 1000
    vis = '<div class="cap">Projektkosten in kCHF – Szenario und Diesel-Referenz auf gleicher Skala</div>' + svg_compare(segs, ref, "kCHF")
    pos = "".join(f'<tr><td><span class="tag">{E(x["kategorie"])}</span></td><td>{E(x["name"])}</td><td class="muted small">{E(x["hinweis"] or "")}</td><td class="r">{f(x["chf"])}</td></tr>'
                  for x in eco["positionen"])
    more = (f'<table class="t"><tr><th>Kategorie</th><th>Position</th><th>Berechnung</th><th class="r">CHF</th></tr>{pos}'
            f'<tr class="sum"><td></td><td>Total</td><td class="muted">{f(eco["chf_m3"], 2)} CHF/m³</td><td class="r">{f(eco["total"])}</td></tr>'
            f'<tr><td></td><td>Diesel-Referenz</td><td></td><td class="r">{f(eco["ref"]["kosten"])}</td></tr></table>'
            + "<h4>Alle Parameter</h4>" + param_tables("kosten", p))
    topics.append(topic("kosten", "Kosten", "Kostenstruktur und Vergleich mit der Diesel-Referenz",
                        [stat(f'CHF {f(eco["total"] / 1000)}k', "Gesamtkosten"), stat(f'{f(eco["chf_m3"], 1)}', "CHF pro m³"),
                         stat(f'{"+" if dk >= 0 else "−"}{f(abs(dk) / 1000)}k', "vs. Diesel-Referenz")], vis, more, pdf))

    # CO2
    cgrp = [("LKW Diesel", ["LKW Diesel"], COL["slate"]), ("Bagger Diesel", ["Bagger (Diesel)"], COL["red"]),
            ("Netzstrom", ["Netzstrom Baustelle"], COL["accent"]), ("E-LKW Depot", ["E-LKW Strom Depot"], COL["violet"]),
            ("Aggregat", ["Aggregat"], COL["orange"]), ("Grau PV/Speicher", ["PV grau", "Speicher grau"], COL["amber"])]
    csegs = [(n, sum(eco["co2"].get(c, 0) for c in ks), col) for n, ks, col in cgrp]
    cref = eco["ref"]["co2"]
    fdr = p["diesel_ttw"] + p["diesel_wtt"]
    ref_segs = [("LKW Diesel", eco["ref"]["lkw_l"] * fdr / 1000 if p["scope_lkw"] else 0, "#cbd5e1"),
                ("Bagger Diesel", eco["ref"]["bagger_l"] * fdr / 1000, "#e2a3a3")]
    ref_segs.append(("Netzstrom", max(0.0, cref - sum(v for _, v, _ in ref_segs)), "#a7d5c8"))
    vis = '<div class="cap">CO₂ in t CO₂e – Szenario und Diesel-Referenz auf gleicher Skala</div>' + svg_compare(csegs, cref, "t", 1, ref_segs=ref_segs)
    fd = p["diesel_ttw"] + p["diesel_wtt"]
    more = (f'<div class="formula">CO₂e = Σ Aktivität × Emissionsfaktor<br>Diesel: Liter × ({f(p["diesel_ttw"], 2)} + {f(p["diesel_wtt"], 2)}) = Liter × {f(fd, 2)} kg/l<br>'
            f'Strom: kWh × {f(p["strom_g_kwh"])} g/kWh · HVO: Liter × {f(p["hvo_kg_l"], 2)} kg/l</div>'
            + kv([(E(a), f"{f(b, 2)} t") for a, b in eco["co2"].items() if b > 0.0005] + [("Total", f'{f(eco["co2_total"], 2)} t'), ("pro m³", f'{f(eco["co2_kg_m3"], 2)} kg'),
                  ("Vermiedene Emissionen ggü. Diesel", f'{f(eco["co2_vermieden_t"], 1)} t'),
                  ("Mehrkosten ggü. Diesel", f'CHF {f(eco["total"] - eco["ref"]["kosten"])}'),
                  ("CO₂-Vermeidungskosten", "–" if eco["vermeidung_chf_t"] is None else f'{f(eco["vermeidung_chf_t"])} CHF/t')])
            + "<h4>Alle Parameter</h4>" + param_tables("co2", p))
    topics.append(topic("co2", "CO₂", "Emissionen nach Quelle und Methode",
                        [stat(f'{f(eco["co2_total"], 1)} t', "CO₂e total"), stat(f'−{f(eco["co2_reduktion"] * 100)} %', "vs. Diesel"),
                         stat("–" if eco["vermeidung_chf_t"] is None else f'{f(eco["vermeidung_chf_t"])} CHF/t', "Vermeidungskosten")], vis, more, pdf))

    now = dt.datetime.now().strftime("%d.%m.%Y, %H:%M")
    meta_items = [("Projekt", project), ("Szenario", name), ("Bauphase", "Tiefbau – Aushub"),
                  ("Aushub", f'{f(p["volumen_m3"])} m³ in {p["dauer_wochen"]} Wochen'),
                  ("Versorgung", "Off-Grid" if off else f'Netz {p["anschluss_a"]} A (empf. {k["empf_anschluss_a"]} A)'),
                  ("Erstellt", now)]
    meta_html = "".join(f'<span><em>{a}</em>{E(str(b))}</span>' for a, b in meta_items)
    hinw = "".join(f'<li class="{h["level"]}">{E(h["text"])}</li>' for h in res["hinweise"])
    return fill(TEMPLATE,
        css=CSS, name=E(name), project=E(project), date=date, meta=meta_html, ok_cls="ok" if ok else "bad",
        ok_txt="Betrieb ohne Stillstand und Überlast möglich" if ok else "Versorgung nicht ausreichend",
        norm_cls="ok" if not n_norm else "warn", norm_txt="Arbeitszeit & Baulärm plausibel" if not n_norm else f"{n_norm} Normenhinweis(e)",
        system=svg_system(res), kpis=kpi_html, topics="".join(topics), hinweise=hinw,
        toc="".join(f'<a href="#t-{g["id"]}">{icon(g["icon"], 15)}{E(g["label"])}</a>' for g in GROUPS),
        tools="" if pdf else TOOLS, bodycls="pdf" if pdf else "")


def fill(tpl, **kw):
    css = kw.pop("css")
    for k, v in kw.items():
        tpl = tpl.replace("{" + k + "}", str(v))
    return tpl.replace("{css}", css)


TOOLS = ""  # keine Schaltflächen im Berichtskopf

TEMPLATE = '''<!doctype html>
<html lang="de-CH"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Konfigurationsbericht – {project} – {name}</title><style>{css}</style></head>
<body class="{bodycls}">
<header class="hero"><div class="in">
  <div class="hl">
    <div class="eyebrow">E-Baustellen-Planer · Konfigurationsbericht</div>
    <h1>{name}</h1>
    <p class="lead">{project} · Tiefbau – Aushub</p>
    <div class="meta">{meta}</div>
  </div>
  <div class="hr">
    <div class="status"><span class="pill {ok_cls}">{ok_txt}</span><span class="pill {norm_cls}">{norm_txt}</span></div>
    {tools}
  </div>
</div></header>
<nav class="toc no-print"><div class="in">{toc}</div></nav>
<main class="wrap">
  <h2 class="first">Übersicht der Konfiguration</h2>
  <div class="card sys"><div class="sys-head"><span>Szenario</span> <b>{name}</b></div>{system}</div>
  <div class="kpis">{kpis}</div>
  <h2 class="pb">Konfiguration nach Themen</h2>
  <p class="sub">Je Thema die wichtigsten Werte und eine Grafik. «Mehr zum Thema» öffnet Details, Ergebnisse und alle Parameter mit Quelle.</p>
  <div class="topics">{topics}</div>
  <h2>Hinweise</h2>
  <div class="card"><ul class="hinw">{hinweise}</ul></div>
  <p class="foot">Alle Daten synthetisch, aber repräsentativ. Annahmen und Quellen: Methodik-Dokument (docs/Methodik.html). Normenprüfung ist eine Plausibilitätskontrolle und ersetzt keine rechtliche Prüfung.</p>
</main>
<div id="tip" class="tip"></div>
<script>
(function(){
  // Verknüpfung mit dem Editor: Elemente der gewählten Gruppe/Untergruppe hervorheben
  if(!(window.parent && window.parent !== window)) return;
  window.addEventListener('message', function(e){
    if(e.source !== window.parent || !e.data || e.data.type !== 'ebs-hl') return;
    var g = e.data.group || '', sub = e.data.sub || '';
    [].forEach.call(document.querySelectorAll('.hl'), function(el){ el.classList.remove('hl'); });
    if(!g) return;
    var all = [].slice.call(document.querySelectorAll('svg [data-goto]')).filter(function(el){
      return (el.getAttribute('data-goto') || '').split('.')[0] === g; });
    var exact = all.filter(function(el){ return sub && el.getAttribute('data-goto') === g + '.' + sub; });
    (exact.length ? exact : all).forEach(function(el){ el.classList.add('hl'); });
    var card = document.getElementById('t-' + g); if(card) card.classList.add('hl');
  });
})();
</script>
<script>
(function(){
  // «Mehr zum Thema»: nur eines offen; schliessen bei Klick daneben oder wenn es aus dem Sichtbereich scrollt
  if(document.body.classList.contains('pdf'))return;
  var all=[].slice.call(document.querySelectorAll('details.more'));
  all.forEach(function(d){
    d.addEventListener('toggle',function(){
      if(d.open){all.forEach(function(o){if(o!==d)o.open=false;});d._seen=false;}
    });
  });
  document.addEventListener('click',function(e){
    all.forEach(function(d){if(d.open&&!d.contains(e.target))d.open=false;});
  });
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){
      es.forEach(function(en){
        var d=en.target.closest('details');
        if(!d||!d.open)return;
        if(en.isIntersecting){d._seen=true;}
        else if(d._seen){d.open=false;}
      });
    },{threshold:0});
    all.forEach(function(d){var b=d.querySelector('.more-body');if(b)io.observe(b);});
  }
})();
</script>
<script>
(function(){
  var emb = window.parent && window.parent !== window;
  if(emb){document.body.classList.add('embedded');}
  document.addEventListener('click',function(e){
    var t=e.target.closest?e.target.closest('[data-goto]'):null;
    if(!t||!emb||!t.getAttribute('data-goto'))return;
    window.parent.postMessage({type:'ebs-goto',target:t.getAttribute('data-goto')},'*');
  });
})();
(function(){
  var tip=document.getElementById('tip');
  document.addEventListener('mousemove',function(e){
    var t=e.target.closest?e.target.closest('[data-tip]'):null;
    if(!t){tip.style.opacity=0;return;}
    var g=document.body.classList.contains('embedded')&&t.closest('[data-goto]')&&t.closest('[data-goto]').getAttribute('data-goto');
    tip.innerHTML=t.getAttribute('data-tip')+(g&&t.getAttribute('data-tip')!=='Im Editor bearbeiten'?'<div style="margin-top:4px;opacity:.7">✎ Klicken zum Bearbeiten</div>':'');tip.style.opacity=1;
    var x=e.clientX+14,y=e.clientY+14,r=tip.getBoundingClientRect();
    if(x+r.width>innerWidth-8)x=e.clientX-r.width-14;
    if(y+r.height>innerHeight-8)y=e.clientY-r.height-14;
    tip.style.left=x+'px';tip.style.top=y+'px';
  });
  document.addEventListener('mouseleave',function(){tip.style.opacity=0;});
})();
</script>
</body></html>'''

CSS = '''
:root{--bg:#f4f6f8;--surface:#fff;--s2:#f8fafb;--line:#e3e8ee;--text:#0f1b2a;--muted:#5d6b7c;--accent:#0e7c66;--accent-soft:#e3f4ef;color-scheme:light}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 Inter,system-ui,-apple-system,"Segoe UI",Arial,sans-serif;-webkit-font-smoothing:antialiased}
.in,.wrap{max-width:1120px;margin:0 auto;padding:0 20px}.wrap{padding-bottom:40px}
.hero{background:linear-gradient(135deg,#0b5c4c,#0f1b2a);color:#fff;padding:14px 0}.hero .in{display:flex;justify-content:space-between;align-items:center;gap:10px 24px;flex-wrap:wrap}.hero .hr{display:flex;flex-direction:column;align-items:flex-end;gap:6px}
.hero .meta{display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:8px;font-size:12px;opacity:.92}
.hero .meta em{font-style:normal;opacity:.65;margin-right:5px;text-transform:uppercase;font-size:10px;letter-spacing:.06em}
.embedded .hero{display:none}.embedded .kpis{display:none}
.sys-head{display:none;margin:0 0 8px;font-size:14px}.sys-head span{color:var(--muted);font-size:12.5px;margin-right:4px}.embedded .sys-head{display:block}.embedded h2.first{display:none}
.eyebrow{font-size:10px;letter-spacing:.1em;text-transform:uppercase;opacity:.75;font-weight:600}
h1{font-size:22px;margin:2px 0 0;letter-spacing:-.02em;line-height:1.2}.lead{margin:0;opacity:.8;font-size:12.5px}
.status{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end}
.pill{font-size:11.5px;padding:3px 10px;border-radius:999px;font-weight:600}.pill.ok{background:#e6f6ec;color:#067647}.pill.warn{background:#fef3e2;color:#b45309}.pill.bad{background:#fdecea;color:#b42318}
.tools{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end}.tools button{border:1px solid rgba(255,255,255,.35);background:transparent;color:#fff;border-radius:7px;padding:3px 10px;cursor:pointer;font:inherit;font-size:12px}
.tools button:hover{background:rgba(255,255,255,.12)}
.toc{position:sticky;top:0;z-index:5;background:var(--surface);border-bottom:1px solid var(--line)}
.toc .in{display:flex;gap:16px;overflow-x:auto;padding-top:6px;padding-bottom:6px}
.toc a{display:inline-flex;align-items:center;gap:5px;color:var(--muted);text-decoration:none;font-size:13px;white-space:nowrap}.toc a:hover{color:var(--accent)}
h2{font-size:19px;margin:22px 0 10px;letter-spacing:-.01em}p.sub{color:var(--muted);margin:-4px 0 14px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px}
.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.kpi .kl{font-size:12px;color:var(--muted)}.kpi .kv2{font-size:22px;font-weight:700;letter-spacing:-.02em;color:var(--accent)}.kpi .ks{font-size:12px;color:var(--muted)}
.kpi.bad .kv2{color:#b42318}
.topics{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:stretch}
.topic{display:flex;flex-direction:column}.topic .vis{flex:1 0 auto}.topic details.more{margin-top:auto}
.topic{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px;break-inside:avoid}
.th{display:flex;gap:12px;align-items:center;margin-bottom:10px}.th .ic{width:40px;height:40px;border-radius:50%;background:var(--accent);display:grid;place-items:center;flex:none}
.th h3{margin:0;font-size:16.5px}.th p{margin:0;color:var(--muted);font-size:12.5px}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:10px}
.st{background:var(--s2);border-radius:10px;padding:8px 10px}.sv{font-size:18px;font-weight:700;letter-spacing:-.01em}.sl{font-size:11.5px;color:var(--muted)}
.vis{margin:4px 0 6px}.cap{font-size:11.5px;color:var(--muted);margin:6px 0 4px}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}.chip{font-size:12px;border-radius:999px;padding:3px 10px;border:1px solid var(--line)}
.chip.on{background:var(--accent-soft);color:var(--accent);border-color:transparent}.chip.off{color:#94a3b8;border-style:dashed}
.wstrip{display:flex;flex-wrap:wrap;gap:2px;font-size:14px}.wstrip span.free{opacity:.3}
.refbar{position:relative;height:16px;margin:4px 0 0}.refbar span{display:block;height:3px;background:#94a3b8;border-radius:2px;margin-top:6px}.refbar em{position:absolute;right:0;top:-3px;font-size:10.5px;color:var(--muted);font-style:normal}
details.more{margin-top:8px;border-top:1px solid var(--line)}
details.more summary{list-style:none;cursor:pointer;padding:10px 0 2px;color:var(--accent);font-weight:600;font-size:13px;display:flex;align-items:center;gap:6px}
details.more summary::-webkit-details-marker{display:none}
details.more summary::before{content:"+";display:inline-grid;place-items:center;width:18px;height:18px;border-radius:50%;background:var(--accent-soft);font-size:13px;transition:transform .2s}
details.more[open] summary::before{content:"–"}
details.more[open] summary span::after{content:" (ausgeklappt)";color:var(--muted);font-weight:400}
.more-body{padding:8px 6px 4px 0;animation:fade .25s ease;max-height:340px;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin;border-bottom:1px solid var(--line)}
details.more summary:focus{outline:none}details.more summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}@keyframes fade{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}
h4{font-size:13px;margin:14px 0 6px;color:var(--text)}
table.t{width:100%;border-collapse:collapse;font-size:12.5px;font-variant-numeric:tabular-nums}
table.t th{text-align:left;color:var(--muted);font-weight:500;border-bottom:1px solid var(--line);padding:5px 6px;font-size:11.5px}
table.t td{border-bottom:1px solid var(--line);padding:5px 6px;vertical-align:top}.r{text-align:right}.muted{color:var(--muted)}.small{font-size:11.5px}
table.t tr.sub td{background:var(--s2);font-weight:600;font-size:12px}table.t tr.ch td{background:#f0faf6}table.t tr.sum td{font-weight:700;border-top:2px solid var(--text)}
table.kv td:first-child{color:var(--muted)}
.tag{display:inline-block;font-size:10.5px;padding:0 6px;border-radius:999px;background:var(--accent-soft);color:var(--accent);margin-left:4px}
.chk{display:grid;grid-template-columns:auto 1fr;gap:2px 8px;padding:6px 0;border-bottom:1px solid var(--line);font-size:12.5px}
.chk::before{content:"✓";grid-row:span 2;width:20px;height:20px;border-radius:50%;display:grid;place-items:center;font-size:11px;font-weight:700;background:#e6f6ec;color:#067647}
.chk.warn::before{content:"!";background:#fef3e2;color:#b45309}.chk.bad::before{content:"✕";background:#fdecea;color:#b42318}.chk span{color:var(--muted)}
.formula{font-family:ui-monospace,Menlo,monospace;font-size:12px;background:var(--s2);border-radius:8px;padding:8px 10px;margin-bottom:8px}
ul.hinw{margin:0;padding-left:18px}ul.hinw li{margin:4px 0}ul.hinw li.warn{color:#b45309}ul.hinw li.ok{color:#067647}
.foot{color:var(--muted);font-size:12px;margin-top:20px}
.tip{position:fixed;z-index:50;pointer-events:none;opacity:0;transition:opacity .12s;background:#0f1b2a;color:#fff;font-size:12px;line-height:1.45;
  padding:7px 10px;border-radius:8px;box-shadow:0 6px 20px rgba(0,0,0,.25);max-width:320px}
.tip b{font-weight:600}
svg [data-goto].hl{stroke:#ea580c!important;stroke-width:4.5px!important;stroke-dasharray:none!important;fill:#fff1e6!important;filter:drop-shadow(0 0 10px rgba(249,115,22,.75));transition:stroke-width .15s,filter .15s}
svg rect[data-goto="energie.ems"].hl{fill:#0e7c66!important}
.topic{transition:box-shadow .2s,border-color .2s,background .2s}.topic.hl{border-color:#fb923c;background:#fffaf5;box-shadow:0 0 0 2px #fdba74,0 6px 18px rgba(249,115,22,.18)}
.topic.hl .th .ic{background:#f97316}
.embedded .toc{display:none}.embedded [data-goto]{cursor:pointer}.embedded .th[data-goto]:hover h3{color:var(--accent);text-decoration:underline}
svg .hv{cursor:pointer;transition:opacity .12s,filter .12s}svg .hv:hover{filter:brightness(1.08) drop-shadow(0 1px 3px rgba(0,0,0,.25))}
svg .col{fill:transparent;cursor:crosshair}svg .col:hover{fill:rgba(15,27,42,.07)}
.wstrip span[data-tip]{cursor:default;border-radius:4px;padding:0 1px}.wstrip span[data-tip]:hover{background:#e3f4ef}
@media print{.tip{display:none}}
.sys svg text{font-family:Inter,system-ui,Arial,sans-serif}
@media(max-width:820px){.topics{grid-template-columns:1fr}.kpis{grid-template-columns:1fr 1fr}.hero .hr{align-items:flex-start}.status,.tools{justify-content:flex-start}}
@page{size:A4;margin:11mm}
@media print{
  body{background:#fff;font-size:11.5px}.no-print{display:none!important}
  .hero{-webkit-print-color-adjust:exact;print-color-adjust:exact;padding:12px 0}
  *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .topics{display:block}.topic{break-inside:auto;margin-bottom:12px}
  .th,.stats,.vis,.card.sys,.kpi,table.t tr,.chk{break-inside:avoid-page}
  h2,h4,.th,p.sub{break-after:avoid-page}
  h2.pb{break-before:page;margin-top:0}
  .topic + .topic{break-before:page}
  .vis svg{max-height:340px}
  details.more summary::before{display:none}details.more summary{color:var(--muted)}
  details.more[open] summary span::after{content:""}
  .more-body{animation:none;max-height:none;overflow:visible;border:0}
}
'''


def find_chrome() -> str | None:
    cands = [os.environ.get("CHROME_PATH"),
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    for c in cands:
        if c and os.path.exists(c):
            return c
    for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        w = shutil.which(n)
        if w:
            return w
    return None


def build_pdf(html_text: str) -> bytes:
    chrome = find_chrome()
    if not chrome:
        raise RuntimeError("Kein Chrome/Chromium gefunden – bitte den HTML-Bericht im Browser drucken.")
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "bericht.html")
        out = os.path.join(d, "bericht.pdf")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(html_text)
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={os.path.join(d, 'profile')}",
                        f"--print-to-pdf={out}", "file://" + src],
                       check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(out, "rb") as fh:
            return fh.read()
