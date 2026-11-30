"""
Parameterschema des E-Baustellen-Planers.

Jeder Parameter hat: key, Gruppe, Label, Einheit, Typ, Default, Min/Max/Step,
primary (Hauptparameter ja/nein), Hilfetext und Quelle/Annahme.
Das Frontend rendert die Eingabemaske vollständig aus diesem Schema.
"""

GROUPS = [
    {"id": "baustelle", "label": "Baustelle", "icon": "site",
     "desc": "Geometrie der Baugrube, Material und Platzverhältnisse"},
    {"id": "ablauf", "label": "Bauablauf", "icon": "clock",
     "desc": "Bauzeit, Arbeitszeiten und Pausen (ArG / LMV / Baulärm-Richtlinie)"},
    {"id": "bagger", "label": "Bagger", "icon": "excavator",
     "desc": "Anzahl, Antrieb, Batterie und Leistungsaufnahme der Aushubbagger"},
    {"id": "lkw", "label": "Transport", "icon": "truck",
     "desc": "Abtransport des Aushubs: LKW-Typ, Distanz, Umlauf"},
    {"id": "energie", "label": "Energie", "icon": "bolt",
     "desc": "Energiesystem der Baustelle – Komponente wählen und ein-/ausschalten"},
    {"id": "wetter", "label": "Wetter", "icon": "sun",
     "desc": "Saison und Verteilung der Wettertypen"},
    {"id": "kosten", "label": "Kosten", "icon": "chf",
     "desc": "Kostenblock wählen: Strom, Treibstoff, Fahrzeuge, Anlagen, eigene Positionen"},
    {"id": "co2", "label": "CO₂", "icon": "leaf",
     "desc": "Emissionsfaktoren und Systemgrenze"},
]

# Standard-Anschlussgrössen (A) und Annahmen für einmalige Anschlusskosten (CHF)
ANSCHLUSS_STUFEN = [63, 125, 160, 250, 400, 630]

BAGGER_PRESETS = {
    "volvo_ec230e": {
        "label": "Volvo EC230 Electric (Gen. 2, ~23 t)",
        "bagger_batterie_kwh": 450, "bagger_ladeleistung_kw": 150,
        "quelle": "Volvo CE / Equipment World 2025: 450 kWh, 600 V, 7–8 h Laufzeit. Ladeleistung DC: Annahme.",
    },
    "liebherr_r920e_hc": {
        "label": "Liebherr R 920 G8-E High Capacity (~22 t)",
        "bagger_batterie_kwh": 282, "bagger_ladeleistung_kw": 150,
        "quelle": "Liebherr bauma 2025: 188/282 kWh, bis 150 kW DC bzw. 44 kW AC.",
    },
    "liebherr_r920e_std": {
        "label": "Liebherr R 920 G8-E Standard (~22 t)",
        "bagger_batterie_kwh": 188, "bagger_ladeleistung_kw": 44,
        "quelle": "Liebherr bauma 2025: 188 kWh, 44 kW AC-Laden.",
    },
    "generic_25t": {
        "label": "Generisch 25 t (Annahme)",
        "bagger_batterie_kwh": 350, "bagger_ladeleistung_kw": 100,
        "quelle": "Annahme, interpoliert aus Herstellerangaben 20–30 t.",
    },
}

LKW_PRESETS = {
    "earocs400": {"label": "Mercedes eArocs 400 8×4 (414 kWh)", "elkw_batterie_kwh": 414,
                  "quelle": "Mercedes-Benz Trucks / bauma 2025: 2×207 kWh, bis 200 km."},
    "volvo_fmx_e": {"label": "Volvo FMX Electric (540 kWh)", "elkw_batterie_kwh": 540,
                    "quelle": "Volvo Trucks: 180–540 kWh, bis 300 km."},
    "designwerk": {"label": "Designwerk Kipper (Volvo-Basis, ~500 kWh, Annahme)", "elkw_batterie_kwh": 500,
                   "quelle": "Designwerk (CH) baut auf Volvo FM/FMX; Kapazität Annahme."},
}

STROM_CO2_PRESETS = {
    "ch_mix": {"label": "CH-Verbrauchermix (BFE 2026, 94 g/kWh)", "value": 94},
    "kbob": {"label": "CH-Verbrauchermix KBOB inkl. Vorkette (~125 g/kWh, Annahme)", "value": 125},
    "oeko": {"label": "Zertifizierter Ökostrom CH (~20 g/kWh)", "value": 20},
    "eu_mix": {"label": "ENTSO-E Mix (~280 g/kWh)", "value": 280},
}



# --------------------------------------------------------------------------
# Fahrzeugkatalog (Flotten werden aus einzelnen Katalogeinträgen zusammengestellt)
# q: "H" = Herstellerangabe (Batterie/Laden), "A" = Annahme/Richtwert. Leistungs- und Kostenwerte sind Annahmen.
# --------------------------------------------------------------------------
BAGGER_KATALOG = {
    "volvo_ec230e":   {"label": "Volvo EC230 Electric", "klasse": "23 t", "antrieb": "elektrisch", "batterie_kwh": 450, "ladeleistung_kw": 150,
                       "p_arbeit_kw": 52, "p_leer_kw": 6, "m3h": 75, "diesel_lh": 0, "diesel_leer_lh": 0, "miete_tag": 1100, "q": "H",
                       "quelle": "Volvo CE / Equipment World 2025: 450 kWh, 600 V, 7–8 h Laufzeit; DC-Ladeleistung Annahme"},
    "liebherr_r920e_hc": {"label": "Liebherr R 920 G8-E High Capacity", "klasse": "22 t", "antrieb": "elektrisch", "batterie_kwh": 282, "ladeleistung_kw": 150,
                       "p_arbeit_kw": 50, "p_leer_kw": 6, "m3h": 72, "diesel_lh": 0, "diesel_leer_lh": 0, "miete_tag": 1050, "q": "H",
                       "quelle": "Liebherr bauma 2025: 282 kWh, bis 150 kW DC"},
    "liebherr_r920e": {"label": "Liebherr R 920 G8-E Standard", "klasse": "22 t", "antrieb": "elektrisch", "batterie_kwh": 188, "ladeleistung_kw": 44,
                       "p_arbeit_kw": 50, "p_leer_kw": 6, "m3h": 72, "diesel_lh": 0, "diesel_leer_lh": 0, "miete_tag": 950, "q": "H",
                       "quelle": "Liebherr bauma 2025: 188 kWh, 44 kW AC"},
    "komatsu_pc210e": {"label": "Komatsu PC210LCE-11", "klasse": "21 t", "antrieb": "elektrisch", "batterie_kwh": 451, "ladeleistung_kw": 150,
                       "p_arbeit_kw": 48, "p_leer_kw": 6, "m3h": 70, "diesel_lh": 0, "diesel_leer_lh": 0, "miete_tag": 1100, "q": "A",
                       "quelle": "Richtwert nach Herstellerkommunikation (ca. 450 kWh); im Einzelfall prüfen"},
    "sany_sy215e":    {"label": "SANY SY215E", "klasse": "22 t", "antrieb": "elektrisch", "batterie_kwh": 422, "ladeleistung_kw": 120,
                       "p_arbeit_kw": 50, "p_leer_kw": 6, "m3h": 72, "diesel_lh": 0, "diesel_leer_lh": 0, "miete_tag": 950, "q": "A",
                       "quelle": "Richtwert (ca. 420 kWh); im Einzelfall prüfen"},
    "generic_e30":    {"label": "E-Raupenbagger 30 t (generisch)", "klasse": "30 t", "antrieb": "elektrisch", "batterie_kwh": 550, "ladeleistung_kw": 200,
                       "p_arbeit_kw": 62, "p_leer_kw": 7, "m3h": 95, "diesel_lh": 0, "diesel_leer_lh": 0, "miete_tag": 1400, "q": "A",
                       "quelle": "Annahme, extrapoliert aus MDPI WEVJ 2026 (35 t ≈ 52 kWh/h Mittel)"},
    "generic_e14":    {"label": "E-Mobilbagger 14 t (generisch)", "klasse": "14 t", "antrieb": "elektrisch", "batterie_kwh": 260, "ladeleistung_kw": 80,
                       "p_arbeit_kw": 32, "p_leer_kw": 4, "m3h": 45, "diesel_lh": 0, "diesel_leer_lh": 0, "miete_tag": 750, "q": "A",
                       "quelle": "Annahme (Klasse 10–20 t, vgl. HSLU-Praxisbericht 2026)"},
    "liebherr_r924":  {"label": "Liebherr R 924 (Diesel)", "klasse": "24 t", "antrieb": "diesel", "batterie_kwh": 0, "ladeleistung_kw": 0,
                       "p_arbeit_kw": 52, "p_leer_kw": 6, "m3h": 75, "diesel_lh": 15, "diesel_leer_lh": 3, "miete_tag": 700, "q": "H",
                       "quelle": "Liebherr Telematik R 924: Flottenmittel 11–12 l/h inkl. Leerlauf"},
    "cat_323":        {"label": "Caterpillar 323 (Diesel)", "klasse": "23 t", "antrieb": "diesel", "batterie_kwh": 0, "ladeleistung_kw": 0,
                       "p_arbeit_kw": 52, "p_leer_kw": 6, "m3h": 75, "diesel_lh": 14.5, "diesel_leer_lh": 3, "miete_tag": 700, "q": "A",
                       "quelle": "Richtwert Verbrauch 23-t-Klasse"},
    "komatsu_pc240":  {"label": "Komatsu PC240LC (Diesel)", "klasse": "25 t", "antrieb": "diesel", "batterie_kwh": 0, "ladeleistung_kw": 0,
                       "p_arbeit_kw": 55, "p_leer_kw": 6, "m3h": 80, "diesel_lh": 16, "diesel_leer_lh": 3.2, "miete_tag": 750, "q": "A",
                       "quelle": "Richtwert Verbrauch 25-t-Klasse"},
    "generic_d30":    {"label": "Diesel-Raupenbagger 30 t (generisch)", "klasse": "30 t", "antrieb": "diesel", "batterie_kwh": 0, "ladeleistung_kw": 0,
                       "p_arbeit_kw": 62, "p_leer_kw": 7, "m3h": 95, "diesel_lh": 19, "diesel_leer_lh": 3.5, "miete_tag": 900, "q": "A",
                       "quelle": "Annahme"},
}

LKW_KATALOG = {
    "kipper4_diesel": {"label": "4-Achs-Kipper Diesel 32 t", "gesamtgewicht_t": 32, "antrieb": "diesel", "nutzlast_t": 18, "volumen_m3": 12, "batterie_kwh": 0,
                       "verbrauch_kwh_km": 0, "diesel_l100": 32, "chf_h": 125, "q": "A", "quelle": "Standard 8×4-Kipper, Verbrauch Annahme Mischbetrieb"},
    "kipper3_diesel": {"label": "3-Achs-Kipper Diesel 26 t", "gesamtgewicht_t": 26, "antrieb": "diesel", "nutzlast_t": 13, "volumen_m3": 9, "batterie_kwh": 0,
                       "verbrauch_kwh_km": 0, "diesel_l100": 28, "chf_h": 115, "q": "A", "quelle": "Annahme"},
    "sattel_diesel":  {"label": "Sattelkipper Diesel 40 t", "gesamtgewicht_t": 40, "antrieb": "diesel", "nutzlast_t": 25, "volumen_m3": 20, "batterie_kwh": 0,
                       "verbrauch_kwh_km": 0, "diesel_l100": 38, "chf_h": 140, "q": "A", "quelle": "Annahme; Zufahrt/Platz prüfen"},
    "earocs400":      {"label": "Mercedes eArocs 400 8×4", "gesamtgewicht_t": 32, "antrieb": "elektrisch", "nutzlast_t": 17, "volumen_m3": 12, "batterie_kwh": 414,
                       "verbrauch_kwh_km": 1.2, "diesel_l100": 0, "chf_h": 150, "q": "H", "quelle": "Mercedes-Benz Trucks / bauma 2025: 2×207 kWh, bis 200 km; Verbrauch 1.2 kWh/km Annahme"},
    "volvo_fmx_e":    {"label": "Volvo FMX Electric 8×4", "gesamtgewicht_t": 32, "antrieb": "elektrisch", "nutzlast_t": 16, "volumen_m3": 12, "batterie_kwh": 540,
                       "verbrauch_kwh_km": 1.2, "diesel_l100": 0, "chf_h": 155, "q": "H", "quelle": "Volvo Trucks: 180–540 kWh, bis 300 km"},
    "designwerk_8x4": {"label": "Designwerk Kipper 8×4 (CH)", "gesamtgewicht_t": 32, "antrieb": "elektrisch", "nutzlast_t": 16, "volumen_m3": 12, "batterie_kwh": 500,
                       "verbrauch_kwh_km": 1.2, "diesel_l100": 0, "chf_h": 155, "q": "A", "quelle": "Designwerk (Volvo-Basis, CH); Kapazität Annahme"},
    "renault_ctech_e": {"label": "Renault E-Tech C 8×4", "gesamtgewicht_t": 32, "antrieb": "elektrisch", "nutzlast_t": 16, "volumen_m3": 12, "batterie_kwh": 540,
                       "verbrauch_kwh_km": 1.2, "diesel_l100": 0, "chf_h": 150, "q": "A", "quelle": "Richtwert (Plattform wie Volvo FMX)"},
    "scania_bev_8x4": {"label": "Scania BEV Kipper 8×4", "gesamtgewicht_t": 32, "antrieb": "elektrisch", "nutzlast_t": 16, "volumen_m3": 12, "batterie_kwh": 468,
                       "verbrauch_kwh_km": 1.2, "diesel_l100": 0, "chf_h": 150, "q": "A", "quelle": "Richtwert; im Einzelfall prüfen"},
    "ekipper_270":    {"label": "E-Kipper kleine Batterie 270 kWh", "gesamtgewicht_t": 32, "antrieb": "elektrisch", "nutzlast_t": 18, "volumen_m3": 12, "batterie_kwh": 270,
                       "verbrauch_kwh_km": 1.2, "diesel_l100": 0, "chf_h": 145, "q": "A", "quelle": "Annahme (Variante mit Zwischenladen)"},
    "esattel":        {"label": "E-Sattelkipper 40 t", "gesamtgewicht_t": 40, "antrieb": "elektrisch", "nutzlast_t": 24, "volumen_m3": 20, "batterie_kwh": 600,
                       "verbrauch_kwh_km": 1.2, "diesel_l100": 0, "chf_h": 165, "q": "A", "quelle": "Annahme (z.B. eActros 600 mit Kippauflieger)"},
}

BAGGER_FELDER = [("batterie_kwh", "Batterie", "kWh", 10), ("ladeleistung_kw", "Laden", "kW", 1), ("p_arbeit_kw", "Leistung Arbeit", "kW", 1),
                 ("p_leer_kw", "Leerlauf", "kW", 0.5), ("m3h", "Ladeleistung", "m³/h", 5), ("diesel_lh", "Diesel Arbeit", "l/h", 0.5),
                 ("miete_tag", "Kosten", "CHF/Tag", 50), ("maschinist_chf_h", "Maschinist", "CHF/h", 5),
                 ("antransport_chf", "Antransport", "CHF", 250)]
LKW_FELDER = [("nutzlast_t", "Nutzlast", "t", 0.5), ("volumen_m3", "Mulde", "m³", 0.5), ("batterie_kwh", "Batterie", "kWh", 10),
              ("verbrauch_kwh_km", "Verbrauch", "kWh/km", 0.05), ("diesel_l100", "Diesel", "l/100 km", 1), ("chf_h", "Kosten inkl. Fahrer", "CHF/h", 5),
              ("gesamtgewicht_t", "Gesamtgewicht (LSVA)", "t", 1)]

def P(key, group, label, default, unit="", typ="number", mn=None, mx=None, step=None,
      primary=False, help="", source="", options=None):
    return {"key": key, "group": group, "label": label, "default": default, "unit": unit,
            "type": typ, "min": mn, "max": mx, "step": step, "primary": primary,
            "help": help, "source": source, "options": options}


PARAMS = [
    # ---------------- Baustelle ----------------
    P("volumen_m3", "baustelle", "Aushubvolumen (fest)", 18000, "m³", mn=1000, mx=100000, step=500, primary=True,
      help="Gesamtes Aushubvolumen im gewachsenen (festen) Zustand.",
      source="Projektvorgabe Bsp. Wankdorf: ca. 18'000 m³"),
    P("laenge_m", "baustelle", "Länge Baugrube", 92, "m", mn=10, mx=400, step=1, primary=True,
      help="Länge der Baugrube (für Plausibilisierung des Volumens und PV-Fläche)."),
    P("breite_m", "baustelle", "Breite Baugrube", 45, "m", mn=10, mx=300, step=1, primary=True),
    P("tiefe_m", "baustelle", "Tiefe Aushub", 4.4, "m", mn=1, mx=30, step=0.1, primary=True,
      help="Mittlere Aushubtiefe. Volumen aus Geometrie = L × B × T (Böschungen vernachlässigt)."),
    P("installationsflaeche_m2", "baustelle", "Installationsfläche um die Baustelle", 900, "m²", mn=0, mx=10000, step=50,
      primary=True, help="Verfügbare Fläche für Container, Ladeplatz, Speicher, mobile PV."),
    P("zufahrten", "baustelle", "Ein-/Ausfahrten Baulogistik", 1, "Stk", mn=1, mx=4, step=1, primary=True,
      help="Anzahl unabhängiger Zu-/Wegfahrten. Begrenzt den LKW-Durchsatz."),
    P("lkw_warteplaetze", "baustelle", "Lade-/Warteplätze für LKW", 2, "Stk", mn=1, mx=6, step=1, primary=True,
      help="Wie viele LKW gleichzeitig beim Bagger stehen bzw. warten können (typisch 2–3)."),
    P("dichte_t_m3", "baustelle", "Rohdichte Aushub (fest)", 2.0, "t/m³", mn=1.4, mx=2.4, step=0.05,
      help="Kies/Moräne Bern typ. 1.9–2.2 t/m³.", source="Annahme, Literaturwerte Erdbau"),
    P("auflockerung", "baustelle", "Auflockerungsfaktor", 1.25, "–", mn=1.0, mx=1.6, step=0.01,
      help="Volumenzunahme beim Lösen (lose / fest).", source="Annahme, Erdbau-Richtwerte 1.15–1.35"),
    P("durchsatz_pro_zufahrt", "baustelle", "Max. LKW-Durchsatz pro Zufahrt", 20, "LKW/h", mn=4, mx=60, step=1,
      help="Begrenzung durch Verkehrsführung, Ein-/Ausfahrt, Reinigung (Radwaschanlage)."),
    P("breitengrad", "baustelle", "Breitengrad Standort", 46.96, "°", mn=45.8, mx=47.8, step=0.01,
      help="Bern-Wankdorf ≈ 46.96° N (für PV-Ertrag)."),

    # ---------------- Bauablauf ----------------
    P("dauer_wochen", "ablauf", "Bauzeit Aushub", 6, "Wochen", mn=1, mx=40, step=1, primary=True,
      source="Projektvorgabe: ca. 6 Wochen geplant"),
    P("tage_pro_woche", "ablauf", "Arbeitstage pro Woche", 5, "Tage", mn=4, mx=6, step=1, primary=True,
      help="Samstagsarbeit nur mit Bewilligung; LKW-Sonntagsfahrverbot."),
    P("arbeitsbeginn", "ablauf", "Arbeitsbeginn", 7.0, "Uhr", mn=5, mx=10, step=0.25, primary=True,
      help="Baulärm-Richtlinie BAFU: lärmige Arbeiten ab 07:00. ArG Art. 10: Tagesarbeit 06–20 Uhr."),
    P("arbeitsende", "ablauf", "Arbeitsende", 17.0, "Uhr", mn=14, mx=21, step=0.25, primary=True,
      help="BAFU: Bauarbeiten bis 19:00, lärmintensive Arbeiten bis 17:00."),
    P("mittag_start", "ablauf", "Mittagspause Beginn", 12.0, "Uhr", mn=11, mx=13, step=0.25, primary=True,
      help="BAFU-Baulärmrichtlinie: Mittagsruhe 12–13 Uhr."),
    P("mittag_dauer_min", "ablauf", "Mittagspause Dauer", 60, "min", mn=30, mx=90, step=15, primary=True),
    P("znueni", "ablauf", "Znüni-Pause (09:00, 15 min)", True, "", typ="bool",
      help="Im Bauhauptgewerbe üblich (LMV); erfüllt zusammen mit Mittag ArG Art. 15."),
    P("zvieri", "ablauf", "Zvieri-Pause (15:00, 15 min)", False, "", typ="bool"),
    P("ruest_min", "ablauf", "Rüst-/Wartungszeit pro Tag", 30, "min", mn=0, mx=90, step=5,
      help="Tägliche Kontrolle, Schmierung, Umsetzen — Bagger steht, Grundlast läuft."),

    # ---------------- Bagger ----------------
    P("bagger_flotte", "bagger", "Bagger-Flotte", [{"typ": "volvo_ec230e", "anzahl": 2}], "", typ="fleet_bagger", primary=True,
      help="Bagger einzeln aus dem Katalog wählen; Spezifikationen pro Zeile anpassbar.",
      source="Projektvorgabe: 2 × 25 t E-Bagger"),
    P("bagger_anzahl", "bagger", "Anzahl Bagger", 2, "Stk", mn=1, mx=6, step=1, primary=True,
      source="Projektvorgabe: 2 × 25 t E-Bagger"),
    P("bagger_antrieb", "bagger", "Antrieb", "elektrisch", "", typ="select", primary=True,
      options=[{"value": "elektrisch", "label": "Batterieelektrisch"}, {"value": "diesel", "label": "Diesel"}]),
    P("bagger_preset", "bagger", "Modell (Vorlage)", "volvo_ec230e", "", typ="select", primary=True,
      options=[{"value": k, "label": v["label"]} for k, v in BAGGER_PRESETS.items()],
      help="Füllt Batteriegrösse und Ladeleistung mit Herstellerangaben."),
    P("bagger_batterie_kwh", "bagger", "Batteriekapazität pro Bagger", 450, "kWh", mn=50, mx=800, step=10, primary=True),
    P("bagger_ladeleistung_kw", "bagger", "Ladeleistung pro Bagger", 150, "kW", mn=11, mx=350, step=1, primary=True,
      help="Max. Ladeleistung des Ladepunktes/Bagger (das Minimum gilt)."),
    P("bagger_p_arbeit_kw", "bagger", "Leistung im Arbeitsbetrieb", 52, "kW", mn=15, mx=150, step=1,
      help="Mittlere Leistungsaufnahme während aktivem Graben/Laden.",
      source="Abgeleitet aus MDPI WEVJ 2026: 17 t ≈ 28 kWh/h, 35 t ≈ 52 kWh/h (Mittel inkl. ~30 % Leerlauf)"),
    P("bagger_p_leerlauf_kw", "bagger", "Leistung im Leerlauf/Warten", 6, "kW", mn=0, mx=20, step=0.5,
      help="Hydraulik-Standby, Klima, Elektronik beim Warten auf LKW."),
    P("bagger_m3h", "bagger", "Ladeleistung Bagger (fest)", 75, "m³/h", mn=20, mx=200, step=5,
      help="Spielzeitbasierte Leistung bei 100 % Auslastung, ca. 1.3 m³ Löffel, 20–25 s Spiel.",
      source="Annahme Erdbau-Leistungsrechnung"),
    P("bagger_lastvariabilitaet", "bagger", "Lastvariabilität (σ)", 0.15, "–", mn=0, mx=0.5, step=0.01,
      help="Relative Streuung der 15-min-Mittelleistung (Bodenart, Fahrer, Hindernisse)."),
    P("bagger_soc_min", "bagger", "Minimaler Ladezustand", 0.10, "–", mn=0.0, mx=0.4, step=0.01),
    P("bagger_lade_eta", "bagger", "Ladewirkungsgrad", 0.93, "–", mn=0.8, mx=0.99, step=0.01),
    P("laden_mittag", "bagger", "Zwischenladen in der Mittagspause", True, "", typ="bool", primary=True,
      help="Bagger wird in der Mittagspause eingesteckt (Gelegenheitsladen)."),
    P("bagger_diesel_arbeit_lh", "bagger", "Diesel-Referenzbagger: Arbeit", 15, "l/h", mn=5, mx=40, step=0.5,
      source="Liebherr R 924 Telematik-Flottenmittel 11–12 l/h (inkl. Leerlauf)"),
    P("bagger_diesel_leerlauf_lh", "bagger", "Diesel-Referenzbagger: Leerlauf", 3, "l/h", mn=0, mx=8, step=0.5),

    # ---------------- Transport ----------------
    P("lkw_flotte", "lkw", "LKW-Flotte", [{"typ": "esattel", "anzahl": 8}], "", typ="fleet_lkw", primary=True,
      help="LKW-Typen einzeln wählen; Spezifikationen pro Zeile anpassbar."),
    P("lkw_auto", "lkw", "Anzahl automatisch (optimal)", True, "", typ="bool", primary=True,
      help="Ein: die Flottengrösse wird passend zum Bauprogramm berechnet, das Mischverhältnis der Typen bleibt. Aus: die eingegebenen Anzahlen gelten."),
    P("lkw_anteil_elektrisch", "lkw", "Anteil E-LKW", 0, "%", mn=0, mx=100, step=10, primary=True,
      help="Anteil batterieelektrischer Kipper an der Transportflotte."),
    P("lkw_anzahl", "lkw", "Anzahl LKW (0 = automatisch optimal)", 0, "Stk", mn=0, mx=40, step=1, primary=True,
      help="0: Das Tool wählt die Flotte passend zum Bauprogramm. Eine feste Zahl ist erlaubt, auch wenn sie nicht optimal ist: weniger LKW verlängern die Bauzeit, mehr LKW verkürzen sie (bis zum Engpass Ladestellen/Zufahrt) oder warten."),
    P("lkw_nutzlast_t", "lkw", "Nutzlast pro LKW", 18, "t", mn=8, mx=32, step=0.5, primary=True,
      help="4-Achs-Kipper (32 t GG): ca. 17–19 t Nutzlast."),
    P("lkw_volumen_m3", "lkw", "Muldenvolumen", 12, "m³", mn=5, mx=25, step=0.5, primary=True,
      help="Volumen der Mulde (loses Material)."),
    P("distanz_km", "lkw", "Distanz zur Deponie (einfach)", 15, "km", mn=1, mx=80, step=1, primary=True,
      help="Annahme für Deponie/Kieswerk in der Region Bern."),
    P("geschwindigkeit_kmh", "lkw", "Mittlere Fahrgeschwindigkeit", 32, "km/h", mn=10, mx=70, step=1,
      help="Stadtverkehr Bern + Agglomeration."),
    P("entlade_min", "lkw", "Abkippen/Wartezeit Deponie", 10, "min", mn=2, mx=40, step=1),
    P("rangier_min", "lkw", "Rangieren/Wechsel beim Bagger", 3, "min", mn=0, mx=15, step=0.5),
    P("lkw_diesel_l100", "lkw", "Diesel-Referenz-LKW Verbrauch", 32, "l/100 km", mn=25, mx=70, step=1,
      source="Annahme 4-Achs-Kipper Mischbetrieb beladen/leer"),
    P("elkw_preset", "lkw", "E-LKW Modell (Vorlage)", "earocs400", "", typ="select",
      options=[{"value": k, "label": v["label"]} for k, v in LKW_PRESETS.items()]),
    P("elkw_batterie_kwh", "lkw", "E-LKW Batteriekapazität", 414, "kWh", mn=100, mx=800, step=10),
    P("elkw_verbrauch_kwh_km", "lkw", "E-LKW Verbrauch", 1.2, "kWh/km", mn=0.8, mx=3.0, step=0.05,
      source="Annahme; schwere E-Kipper 1.2–1.8 kWh/km (Mischbetrieb)"),
    P("elkw_ladeort", "lkw", "Ladeort E-LKW", "depot", "", typ="select",
      options=[{"value": "depot", "label": "Depot (nachts, nicht auf Baustelle)"},
               {"value": "baustelle", "label": "Zwischenladen auf Baustelle"}],
      help="Bei 'Baustelle' wird das Tagesdefizit tagsüber auf der Baustelle nachgeladen."),
    P("elkw_ladeleistung_kw", "lkw", "Ladeleistung pro E-LKW-Ladepunkt", 150, "kW", mn=22, mx=400, step=1),
    P("elkw_ladepunkte", "lkw", "Anzahl E-LKW-Ladepunkte Baustelle", 1, "Stk", mn=0, mx=6, step=1),

    # ---------------- Energie ----------------
    P("netzmodus", "energie", "Versorgungsart", "netz", "", typ="select", primary=True,
      options=[{"value": "netz", "label": "Netzanschluss"}, {"value": "offgrid", "label": "Off-Grid (Insel)"}]),
    P("anschluss_a", "energie", "Netzanschluss (Absicherung)", 125, "A", typ="select", primary=True,
      options=[{"value": a, "label": f"{a} A  (≈ {round(3**0.5*400*a/1000)} kVA)"} for a in ANSCHLUSS_STUFEN],
      help="Typische Bauanschlüsse: CEE 63/125 A, Verteiler 160/250/400 A. 3×400 V."),
    P("lademanagement", "energie", "Lastmanagement / Smart Charging", True, "", typ="bool", primary=True,
      help="Ladeleistungen werden so gesteuert, dass das Spitzenziel nicht überschritten wird."),
    P("spitzenziel_kw", "energie", "Spitzenlast-Ziel (0 = automatisch)", 0, "kW", mn=0, mx=500, step=5, primary=True,
      help="0: Tool sucht die minimal mögliche Netzbezugsspitze ohne Stillstand."),
    P("pv_kwp", "energie", "PV-Leistung", 0, "kWp", mn=0, mx=300, step=5, primary=True,
      help="z.B. auf Containerdächern, Bauzaun oder Solar-Trailer."),
    P("bess_kwh", "energie", "Speicher-Energie", 0, "kWh", mn=0, mx=3000, step=10, primary=True),
    P("bess_kw", "energie", "Speicher-Leistung", 0, "kW", mn=0, mx=1500, step=5, primary=True),
    P("genset_kva", "energie", "Aggregat-Leistung", 0, "kVA", mn=0, mx=800, step=10, primary=True,
      help="Nur für Off-Grid/Backup; läuft, wenn PV + Speicher nicht reichen."),
    P("genset_kraftstoff", "energie", "Kraftstoff Aggregat", "hvo", "", typ="select",
      options=[{"value": "diesel", "label": "Diesel"}, {"value": "hvo", "label": "HVO"}]),
    P("genset_l_kwh", "energie", "Spez. Verbrauch Aggregat", 0.30, "l/kWh", mn=0.2, mx=0.5, step=0.01),
    P("cosphi", "energie", "Leistungsfaktor cos φ", 0.95, "–", mn=0.8, mx=1.0, step=0.01),
    P("spannung_v", "energie", "Netzspannung (verkettet)", 400, "V", mn=230, mx=690, step=10),
    P("grundlast_tag_kw", "energie", "Grundlast Arbeitszeit", 12, "kW", mn=0, mx=200, step=1,
      help="Container/Büro, Beleuchtung, Kleingeräte, Wasserhaltung (Pumpen)."),
    P("grundlast_nacht_kw", "energie", "Grundlast ausserhalb Arbeitszeit", 5, "kW", mn=0, mx=100, step=1,
      help="Wasserhaltung, Sicherheitsbeleuchtung, Heizung Container."),
    P("bess_eta", "energie", "Speicher-Wirkungsgrad (Roundtrip)", 0.90, "–", mn=0.7, mx=0.98, step=0.01),
    P("bess_soc_min", "energie", "Speicher min. SoC", 0.10, "–", mn=0, mx=0.5, step=0.01),
    P("pv_pr", "energie", "PV Performance Ratio", 0.80, "–", mn=0.6, mx=0.9, step=0.01),
    P("pv_neigung_gewinn", "energie", "PV Ausrichtungsfaktor", 1.0, "–", mn=0.6, mx=1.2, step=0.01,
      help="1.0 = flach/leicht geneigt; <1 vertikal am Bauzaun."),
    P("reserve_anschluss", "energie", "Sicherheitsreserve Anschluss", 0.15, "–", mn=0, mx=0.5, step=0.01,
      help="Aufschlag auf die simulierte Spitze für die Anschlussempfehlung."),
    P("einspeisung", "energie", "PV-Rückspeisung ins Netz erlaubt", False, "", typ="bool"),

    # ---------------- Wetter ----------------
    P("saison", "wetter", "Saison (Start Aushub)", "fruehling", "", typ="select", primary=True,
      options=[{"value": "winter", "label": "Winter (Jan)"}, {"value": "fruehling", "label": "Frühling (Apr)"},
               {"value": "sommer", "label": "Sommer (Jul)"}, {"value": "herbst", "label": "Herbst (Okt)"}]),
    P("anteil_sonnig", "wetter", "Anteil sonnige Tage", 35, "%", mn=0, mx=100, step=5, primary=True),
    P("anteil_regen", "wetter", "Anteil Regentage", 25, "%", mn=0, mx=100, step=5, primary=True,
      help="Rest = bewölkt. Regen reduziert Produktivität und PV."),
    P("regen_produktivitaet", "wetter", "Produktivität an Regentagen", 0.80, "–", mn=0.3, mx=1.0, step=0.05),
    P("winter_mehrverbrauch", "wetter", "Mehrverbrauch bei Kälte", 0.12, "–", mn=0, mx=0.4, step=0.01,
      help="Batterie-/Kabinenheizung im Winter; Übergangszeit halber Wert."),
    P("mc_laeufe", "wetter", "Monte-Carlo-Läufe (Robustheit)", 20, "Stk", mn=5, mx=200, step=5),
    P("seed", "wetter", "Zufalls-Seed", 42, "", mn=0, mx=9999, step=1),

    # ---------------- Kosten ----------------
    P("strom_energie_rp", "kosten", "Strom Energiepreis", 13.0, "Rp/kWh", mn=5, mx=50, step=0.1, primary=True,
      source="Annahme Geschäftskunde 2026"),
    P("strom_netz_rp", "kosten", "Netznutzung Arbeit", 5.45, "Rp/kWh", mn=0, mx=20, step=0.05,
      source="ewb Business 2026 Normaltarif 5.45 Rp/kWh"),
    P("strom_abgaben_rp", "kosten", "Abgaben, Netzzuschlag, SDL", 3.9, "Rp/kWh", mn=0, mx=10, step=0.1,
      source="Annahme (Netzzuschlag 2.3 + Abgaben/SDL)"),
    P("leistungspreis", "kosten", "Leistungspreis", 18.0, "CHF/kW/Mt", mn=0, mx=40, step=0.5, primary=True,
      source="ewb Business 2026: 18 CHF/kW/Monat"),
    P("maschinist_chf_h", "kosten", "Maschinist (Baggerführer)", 95, "CHF/h", mn=0, mx=200, step=5, primary=True,
      help="Lohnkosten inkl. Sozialleistungen pro Stunde und Bagger; Arbeitszeit = produktive Zeit + 0.5 h.",
      source="Annahme (Regiesatz Maschinist Bauhauptgewerbe CH ca. 85–110 CHF/h)"),
    P("antransport_chf", "kosten", "Antransport/Rücktransport pro Bagger", 3000, "CHF", mn=0, mx=20000, step=250, primary=True,
      help="Tieflader-Transport zur Baustelle und zurück, inkl. Bewilligung; einmalig pro Maschine.",
      source="Annahme (Tieflader ca. 1'200–2'000 CHF pro Fahrt)"),
    P("lsva_rp_tkm", "kosten", "LSVA-Tarif Euro 6 (Kat. III)", 2.39, "Rp/tkm", mn=0, mx=5, step=0.01, primary=True,
      help="Leistungsabhängige Schwerverkehrsabgabe: Gesamtgewicht × gefahrene km in der Schweiz (beladen und leer).",
      source="BAZG / LSVA-Tarif ab 2025: Kat. III (Euro 6) 2.39 Rp/tkm; Euro 6 soll 2029 in Kat. II wechseln"),
    P("lsva_elektro_rabatt", "kosten", "LSVA-Rabatt E-LKW", 100, "%", mn=0, mx=100, step=5, primary=True,
      help="E-LKW sind bis Ende 2030 befreit (100 %); ab 2031 Rabatt von mind. 70 %, ab 2036 voller Tarif.",
      source="LSVA-Reform 2026 (Parlament / BAZG): Befreiung E-LKW bis 2030"),
    P("strom_depot_rp", "kosten", "Strompreis Depot (E-LKW)", 30.0, "Rp/kWh", mn=5, mx=60, step=0.5),
    P("diesel_chf_l", "kosten", "Dieselpreis", 2.20, "CHF/l", mn=1.0, mx=3.5, step=0.05, primary=True),
    P("hvo_chf_l", "kosten", "HVO-Preis", 2.40, "CHF/l", mn=1.0, mx=4.0, step=0.05),
    P("miete_ebagger_tag", "kosten", "E-Bagger Maschinenkosten", 1100, "CHF/Tag", mn=200, mx=4000, step=50, primary=True,
      help="Miete/Maschinenkostensatz ohne Fahrer und Energie.",
      source="Annahme; Praxisbericht HSLU: Anschaffung 1.5–2× Diesel"),
    P("miete_dbagger_tag", "kosten", "Diesel-Bagger Maschinenkosten", 700, "CHF/Tag", mn=200, mx=4000, step=50, primary=True),
    P("lkw_diesel_chf_h", "kosten", "Diesel-LKW inkl. Fahrer (ohne Treibstoff)", 125, "CHF/h", mn=60, mx=300, step=5),
    P("lkw_e_chf_h", "kosten", "E-LKW inkl. Fahrer (ohne Strom)", 150, "CHF/h", mn=60, mx=300, step=5),
    P("anschluss_einmalig", "kosten", "Netzanschluss einmalig (je Stufe)",
      {"63": 2500, "125": 5000, "160": 7500, "250": 12000, "400": 22000, "630": 40000}, "CHF", typ="table",
      help="Anschlussgebühr, Kabelzug, Abnahme. Stark EVU- und ortsabhängig.", source="Annahme"),
    P("verteiler_miete_woche", "kosten", "Baustromverteiler Miete", 250, "CHF/Woche", mn=0, mx=2000, step=10),
    P("bezugsmodell", "kosten", "Bezugsmodell Speicher/PV/Lader", "miete", "", typ="select", primary=True,
      options=[{"value": "miete", "label": "Miete"}, {"value": "kauf", "label": "Kauf (Abschreibung)"}]),
    P("bess_miete_kwh_woche", "kosten", "Speicher Miete", 5.0, "CHF/kWh/Woche", mn=0, mx=30, step=0.5),
    P("bess_capex_kwh", "kosten", "Speicher Investition", 550, "CHF/kWh", mn=100, mx=2000, step=10),
    P("pv_miete_kwp_woche", "kosten", "PV Miete", 12, "CHF/kWp/Woche", mn=0, mx=60, step=1),
    P("pv_capex_kwp", "kosten", "PV Investition (mobil)", 1300, "CHF/kWp", mn=300, mx=4000, step=50),
    P("lader_miete_woche", "kosten", "Ladestation Miete pro Ladepunkt", 700, "CHF/Woche", mn=0, mx=5000, step=50),
    P("lader_capex", "kosten", "Ladestation Investition pro Ladepunkt", 80000, "CHF", mn=0, mx=300000, step=1000,
      source="Praxisbericht HSLU 2026: Schnelllader ≥20 t ca. CHF 80'000"),
    P("genset_miete_kva_woche", "kosten", "Aggregat Miete", 3.0, "CHF/kVA/Woche", mn=0, mx=20, step=0.5),
    P("lebensdauer_jahre", "kosten", "Nutzungsdauer Kaufkomponenten", 10, "Jahre", mn=3, mx=25, step=1),
    P("auslastung_jahr", "kosten", "Einsatzwochen pro Jahr (Kauf)", 40, "Wochen", mn=10, mx=52, step=1,
      help="Für die anteilige Abschreibung auf dieses Projekt."),
    P("transport_installation", "kosten", "Transport/Installation Speicher+PV", 3000, "CHF", mn=0, mx=50000, step=500),
    P("custom_kosten", "kosten", "Eigene Kostenpositionen", [], "", typ="custom",
      help="Beliebige Zusatzpositionen: einmalig, pro Woche, pro Arbeitstag, pro m³ oder pro kWh."),

    # ---------------- CO2 ----------------
    P("strom_co2_preset", "co2", "Strommix (Vorlage)", "oeko", "", typ="select", primary=True,
      options=[{"value": k, "label": v["label"]} for k, v in STROM_CO2_PRESETS.items()]),
    P("strom_g_kwh", "co2", "Emissionsfaktor Strom", 20, "g CO₂e/kWh", mn=0, mx=600, step=1, primary=True,
      source="Standard: zertifizierter Ökostrom CH ~20 g/kWh (Annahme, inkl. Lebenszyklus). Alternative: CH-Verbrauchermix 94 g/kWh (BFE 2026)"),
    P("diesel_ttw", "co2", "Diesel direkt (Tank-to-Wheel)", 2.65, "kg CO₂e/l", mn=2.4, mx=2.8, step=0.01, primary=True,
      source="Verbrennung fossiler Diesel, IPCC/BAFU ca. 2.65 kg/l"),
    P("diesel_wtt", "co2", "Diesel Vorkette (Well-to-Tank)", 0.40, "kg CO₂e/l", mn=0, mx=1.0, step=0.01,
      source="BFE Energieetikette 2026: 0.40 kg CO₂/l"),
    P("hvo_kg_l", "co2", "HVO gesamt", 0.55, "kg CO₂e/l", mn=0, mx=3, step=0.05,
      source="Annahme; −70 bis −90 % ggü. Diesel je nach Rohstoff"),
    P("pv_g_kwh", "co2", "PV graue Emissionen", 40, "g CO₂e/kWh", mn=0, mx=150, step=1,
      source="Annahme LCA PV 30–50 g/kWh"),
    P("bess_grau_kg_kwh", "co2", "Speicher graue Emissionen", 70, "kg CO₂e/kWh", mn=0, mx=200, step=5,
      help="Herstellung, anteilig auf Projektdauer verteilt.", source="Annahme LFP 50–100 kg/kWh"),
    P("graue_einbeziehen", "co2", "Graue Emissionen Speicher/PV einbeziehen", True, "", typ="bool"),
    P("scope_lkw", "co2", "Transport in Systemgrenze", True, "", typ="bool", primary=True),
]

# Bauphasen: nur «Aushub» ist im Prototyp berechnet, die übrigen sind als Struktur vorbereitet
PHASES = [
    {"id": "aushub", "bereich": "Tiefbau", "label": "Aushub", "status": "aktiv",
     "desc": "Baugrube ausheben und Material abtransportieren: Bagger, Kipper-LKW, Ladeinfrastruktur.",
     "topics": [["site", "Baustelle", "Baugrube, Material, Zufahrten"], ["clock", "Bauablauf", "Bauzeit, Arbeitszeit, Pausen"],
                ["excavator", "Bagger", "Flotte, Batterie, Leistung"], ["truck", "Transport", "Kipper, Route, Umlauf"],
                ["bolt", "Energie", "Netz, EMS, PV, Speicher, Aggregat"], ["sun", "Wetter", "Saison, Wettertypen"],
                ["chf", "Kosten", "Tarife, Mieten, Anlagen"], ["leaf", "CO₂", "Faktoren, Systemgrenze"]]},
    {"id": "sicherung", "bereich": "Tiefbau", "label": "Verbau", "status": "geplant",
     "desc": "Baugrubensicherung (Spezialtiefbau) vor/während dem Aushub: Bohrpfähle, Mikropfähle, Anker, Jet-Grouting, Wasserhaltung.",
     "topics": [["site", "Baugrube", "Verbauart, Pfahl-/Ankeranzahl, Tiefen"], ["clock", "Bauablauf", "Takt je Bohrgerät, Schichten"],
                ["drill", "Bohrgeräte", "Bohrgerät, Ankerbohrgerät (el./Diesel), Leistung"], ["pump", "Wasserhaltung", "Pumpen 24 h, Brunnen, Filter"],
                ["bolt", "Energie", "Netz, EMS, PV, Speicher, Aggregat"], ["sun", "Wetter", "Saison, Grundwasser"],
                ["chf", "Kosten", "Geräte, Energie, Material"], ["leaf", "CO₂", "Faktoren, Zement/Stahl optional"]]},
    {"id": "rohbau", "bereich": "Hochbau", "label": "Rohbau", "status": "geplant",
     "desc": "Tragwerk erstellen: Turmdrehkran, Betonlogistik (Fahrmischer, Pumpe), Schalung, Bewehrung.",
     "topics": [["building", "Gebäude", "BGF, Geschosse, Betonvolumen"], ["clock", "Bauablauf", "Geschosstakt, Betoniertage"],
                ["crane", "Kran", "Turmdrehkran el. (30–60 kW), Hübe/Tag"], ["mixer", "Betonlogistik", "Fahrmischer, Pumpe, Werk-Distanz"],
                ["bolt", "Energie", "Netz, EMS, PV, Speicher; Kranspitzen"], ["sun", "Wetter", "Wind (Kranstillstand), Winterbau"],
                ["chf", "Kosten", "Kran, Pumpe, Energie"], ["leaf", "CO₂", "Faktoren, Transportbeton"]]},
    {"id": "ausbau", "bereich": "Hochbau", "label": "Ausbau", "status": "geplant",
     "desc": "Innenausbau und Gebäudetechnik: Bauheizung/Trocknung, Kleingeräte, Bauaufzug, Materiallogistik.",
     "topics": [["building", "Gebäude", "Geschossfläche, Gewerke, Etappen"], ["clock", "Bauablauf", "Gewerkefolge, Arbeitszeit"],
                ["tools", "Geräte", "Kleingeräte, Bauaufzug, Bauheizung"], ["truck", "Logistik", "Materialanlieferung, Lieferfenster"],
                ["bolt", "Energie", "Netz, EMS, Wärme/Trocknung"], ["sun", "Wetter", "Heiztage, Lüftung"],
                ["chf", "Kosten", "Energie, Geräte, Logistik"], ["leaf", "CO₂", "Strom, Wärme, Transporte"]]},
]

# Untergruppen der Energie-Gruppe (Sub-Icons im Panel)
SUBGROUPS = {
    "energie": [
        {"id": "netz", "title": "Netzanschluss", "label": "Netz", "icon": "plug",
         "desc": "Netzanschluss beim Verteilnetzbetreiber (z.B. ewb) – oder Off-Grid-Betrieb ohne Netz. Inkl. Grundlast der Baustelleneinrichtung.",
         "enable": None},
        {"id": "ems", "title": "Energiemanagement (EMS)", "label": "EMS", "icon": "cpu",
         "desc": "Energiemanagement: Lastmanagement / Smart Charging verteilt die Ladeleistung, damit die Netzspitze tief bleibt.",
         "enable": {"label": "Lastmanagement (EMS) aktiv", "bool": "lademanagement"}},
        {"id": "pv", "title": "Mobile PV", "label": "PV", "icon": "panel",
         "desc": "Mobile PV-Anlage auf Containerdächern, am Bauzaun oder als Solar-Trailer.",
         "enable": {"label": "Mobile PV einsetzen", "on": {"pv_kwp": 60}}},
        {"id": "bess", "title": "Batteriespeicher", "label": "Batterie", "icon": "battery",
         "desc": "Stationärer Batteriespeicher für Peak Shaving am Netz oder als Hauptquelle im Off-Grid-Betrieb.",
         "enable": {"label": "Batteriespeicher einsetzen", "on": {"bess_kwh": 300, "bess_kw": 150}}},
        {"id": "gen", "title": "Stromaggregat", "label": "Aggregat", "icon": "engine",
         "desc": "Stromaggregat (Diesel oder HVO) als Backup oder für Off-Grid, wenn PV und Speicher nicht reichen.",
         "enable": {"label": "Stromaggregat einsetzen", "on": {"genset_kva": 100}}},
    ],
    "kosten": [
        {"id": "strom", "label": "Strom", "icon": "bolt", "title": "Strom & Netzanschluss",
         "desc": "Arbeitspreis, Netznutzung, Abgaben, Leistungspreis sowie einmalige Anschlusskosten und Verteiler-Miete.",
         "enable": None},
        {"id": "treibstoff", "label": "Treibstoff", "icon": "fuel", "title": "Diesel & HVO",
         "desc": "Treibstoffpreise für Diesel-Bagger, Diesel-LKW und das Stromaggregat.", "enable": None},
        {"id": "fahrzeuge", "label": "Fahrzeuge", "icon": "truck", "title": "Fahrzeuge & LSVA",
         "desc": "Maschinen- und LKW-Sätze werden pro Fahrzeug in der Flotte festgelegt. Hier: Maschinist, Antransport und LSVA.",
         "enable": None},
        {"id": "komponenten", "label": "Anlagen", "icon": "battery", "title": "Speicher, PV, Lader, Aggregat",
         "desc": "Miete pro Woche oder Kauf mit anteiliger Abschreibung auf das Projekt.", "enable": None},
        {"id": "eigene", "label": "Eigene", "icon": "plus", "title": "Eigene Kostenpositionen",
         "desc": "Beliebige Zusatzpositionen, z.B. Radwaschanlage, Verkehrsdienst, Messkonzept.", "enable": None},
    ],
}
_SUB_KOSTEN = {
    "strom_energie_rp": "strom", "strom_netz_rp": "strom", "strom_abgaben_rp": "strom", "leistungspreis": "strom",
    "strom_depot_rp": "strom", "anschluss_einmalig": "strom", "verteiler_miete_woche": "strom",
    "diesel_chf_l": "treibstoff", "hvo_chf_l": "treibstoff",
    "maschinist_chf_h": "fahrzeuge", "antransport_chf": "fahrzeuge", "lsva_rp_tkm": "fahrzeuge", "lsva_elektro_rabatt": "fahrzeuge", "miete_ebagger_tag": "fahrzeuge", "miete_dbagger_tag": "fahrzeuge", "lkw_diesel_chf_h": "fahrzeuge", "lkw_e_chf_h": "fahrzeuge",
    "bezugsmodell": "komponenten", "bess_miete_kwh_woche": "komponenten", "bess_capex_kwh": "komponenten",
    "pv_miete_kwp_woche": "komponenten", "pv_capex_kwp": "komponenten", "lader_miete_woche": "komponenten",
    "lader_capex": "komponenten", "genset_miete_kva_woche": "komponenten", "lebensdauer_jahre": "komponenten",
    "auslastung_jahr": "komponenten", "transport_installation": "komponenten",
    "custom_kosten": "eigene",
}
# nur Miete- bzw. nur Kaufparameter zeigen
_MODELL = {"bess_miete_kwh_woche": "miete", "pv_miete_kwp_woche": "miete", "lader_miete_woche": "miete",
           "genset_miete_kva_woche": "miete", "bess_capex_kwh": "kauf", "pv_capex_kwp": "kauf", "lader_capex": "kauf",
           "lebensdauer_jahre": "kauf", "auslastung_jahr": "kauf"}
_SUB = {
    "netzmodus": "netz", "anschluss_a": "netz", "cosphi": "netz", "spannung_v": "netz", "reserve_anschluss": "netz",
    "grundlast_tag_kw": "netz", "grundlast_nacht_kw": "netz",
    "lademanagement": "ems", "spitzenziel_kw": "ems",
    "pv_kwp": "pv", "pv_pr": "pv", "pv_neigung_gewinn": "pv", "einspeisung": "pv",
    "bess_kwh": "bess", "bess_kw": "bess", "bess_eta": "bess", "bess_soc_min": "bess",
    "genset_kva": "gen", "genset_kraftstoff": "gen", "genset_l_kwh": "gen",
}
def _sg(i, label, icon, title, desc):
    return {"id": i, "label": label, "icon": icon, "title": title, "desc": desc, "enable": None}


SUBGROUPS.update({
    "baustelle": [
        _sg("grube", "Baugrube", "cube", "Baugrube & Volumen", "Aushubvolumen und Geometrie der Baugrube."),
        _sg("material", "Material", "layers", "Aushubmaterial", "Rohdichte und Auflockerung bestimmen Masse und Ladung pro LKW."),
        _sg("platz", "Zufahrt", "gate", "Zufahrten & Platz", "Ein-/Ausfahrten, LKW-Lade-/Warteplätze und Installationsfläche."),
        _sg("standort", "Standort", "pin", "Standort", "Geografische Lage für den PV-Ertrag."),
    ],
    "ablauf": [
        _sg("bauzeit", "Bauzeit", "calendar", "Bauzeit", "Dauer der Aushubphase und Arbeitstage pro Woche."),
        _sg("arbeitszeit", "Arbeitszeit", "clock", "Arbeitszeit", "Arbeitsbeginn und -ende gemäss ArG und Baulärm-Richtlinie, tägliche Rüstzeit."),
        _sg("pausen", "Pausen", "coffee", "Pausen", "Mittagspause, Znüni und Zvieri (ArG Art. 15, LMV). Pausen sind Ladefenster."),
    ],
    "bagger": [
        _sg("flotte", "Flotte", "excavator", "Bagger-Flotte", "Anzahl, Antrieb und Modell der Aushubbagger."),
        _sg("batterie", "Batterie", "battery", "Batterie & Laden", "Batteriekapazität, Ladeleistung und Ladestrategie der E-Bagger."),
        _sg("leistung", "Leistung", "gauge", "Leistung & Produktivität", "Leistungsaufnahme im Arbeits- und Leerlaufbetrieb, Ladeleistung in m³/h."),
        _sg("diesel", "Diesel", "fuel", "Diesel-Referenz", "Dieselverbrauch für Diesel-Bagger und die Diesel-Referenz."),
    ],
    "lkw": [
        _sg("flotte", "Flotte", "truck", "LKW-Flotte", "Anzahl LKW, Anteil E-LKW, Nutzlast und Muldenvolumen."),
        _sg("route", "Route", "route", "Route & Umlauf", "Distanz zur Deponie, Geschwindigkeit, Kipp- und Rangierzeiten."),
        _sg("elkw", "E-LKW", "plug", "E-LKW & Laden", "Batterie, Verbrauch und Ladeort der E-LKW."),
        _sg("diesel", "Diesel", "fuel", "Diesel-LKW", "Verbrauch der Diesel-LKW."),
    ],
    "wetter": [
        _sg("saison", "Saison", "calendar", "Saison", "Startzeitpunkt des Aushubs – bestimmt Sonnenstand und Kälteeinfluss."),
        _sg("wetter", "Wetter", "cloud", "Wettertypen", "Anteile sonniger und regnerischer Tage, Einfluss auf Produktivität und Verbrauch."),
        _sg("robust", "Robustheit", "dice", "Robustheit", "Anzahl Monte-Carlo-Läufe und Zufalls-Seed."),
    ],
    "co2": [
        _sg("strom", "Strom", "bolt", "Strom-Emissionsfaktor", "Emissionsfaktor des bezogenen Stroms (Strommix)."),
        _sg("treibstoff", "Treibstoff", "fuel", "Diesel & HVO", "Emissionsfaktoren Diesel (direkt + Vorkette) und HVO."),
        _sg("grenze", "Systemgrenze", "frame", "Systemgrenze", "Was in der Bilanz zählt: Transport, graue Emissionen von PV und Speicher."),
    ],
})
_SUB.update({
    "volumen_m3": "grube", "laenge_m": "grube", "breite_m": "grube", "tiefe_m": "grube",
    "dichte_t_m3": "material", "auflockerung": "material",
    "zufahrten": "platz", "lkw_warteplaetze": "platz", "durchsatz_pro_zufahrt": "platz", "installationsflaeche_m2": "platz",
    "breitengrad": "standort",
    "dauer_wochen": "bauzeit", "tage_pro_woche": "bauzeit",
    "arbeitsbeginn": "arbeitszeit", "arbeitsende": "arbeitszeit", "ruest_min": "arbeitszeit",
    "mittag_start": "pausen", "mittag_dauer_min": "pausen", "znueni": "pausen", "zvieri": "pausen",
    "bagger_anzahl": "flotte", "bagger_antrieb": "flotte", "bagger_preset": "flotte",
    "bagger_batterie_kwh": "batterie", "bagger_ladeleistung_kw": "batterie", "bagger_soc_min": "batterie",
    "bagger_lade_eta": "batterie", "laden_mittag": "batterie",
    "bagger_p_arbeit_kw": "leistung", "bagger_p_leerlauf_kw": "leistung", "bagger_m3h": "leistung", "bagger_lastvariabilitaet": "leistung",
    "bagger_diesel_arbeit_lh": "diesel", "bagger_diesel_leerlauf_lh": "diesel",
    "lkw_anzahl": "flotte", "lkw_anteil_elektrisch": "flotte", "lkw_nutzlast_t": "flotte", "lkw_volumen_m3": "flotte",
    "distanz_km": "route", "geschwindigkeit_kmh": "route", "entlade_min": "route", "rangier_min": "route",
    "elkw_preset": "elkw", "elkw_batterie_kwh": "elkw", "elkw_verbrauch_kwh_km": "elkw", "elkw_ladeort": "elkw",
    "elkw_ladeleistung_kw": "elkw", "elkw_ladepunkte": "elkw",
    "lkw_diesel_l100": "diesel",
    "saison": "saison", "anteil_sonnig": "wetter", "anteil_regen": "wetter", "regen_produktivitaet": "wetter",
    "winter_mehrverbrauch": "wetter", "mc_laeufe": "robust", "seed": "robust",
    "strom_co2_preset": "strom", "strom_g_kwh": "strom",
    "diesel_ttw": "treibstoff", "diesel_wtt": "treibstoff", "hvo_kg_l": "treibstoff",
    "scope_lkw": "grenze", "graue_einbeziehen": "grenze", "pv_g_kwh": "grenze", "bess_grau_kg_kwh": "grenze",
})
_SUB.update(_SUB_KOSTEN)
_SUB.update({"bagger_flotte": "flotte", "lkw_flotte": "flotte", "lkw_auto": "flotte"})
_HIDE = ['bagger_anzahl', 'bagger_antrieb', 'bagger_preset', 'bagger_batterie_kwh', 'bagger_ladeleistung_kw', 'bagger_p_arbeit_kw', 'bagger_p_leerlauf_kw', 'bagger_m3h', 'lkw_anteil_elektrisch', 'lkw_anzahl', 'lkw_nutzlast_t', 'lkw_volumen_m3', 'elkw_preset', 'elkw_batterie_kwh', 'elkw_verbrauch_kwh_km', 'miete_ebagger_tag', 'miete_dbagger_tag', 'lkw_diesel_chf_h', 'lkw_e_chf_h']
for _p in PARAMS:
    _p["hidden"] = _p["key"] in _HIDE
    _p["sub"] = _SUB.get(_p["key"])
    _p["only"] = _MODELL.get(_p["key"])
# In den Kosten-Untergruppen die wichtigsten Werte als Hauptparameter
for _k in ("strom_netz_rp", "lkw_diesel_chf_h", "lkw_e_chf_h", "bess_miete_kwh_woche", "bess_capex_kwh",
           "pv_miete_kwp_woche", "pv_capex_kwp", "lader_miete_woche", "lader_capex", "custom_kosten", "hvo_chf_l"):
    next(x for x in PARAMS if x["key"] == _k)["primary"] = True

PARAM_INDEX = {p["key"]: p for p in PARAMS}


def defaults():
    import copy
    return {p["key"]: copy.deepcopy(p["default"]) for p in PARAMS}


# Vordefinierte Szenarien (nur Abweichungen vom Default; Standard = voll-elektrisch)
DIESEL_LKW = [{"typ": "sattel_diesel", "anzahl": 8}]   # gleiche Fahrzeugklasse wie der Standard (40 t), damit alle Vorlagen vergleichbar sind
PRESET_SCENARIOS = {
    "diesel_ref": {"short": "Diesel-Ref.", "name": "Referenz Diesel", "desc": "Diesel-Zwilling des Standards: 2 Diesel-Bagger (Liebherr R 924), Diesel-Sattelkipper 40 t, Bauanschluss 63 A",
                   "p": {"bagger_flotte": [{"typ": "liebherr_r924", "anzahl": 2}], "lkw_flotte": DIESEL_LKW, "anschluss_a": 63}},
    "e_netz": {"short": "E · Netz EMS", "name": "E-Bagger + Netz (Smart Charging)", "desc": "2 E-Bagger, Laden am Netz mit Lastmanagement, Diesel-LKW",
               "p": {"lkw_flotte": DIESEL_LKW, "anschluss_a": 250}},
    "e_ohne_lm": {"short": "E · ohne EMS", "name": "E-Bagger ohne Lastmanagement", "desc": "Ungesteuertes Laden, Anschluss 400 A",
                  "p": {"lkw_flotte": DIESEL_LKW, "lademanagement": False, "anschluss_a": 400}},
    "e_pv_bess": {"short": "E · PV + Speicher", "name": "E-Bagger + PV + Speicher (Peak Shaving)", "desc": "Kleiner Anschluss 125 A mit 60 kWp PV und 300 kWh Speicher",
                  "p": {"lkw_flotte": DIESEL_LKW, "anschluss_a": 125, "pv_kwp": 60, "bess_kwh": 300, "bess_kw": 150}},
    "e_klein": {"short": "E 282 kWh · Speicher", "name": "E-Bagger 282 kWh + Speicher", "desc": "Kleinere Bagger-Batterie (Liebherr R 920 G8-E HC) mit Zwischenladen und 200 kWh Speicher",
                "p": {"bagger_flotte": [{"typ": "liebherr_r920e_hc", "anzahl": 2}], "lkw_flotte": DIESEL_LKW,
                      "anschluss_a": 125, "bess_kwh": 200, "bess_kw": 100}},
    "voll_e": {"short": "Voll-E", "name": "Voll-elektrisch inkl. E-LKW", "desc": "Standard: E-Bagger + E-Sattelkipper 40 t (Laden im Depot), Anschluss 125 A",
               "p": {}},
    "voll_e_zwl": {"short": "Voll-E · Zwischenladen", "name": "Voll-elektrisch, E-Sattelkipper 270 kWh + Zwischenladen", "desc": "E-Sattelkipper mit kleiner Batterie (270 kWh) laden tagsüber auf der Baustelle (2 × 150 kW), Speicher 300 kWh",
                   "p": {"lkw_flotte": [{"typ": "esattel", "anzahl": 8, "batterie_kwh": 270}], "elkw_ladeort": "baustelle", "elkw_ladepunkte": 2,
                         "anschluss_a": 250, "bess_kwh": 300, "bess_kw": 150}},
    "offgrid": {"short": "Off-Grid", "name": "Off-Grid (PV + Speicher + HVO-Aggregat)", "desc": "Kein Netzanschluss: 100 kWp PV, 800 kWh Speicher, 150 kVA HVO-Aggregat",
                "p": {"lkw_flotte": DIESEL_LKW, "netzmodus": "offgrid", "pv_kwp": 100, "bess_kwh": 800, "bess_kw": 300, "genset_kva": 150,
                      "genset_kraftstoff": "hvo"}},
}
