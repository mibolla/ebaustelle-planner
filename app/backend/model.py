"""
E-Baustellen-Planer — Simulationskern.

Modellkette (alle Zeitreihen in 15-min-Auflösung, 96 Schritte/Tag):
  1. Logistik      : Fahrten, Umlaufzeit, LKW-Flotte, Bagger-Auslastung
  2. Tagesplan     : Arbeits-/Pausenmaske nach ArG, LMV und Baulärm-Richtlinie
  3. Lasten        : Bagger-Batterie (SoC je Maschine), E-LKW-Zwischenladen, Grundlast
  4. Erzeugung     : PV (Clear-Sky Haurwitz × Wetterfaktor)
  5. Energy Hub    : Dispatch Netz / PV / Speicher / Aggregat mit Lastmanagement
  6. Ökonomie, CO₂ : Projektkosten und Emissionen inkl. Diesel-Referenz
  7. Robustheit    : Monte-Carlo über Wetter und Lastvariabilität
"""
from __future__ import annotations

import copy
import math
import numpy as np

from params import defaults, ANSCHLUSS_STUFEN, BAGGER_PRESETS, LKW_PRESETS, STROM_CO2_PRESETS, BAGGER_KATALOG, LKW_KATALOG

DT = 0.25            # h
STEPS = 96
SQ3 = math.sqrt(3)

SAISON_DOY = {"winter": 15, "fruehling": 105, "sommer": 196, "herbst": 288}
SAISON_KAELTE = {"winter": 1.0, "fruehling": 0.4, "sommer": 0.0, "herbst": 0.5}
WETTER = {  # PV-Faktor (Mittel, Streuung), Bezeichnung
    "sonnig": (0.92, 0.05, "Sonnig"),
    "bewoelkt": (0.45, 0.15, "Bewölkt"),
    "regen": (0.15, 0.07, "Regen"),
}


# --------------------------------------------------------------------------
# Hilfsfunktionen
# --------------------------------------------------------------------------
def merge_params(user: dict | None) -> dict:
    p = defaults()
    if user:
        for k, v in user.items():
            if k in p and v is not None:
                p[k] = v
    # Typen normalisieren
    p["anschluss_a"] = int(p["anschluss_a"])
    return p


def anschluss_kw(ampere: float, p: dict) -> float:
    return SQ3 * p["spannung_v"] * ampere * p["cosphi"] / 1000.0


def step_of(hour: float) -> int:
    return int(round(hour / DT))


def clearsky_ghi(doy: int, lat: float) -> np.ndarray:
    """Clear-Sky-Globalstrahlung (W/m²) nach Haurwitz, 15-min, wahre Sonnenzeit ≈ MEZ-0.5h."""
    decl = math.radians(23.45) * math.sin(2 * math.pi * (284 + doy) / 365)
    latr = math.radians(lat)
    hours = (np.arange(STEPS) + 0.5) * DT - 0.5 - (1.0 if 85 < doy < 300 else 0.0)  # MESZ-Korrektur
    ha = np.radians(15 * (hours - 12))
    cosz = np.sin(latr) * math.sin(decl) + np.cos(latr) * math.cos(decl) * np.cos(ha)
    cosz = np.clip(cosz, 0, None)
    ghi = np.where(cosz > 0.01, 1098 * cosz * np.exp(-0.057 / np.maximum(cosz, 0.01)), 0.0)
    return ghi


# --------------------------------------------------------------------------
# 0. Flotten aus Katalog + individuellen Anpassungen
# --------------------------------------------------------------------------
def _num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def bagger_units(p: dict) -> list:
    """Liste aller Bagger (eine Zeile pro Maschine) mit vollständigen Spezifikationen."""
    units = []
    for row in p.get("bagger_flotte") or []:
        base = BAGGER_KATALOG.get(row.get("typ"))
        if not base:
            continue
        spec = dict(base, typ=row.get("typ"))
        spec.setdefault("maschinist_chf_h", p["maschinist_chf_h"])
        spec.setdefault("antransport_chf", p["antransport_chf"])
        for k in ("batterie_kwh", "ladeleistung_kw", "p_arbeit_kw", "p_leer_kw", "m3h", "diesel_lh", "diesel_leer_lh", "miete_tag",
                  "maschinist_chf_h", "antransport_chf"):
            if row.get(k) not in (None, ""):
                spec[k] = _num(row[k], spec[k])
        for _ in range(max(0, int(_num(row.get("anzahl"), 1)))):
            units.append(spec)
    if not units:  # Rückfall: ein Standard-E-Bagger
        units = [dict(BAGGER_KATALOG["volvo_ec230e"], typ="volvo_ec230e", maschinist_chf_h=p["maschinist_chf_h"], antransport_chf=p["antransport_chf"])]
    return units


def lkw_types(p: dict) -> list:
    out = []
    for row in p.get("lkw_flotte") or []:
        base = LKW_KATALOG.get(row.get("typ"))
        if not base:
            continue
        spec = dict(base, typ=row.get("typ"), anzahl=max(0, int(_num(row.get("anzahl"), 0))))
        for k in ("nutzlast_t", "volumen_m3", "batterie_kwh", "verbrauch_kwh_km", "diesel_l100", "chf_h", "gesamtgewicht_t"):
            if row.get(k) not in (None, ""):
                spec[k] = _num(row[k], spec[k])
        out.append(spec)
    if not out:
        out = [dict(LKW_KATALOG["kipper4_diesel"], typ="kipper4_diesel", anzahl=11)]
    return out


def derive_fleet(p: dict) -> dict:
    """Kennwerte der Flotten in die (älteren) Sammelparameter schreiben – für Anzeige und Referenzen."""
    u = bagger_units(p)
    e = [x for x in u if x["antrieb"] == "elektrisch"]
    p["bagger_anzahl"] = len(u)
    p["bagger_antrieb"] = "elektrisch" if e else "diesel"
    p["bagger_gemischt"] = bool(e) and len(e) < len(u)
    p["bagger_anzahl_e"] = len(e)
    if e:
        p["bagger_batterie_kwh"] = sum(x["batterie_kwh"] for x in e) / len(e)
        p["bagger_ladeleistung_kw"] = sum(x["ladeleistung_kw"] for x in e) / len(e)
    p["bagger_p_arbeit_kw"] = sum(x["p_arbeit_kw"] for x in u) / len(u)
    p["bagger_p_leerlauf_kw"] = sum(x["p_leer_kw"] for x in u) / len(u)
    p["bagger_m3h"] = sum(x["m3h"] for x in u) / len(u)
    p["bagger_label"] = " + ".join(f'{sum(1 for y in u if y["typ"] == t)} × {BAGGER_KATALOG[t]["label"]}'
                                   for t in dict.fromkeys(x["typ"] for x in u))
    return p


# --------------------------------------------------------------------------
# 1. Logistik (gemischte LKW-Flotte)
# --------------------------------------------------------------------------
def logistik(p: dict, prod_h: float, arbeitstage: int) -> dict:
    units = bagger_units(p)
    types = lkw_types(p)
    nb = len(units)
    m3h_tot = sum(x["m3h"] for x in units)
    m3h_avg = m3h_tot / nb
    V = p["volumen_m3"]
    masse = V * p["dichte_t_m3"]
    lose_dichte = p["dichte_t_m3"] / p["auflockerung"]
    fahr_min = 2 * p["distanz_km"] / p["geschwindigkeit_kmh"] * 60

    for t in types:
        t["last_t"] = min(t["nutzlast_t"], t["volumen_m3"] * lose_dichte)
        t["last_limit"] = "Nutzlast" if t["nutzlast_t"] <= t["volumen_m3"] * lose_dichte else "Muldenvolumen"
        t["last_fest_m3"] = t["last_t"] / p["dichte_t_m3"]
        t["belade_min"] = t["last_fest_m3"] / m3h_avg * 60
        t["umlauf_min"] = t["belade_min"] + p["rangier_min"] + fahr_min + p["entlade_min"]
        t["trips_h"] = 60 / t["umlauf_min"]            # Fahrten pro Stunde und LKW
        t["tph"] = t["last_t"] * t["trips_h"]          # Tonnen pro Stunde und LKW

    soll_tph = masse / (arbeitstage * prod_h)
    # Mischverhältnis: eingegebene Anzahlen als Gewichte
    w = [t["anzahl"] for t in types]
    if sum(w) == 0:
        w = [1] + [0] * (len(types) - 1)

    def auto_counts():
        base = sum(wi * t["tph"] for wi, t in zip(w, types))
        sc = soll_tph / base if base > 0 else 0
        n = [int(round(wi * sc)) for wi in w]
        k_main = max(range(len(types)), key=lambda i: w[i])
        while sum(ni * t["tph"] for ni, t in zip(n, types)) < soll_tph * 0.999:
            n[k_main] += 1
        while True:  # unnötige LKW wieder abziehen
            red = False
            for i in sorted(range(len(n)), key=lambda i: -types[i]["tph"]):
                if n[i] > 0 and sum(nj * t["tph"] for nj, t in zip(n, types)) - types[i]["tph"] >= soll_tph * 0.999:
                    n[i] -= 1
                    red = True
                    break
            if not red:
                break
        return n

    n_auto = auto_counts()
    manuell = not p.get("lkw_auto", True)
    n = [t["anzahl"] for t in types] if manuell else n_auto
    if sum(n) == 0:
        n = n_auto
    for t, ni in zip(types, n):
        t["n"] = ni

    lkw = sum(n)
    fleet_tph = sum(t["n"] * t["tph"] for t in types)
    trip_rate = sum(t["n"] * t["trips_h"] for t in types) or 1e-9
    last_avg = fleet_tph / trip_rate if fleet_tph > 0 else types[0]["last_t"]
    belade_avg = sum(t["n"] * t["trips_h"] * t["belade_min"] for t in types) / trip_rate
    umlauf_avg = sum(t["n"] * t["umlauf_min"] for t in types) / max(lkw, 1)

    # Kapazitäten (in Fahrten/h und t/h)
    ladestellen = min(nb, p["lkw_warteplaetze"])
    kap_bagger_h = ladestellen * 60 / (belade_avg + p["rangier_min"])
    kap_zufahrt_h = p["zufahrten"] * p["durchsatz_pro_zufahrt"]
    kap_site_tph = min(kap_bagger_h, kap_zufahrt_h) * last_avg
    engpass = "Bagger/Ladestellen" if kap_bagger_h <= kap_zufahrt_h else "Zufahrt"

    ist_tph = min(fleet_tph, kap_site_tph) if manuell else min(fleet_tph, kap_site_tph, soll_tph)
    if ist_tph < soll_tph * 0.999:
        engpass = "LKW-Flotte" if fleet_tph < kap_site_tph else engpass
    elif ist_tph > soll_tph * 1.001:
        engpass = "schneller als geplant"
    else:
        engpass = "kein Engpass"
    tage_noetig = masse / (ist_tph * prod_h) if ist_tph > 0 else float("inf")
    arbeitstage_eff = max(1, math.ceil(tage_noetig - 1e-6))
    lkw_auslastung = ist_tph / fleet_tph if fleet_tph > 0 else 0.0

    fahrten_tot = 0.0
    for t in types:
        t["fahrten"] = t["n"] * t["trips_h"] * lkw_auslastung * prod_h * tage_noetig
        t["km"] = t["fahrten"] * 2 * p["distanz_km"]
        t["km_lkw_tag"] = (t["trips_h"] * lkw_auslastung * prod_h * 2 * p["distanz_km"])
        el = t["antrieb"] == "elektrisch"
        t["e_tag"] = t["km_lkw_tag"] * t["verbrauch_kwh_km"] if el else 0.0
        t["defizit_tag"] = max(0.0, t["e_tag"] - t["batterie_kwh"] * 0.85) if el else 0.0
        fahrten_tot += t["fahrten"]

    ist_m3h = ist_tph / p["dichte_t_m3"]
    auslastung = float(min(max(ist_m3h / m3h_tot, 0.05), 0.95))

    et = [t for t in types if t["antrieb"] == "elektrisch" and t["n"] > 0]
    n_e = sum(t["n"] for t in et)
    e_tag_avg = sum(t["n"] * t["e_tag"] for t in et) / n_e if n_e else 0.0
    def_tot = sum(t["n"] * t["defizit_tag"] for t in et)
    main = max(types, key=lambda t: t["n"])

    return dict(
        masse_t=masse, last_t=last_avg, last_limit=main["last_limit"], last_fest_m3=last_avg / p["dichte_t_m3"],
        fahrten=int(math.ceil(fahrten_tot - 1e-6)), belade_min=belade_avg, fahr_min=fahr_min, umlauf_min=umlauf_avg,
        fahrten_tag_soll=soll_tph * prod_h / last_avg, fahrten_h_soll=float(soll_tph / last_avg), fahrten_h_ist=ist_tph / last_avg,
        kap_bagger_h=kap_bagger_h, kap_zufahrt_h=kap_zufahrt_h, kap_lkw_h=fleet_tph / last_avg,
        lkw_benoetigt=sum(n_auto), lkw=lkw, lkw_e=n_e, lkw_d=lkw - n_e, engpass=engpass,
        tage_noetig=float(tage_noetig), tage_geplant=arbeitstage, bagger_auslastung=auslastung,
        arbeitstage_eff=arbeitstage_eff, lkw_manuell=manuell, lkw_auslastung=float(lkw_auslastung),
        fahrten_pro_lkw_tag=float(fahrten_tot / max(lkw, 1) / max(tage_noetig, 1e-9)),
        km_lkw_tag=float(sum(t["n"] * t["km_lkw_tag"] for t in types) / max(lkw, 1)),
        e_bedarf_elkw_tag=float(e_tag_avg), elkw_defizit_tag=float(def_tot / n_e if n_e else 0.0),
        elkw_reicht=def_tot <= 0, volumen_geometrie=p["laenge_m"] * p["breite_m"] * p["tiefe_m"],
        typen=[{k: t[k] for k in ("typ", "label", "antrieb", "n", "anzahl", "nutzlast_t", "volumen_m3", "batterie_kwh",
                                   "verbrauch_kwh_km", "diesel_l100", "chf_h", "last_t", "umlauf_min", "fahrten", "km",
                                   "e_tag", "defizit_tag", "gesamtgewicht_t")} for t in types],
        bagger=[{k: x[k] for k in ("typ", "label", "antrieb", "batterie_kwh", "ladeleistung_kw", "p_arbeit_kw", "p_leer_kw",
                                    "m3h", "diesel_lh", "diesel_leer_lh", "miete_tag", "maschinist_chf_h", "antransport_chf")} for x in units],
    )


# --------------------------------------------------------------------------
# 2. Tagesplan
# --------------------------------------------------------------------------
def tagesplan(p: dict) -> dict:
    work = np.zeros(STEPS, bool)
    s0, s1 = step_of(p["arbeitsbeginn"]), step_of(p["arbeitsende"])
    work[s0:s1] = True
    pausen = []
    m0 = step_of(p["mittag_start"])
    m1 = m0 + step_of(p["mittag_dauer_min"] / 60)
    mittag = np.zeros(STEPS, bool)
    mittag[m0:m1] = True
    pausen.append(("Mittag", p["mittag_start"], p["mittag_dauer_min"]))
    pause = mittag.copy()
    if p["znueni"]:
        pause[step_of(9.0)] = True
        pausen.append(("Znüni", 9.0, 15))
    if p["zvieri"]:
        pause[step_of(15.0)] = True
        pausen.append(("Zvieri", 15.0, 15))
    praesenz = work.copy()
    work = work & ~pause
    # Rüstzeit am Morgen (Bagger steht, Personal anwesend)
    ruest_steps = step_of(p["ruest_min"] / 60)
    ruest = np.zeros(STEPS, bool)
    if ruest_steps:
        ruest[s0:s0 + ruest_steps] = True
        work = work & ~ruest
    prod_h = work.sum() * DT
    return dict(work=work, mittag=mittag, pause=pause, praesenz=praesenz, ruest=ruest,
                prod_h=prod_h, praesenz_h=praesenz.sum() * DT, pausen=pausen)


def compliance(p: dict, plan: dict) -> list:
    """Plausibilitätsprüfung gegen Schweizer Vorgaben (keine Rechtsberatung)."""
    out = []
    span = p["arbeitsende"] - p["arbeitsbeginn"]
    pause_min = sum(d for _, _, d in plan["pausen"])
    arbeit_h = span - pause_min / 60 + (0.25 if p["znueni"] else 0)  # Znüni gilt im LMV als Arbeitszeit
    req = 0 if arbeit_h <= 5.5 else 15 if arbeit_h <= 7 else 30 if arbeit_h <= 9 else 60
    out.append(dict(
        norm="ArG Art. 15 – Pausen", ok=p["mittag_dauer_min"] >= req,
        text=f"Arbeitszeit {arbeit_h:.2f} h/Tag → Mindestpause {req} min; geplant: Mittag {p['mittag_dauer_min']} min."))
    out.append(dict(
        norm="ArG Art. 10 – Tagesarbeit 06–20 Uhr", ok=p["arbeitsbeginn"] >= 6 and p["arbeitsende"] <= 20,
        text=f"Arbeitsfenster {p['arbeitsbeginn']:05.2f}–{p['arbeitsende']:05.2f} Uhr. Ausserhalb: bewilligungspflichtige Abend-/Nachtarbeit."))
    woche = arbeit_h * p["tage_pro_woche"]
    out.append(dict(
        norm="ArG Art. 9 / LMV – Wochenarbeitszeit", ok=woche <= 50,
        warn=woche > 45,
        text=f"{woche:.1f} h/Woche (ArG-Höchstarbeitszeit Bau 50 h; LMV-Jahressoll ≈ 2112 h ⇒ Ø ≈ 41–42 h, Mehrstunden ausgleichen)."))
    out.append(dict(
        norm="BAFU Baulärm-Richtlinie – Ruhezeiten", ok=p["arbeitsbeginn"] >= 7 and p["arbeitsende"] <= 19
        and p["mittag_start"] <= 12 and p["mittag_start"] + p["mittag_dauer_min"] / 60 >= 13,
        warn=p["arbeitsende"] > 17,
        text="Bauarbeiten 07–12 und 13–19 Uhr; lärmintensive Arbeiten 07–12 und 13–17 Uhr. Stadt Bern: Reglement zur Bekämpfung des Baulärms (SSSB 824.3)."))
    out.append(dict(
        norm="SVG/VRV – LKW-Nacht- und Sonntagsfahrverbot", ok=p["arbeitsbeginn"] >= 5 and p["arbeitsende"] <= 22 and p["tage_pro_woche"] <= 6,
        text="Schwere Motorwagen: Nachtfahrverbot 22–05 Uhr, Sonntagsfahrverbot."))
    return out


# --------------------------------------------------------------------------
# 3.–5. Simulation Energy Hub
# --------------------------------------------------------------------------
def simulate(p: dict, log: dict, plan: dict, target_kw: float, seed: int, detail: bool = True) -> dict:
    rng = np.random.default_rng(seed)
    wochen = int(p["dauer_wochen"])
    ndays = wochen * 7
    workday = np.array([(d % 7) < p["tage_pro_woche"] for d in range(ndays)])
    n_at = p.get("_arbeitstage")
    if n_at:  # nur so viele Arbeitstage wie die Logistik effektiv braucht
        workday &= np.cumsum(workday) <= n_at

    # Wettertypen ziehen
    ps = p["anteil_sonnig"] / 100
    pr = p["anteil_regen"] / 100
    pb = max(0.0, 1 - ps - pr)
    tot = ps + pr + pb
    wtypes = rng.choice(["sonnig", "bewoelkt", "regen"], size=ndays, p=[ps / tot, pb / tot, pr / tot])

    doy0 = SAISON_DOY[p["saison"]]
    kaelte = SAISON_KAELTE[p["saison"]] * p["winter_mehrverbrauch"]

    units = log["bagger"]
    nb = len(units)
    elm = np.array([x["antrieb"] == "elektrisch" for x in units])
    elektrisch = bool(elm.any())
    cap = np.array([float(x["batterie_kwh"]) if x["antrieb"] == "elektrisch" else 0.0 for x in units])
    emin = cap * p["bagger_soc_min"]
    pch = np.array([float(x["ladeleistung_kw"]) for x in units])
    p_leer = np.array([float(x["p_leer_kw"]) for x in units])
    p_arb = np.array([float(x["p_arbeit_kw"]) for x in units])
    eta = p["bagger_lade_eta"]
    u0 = log["bagger_auslastung"]
    cap_e = cap[elm].sum() if elektrisch else 1.0

    offgrid = p["netzmodus"] == "offgrid"
    G = 0.0 if offgrid else anschluss_kw(p["anschluss_a"], p)
    T = 0.0 if offgrid else min(target_kw, G)

    bess_cap = p["bess_kwh"]
    bess_p = p["bess_kw"] if bess_cap > 0 else 0.0
    bess_min = bess_cap * p["bess_soc_min"]
    eta_c = eta_d = math.sqrt(p["bess_eta"])
    gen_p = p["genset_kva"] * 0.8
    gen_on = False

    # E-LKW Zwischenladen
    elkw_site = (p["elkw_ladeort"] == "baustelle") and log["lkw_e"] > 0
    elkw_tag_kwh = log["elkw_defizit_tag"] * log["lkw_e"] if elkw_site else 0.0  # Summe aller E-LKW-Defizite
    elkw_pmax = p["elkw_ladepunkte"] * p["elkw_ladeleistung_kw"] if elkw_site else 0.0

    E = cap.copy()                # Bagger-Energie je Maschine
    Eb = float(bess_cap)          # Speicher-Energie
    n = ndays * STEPS
    keys = ["grund", "bagger_laden", "lkw_laden", "bess_laden", "bess_entladen", "pv", "pv_genutzt",
            "netz", "aggregat", "abregelung", "ueberlast", "bagger_zug", "bess_soc", "bagger_soc", "einspeisung",
            "unversorgt"]
    S = {k: np.zeros(n) for k in keys}

    daily = []
    work = plan["work"]
    mittag = plan["mittag"]
    praesenz = plan["praesenz"]
    s_end = step_of(p["arbeitsende"])
    s_start = step_of(p["arbeitsbeginn"])

    for d in range(ndays):
        doy = (doy0 + d) % 365 or 365
        wt = wtypes[d]
        f_mean, f_sd, _ = WETTER[wt]
        ghi = clearsky_ghi(doy, p["breitengrad"])
        noise = np.clip(f_mean + f_sd * rng.standard_normal(STEPS), 0.02, 1.0)
        # gleitende Glättung des Wetterrauschens
        noise = np.convolve(noise, np.ones(4) / 4, mode="same")
        pv = p["pv_kwp"] * ghi / 1000 * p["pv_pr"] * p["pv_neigung_gewinn"] * noise

        is_work = workday[d]
        prod_f = p["regen_produktivitaet"] if wt == "regen" else 1.0
        u = u0 * prod_f
        p_mean = (p_leer + u * (p_arb - p_leer)) * (1 + kaelte)
        stillstand = np.zeros(nb)
        lkw_rest = elkw_tag_kwh if is_work else 0.0
        work_steps_left = int(work.sum())
        gen_fuel = 0.0
        tag_zug = 0.0

        for s in range(STEPS):
            i = d * STEPS + s
            grund = (p["grundlast_tag_kw"] if (is_work and praesenz[s]) else p["grundlast_nacht_kw"])

            # Bagger: Entnahme aus eigener Batterie
            zug = 0.0
            if is_work and work[s]:
                work_steps_left -= 1
                for b in range(nb):
                    dem = max(0.0, p_mean[b] * (1 + p["bagger_lastvariabilitaet"] * rng.standard_normal()))
                    if elm[b]:
                        avail = (E[b] - emin[b]) / DT
                        take = min(dem, max(avail, 0.0))
                        if take < dem * 0.999:
                            stillstand[b] += DT * (1 - take / dem if dem > 0 else 0)
                        E[b] -= take * DT
                        zug += take
                    else:
                        zug += dem
            tag_zug += zug * DT

            # Ladewunsch Bagger (netzseitig)
            plugged = elektrisch and (not (is_work and praesenz[s]) or (p["laden_mittag"] and mittag[s] and is_work))
            req_b = np.zeros(nb)
            if plugged:
                for b in range(nb):
                    if elm[b]:
                        req_b[b] = min(pch[b], (cap[b] - E[b]) / DT / eta)

            # Ladewunsch E-LKW (über die Arbeitszeit verteilt)
            req_l = 0.0
            if lkw_rest > 1e-6 and praesenz[s] and is_work:
                remaining_steps = max(1, int(praesenz[s:].sum()))
                req_l = min(elkw_pmax, max(lkw_rest / DT / remaining_steps * 1.5, 0))
                req_l = min(req_l, lkw_rest / DT)

            flex = req_b.sum() + req_l
            pv_s = pv[s]

            # ----- Dispatch -----
            last = grund + flex
            netto = last - pv_s
            bess_c = bess_d = gen = 0.0
            curtail_flex = 0.0
            ueber = 0.0
            unv = 0.0
            if netto < 0:  # PV-Überschuss -> Speicher, Rest ab-/einspeisen
                surplus = -netto
                if bess_cap > 0:
                    bess_c = min(bess_p, surplus, (bess_cap - Eb) / DT / eta_c)
                surplus -= bess_c
                grid = 0.0
                einsp = surplus if (p["einspeisung"] and not offgrid) else 0.0
                pv_used = pv_s - surplus
                abreg = surplus - einsp
            else:
                einsp = 0.0
                abreg = 0.0
                pv_used = pv_s
                deficit = netto - T
                if deficit > 0:
                    if bess_cap > 0:
                        bess_d = min(bess_p, deficit, max(Eb - bess_min, 0) * eta_d / DT)
                        deficit -= bess_d
                    if deficit > 0 and gen_p > 0 and offgrid:
                        gen = min(gen_p, deficit)
                        deficit -= gen
                    if deficit > 0 and p["lademanagement"]:
                        curtail_flex = min(flex, deficit)
                        deficit -= curtail_flex
                    if deficit > 0 and gen_p > 0 and not offgrid:
                        gen = min(gen_p, deficit)
                        deficit -= gen
                    if deficit > 0 and offgrid:
                        c2 = min(flex - curtail_flex, deficit)
                        curtail_flex += c2
                        deficit -= c2
                        unv = max(deficit, 0.0)
                if offgrid:
                    grid = 0.0
                else:
                    grid = max(0.0, netto - bess_d - gen - curtail_flex)
                    ueber = max(0.0, grid - G)
                    headroom = T - grid
                    if bess_cap > 0 and headroom > 0 and Eb < bess_cap and bess_d == 0:
                        bess_c = min(bess_p, headroom, (bess_cap - Eb) / DT / eta_c)
                        grid += bess_c

            # Aggregat im Off-Grid lädt Speicher bei tiefem SoC (Hysterese)
            if offgrid and gen_p > 0 and bess_cap > 0:
                soc = Eb / bess_cap
                if soc < 0.25:
                    gen_on = True
                elif soc > 0.70:
                    gen_on = False
                if gen_on:
                    extra = min(gen_p - gen, (bess_cap - Eb) / DT / eta_c - bess_c, bess_p - bess_c)
                    if extra > 0:
                        gen += extra
                        bess_c += extra

            # Lieferte Ladeleistung auf Verbraucher verteilen
            delivered_flex = flex - curtail_flex
            if flex > 0:
                share = delivered_flex / flex
                got_b = req_b * share
                got_l = req_l * share
            else:
                got_b = req_b
                got_l = 0.0
            if elektrisch:
                E += got_b * DT * eta
                np.minimum(E, cap, out=E)
            lkw_rest = max(0.0, lkw_rest - got_l * DT)

            Eb += (bess_c * eta_c - bess_d / eta_d) * DT
            Eb = min(max(Eb, 0.0), bess_cap)
            gen_fuel += gen * DT * p["genset_l_kwh"]

            S["grund"][i] = grund
            S["bagger_laden"][i] = got_b.sum() if elektrisch else 0.0
            S["lkw_laden"][i] = got_l
            S["bess_laden"][i] = bess_c
            S["bess_entladen"][i] = bess_d
            S["pv"][i] = pv_s
            S["pv_genutzt"][i] = pv_used
            S["netz"][i] = grid
            S["aggregat"][i] = gen
            S["abregelung"][i] = abreg
            S["einspeisung"][i] = einsp
            S["ueberlast"][i] = ueber
            S["unversorgt"][i] = unv
            S["bagger_zug"][i] = zug
            S["bess_soc"][i] = Eb / bess_cap if bess_cap > 0 else 0.0
            S["bagger_soc"][i] = (E[elm].sum() / cap_e) if elektrisch else 0.0

        sl = slice(d * STEPS, (d + 1) * STEPS)
        daily.append(dict(
            tag=d, wochentag=d % 7, arbeitstag=bool(is_work), wetter=wt,
            netz_kwh=float(S["netz"][sl].sum() * DT), netz_peak=float(S["netz"][sl].max()),
            pv_kwh=float(S["pv"][sl].sum() * DT), pv_genutzt_kwh=float(S["pv_genutzt"][sl].sum() * DT),
            bagger_kwh=float(tag_zug), bagger_laden_kwh=float(S["bagger_laden"][sl].sum() * DT),
            lkw_laden_kwh=float(S["lkw_laden"][sl].sum() * DT),
            lkw_defizit_kwh=float(lkw_rest),
            aggregat_kwh=float(S["aggregat"][sl].sum() * DT), aggregat_l=float(gen_fuel),
            stillstand_h=float(stillstand.sum()), ueberlast_kw=float(S["ueberlast"][sl].max()),
            unversorgt_kwh=float(S["unversorgt"][sl].sum() * DT),
            bagger_soc_min=float(S["bagger_soc"][sl].min()), bess_soc_min=float(S["bess_soc"][sl].min()) if bess_cap else 0.0,
            produktivitaet=prod_f,
        ))

    res = dict(daily=daily, workday=workday.tolist(), wetter=wtypes.tolist(), G=G, T=T)
    if detail:
        res["series"] = {k: np.round(v, 2).tolist() for k, v in S.items()}
    else:
        res["series_netz_max"] = float(S["netz"].max())
    return res


def kpis_from_sim(sim: dict) -> dict:
    dd = sim["daily"]
    wd = [x for x in dd if x["arbeitstag"]]
    return dict(
        stillstand_h=sum(x["stillstand_h"] for x in dd),
        ueberlast_max=max(x["ueberlast_kw"] for x in dd),
        lkw_defizit=sum(x["lkw_defizit_kwh"] for x in dd),
        unversorgt=sum(x["unversorgt_kwh"] for x in dd),
        netz_peak=max(x["netz_peak"] for x in dd),
        netz_kwh=sum(x["netz_kwh"] for x in dd),
        pv_kwh=sum(x["pv_kwh"] for x in dd),
        pv_genutzt=sum(x["pv_genutzt_kwh"] for x in dd),
        bagger_kwh=sum(x["bagger_kwh"] for x in dd),
        bagger_laden=sum(x["bagger_laden_kwh"] for x in dd),
        lkw_laden=sum(x["lkw_laden_kwh"] for x in dd),
        aggregat_kwh=sum(x["aggregat_kwh"] for x in dd),
        aggregat_l=sum(x["aggregat_l"] for x in dd),
        tage_stillstand=sum(1 for x in dd if x["stillstand_h"] > 0.01),
        tage_ueberlast=sum(1 for x in dd if x["ueberlast_kw"] > 0.01),
        arbeitstage=len(wd),
    )


def feasible(k: dict) -> bool:
    return k["stillstand_h"] < 0.05 and k["ueberlast_max"] < 0.5 and k["lkw_defizit"] < 1 and k["unversorgt"] < 1


def find_min_target(p, log, plan, seed, n_seeds: int = 4) -> tuple[float, bool]:
    """Bisektion: kleinste Netzbezugsspitze ohne Stillstand/Überlast – robust über mehrere Wetter-Realisationen."""
    G = anschluss_kw(p["anschluss_a"], p)
    seeds = [seed + 7 * i for i in range(n_seeds)]

    def ok(T):
        return all(feasible(kpis_from_sim(simulate(p, log, plan, T, s, detail=False))) for s in seeds)

    if not ok(G):
        return G, False
    if not p["lademanagement"] and p["bess_kwh"] <= 0:
        return G, True
    lo, hi = 0.0, G
    for _ in range(10):
        mid = (lo + hi) / 2
        if ok(mid):
            hi = mid
        else:
            lo = mid
    # 5 % Planungsmarge auf das Steuerziel, begrenzt durch den Anschluss
    return min(G, hi * 1.05 + 1.0), True


# --------------------------------------------------------------------------
# 6. Ökonomie und CO2
# --------------------------------------------------------------------------
def kosten_co2(p: dict, log: dict, plan: dict, sim: dict, k: dict) -> dict:
    wochen = p["dauer_wochen"]
    at = k["arbeitstage"]
    monate = wochen * 7 / 30.4
    prod_h = plan["prod_h"]
    praes_h = plan["praesenz_h"]
    offgrid = p["netzmodus"] == "offgrid"
    kauf = p["bezugsmodell"] == "kauf"
    anteil = wochen / (p["lebensdauer_jahre"] * p["auslastung_jahr"])  # Anteil Abschreibung

    pos = []

    def add(kat, name, chf, hinweis=""):
        pos.append(dict(kategorie=kat, name=name, chf=round(float(chf), 0), hinweis=hinweis))

    # Strom
    rp = p["strom_energie_rp"] + p["strom_netz_rp"] + p["strom_abgaben_rp"]
    if not offgrid:
        add("Energie", "Netzstrom Arbeit", k["netz_kwh"] * rp / 100, f"{k['netz_kwh']:,.0f} kWh × {rp:.2f} Rp")
        # Leistungspreis: Monatsmaxima
        peaks = []
        dd = sim["daily"]
        for m0 in range(0, len(dd), 30):
            chunk = dd[m0:m0 + 30]
            frac = len(chunk) / 30.4
            peaks.append(max(x["netz_peak"] for x in chunk) * frac)
        add("Leistung", "Leistungspreis (Monatsspitzen)", sum(peaks) * p["leistungspreis"],
            f"Spitze {k['netz_peak']:.0f} kW × {p['leistungspreis']} CHF/kW/Mt")
        add("Netzanschluss", f"Bauanschluss {p['anschluss_a']} A (einmalig)",
            float(p["anschluss_einmalig"].get(str(p["anschluss_a"]), 0)))
        add("Netzanschluss", "Baustromverteiler Miete", p["verteiler_miete_woche"] * wochen)

    # Bagger (je Maschine)
    nb = p["bagger_anzahl"]
    diesel_bagger_l = 0.0
    for typ in dict.fromkeys(x["typ"] for x in log["bagger"]):
        grp = [x for x in log["bagger"] if x["typ"] == typ]
        x0 = grp[0]
        add("Maschinen", f'{len(grp)} × {x0["label"]}', len(grp) * at * x0["miete_tag"], f'{len(grp)} × {at} Tage × {x0["miete_tag"]:,.0f} CHF')
    h_masch = prod_h + 0.5
    us = log["bagger"]
    sats = sorted({x["maschinist_chf_h"] for x in us})
    add("Maschinen", f"Maschinist ({nb} Bagger)", sum(x["maschinist_chf_h"] for x in us) * h_masch * at,
        f'{nb} × {h_masch:.1f} h × {at} T × ' + (f'{sats[0]:.0f} CHF/h' if len(sats) == 1 else f'{sats[0]:.0f}–{sats[-1]:.0f} CHF/h'))
    at_ = sorted({x["antransport_chf"] for x in us})
    add("Maschinen", f"Antransport/Rücktransport ({nb} Bagger)", sum(x["antransport_chf"] for x in us),
        f'{nb} × ' + (f'{at_[0]:,.0f} CHF' if len(at_) == 1 else f'{at_[0]:,.0f}–{at_[-1]:,.0f} CHF'))
    dl = k.get("bagger_diesel_l", 0.0)
    if dl > 0:
        diesel_bagger_l = dl
        add("Treibstoff", "Diesel Bagger", dl * p["diesel_chf_l"], f"{dl:,.0f} l")

    # LKW (je Typ)
    lkw_h_tag = prod_h + 0.5  # inkl. An-/Abfahrt
    tage_lkw = at
    km_total = sum(t["km"] for t in log["typen"])
    diesel_lkw_l = 0.0
    elkw_kwh_total = 0.0
    km_d = 0.0
    for t in log["typen"]:
        if t["n"] <= 0:
            continue
        add("Transport", f'{t["n"]} × {t["label"]}', t["n"] * lkw_h_tag * tage_lkw * t["chf_h"],
            f'{t["n"]} LKW × {lkw_h_tag:.1f} h × {tage_lkw} T × {t["chf_h"]:.0f} CHF/h · {t["km"]:,.0f} km '
            f'({t["km"] / t["n"]:,.0f} km/LKW, {t["fahrten"]:,.0f} Fahrten)')
        if t["antrieb"] == "elektrisch":
            elkw_kwh_total += t["km"] * t["verbrauch_kwh_km"]
        else:
            diesel_lkw_l += t["km"] * t["diesel_l100"] / 100
            km_d += t["km"]
    # LSVA: Gesamtgewicht × km × Tarif; E-LKW mit Rabatt (bis 2030: 100 %)
    for t in log["typen"]:
        if t["n"] <= 0 or t["km"] <= 0:
            continue
        el_ = t["antrieb"] == "elektrisch"
        faktor = (1 - p["lsva_elektro_rabatt"] / 100) if el_ else 1.0
        chf = t["km"] * t["gesamtgewicht_t"] * p["lsva_rp_tkm"] / 100 * faktor
        add("Transport", f'LSVA {t["n"]} × {t["label"]}', chf,
            f'{t["km"]:,.0f} km × {t["gesamtgewicht_t"]:.0f} t × {p["lsva_rp_tkm"]:.2f} Rp/tkm'
            + (f' − {p["lsva_elektro_rabatt"]:.0f} % E-Rabatt' if el_ else " (Euro 6)"))
    if diesel_lkw_l:
        add("Treibstoff", "Diesel LKW", diesel_lkw_l * p["diesel_chf_l"], f"{diesel_lkw_l:,.0f} l, {km_d:,.0f} km")
    elkw_depot_kwh = max(0.0, elkw_kwh_total - k["lkw_laden"])
    if log["lkw_e"]:
        add("Energie", "Strom E-LKW im Depot", elkw_depot_kwh * p["strom_depot_rp"] / 100, f"{elkw_depot_kwh:,.0f} kWh")

    # Komponenten
    def komp(name, miete, capex):
        if kauf:
            add("Komponenten", f"{name} (Abschreibung)", capex * anteil, f"Anteil {anteil:.1%} von CHF {capex:,.0f}")
        else:
            add("Komponenten", f"{name} (Miete)", miete)

    if p["bess_kwh"] > 0:
        komp("Batteriespeicher", p["bess_kwh"] * p["bess_miete_kwh_woche"] * wochen, p["bess_kwh"] * p["bess_capex_kwh"])
    if p["pv_kwp"] > 0:
        komp("Mobile PV", p["pv_kwp"] * p["pv_miete_kwp_woche"] * wochen, p["pv_kwp"] * p["pv_capex_kwp"])
    if p["bess_kwh"] > 0 or p["pv_kwp"] > 0:
        add("Komponenten", "Transport/Installation Speicher/PV", p["transport_installation"])
    n_lader = p.get("bagger_anzahl_e", 0) + \
        (p["elkw_ladepunkte"] if (p["elkw_ladeort"] == "baustelle" and log["lkw_e"]) else 0)
    if n_lader:
        komp(f"Ladestationen ({n_lader} LP)", n_lader * p["lader_miete_woche"] * wochen, n_lader * p["lader_capex"])
    gen_l = k["aggregat_l"]
    if p["genset_kva"] > 0:
        add("Komponenten", "Stromaggregat Miete", p["genset_kva"] * p["genset_miete_kva_woche"] * wochen)
        preis = p["hvo_chf_l"] if p["genset_kraftstoff"] == "hvo" else p["diesel_chf_l"]
        if gen_l:
            add("Treibstoff", f"{p['genset_kraftstoff'].upper()} Aggregat", gen_l * preis, f"{gen_l:,.0f} l")

    # Eigene Positionen
    for c in p.get("custom_kosten") or []:
        try:
            betrag = float(c.get("betrag", 0))
        except (TypeError, ValueError):
            continue
        einheit = c.get("einheit", "einmalig")
        mult = {"einmalig": 1, "pro_woche": wochen, "pro_tag": at, "pro_m3": p["volumen_m3"],
                "pro_kwh": k["netz_kwh"]}.get(einheit, 1)
        add(c.get("kategorie") or "Eigene", c.get("name") or "Position", betrag * mult, einheit.replace("_", " "))

    total = sum(x["chf"] for x in pos)
    kat = {}
    for x in pos:
        kat[x["kategorie"]] = kat.get(x["kategorie"], 0) + x["chf"]

    # ---- CO2 ----
    fd = p["diesel_ttw"] + p["diesel_wtt"]
    fs = p["strom_g_kwh"] / 1000
    co2 = {}
    co2["Bagger (Diesel)"] = diesel_bagger_l * fd
    co2["Netzstrom Baustelle"] = k["netz_kwh"] * fs if not offgrid else 0.0
    if p["scope_lkw"]:
        co2["LKW Diesel"] = diesel_lkw_l * fd
        co2["E-LKW Strom Depot"] = elkw_depot_kwh * fs
    f_gen = p["hvo_kg_l"] if p["genset_kraftstoff"] == "hvo" else fd
    co2["Aggregat"] = gen_l * f_gen
    if p["graue_einbeziehen"]:
        co2["PV grau"] = k["pv_genutzt"] * p["pv_g_kwh"] / 1000
        co2["Speicher grau"] = p["bess_kwh"] * p["bess_grau_kg_kwh"] * wochen / (p["lebensdauer_jahre"] * 52)
    co2 = {a: round(b / 1000, 3) for a, b in co2.items()}  # t
    co2_total = sum(co2.values())

    # Diesel-Referenz (gleiche Logistik, alles Diesel)
    u = log["bagger_auslastung"]
    l_h = p["bagger_diesel_leerlauf_lh"] + u * (p["bagger_diesel_arbeit_lh"] - p["bagger_diesel_leerlauf_lh"])
    ref_bagger_l = nb * l_h * prod_h * at
    ref_lkw_l = km_total * p["lkw_diesel_l100"] / 100
    ref_netz_kwh = (p["grundlast_tag_kw"] * praes_h * at + p["grundlast_nacht_kw"] * (24 * wochen * 7 - praes_h * at))
    ref_co2 = (ref_bagger_l * fd + (ref_lkw_l * fd if p["scope_lkw"] else 0) + ref_netz_kwh * fs) / 1000
    ref_teile = {
        "Maschinen": nb * at * p["miete_dbagger_tag"] + nb * (prod_h + 0.5) * at * p["maschinist_chf_h"] + nb * p["antransport_chf"],
        "Transport": log["lkw"] * lkw_h_tag * tage_lkw * p["lkw_diesel_chf_h"],
        "LSVA": km_total * 32 * p["lsva_rp_tkm"] / 100,          # Diesel-Referenz: 4-Achs-Kipper 32 t, Euro 6
        "Treibstoff": (ref_bagger_l + ref_lkw_l) * p["diesel_chf_l"],
        "Energie & Netz": (ref_netz_kwh * rp / 100 + (p["grundlast_tag_kw"] * 1.3) * p["leistungspreis"] * monate
                           + p["anschluss_einmalig"].get("63", 0) + p["verteiler_miete_woche"] * wochen),
    }
    ref_kosten = sum(ref_teile.values())

    return dict(
        positionen=pos, total=round(total), kategorien=kat, chf_m3=total / p["volumen_m3"],
        co2=co2, co2_total=co2_total, co2_kg_m3=co2_total * 1000 / p["volumen_m3"],
        ref=dict(co2=ref_co2, kosten=ref_kosten, teile=ref_teile, km=km_total, diesel_l=ref_bagger_l + ref_lkw_l,
                 bagger_l=ref_bagger_l, lkw_l=ref_lkw_l, peak_kw=p["grundlast_tag_kw"],
                 # gleiche Kategorien wie das Szenario (für den Vergleich nebeneinander)
                 kat={"Transport": ref_teile["Transport"] + ref_teile["LSVA"], "Maschinen": ref_teile["Maschinen"],
                      "Treibstoff": ref_teile["Treibstoff"], "Energie": ref_teile["Energie & Netz"]},
                 co2kat={"Bagger (Diesel)": round(ref_bagger_l * fd / 1000, 3),
                         "LKW Diesel": round(ref_lkw_l * fd / 1000, 3) if p["scope_lkw"] else 0.0,
                         "Netzstrom Baustelle": round(ref_netz_kwh * fs / 1000, 3)}),
        co2_reduktion=1 - co2_total / ref_co2 if ref_co2 > 0 else 0,
        # CO2-Vermeidungskosten: Mehrkosten ggü. Diesel-Referenz pro vermiedener Tonne (None, wenn keine Einsparung)
        vermeidung_chf_t=((total - ref_kosten) / (ref_co2 - co2_total)) if (ref_co2 - co2_total) > 0.1 else None,
        co2_vermieden_t=ref_co2 - co2_total,
        diesel_l=diesel_bagger_l + diesel_lkw_l + (gen_l if p["genset_kraftstoff"] == "diesel" else 0),
        km_total=km_total, elkw_kwh_total=elkw_kwh_total, elkw_depot_kwh=elkw_depot_kwh,
    )


# --------------------------------------------------------------------------
# Hauptfunktion
# --------------------------------------------------------------------------
# ---------------------------------------------------------------- Diesel-Zwilling (Referenz)
_BAGGER_ZWILLING = {"generic_e30": "generic_d30", "generic_e14": "cat_323"}   # sonst: Liebherr R 924 (≈ 24 t)
_LKW_ZWILLING = {26: "kipper3_diesel", 32: "kipper4_diesel", 40: "sattel_diesel"}


def diesel_zwilling(user_params: dict | None) -> dict:
    """Gleiche Baustelle, gleiches Bauprogramm und gleiche Flotte – jedes E-Fahrzeug durch den Diesel-Typ
    derselben Klasse ersetzt; Bauanschluss 63 A ohne PV, Speicher oder Aggregat."""
    q = copy.deepcopy(user_params or {})
    p = merge_params(q)
    bf = []
    for row in p.get("bagger_flotte") or []:
        base = BAGGER_KATALOG.get(row.get("typ"), {})
        typ = row.get("typ") if base.get("antrieb") == "diesel" else _BAGGER_ZWILLING.get(row.get("typ"), "liebherr_r924")
        r = {"typ": typ, "anzahl": row.get("anzahl", 1)}
        for k in ("maschinist_chf_h", "antransport_chf"):
            if row.get(k) not in (None, ""):
                r[k] = row[k]
        bf.append(r)
    lf = []
    for row in p.get("lkw_flotte") or []:
        base = LKW_KATALOG.get(row.get("typ"), {})
        if base.get("antrieb") == "diesel":
            lf.append(dict(row))
            continue
        gg = _num(row.get("gesamtgewicht_t"), base.get("gesamtgewicht_t", 32))
        typ = _LKW_ZWILLING[min(_LKW_ZWILLING, key=lambda g: abs(g - gg))]
        lf.append({"typ": typ, "anzahl": row.get("anzahl", 0)})
    q.update(bagger_flotte=bf or None, lkw_flotte=lf or None, netzmodus="netz", anschluss_a=63,
             pv_kwp=0, bess_kwh=0, bess_kw=0, genset_kva=0, spitzenziel_kw=0)
    return {k: v for k, v in q.items() if v is not None}


def run(user_params: dict | None, robust: bool = True, _zwilling: bool = False) -> dict:
    p = derive_fleet(merge_params(user_params))
    plan = tagesplan(p)
    arbeitstage = int(p["dauer_wochen"] * p["tage_pro_woche"])
    log = logistik(p, plan["prod_h"], arbeitstage)
    p_plan = p
    # Effektive Bauzeit aus der Logistik (z.B. bei manuell gewählter LKW-Zahl)
    p = dict(p, _arbeitstage=log["arbeitstage_eff"],
             dauer_wochen=max(1, math.ceil(log["arbeitstage_eff"] / p["tage_pro_woche"])))
    seed = int(p["seed"])
    offgrid = p["netzmodus"] == "offgrid"
    G = anschluss_kw(p["anschluss_a"], p)

    hinweise = []
    if offgrid:
        target, ok = 0.0, True
    elif p["spitzenziel_kw"] > 0:
        target, ok = min(p["spitzenziel_kw"], G), True
    else:
        target, ok = find_min_target(p, log, plan, seed)
        if not ok:
            hinweise.append(("warn", "Mit dem gewählten Anschluss ist der Betrieb nicht ohne Stillstand/Überlast möglich."))

    sim = simulate(p, log, plan, target, seed, detail=True)
    k = kpis_from_sim(sim)

    # Diesel-Bagger Liter (für Kosten)
    u = log["bagger_auslastung"]
    l_h = p["bagger_diesel_leerlauf_lh"] + u * (p["bagger_diesel_arbeit_lh"] - p["bagger_diesel_leerlauf_lh"])
    k["bagger_kwh_diesel_l"] = p["bagger_anzahl"] * l_h * plan["prod_h"] * k["arbeitstage"]
    k["bagger_diesel_l"] = sum((x["diesel_leer_lh"] + u * (x["diesel_lh"] - x["diesel_leer_lh"])) * plan["prod_h"] * k["arbeitstage"]
                               for x in log["bagger"] if x["antrieb"] == "diesel")

    ok_sim = feasible(k)
    peak = k["netz_peak"]
    # Anschlussempfehlung
    need = peak * (1 + p["reserve_anschluss"])
    empf_a = next((a for a in ANSCHLUSS_STUFEN if anschluss_kw(a, p) >= need), ANSCHLUSS_STUFEN[-1])
    if not offgrid and anschluss_kw(empf_a, p) < need:
        hinweise.append(("warn", "Spitzenlast übersteigt 630 A – Trafostation/Mittelspannung prüfen."))

    eco = kosten_co2(p, log, plan, sim, k)
    # Referenz = Diesel-Zwilling, mit demselben Modell gerechnet (statt Näherungsformel)
    if _zwilling:
        z_eco, z_k = eco, k
    else:
        z = run(diesel_zwilling(user_params), robust=False, _zwilling=True)
        z_eco, z_k = z["eco"], z["kpi"]
    zb = float(z_k.get("bagger_diesel_l", 0))
    zk = z_eco["kategorien"]
    z_lsva = sum(x["chf"] for x in z_eco["positionen"] if x["name"].startswith("LSVA"))
    teile = {"Maschinen": zk.get("Maschinen", 0), "Transport": zk.get("Transport", 0) - z_lsva, "LSVA": z_lsva,
             "Treibstoff": zk.get("Treibstoff", 0),
             "Energie & Netz": sum(zk.get(c, 0) for c in ("Energie", "Leistung", "Netzanschluss", "Komponenten"))}
    eco["ref"] = dict(kosten=z_eco["total"], co2=float(z_eco["co2_total"]), teile=teile,
                      kat=dict(z_eco["kategorien"]), co2kat=dict(z_eco["co2"]), km=z_eco["km_total"],
                      diesel_l=float(z_eco["diesel_l"]), bagger_l=zb, lkw_l=float(z_eco["diesel_l"]) - zb,
                      peak_kw=float(z_k["netz_peak"]), lkw=z.get("logistik", {}).get("lkw") if not _zwilling else log["lkw"])
    rc = eco["ref"]["co2"]
    eco["co2_reduktion"] = 1 - float(eco["co2_total"]) / rc if rc > 0 else 0
    eco["vermeidung_chf_t"] = ((eco["total"] - eco["ref"]["kosten"]) / (rc - float(eco["co2_total"]))) if (rc - float(eco["co2_total"])) > 0.1 else None
    eco["co2_vermieden_t"] = rc - float(eco["co2_total"])

    # Typischer Tag: Arbeitstag mit medianem Netzbezug (bzw. Bagger-Ladeenergie)
    wd = [x for x in sim["daily"] if x["arbeitstag"]]
    key = "netz_kwh" if not offgrid else "bagger_laden_kwh"
    srt = sorted(wd, key=lambda x: x[key])
    typ_tag = srt[len(srt) // 2]["tag"] if srt else 0
    max_tag = max(sim["daily"], key=lambda x: x["netz_peak"] if not offgrid else x["aggregat_kwh"])["tag"]

    # Robustheit (Monte Carlo)
    mc = None
    if robust:
        runs = []
        for r in range(int(p["mc_laeufe"])):
            s = simulate(p, log, plan, target, seed + 1000 + r, detail=False)
            kk = kpis_from_sim(s)
            runs.append(dict(peak=kk["netz_peak"], stillstand=kk["stillstand_h"], netz_kwh=kk["netz_kwh"],
                             aggregat_l=kk["aggregat_l"], pv=kk["pv_genutzt"], ok=feasible(kk),
                             unversorgt=kk["unversorgt"], lkw_defizit=kk["lkw_defizit"],
                             bess_soc_min=min(x["bess_soc_min"] for x in s["daily"]) if p["bess_kwh"] else None))
        def q(vals, qq):
            return float(np.percentile(vals, qq)) if vals else 0.0
        mc = dict(
            n=len(runs), anteil_ok=sum(r["ok"] for r in runs) / len(runs),
            peak=[q([r["peak"] for r in runs], x) for x in (5, 50, 95)],
            stillstand=[q([r["stillstand"] for r in runs], x) for x in (5, 50, 95)],
            netz_kwh=[q([r["netz_kwh"] for r in runs], x) for x in (5, 50, 95)],
            aggregat_l=[q([r["aggregat_l"] for r in runs], x) for x in (5, 50, 95)],
            runs=runs,
        )

    # Hinweise
    if log["volumen_geometrie"] and abs(log["volumen_geometrie"] - p["volumen_m3"]) / p["volumen_m3"] > 0.15:
        hinweise.append(("info", f"Volumen aus Geometrie ({log['volumen_geometrie']:,.0f} m³) weicht >15 % vom Aushubvolumen ab."))
    if log["tage_noetig"] > log["tage_geplant"] * 1.001:
        hinweise.append(("warn", f"Logistik-Engpass ({log['engpass']}): {log['arbeitstage_eff']} statt {log['tage_geplant']} Arbeitstage nötig"
                                 + (f" (optimal wären {log['lkw_benoetigt']} LKW)." if log["lkw_manuell"] else ".")))
    elif log["lkw_manuell"] and log["arbeitstage_eff"] < log["tage_geplant"]:
        hinweise.append(("info", f"Mit {log['lkw']} LKW früher fertig: {log['arbeitstage_eff']} statt {log['tage_geplant']} Arbeitstage."))
    if log["lkw_manuell"] and log["lkw_auslastung"] < 0.9:
        hinweise.append(("info", f"LKW warten an der Baustelle: Flotte nur zu {log['lkw_auslastung']:.0%} ausgelastet "
                                 f"(Engpass {'Ladestellen' if log['kap_bagger_h'] <= log['kap_zufahrt_h'] else 'Zufahrt'})."))
    if log["lkw_e"] and not log["elkw_reicht"]:
        hinweise.append(("info" if p["elkw_ladeort"] == "baustelle" else "warn",
                         f"E-LKW brauchen {log['e_bedarf_elkw_tag']:.0f} kWh/Tag > nutzbare Batterie – Zwischenladen nötig."))
    if k["stillstand_h"] > 0.05:
        hinweise.append(("warn", f"Bagger-Stillstand wegen leerer Batterie: {k['stillstand_h']:.1f} h über die Bauzeit."))
    if p["bagger_antrieb"] == "elektrisch":
        e_tag = (p["bagger_p_leerlauf_kw"] + u * (p["bagger_p_arbeit_kw"] - p["bagger_p_leerlauf_kw"])) * plan["prod_h"]
        if e_tag > min(x["batterie_kwh"] for x in log["bagger"] if x["antrieb"] == "elektrisch") * (1 - p["bagger_soc_min"]):
            hinweise.append(("info", f"Tagesbedarf pro Bagger ≈ {e_tag:.0f} kWh > nutzbare Batterie – Zwischenladen erforderlich."))
    if eco["co2_reduktion"] > 0:
        hinweise.append(("ok", f"CO₂-Reduktion ggü. Diesel-Referenz: {eco['co2_reduktion']:.0%}."))

    regen_tage = sum(1 for x in sim["daily"] if x["arbeitstag"] and x["wetter"] == "regen")
    tage_mit_wetter = log["tage_noetig"] + regen_tage * (1 - p["regen_produktivitaet"])

    return dict(
        params=dict(p_plan, wochen_eff=p["dauer_wochen"]),
        plan=dict(prod_h=plan["prod_h"], praesenz_h=plan["praesenz_h"], pausen=plan["pausen"],
                  work=plan["work"].astype(int).tolist(), pause=plan["pause"].astype(int).tolist()),
        compliance=compliance(p, plan),
        logistik=log,
        sim=dict(daily=sim["daily"], series=sim["series"], G=sim["G"], T=sim["T"],
                 typ_tag=typ_tag, max_tag=max_tag),
        kpi=dict(k, feasible=ok_sim, anschluss_kw=G, ziel_kw=target, empf_anschluss_a=empf_a,
                 empf_anschluss_kw=anschluss_kw(empf_a, p), tage_mit_wetter=tage_mit_wetter,
                 autarkie=(k["pv_genutzt"] / (k["pv_genutzt"] + k["netz_kwh"] + k["aggregat_kwh"]))
                 if (k["pv_genutzt"] + k["netz_kwh"] + k["aggregat_kwh"]) > 0 else 0),
        eco=eco, mc=mc,
        hinweise=[dict(level=a, text=b) for a, b in hinweise],
    )


# --------------------------------------------------------------------------
# Dimensionierung (Sweeps)
# --------------------------------------------------------------------------
def sweep(user_params: dict | None) -> dict:
    base = merge_params(user_params)
    out_bess = []
    sizes = [0, 100, 200, 300, 400, 600, 800, 1000, 1400]
    crate = 0.5
    offgrid = base["netzmodus"] == "offgrid"
    for kwh in sizes:
        pp = dict(base, bess_kwh=kwh, bess_kw=kwh * crate, mc_laeufe=5)
        if not offgrid:
            # kleinsten zulässigen Anschluss je Speichergrösse suchen
            best = None
            for a in ANSCHLUSS_STUFEN:
                r = run(dict(pp, anschluss_a=a, spitzenziel_kw=0), robust=False)
                if r["kpi"]["feasible"]:
                    best = r
                    break
            if best is None:
                best = r
            out_bess.append(dict(bess_kwh=kwh, bess_kw=kwh * crate, anschluss_a=best["params"]["anschluss_a"],
                                 peak=best["kpi"]["netz_peak"], kosten=best["eco"]["total"],
                                 co2=best["eco"]["co2_total"], ok=best["kpi"]["feasible"]))
        else:
            r = run(pp, robust=False)
            out_bess.append(dict(bess_kwh=kwh, bess_kw=kwh * crate, peak=0, kosten=r["eco"]["total"],
                                 co2=r["eco"]["co2_total"], ok=r["kpi"]["feasible"],
                                 aggregat_l=r["kpi"]["aggregat_l"], unversorgt=r["kpi"]["unversorgt"]))
    ok = [x for x in out_bess if x["ok"]]
    best = min(ok, key=lambda x: x["kosten"]) if ok else None

    out_a = []
    if not offgrid:
        for a in ANSCHLUSS_STUFEN:
            r = run(dict(base, anschluss_a=a, spitzenziel_kw=0, mc_laeufe=5), robust=False)
            out_a.append(dict(anschluss_a=a, kw=anschluss_kw(a, base), ok=r["kpi"]["feasible"],
                              peak=r["kpi"]["netz_peak"], kosten=r["eco"]["total"],
                              stillstand=r["kpi"]["stillstand_h"]))
    return dict(bess=out_bess, best=best, anschluss=out_a, crate=crate)


def meta():
    from params import GROUPS, PARAMS, PRESET_SCENARIOS, SUBGROUPS, PHASES
    from params import BAGGER_FELDER, LKW_FELDER
    return dict(groups=GROUPS, params=PARAMS, subgroups=SUBGROUPS, phases=PHASES, presets=PRESET_SCENARIOS, bagger_presets=BAGGER_PRESETS,
                bagger_katalog=BAGGER_KATALOG, lkw_katalog=LKW_KATALOG, bagger_felder=BAGGER_FELDER, lkw_felder=LKW_FELDER,
                lkw_presets=LKW_PRESETS, strom_co2_presets=STROM_CO2_PRESETS, anschluss_stufen=ANSCHLUSS_STUFEN)
