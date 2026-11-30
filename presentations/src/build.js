/* Generator für zwei Präsentationen: Management (kurz) und Detail */
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa6");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.SKILL_DIR + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..", "..");
const IMG = ROOT + "/docs/img/";
const OUT = ROOT + "/presentations/";
const DATA = JSON.parse(fs.readFileSync(path.join(__dirname, "data.json"), "utf8"));

const THEME = {
  name: "eBaustelle",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "0F1B2A", lt1: "FFFFFF", dk2: "0B5C4C", lt2: "F1F4F6",
    accent1: "0E7C66", accent2: "F59E0B", accent3: "3B82F6", accent4: "8B5CF6",
    accent5: "EF4444", accent6: "64748B", hlink: "0E7C66", folHlink: "0B5C4C",
  },
};
const HEX = THEME.colors;
const SHORT = {
  diesel_ref: "Diesel-Referenz", e_netz: "E-Bagger + Netz (EMS)", e_ohne_lm: "E-Bagger ohne EMS",
  e_pv_bess: "E + PV + Speicher", e_klein: "E 282 kWh + Speicher", voll_e: "Voll-elektrisch",
  voll_e_zwl: "Voll-el. + Zwischenladen", offgrid: "Off-Grid",
};
const fmt = (v, d = 0) => new Intl.NumberFormat("de-CH", { minimumFractionDigits: d, maximumFractionDigits: d }).format(v);

async function iconPng(name, hex) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + hex, size: 256 }));
  const buf = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

function setupDeck(title) {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
  pres.title = title;
  pres.author = "HSLU eBaustelle";
  pres.company = "HSLU";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const footer = { text: "E-Baustellen-Planer · Bsp. Wankdorf", options: { x: 0.6, y: 7.0, w: 9, h: 0.3, fontSize: 10, color: C.accent6, margin: 0 } };

  pres.defineSlideMaster({
    title: "Titel", background: { color: C.text1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.6, fontSize: 48, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.0, h: 1.2, fontSize: 20, color: C.background2, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "Kapitel", background: { color: C.accent1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.8, w: 11.7, h: 1.2, fontSize: 44, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.0, h: 0.8, fontSize: 18, color: C.background2, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "Inhalt", background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 32, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: footer },
    ],
    slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
  });
  pres.defineSlideMaster({
    title: "Abschluss", background: { color: C.text1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.6, w: 11.7, h: 1.0, fontSize: 40, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    ],
  });
  return { pres, C };
}

// ---------- Bausteine ----------
function card(s, C, x, y, w, h, name) {
  s.addShape("roundRect", { x, y, w, h, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: name });
}
async function iconCircle(s, C, icon, x, y, d = 0.62, name = "icon") {
  s.addShape("ellipse", { x, y, w: d, h: d, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: name + " Kreis" });
  s.addImage({ data: await iconPng(icon, "FFFFFF"), x: x + d * 0.24, y: y + d * 0.24, w: d * 0.52, h: d * 0.52, objectName: name, altText: name });
}
function stat(s, C, x, y, w, big, label, name, size = 44) {
  card(s, C, x, y, w, 2.2, name + " Karte");
  s.addText(big, { x: x + 0.3, y: y + 0.25, w: w - 0.6, h: 1.0, fontSize: size, bold: true, color: C.accent1, margin: 0, isTextBox: true, objectName: name + " Zahl", valign: "middle" });
  s.addText(label, { x: x + 0.3, y: y + 1.25, w: w - 0.6, h: 0.8, fontSize: 14, color: C.text1, margin: 0, isTextBox: true, objectName: name + " Text", valign: "top" });
}
function txt(s, text, o) { s.addText(text, Object.assign({ margin: 0, isTextBox: true, valign: "top", fontSize: 14 }, o)); }
function shot(s, file, x, y, w, name, alt) {
  const h = w * 1150 / 1500;
  s.addImage({ path: IMG + file, x, y, w, h, objectName: name, altText: alt });
  return h;
}
const chartBase = (C) => ({
  catAxisLabelColor: HEX.accent6, valAxisLabelColor: HEX.accent6, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11, dataLabelColor: HEX.dk1,
  valGridLine: { color: "E3E8EE", size: 0.5 }, catGridLine: { style: "none" }, legendFontFace: "+mn-lt", legendFontSize: 11,
  titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: HEX.dk1,
});

function scen(keys) { return keys.map(k => DATA.scen.find(x => x.key === k)); }

function peakChart(s, pres, C, x, y, w, h) {
  const sc = scen(["diesel_ref", "e_ohne_lm", "e_netz", "e_klein", "e_pv_bess", "voll_e_zwl"]);
  s.addChart(pres.charts.BAR, [{ name: "Netzbezugsspitze kW", labels: sc.map(z => SHORT[z.key]), values: sc.map(z => Math.round(z.peak)) }], Object.assign(chartBase(C), {
    x, y, w, h, barDir: "bar", chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd", showLegend: false,
    showTitle: true, title: "Netzbezugsspitze je Variante (kW)", valAxisMinVal: 0, dataLabelFormatCode: "0", catAxisOrientation: "maxMin",
    objectName: "Diagramm Netzspitze",
  }));
}
function costChart(s, pres, C, x, y, w, h, keys) {
  const sc = scen(keys);
  const g = (z, ks) => ks.reduce((a, k) => a + (z.kat[k] || 0), 0) / 1000;
  const series = [
    ["Transport", ["Transport"]], ["Maschinen", ["Maschinen"]], ["Treibstoff", ["Treibstoff"]],
    ["Energie & Netz", ["Energie", "Leistung", "Netzanschluss"]], ["Speicher/PV/Lader", ["Komponenten"]],
  ].map(([n, ks]) => ({ name: n, labels: sc.map(z => SHORT[z.key]), values: sc.map(z => Math.round(g(z, ks))) }));
  s.addChart(pres.charts.BAR, series, Object.assign(chartBase(C), {
    x, y, w, h, barDir: "bar", barGrouping: "stacked", chartColors: [HEX.accent6, HEX.accent3, HEX.accent5, HEX.accent1, HEX.accent2],
    showLegend: true, legendPos: "b", showTitle: true, title: "Projektkosten Aushub (kCHF)", catAxisOrientation: "maxMin",
    valAxisMinVal: 0, objectName: "Diagramm Kosten",
  }));
}
function co2Chart(s, pres, C, x, y, w, h, keys) {
  const sc = scen(keys);
  s.addChart(pres.charts.BAR, [{ name: "t CO2e", labels: sc.map(z => SHORT[z.key]), values: sc.map(z => +z.co2.toFixed(1)) }], Object.assign(chartBase(C), {
    x, y, w, h, barDir: "bar", chartColors: [HEX.dk2], showValue: true, dataLabelPosition: "outEnd", showLegend: false,
    showTitle: true, title: "CO₂-Emissionen (t CO₂e)", valAxisMinVal: 0, catAxisOrientation: "maxMin", dataLabelFormatCode: "0.0",
    objectName: "Diagramm CO2",
  }));
}
function dayChart(s, pres, C, x, y, w, h, d, title) {
  const labels = Array.from({ length: 96 }, (_, i) => `${String(Math.floor(i / 4)).padStart(2, "0")}:${String((i % 4) * 15).padStart(2, "0")}`);
  const r = v => v.map(a => Math.round(a * 10) / 10);
  const areas = [{ name: "Grundlast", labels, values: r(d.grund) }, { name: "Bagger laden", labels, values: r(d.bagger_laden) }];
  const lines = [{ name: "Netzbezug", labels, values: r(d.netz) }];
  if (d.bess_entladen) lines.push({ name: "Speicher entladen", labels, values: r(d.bess_entladen) });
  s.addChart([
    { type: pres.charts.AREA, data: areas, options: { barGrouping: "stacked", chartColors: ["94A3B8", HEX.accent3], chartColorsOpacity: 70 } },
    { type: pres.charts.LINE, data: lines, options: { chartColors: [HEX.dk1, HEX.accent1], lineSize: 2, lineDataSymbol: "none" } },
  ], Object.assign(chartBase(C), {
    x, y, w, h, showLegend: true, legendPos: "b", showTitle: true, title, catAxisLabelFrequency: 8, valAxisMinVal: 0,
    valAxisTitle: "kW", showValAxisTitle: true, valAxisTitleFontSize: 11, valAxisTitleColor: HEX.accent6, objectName: "Diagramm Lastgang",
  }));
}

// ====================================================================== MANAGEMENT
async function buildMgmt() {
  const { pres, C } = setupDeck("E-Baustellen-Planer – Management");
  let s;
  pres.addSection({ title: "Einstieg" });
  s = pres.addSlide({ masterName: "Titel", sectionTitle: "Einstieg" });
  s.addText("E-Baustellen-Planer", { placeholder: "title" });
  s.addText("Planungstool für die Energieversorgung elektrifizierter Baustellen · Prototyp am Beispiel «Bsp. Wankdorf» · Management Summary", { placeholder: "body" });
  s.addImage({ data: await iconPng("FaBolt", HEX.accent2), x: 0.8, y: 1.2, w: 0.7, h: 0.7, objectName: "Logo Blitz", altText: "Blitz-Symbol" });
  s.addNotes("Ziel der Präsentation: Was ist der E-Baustellen-Planer, was zeigt er am Beispiel Wankdorf, und wie kann eine Bauunternehmung ihn nutzen.");

  s = pres.addSlide({ masterName: "Inhalt", sectionTitle: "Einstieg" });
  s.addText("Ohne Planung wird die E-Baustelle zu gross dimensioniert", { placeholder: "title" });
  stat(s, C, 0.6, 1.7, 3.85, "250 A", "bestellt in Basel. Ein 63-A-Bauanschluss hätte gereicht (HSLU-Pilot 2026)", "Stat Anschluss");
  stat(s, C, 4.74, 1.7, 3.85, "CHF 80k", "kostet ein Schnelllader für Bagger ab 20 t. Die Ladestrategie entscheidet", "Stat Lader");
  stat(s, C, 8.88, 1.7, 3.85, "> 90 %", "der Restemissionen einer E-Aushubbaustelle kommen vom Diesel-Abtransport", "Stat CO2");
  txt(s, [{ text: "Die Frage für jede E-Baustelle: ", options: { bold: true } }, { text: "Welcher Netzanschluss, welcher Speicher, welche Fahrzeuge, und was kostet das an CHF und CO₂?" }],
    { x: 0.6, y: 4.4, w: 12.1, h: 0.9, fontSize: 20, color: C.text1, objectName: "Kernfrage" });
  txt(s, "«Der Ladebedarf einer E-Baustelle ist kein Einzelwert, sondern ein Profil.» (HSLU, Elektrifizierung städtischer Baustellen, 2026)",
    { x: 0.6, y: 5.5, w: 12.1, h: 0.6, fontSize: 14, italic: true, color: C.accent6, objectName: "Zitat" });
  s.addNotes("Erfahrungen aus den drei HSLU-Pilotbaustellen: Anschlüsse werden systematisch überdimensioniert. Hohe Kosten entstehen bei Ladeinfrastruktur und Leistungspreis. Restemissionen stammen aus dem Transport.");

  pres.addSection({ title: "Lösung" });
  s = pres.addSlide({ masterName: "Inhalt", sectionTitle: "Lösung" });
  s.addText("Der E-Baustellen-Planer rechnet die Baustelle als Energy Hub", { placeholder: "title" });
  const rows = [
    ["FaChartLine", "Lastprofil in 15 min", "aus Bauprogramm, Logistik, Arbeits- und Pausenzeiten"],
    ["FaPlug", "Anschluss & Speicher", "minimale Netzspitze mit Lastmanagement, Peak Shaving, Off-Grid"],
    ["FaCoins", "Flotte & Kosten", "Bagger und LKW einzeln aus Katalog; Energie, Maschinist, LSVA, Mieten"],
    ["FaLeaf", "CO₂", "transparente Methode, automatische Diesel-Referenz"],
  ];
  for (let i = 0; i < rows.length; i++) {
    const y = 1.6 + i * 1.25;
    await iconCircle(s, C, rows[i][0], 0.6, y, 0.7, rows[i][1]);
    txt(s, rows[i][1], { x: 1.55, y: y - 0.02, w: 4.2, h: 0.4, fontSize: 18, bold: true, color: C.text1, objectName: rows[i][1] + " Titel" });
    txt(s, rows[i][2], { x: 1.55, y: y + 0.4, w: 4.2, h: 0.6, fontSize: 14, color: C.accent6, objectName: rows[i][1] + " Text" });
  }
  shot(s, "tool_konfig.png", 6.1, 1.45, 6.6, "Screenshot Tool", "Konfigurationsansicht des E-Baustellen-Planers mit Systembild");
  s.addNotes("Python-Backend mit Simulationskern, Weboberfläche im Browser. Alle Parameter gruppiert nach Baustelle, Bauablauf, Bagger, Transport, Energie, Wetter, Kosten, CO2.");

  pres.addSection({ title: "Ergebnisse Wankdorf" });
  s = pres.addSlide({ masterName: "Inhalt", sectionTitle: "Ergebnisse Wankdorf" });
  s.addText("Mit Lastmanagement reichen 63 bis 125 A statt 630 A", { placeholder: "title" });
  peakChart(s, pres, C, 0.6, 1.45, 7.6, 5.3);
  card(s, C, 8.6, 1.6, 4.1, 5.0, "Erkenntnisse");
  txt(s, [
    { text: "Bsp. Wankdorf", options: { bold: true, fontSize: 18, breakLine: true } },
    { text: "18'000 m³ · 6 Wochen · 2 × 25-t-E-Bagger", options: { color: C.accent6, breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "Ungesteuert laden beide Bagger um 17 Uhr mit je 150 kW: 312 kW Spitze.", options: { bullet: true, breakLine: true } },
    { text: "Smart Charging verteilt das Laden über die Nacht: 38 kW.", options: { bullet: true, breakLine: true } },
    { text: "Ein Speicher senkt die Spitze weiter auf 25–31 kW, lohnt sich hier aber kaum.", options: { bullet: true } },
  ], { x: 8.9, y: 1.85, w: 3.5, h: 4.6, fontSize: 15, color: C.text1, paraSpaceAfter: 8, objectName: "Erkenntnisse Text" });
  s.addNotes("Die LKW-Kette begrenzt die Bagger-Auslastung auf rund 50 %. Pro Bagger ca. 230 kWh pro Tag; das lässt sich über Nacht mit wenigen kW laden.");

  s = pres.addSlide({ masterName: "Inhalt", sectionTitle: "Ergebnisse Wankdorf" });
  s.addText("Der grosse CO₂-Hebel liegt beim Abtransport", { placeholder: "title" });
  const keys = ["diesel_ref", "e_netz", "e_pv_bess", "voll_e", "offgrid"];
  costChart(s, pres, C, 0.6, 1.45, 6.3, 5.3, keys);
  co2Chart(s, pres, C, 7.1, 1.45, 5.6, 3.9, keys);
  txt(s, [{ text: "−97 % CO₂ ", options: { bold: true, color: C.accent1, fontSize: 22 } }, { text: "voll-elektrisch inkl. E-LKW, bei +5.5 % Kosten (421 CHF/t CO₂). E-Bagger allein: −18 % (2'782 CHF/t).", options: { fontSize: 15 } }],
    { x: 7.2, y: 5.55, w: 5.5, h: 1.1, color: C.text1, objectName: "Kernaussage CO2" });
  s.addNotes("Transport inkl. LSVA macht rund 70 % der Kosten und im E-Bagger-Szenario rund 99 % der Emissionen aus. E-LKW sind bis 2030 von der LSVA befreit und laden Ökostrom im Depot (30 Rp/kWh, 1.2 kWh/km); das senkt die Mehrkosten voll-elektrisch auf +5.5 % und die CO₂-Vermeidungskosten auf 421 CHF/t.");

  s = pres.addSlide({ masterName: "Inhalt", sectionTitle: "Ergebnisse Wankdorf" });
  s.addText("Empfehlung für Bsp. Wankdorf", { placeholder: "title" });
  const rec = [
    ["FaPlug", "125-A-Bauanschluss mit Lastmanagement", "Nachtladen der E-Bagger, gesteuert. Kein 400/630-A-Anschluss, keine Trafostation. Anschlussgesuch bei ewb frühzeitig."],
    ["FaTruck", "E-Kipper in die Ausschreibung", "11 Kipper, 15 km Umlauf: 414-kWh-E-LKW schaffen den Tag ohne Zwischenladen. Grösster CO₂-Hebel."],
    ["FaBatteryHalf", "Speicher nur als Option", "Sinnvoll bei kleinen Bagger-Batterien, Mittagsladen oder fehlendem Netz. Off-Grid ist möglich, aber teurer."],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.14;
    card(s, C, x, 1.6, 3.85, 3.7, rec[i][1]);
    await iconCircle(s, C, rec[i][0], x + 0.35, 1.9, 0.75, rec[i][1] + " Icon");
    txt(s, rec[i][1], { x: x + 0.35, y: 2.9, w: 3.15, h: 0.9, fontSize: 19, bold: true, color: C.text1, objectName: rec[i][1] + " Titel" });
    txt(s, rec[i][2], { x: x + 0.35, y: 3.85, w: 3.15, h: 2.2, fontSize: 15, color: C.text1, objectName: rec[i][1] + " Text" });
  }
  const kf = [["38 kW", "Netzspitze mit Lastmanagement"], ["≈ 230 kWh", "pro Bagger und Tag"], ["−97 %", "CO₂ voll-elektrisch"], ["421 CHF/t", "CO₂-Vermeidungskosten voll-elektrisch"]];
  for (let i = 0; i < 4; i++) {
    txt(s, kf[i][0], { x: 0.6 + i * 3.1, y: 5.55, w: 2.9, h: 0.6, fontSize: 28, bold: true, color: C.accent1, objectName: "Kennzahl " + i });
    txt(s, kf[i][1], { x: 0.6 + i * 3.1, y: 6.15, w: 2.9, h: 0.4, fontSize: 14, color: C.accent6, objectName: "Kennzahl Text " + i });
  }
  s.addNotes("Empfehlungen basieren auf synthetischen, repräsentativen Daten. Validierung mit Telemetrie und Lastgangmessung empfohlen.");

  pres.addSection({ title: "Nutzung" });
  s = pres.addSlide({ masterName: "Inhalt", sectionTitle: "Nutzung" });
  s.addText("In vier Schritten zum Energiekonzept", { placeholder: "title" });
  const steps = [
    ["FaHelmetSafety", "Baustelle erfassen", "Volumen, Geometrie, Zufahrten, Bauzeit"],
    ["FaTruckMonster", "Flotte wählen", "Bagger und LKW einzeln aus Katalog, gemischt E/Diesel"],
    ["FaSolarPanel", "Energie gestalten", "Anschluss, Lastmanagement, PV, Speicher, Off-Grid"],
    ["FaScaleBalanced", "Vergleichen", "Szenarien speichern, Kosten, CO₂ und Robustheit vergleichen"],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.1;
    await iconCircle(s, C, steps[i][0], x, 1.75, 0.9, steps[i][1]);
    txt(s, `${i + 1}  ${steps[i][1]}`, { x, y: 2.85, w: 2.8, h: 0.5, fontSize: 19, bold: true, color: C.text1, objectName: steps[i][1] + " Titel" });
    txt(s, steps[i][2], { x, y: 3.4, w: 2.8, h: 1.0, fontSize: 15, color: C.accent6, objectName: steps[i][1] + " Text" });
    if (i < 3) s.addShape("line", { x: x + 1.05, y: 2.2, w: 1.9, h: 0, line: { color: C.accent6, width: 1.25, dashType: "dash", endArrowType: "triangle" }, objectName: "Pfeil " + (i + 1) });
  }
  card(s, C, 0.6, 4.75, 12.1, 1.45, "Nutzen");
  txt(s, [
    { text: "Wer nutzt es?  ", options: { bold: true } }, { text: "Projektleitung und Arbeitsvorbereitung bei Offerte und Planung; Nachhaltigkeit für den CO₂-Ausweis; Gespräch mit Bauherrschaft und ewb.", options: { breakLine: true } },
    { text: "Ergebnis:  ", options: { bold: true } }, { text: "Systembild der Baustelle, Anschlussgrösse, Speicher- und Ladebedarf, Kosten- und CO₂-Bilanz, Normenprüfung; Bericht als HTML/PDF." },
  ], { x: 0.9, y: 4.92, w: 11.5, h: 1.15, fontSize: 15, color: C.text1, paraSpaceAfter: 6, objectName: "Nutzen Text" });
  s.addNotes("Das Tool läuft lokal im Browser; Rechenzeit ca. 1.5 s pro Szenario.");

  s = pres.addSlide({ masterName: "Inhalt", sectionTitle: "Nutzung" });
  s.addText("Am Markt fehlt eine herstellerneutrale Planungsschicht", { placeholder: "title" });
  card(s, C, 0.6, 1.6, 5.9, 4.9, "Markt");
  txt(s, [
    { text: "Was es gibt", options: { bold: true, fontSize: 19, breakLine: true } },
    { text: "Liebherr Energy Planner + Liduro Power Port", options: { bullet: true, breakLine: true } },
    { text: "Atlas Copco ZBC-Speicher + ECO Controller", options: { bullet: true, breakLine: true } },
    { text: "Mobile Speicher: Volvo, Wacker Neuson, Bredenoord, EnBW", options: { bullet: true, breakLine: true } },
    { text: "Generische EMS (ABB, Schneider), Messung (Enflate)", options: { bullet: true, breakLine: true } },
    { text: "Forschung: ForBat@Bau (DE), maxE (AT), HSLU (CH)", options: { bullet: true } },
  ], { x: 0.9, y: 1.85, w: 5.4, h: 4.5, fontSize: 15, color: C.text1, paraSpaceAfter: 8, objectName: "Markt Text" });
  s.addShape("roundRect", { x: 6.8, y: 1.6, w: 5.9, h: 4.9, rectRadius: 0.12, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "Positionierung Karte" });
  txt(s, [
    { text: "Was der E-Baustellen-Planer ergänzt", options: { bold: true, fontSize: 19, breakLine: true } },
    { text: "Baulogistik und Arbeitszeitregeln als Treiber des Lastprofils", options: { bullet: true, breakLine: true } },
    { text: "Herstellerneutraler Vergleich: Netz, Speicher, Off-Grid", options: { bullet: true, breakLine: true } },
    { text: "Robustheit über Wetter und Last", options: { bullet: true, breakLine: true } },
    { text: "Kosten und CO₂ in einem Modell", options: { bullet: true, breakLine: true } },
    { text: "Planung vor dem Mieten von Hardware", options: { bullet: true } },
  ], { x: 7.1, y: 1.85, w: 5.4, h: 4.5, fontSize: 15, color: C.background1, paraSpaceAfter: 8, objectName: "Positionierung Text" });
  s.addNotes("Details in der HTML-Marktrecherche. In der Schweiz gibt es rund 75 EMS-Anbieter, aber keines speziell für Baustellen.");

  s = pres.addSlide({ masterName: "Abschluss", sectionTitle: "Nutzung" });
  s.addText("Nächste Schritte", { placeholder: "title" });
  const nx = [["1", "Validieren", "Telemetrie E-Bagger und Lastgang Wankdorf einspielen"], ["2", "Offerte ewb", "Anschluss 125 A mit Lastmanagement anfragen"],
    ["3", "Ausschreibung", "E-Kipper und Ladeinfrastruktur als Variante"], ["4", "Weiterentwickeln", "Bauphasen, Live-Daten, Anbindung an Baulogistik"]];
  for (let i = 0; i < 4; i++) {
    const x = 0.8 + i * 3.0;
    s.addShape("ellipse", { x, y: 2.6, w: 0.8, h: 0.8, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "Schritt " + nx[i][0] });
    txt(s, nx[i][0], { x, y: 2.6, w: 0.8, h: 0.8, fontSize: 24, bold: true, color: C.background1, align: "center", valign: "middle", objectName: "Schritt Nr " + nx[i][0] });
    txt(s, nx[i][1], { x, y: 3.7, w: 2.7, h: 0.5, fontSize: 20, bold: true, color: C.background1, objectName: "Schritt Titel " + nx[i][0] });
    txt(s, nx[i][2], { x, y: 4.25, w: 2.7, h: 1.2, fontSize: 15, color: C.background2, objectName: "Schritt Text " + nx[i][0] });
  }
  txt(s, "Tool online: mibolla.github.io/ebaustelle-planner · Dokumentation: Kurzanleitung, Produkt, Methodik, Marktrecherche",
    { x: 0.8, y: 6.3, w: 11.7, h: 0.4, fontSize: 12, color: C.accent6, objectName: "Links" });

  await pres.writeFile({ fileName: OUT + "E-Baustellen-Planer_Management.pptx" });
  await applyTheme(OUT + "E-Baustellen-Planer_Management.pptx", THEME);
}

// ====================================================================== DETAIL
async function buildDetail() {
  const { pres, C } = setupDeck("E-Baustellen-Planer – Detail");
  let s;
  const content = (sec, title) => { const sl = pres.addSlide({ masterName: "Inhalt", sectionTitle: sec }); sl.addText(title, { placeholder: "title" }); return sl; };
  const divider = (sec, title, sub) => { pres.addSection({ title: sec }); const sl = pres.addSlide({ masterName: "Kapitel", sectionTitle: sec }); sl.addText(title, { placeholder: "title" }); sl.addText(sub, { placeholder: "body" }); return sl; };

  pres.addSection({ title: "Einstieg" });
  s = pres.addSlide({ masterName: "Titel", sectionTitle: "Einstieg" });
  s.addText("E-Baustellen-Planer", { placeholder: "title" });
  s.addText("Methodik, Ergebnisse und Anwendung · Prototyp am Beispiel «Bsp. Wankdorf» (Aushub in Bern) · Detailpräsentation", { placeholder: "body" });
  s.addImage({ data: await iconPng("FaBolt", HEX.accent2), x: 0.8, y: 1.2, w: 0.7, h: 0.7, objectName: "Logo Blitz", altText: "Blitz-Symbol" });

  s = content("Einstieg", "Inhalt");
  const ag = [["01", "Ausgangslage & Markt", "Bsp. Wankdorf, Marktrecherche CH/DE/AT, Forschung"], ["02", "Methodik", "Architektur, Modellkette, Logistik, Normen, Bagger, Dispatch"],
    ["03", "Ergebnisse Wankdorf", "Lastprofile, Anschluss, Kosten, CO₂, Off-Grid, Robustheit"], ["04", "Anwendung", "Bedienung, Szenarienvergleich, Grenzen, Roadmap"]];
  for (let i = 0; i < 4; i++) {
    const y = 1.6 + i * 1.25;
    txt(s, ag[i][0], { x: 0.6, y, w: 1.2, h: 0.9, fontSize: 40, bold: true, color: C.accent1, objectName: "Agenda Nr " + ag[i][0] });
    txt(s, ag[i][1], { x: 1.9, y: y + 0.05, w: 6, h: 0.45, fontSize: 22, bold: true, color: C.text1, objectName: "Agenda Titel " + ag[i][0] });
    txt(s, ag[i][2], { x: 1.9, y: y + 0.52, w: 9, h: 0.4, fontSize: 15, color: C.accent6, objectName: "Agenda Text " + ag[i][0] });
  }

  divider("Ausgangslage & Markt", "01  Ausgangslage & Markt", "Bsp. Wankdorf · Marktrecherche · Forschungslandschaft");

  s = content("Ausgangslage & Markt", "Aushub Bsp. Wankdorf: 18'000 m³ in sechs Wochen");
  const ws = [["18'000 m³", "Aushub fest (≈ 36'000 t)"], ["6 Wochen", "30 Arbeitstage, 07–17 Uhr"], ["2 × 25 t", "batterieelektrische Raupenbagger"], ["2'000", "LKW-Fahrten zur Deponie (Annahme 15 km)"]];
  for (let i = 0; i < 4; i++) stat(s, C, 0.6 + i * 3.1, 1.6, 2.85, ws[i][0], ws[i][1], "Wankdorf " + i, 34);
  card(s, C, 0.6, 4.1, 12.1, 2.55, "Fragestellung");
  txt(s, [
    { text: "Fragestellung der Bauunternehmung", options: { bold: true, fontSize: 18, breakLine: true } },
    { text: "Welcher Netzanschluss (A) ist nötig, und was bringt Lastmanagement?", options: { bullet: true, breakLine: true } },
    { text: "Welche Speichergrösse ist sinnvoll, und wie sieht der Off-Grid-Extremfall aus?", options: { bullet: true, breakLine: true } },
    { text: "Wie viele LKW, welche Antriebe, welche Kosten und CO₂ im Vergleich zu Diesel?", options: { bullet: true } },
  ], { x: 0.9, y: 4.3, w: 11.5, h: 2.2, fontSize: 15, color: C.text1, paraSpaceAfter: 6, objectName: "Fragestellung Text" });
  s.addNotes("Beispiel-Baugrube in Bern-Wankdorf. Geometrie als Annahme aus dem Baugrubenplan abgeleitet: 92 × 45 × 4.4 m.");

  s = content("Ausgangslage & Markt", "Der Markt bietet Hardware mit Controllern, kaum Planung");
  const cats = [
    ["FaMapLocationDot", "Planungssoftware", ["Liebherr Energy Planner: Bedarf je Bauphase, Netzanschlusspunkte, Speicherwahl", "ForBat@Bau (TUM): Forschungstool"]],
    ["FaCarBattery", "Mobile Speicher", ["Liebherr Liduro Power Port (62–145 kVA)", "Atlas Copco ZBC + ECO Controller", "Volvo PU500, Wacker Neuson, Bredenoord, EnBW"]],
    ["FaGaugeHigh", "EMS, Laden, Messen", ["ABB, Schneider: generisches Lastmanagement", "Enflate-Box: Messung (HSLU-Pilot)", "Cablex eCube, CleverTrailer (CH)"]],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.14;
    card(s, C, x, 1.6, 3.85, 3.6, cats[i][1]);
    await iconCircle(s, C, cats[i][0], x + 0.3, 1.85, 0.7, cats[i][1] + " Icon");
    txt(s, cats[i][1], { x: x + 1.15, y: 1.95, w: 2.6, h: 0.5, fontSize: 18, bold: true, color: C.text1, objectName: cats[i][1] + " Titel" });
    txt(s, cats[i][2].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < cats[i][2].length - 1 } })),
      { x: x + 0.3, y: 2.8, w: 3.3, h: 3.0, fontSize: 14, color: C.text1, paraSpaceAfter: 8, objectName: cats[i][1] + " Liste" });
  }
  txt(s, [{ text: "CH: ", options: { bold: true } }, { text: "≈ 75 EMS-Anbieter, keines spezifisch für Baustellen.   " }, { text: "DE: ", options: { bold: true } }, { text: "grösster Mietmarkt für Speicher.   " }, { text: "AT: ", options: { bold: true } }, { text: "maxE (Miba, Swietelsky)." }],
    { x: 0.6, y: 5.6, w: 12.1, h: 0.8, fontSize: 16, color: C.text1, objectName: "Länder" });

  s = content("Ausgangslage & Markt", "Funktionsvergleich: Lücke bei Logistik, Robustheit und Neutralität");
  const H = ["Lösung", "Lastprofil", "Anschluss", "Speicher", "Logistik", "Kosten", "CO₂", "Off-Grid", "Robust", "neutral"];
  const F = "●", P = "◐", N = "○";
  const tb = [
    ["Liebherr Energy Planner", P, F, F, N, P, N, P, P, N],
    ["Atlas Copco ECO Controller", F, N, P, N, N, N, F, N, N],
    ["Mobile Speicher (div.)", P, N, P, N, N, N, F, N, N],
    ["Generische EMS (ABB, Schneider)", F, P, N, N, P, P, N, N, F],
    ["ForBat@Bau (Forschung)", F, F, F, P, P, P, N, N, F],
    ["E-Baustellen-Planer", F, F, F, F, F, F, F, F, F],
  ];
  const rowsT = [H.map(h => ({ text: h, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk1 }, fontSize: 13, align: h === "Lösung" ? "left" : "center" } }))]
    .concat(tb.map((r, i) => r.map((c, j) => ({ text: c, options: { fontSize: j ? 18 : 14, bold: i === 5, align: j ? "center" : "left", color: j ? HEX.accent1 : HEX.dk1, fill: { color: i === 5 ? "E3F4EF" : (i % 2 ? "FFFFFF" : HEX.lt2) } } }))));
  s.addTable(rowsT, { x: 0.6, y: 1.6, w: 12.1, colW: [3.5, 0.95, 0.95, 0.95, 0.95, 0.95, 0.95, 0.95, 1.0, 1.0], rowH: 0.6, border: { type: "solid", color: "E3E8EE", pt: 0.5 }, valign: "middle", objectName: "Tabelle Funktionsvergleich" });
  txt(s, "● vorhanden   ◐ teilweise   ○ nicht vorhanden / nicht belegt. Beurteilung nach öffentlich verfügbaren Informationen, Stand November 2026.",
    { x: 0.6, y: 6.05, w: 12.1, h: 0.4, fontSize: 12, color: C.accent6, objectName: "Legende" });

  s = content("Ausgangslage & Markt", "Die Forschung bestätigt: Smart Charging senkt die Spitzen stark");
  const tl = [["2021", "BKK/Bergen", "Peak Shaving, −50 % Netzentgelt"], ["2022–25", "maxE (AT)", "Pufferspeicher, Sektorkopplung"], ["2025", "EBP Netto-Null", "Bagger + Transport = Haupttreiber"],
    ["2025", "Den Haag (EVS38)", "−46 % Spitze mit Smart Charging"], ["2026", "MDPI WEVJ", "17 t: 28 kWh/h, 35 t: 52 kWh/h"], ["2026", "HSLU Piloten", "63 A hätte gereicht, −87–93 % CO₂"]];
  s.addShape("line", { x: 0.9, y: 3.05, w: 11.5, h: 0, line: { color: C.accent6, width: 1.5 }, objectName: "Zeitachse" });
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + i * 2.05;
    s.addShape("ellipse", { x: x + 0.75, y: 2.85, w: 0.4, h: 0.4, fill: { color: C.accent1 }, line: { color: C.background1, width: 2 }, objectName: "Punkt " + i });
    txt(s, tl[i][0], { x, y: 2.15, w: 1.9, h: 0.5, fontSize: 16, bold: true, color: C.accent1, align: "center", objectName: "Jahr " + i });
    txt(s, tl[i][1], { x, y: 3.5, w: 1.9, h: 0.5, fontSize: 15, bold: true, color: C.text1, align: "center", objectName: "Projekt " + i });
    txt(s, tl[i][2], { x, y: 4.0, w: 1.9, h: 1.2, fontSize: 13, color: C.accent6, align: "center", objectName: "Befund " + i });
  }
  txt(s, "Lücke: Kein Ansatz koppelt Baulogistik, Arbeitszeitregeln, Energiesystem, Kosten und CO₂ in einem herstellerneutralen Planungstool.",
    { x: 0.6, y: 5.6, w: 12.1, h: 0.8, fontSize: 16, bold: true, color: C.text1, objectName: "Lücke" });

  divider("Methodik", "02  Methodik", "Architektur · Modellkette · Logistik · Normen · Bagger · Dispatch");

  s = content("Methodik", "Architektur: Python-Rechenkern, Weboberfläche im Browser");
  const arch = [["FaDesktop", "Frontend", "HTML/JS + Chart.js\nParameter aus Schema gerendert\nLive-Neuberechnung, Export"], ["FaServer", "Flask-API", "/api/run · /api/sweep\n/api/scenarios · /api/meta"],
    ["FaGears", "Simulationskern", "model.py: Logistik, Tagesplan,\nEnergy Hub, Kosten, CO₂,\nMonte-Carlo, Sweeps"], ["FaDatabase", "Daten", "params.py: ≈ 90 Parameter\nmit Quelle; Szenarien als JSON"]];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.1;
    card(s, C, x, 1.7, 2.8, 3.6, arch[i][1]);
    await iconCircle(s, C, arch[i][0], x + 0.3, 1.95, 0.75, arch[i][1] + " Icon");
    txt(s, arch[i][1], { x: x + 0.3, y: 2.9, w: 2.3, h: 0.5, fontSize: 18, bold: true, color: C.text1, objectName: arch[i][1] + " Titel" });
    txt(s, arch[i][2], { x: x + 0.3, y: 3.45, w: 2.35, h: 1.7, fontSize: 13, color: C.accent6, objectName: arch[i][1] + " Text" });
    if (i < 3) s.addShape("line", { x: x + 2.83, y: 3.5, w: 0.25, h: 0, line: { color: C.accent6, width: 1.5, endArrowType: "triangle" }, objectName: "Pfeil Arch " + i });
  }
  txt(s, [{ text: "Start: ", options: { bold: true } }, { text: "online mibolla.github.io/ebaustelle-planner (Python im Browser) oder lokal ./start.sh · ≈ 1–3 s pro Szenario inkl. 20 Monte-Carlo-Läufe · Python 3, NumPy, Flask" }],
    { x: 0.6, y: 5.7, w: 12.1, h: 0.6, fontSize: 15, color: C.text1, objectName: "Start" });

  s = content("Methodik", "Sieben Schritte vom Bauprogramm zum Energiekonzept");
  const mk = [["Logistik", "Fahrten, Umlauf, LKW, Auslastung"], ["Tagesplan", "Arbeitszeit, Pausen (ArG, LMV, BAFU)"], ["Lasten", "Bagger-SoC, E-LKW, Grundlast"], ["Erzeugung", "PV Clear-Sky × Wettertyp"],
    ["Energy Hub", "Dispatch: Netz, PV, Speicher, Aggregat"], ["Kosten & CO₂", "inkl. Diesel-Referenz"], ["Robustheit", "Monte-Carlo Wetter + Last"]];
  for (let i = 0; i < 7; i++) {
    const x = 0.6 + i * 1.75;
    s.addShape("roundRect", { x, y: 2.0, w: 1.55, h: 2.4, rectRadius: 0.12, fill: { color: i < 2 ? C.accent1 : i < 5 ? C.text2 : C.text1 }, line: { color: C.background1 }, objectName: "Schritt Box " + i });
    txt(s, String(i + 1), { x: x + 0.15, y: 2.15, w: 1.25, h: 0.6, fontSize: 28, bold: true, color: C.background1, objectName: "Schritt Nr " + i });
    txt(s, mk[i][0], { x: x + 0.15, y: 2.8, w: 1.3, h: 0.5, fontSize: 15, bold: true, color: C.background1, objectName: "Schritt Name " + i });
    txt(s, mk[i][1], { x: x + 0.15, y: 3.3, w: 1.3, h: 1.0, fontSize: 11, color: C.background2, objectName: "Schritt Text " + i });
  }
  txt(s, "15-min-Auflösung (96 Schritte/Tag) über alle Kalendertage der Bauzeit; Ladezustände laufen über Nacht und Wochenende weiter. Auto-Ziel: Bisektion auf die kleinste Netzspitze ohne Stillstand, robust über 4 Wetterrealisationen + 5 % Marge.",
    { x: 0.6, y: 4.9, w: 12.1, h: 1.2, fontSize: 15, color: C.text1, objectName: "Modellkette Erläuterung" });

  s = content("Methodik", "Parameter: Hauptwerte sichtbar, Annahmen mit Standard");
  const grp = [["FaHelmetSafety", "Baustelle", "Volumen, L×B×T, Zufahrten, Warteplätze"], ["FaClock", "Bauablauf", "Bauzeit, Arbeitszeit, Pausen"], ["FaTractor", "Bagger", "Anzahl, Antrieb, Modell, Batterie"],
    ["FaTruck", "Transport", "Anteil E-LKW, Nutzlast, Distanz"], ["FaBolt", "Energie", "Anschluss, EMS, PV, Speicher, Aggregat"], ["FaSun", "Wetter", "Saison, Anteile sonnig/Regen"],
    ["FaCoins", "Kosten", "Tarife, Mieten, Kauf, eigene Positionen"], ["FaLeaf", "CO₂", "Strommix, Diesel TtW/WtT, Systemgrenze"]];
  for (let i = 0; i < 8; i++) {
    const x = 0.6 + (i % 4) * 3.1, y = 1.6 + Math.floor(i / 4) * 1.75;
    card(s, C, x, y, 2.85, 1.5, grp[i][1]);
    await iconCircle(s, C, grp[i][0], x + 0.2, y + 0.25, 0.6, grp[i][1] + " Icon");
    txt(s, grp[i][1], { x: x + 0.95, y: y + 0.28, w: 1.8, h: 0.4, fontSize: 17, bold: true, color: C.text1, objectName: grp[i][1] + " Titel" });
    txt(s, grp[i][2], { x: x + 0.2, y: y + 0.92, w: 2.5, h: 0.5, fontSize: 12, color: C.accent6, objectName: grp[i][1] + " Text" });
  }
  txt(s, "Jeder Parameter: Schieberegler oder Zahleneingabe, Info mit Quelle bzw. Annahme, Markierung bei Abweichung vom Standard, Zurücksetzen. Vorlagen füllen Herstellerwerte (z.B. Volvo EC230 Electric 450 kWh).",
    { x: 0.6, y: 5.25, w: 12.1, h: 0.9, fontSize: 15, color: C.text1, objectName: "Parameter Erläuterung" });

  s = content("Methodik", "Logistik bestimmt die Bagger-Auslastung und damit die Energie");
  card(s, C, 0.6, 1.6, 6.3, 4.9, "Formeln");
  txt(s, [
    { text: "Ladung  L = min(Nutzlast, V_Mulde · ρ / f_Aufl)", options: { breakLine: true } },
    { text: "Fahrten  N = ⌈ m / L ⌉", options: { breakLine: true } },
    { text: "Umlauf  t_U = t_Laden + t_Rangier + 2d/v + t_Kippen", options: { breakLine: true } },
    { text: "Soll  n = N / (Tage · h_prod)", options: { breakLine: true } },
    { text: "LKW  = ⌈ n · t_U / 60 ⌉", options: { breakLine: true } },
    { text: "Kapazität  min(Ladestellen, Zufahrten, LKW)", options: { breakLine: true } },
    { text: "Auslastung  u = n · L_fest / (Bagger · Q)" },
  ], { x: 0.9, y: 1.85, w: 5.8, h: 4.4, fontSize: 13, fontFace: "Courier New", color: C.text1, paraSpaceAfter: 10, objectName: "Formeln Text" });
  const lv = [["36'000 t", "Masse"], ["18 t", "pro Kipper (≈ 9 m³ fest)"], ["76 min", "Umlauf bei 15 km"], ["11 LKW", "für 8.1 Fahrten/h"], ["48 %", "Bagger-Auslastung"], ["≈ 230 kWh", "pro Bagger und Tag"]];
  for (let i = 0; i < 6; i++) {
    const x = 7.2 + (i % 2) * 2.8, y = 1.6 + Math.floor(i / 2) * 1.65;
    txt(s, lv[i][0], { x, y, w: 2.6, h: 0.7, fontSize: 30, bold: true, color: C.accent1, objectName: "Logistik Zahl " + i });
    txt(s, lv[i][1], { x, y: y + 0.7, w: 2.6, h: 0.6, fontSize: 14, color: C.text1, objectName: "Logistik Text " + i });
  }

  s = content("Methodik", "Arbeits- und Pausenzeiten folgen Schweizer Vorgaben");
  const nr = [["Vorgabe", "Regel im Tool", "Wankdorf"], ["ArG Art. 15 Pausen", "> 5.5 h: 15′, > 7 h: 30′, > 9 h: 60′", "9.0 h, 60′ Mittag ✓"], ["ArG Art. 10 Tagesarbeit", "06–20 Uhr, sonst Bewilligung", "07–17 Uhr ✓"],
    ["ArG Art. 9 / LMV", "≤ 50 h/Woche Bau; LMV ≈ 2112 h/Jahr", "45 h/Woche ✓"], ["LMV Znüni", "15′ Pause, als Arbeitszeit", "09:00 ✓"], ["BAFU Baulärm-Richtlinie", "07–12 / 13–19; lärmintensiv bis 17 Uhr", "Mittagsruhe ✓"],
    ["Stadt Bern SSSB 824.3", "schallgedämpfte Maschinen, Zeiten anordenbar", "Hinweis"], ["SVG/VRV", "LKW-Nachtfahrverbot 22–05, Sonntag", "✓"], ["NIN 7.04 · SN EN 61439-4", "Baustelleninstallation, Baustromverteiler", "Hinweis"]];
  s.addTable(nr.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 0, fontSize: 14, color: i === 0 ? HEX.lt1 : HEX.dk1, fill: { color: i === 0 ? HEX.dk1 : (i % 2 ? "FFFFFF" : HEX.lt2) } } }))),
    { x: 0.6, y: 1.55, w: 12.1, colW: [3.6, 5.6, 2.9], rowH: 0.5, border: { type: "solid", color: "E3E8EE", pt: 0.5 }, valign: "middle", objectName: "Tabelle Normen" });
  txt(s, "Automatische Plausibilitätsprüfung im Tool, ersetzt keine rechtliche Prüfung.", { x: 0.6, y: 6.25, w: 12.1, h: 0.4, fontSize: 12, color: C.accent6, objectName: "Hinweis Normen" });

  s = content("Methodik", "Flotte: Bagger und LKW einzeln aus einem Katalog");
  const bg = [["Fahrzeug", "Batterie / Diesel", "Laden / Last", "Status"], ["Volvo EC230 Electric", "450 kWh", "150 kW DC*", "Hersteller"], ["Liebherr R 920 G8-E HC / Std.", "282 / 188 kWh", "150 kW / 44 kW", "Hersteller"],
    ["Komatsu PC210LCE, SANY SY215E", "≈ 420–450 kWh", "120–150 kW", "Richtwert"], ["Diesel 23–30 t (R 924, Cat 323 …)", "14.5–19 l/h", "–", "Richtwert"],
    ["E-Kipper eArocs 400 / FMX", "414 / 540 kWh · 1.2 kWh/km", "17 / 16 t", "Hersteller"], ["Diesel-Kipper 26–40 t", "28–38 l/100 km", "13–25 t", "Richtwert"]];
  s.addTable(bg.map((r, i) => r.map(c => ({ text: c, options: { bold: i === 0, fontSize: 13, color: i === 0 ? HEX.lt1 : HEX.dk1, fill: { color: i === 0 ? HEX.dk1 : (i % 2 ? "FFFFFF" : HEX.lt2) } } }))),
    { x: 0.6, y: 1.55, w: 7.4, colW: [2.9, 1.6, 1.6, 1.3], rowH: 0.48, border: { type: "solid", color: "E3E8EE", pt: 0.5 }, valign: "middle", objectName: "Tabelle Bagger" });
  card(s, C, 8.3, 1.55, 4.4, 5.0, "Bagger Modell");
  txt(s, [
    { text: "Leistungsmodell", options: { bold: true, fontSize: 18, breakLine: true } },
    { text: "P = P_Leer + u·(P_Arb − P_Leer)", options: { fontFace: "Courier New", fontSize: 13, breakLine: true } },
    { text: "52 kW Arbeit, 6 kW Leerlauf, σ = 0.15", options: { bullet: true, breakLine: true } },
    { text: "Kalibriert auf 28 kWh/h (17 t) und 52 kWh/h (35 t)", options: { bullet: true, breakLine: true } },
    { text: "Batteriebilanz je Maschine, SoC_min 10 %", options: { bullet: true, breakLine: true } },
    { text: "Unter SoC_min: Stillstand wird gezählt", options: { bullet: true, breakLine: true } },
    { text: "Gemischte Flotten: jede Maschine eigene Batterie", options: { bullet: true } },
  ], { x: 8.6, y: 1.8, w: 3.9, h: 4.6, fontSize: 14, color: C.text1, paraSpaceAfter: 8, objectName: "Bagger Modell Text" });
  txt(s, "Wankdorf: ≈ 233 kWh pro Bagger und Tag. Specs pro Zeile anpassbar; LKW-Flotte automatisch dimensioniert oder fest. * Annahme",
    { x: 0.6, y: 5.3, w: 7.4, h: 1.0, fontSize: 14, bold: true, color: C.text1, objectName: "Bagger Fazit" });

  s = content("Methodik", "Energy Hub: regelbasierter Dispatch pro 15 Minuten");
  const dp = ["Bedarf: Grundlast + Laden Bagger/LKW", "PV zuerst, Überschuss in den Speicher", "Speicher entlädt über dem Steuerziel", "Lastmanagement drosselt Ladeleistung",
    "Off-Grid: Aggregat, sonst Überlast zählen", "Speicher bis Steuerziel nachladen"];
  for (let i = 0; i < 6; i++) {
    const y = 1.6 + i * 0.82;
    s.addShape("ellipse", { x: 0.6, y, w: 0.55, h: 0.55, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "Dispatch Nr Kreis " + i });
    txt(s, String(i + 1), { x: 0.6, y, w: 0.55, h: 0.55, fontSize: 16, bold: true, color: C.background1, align: "center", valign: "middle", objectName: "Dispatch Nr " + i });
    txt(s, dp[i], { x: 1.35, y: y + 0.08, w: 4.6, h: 0.5, fontSize: 15, color: C.text1, objectName: "Dispatch Text " + i });
  }
  shot(s, "tool_peak.png", 6.3, 1.45, 6.4, "Screenshot Peak Shaving", "Lastgang mit Peak Shaving durch Batteriespeicher");
  txt(s, "Spitzentag 282-kWh-Bagger + 200-kWh-Speicher: Netzbezug bleibt bei 31 kW.", { x: 6.3, y: 6.45, w: 6.4, h: 0.4, fontSize: 12, color: C.accent6, objectName: "Caption Peak" });

  divider("Ergebnisse Wankdorf", "03  Ergebnisse Wankdorf", "Synthetische, repräsentative Daten · 8 Varianten");

  s = content("Ergebnisse Wankdorf", "Typischer Tag: Smart Charging verschiebt das Laden in die Nacht");
  dayChart(s, pres, C, 0.6, 1.45, 8.2, 5.3, DATA.day_typ, "Typischer Arbeitstag, 2 × E-Bagger 450 kWh, Lastmanagement (kW)");
  card(s, C, 9.1, 1.6, 3.6, 5.0, "Tag Erkenntnis");
  txt(s, [
    { text: "Was man sieht", options: { bold: true, fontSize: 18, breakLine: true } },
    { text: "Bagger arbeiten 07–17 Uhr aus der eigenen Batterie", options: { bullet: true, breakLine: true } },
    { text: "Laden über Nacht und kurz in der Mittagspause", options: { bullet: true, breakLine: true } },
    { text: "Netzbezug flach bei ≈ 38 kW", options: { bullet: true, breakLine: true } },
    { text: "Grundlast 5–12 kW (Container, Pumpen, Licht)", options: { bullet: true } },
  ], { x: 9.35, y: 1.85, w: 3.15, h: 4.6, fontSize: 14, color: C.text1, paraSpaceAfter: 8, objectName: "Tag Text" });

  s = content("Ergebnisse Wankdorf", "Netzanschluss: Lastmanagement ist der grösste Hebel");
  peakChart(s, pres, C, 0.6, 1.45, 7.6, 5.3);
  const an = [["630 A", "ohne Lastmanagement nötig (312 kW Spitze)"], ["125 A", "Empfehlung mit Lastmanagement (+15 % Reserve)"], ["63 A", "reicht mit Speicher 200–300 kWh"]];
  for (let i = 0; i < 3; i++) {
    txt(s, an[i][0], { x: 8.6, y: 1.65 + i * 1.65, w: 4.1, h: 0.75, fontSize: 36, bold: true, color: i === 0 ? C.accent5 : C.accent1, objectName: "Anschluss Zahl " + i });
    txt(s, an[i][1], { x: 8.6, y: 2.4 + i * 1.65, w: 4.1, h: 0.7, fontSize: 14, color: C.text1, objectName: "Anschluss Text " + i });
  }

  s = content("Ergebnisse Wankdorf", "Kosten: Transport dominiert, Energie ist ein kleiner Posten");
  costChart(s, pres, C, 0.6, 1.45, 8.4, 5.4, ["diesel_ref", "e_netz", "e_ohne_lm", "e_pv_bess", "e_klein", "voll_e", "voll_e_zwl", "offgrid"]);
  card(s, C, 9.3, 1.6, 3.4, 5.0, "Kosten Erkenntnis");
  txt(s, [
    { text: "CHF 562k", options: { bold: true, fontSize: 30, color: C.accent6, breakLine: true } },
    { text: "Diesel-Referenz", options: { breakLine: true } },
    { text: "CHF 599k", options: { bold: true, fontSize: 30, color: C.accent1, breakLine: true } },
    { text: "E-Bagger + Netz (+6 %)", options: { breakLine: true } },
    { text: "CHF 599k", options: { bold: true, fontSize: 30, color: C.accent1, breakLine: true } },
    { text: "voll-elektrisch (+5.5 % ggü. eigener Referenz CHF 568k)" },
  ], { x: 9.55, y: 1.85, w: 3.0, h: 4.6, fontSize: 14, color: C.text1, paraSpaceAfter: 4, objectName: "Kosten Text" });
  s.addNotes("Maschinen- und LKW-Sätze sind Annahmen je Fahrzeugtyp (E-Bagger 1'100 statt 700 CHF/Tag, E-Kipper 150 statt 125 CHF/h). Neu enthalten: Maschinist 95 CHF/h, Antransport 3'000 CHF je Bagger, LSVA 2.39 Rp/tkm (Euro 6; E-LKW bis 2030 befreit), Diesel 2.20 CHF/l, Depotstrom E-LKW 30 Rp/kWh. Energie und Leistungspreis machen rund 1 % aus.");

  s = content("Ergebnisse Wankdorf", "CO₂: −97 % erst mit elektrischem Abtransport");
  co2Chart(s, pres, C, 0.6, 1.45, 7.2, 5.3, ["diesel_ref", "e_netz", "e_pv_bess", "offgrid", "voll_e", "voll_e_zwl"]);
  card(s, C, 8.1, 1.6, 4.6, 5.0, "Methode");
  txt(s, [
    { text: "Methode (anpassbar)", options: { bold: true, fontSize: 18, breakLine: true } },
    { text: "CO₂e = Σ Aktivität × Faktor", options: { fontFace: "Courier New", breakLine: true } },
    { text: "Diesel 2.65 TtW + 0.40 WtT = 3.05 kg/l", options: { bullet: true, breakLine: true } },
    { text: "Strom Ökostrom 20 g/kWh (Alternative CH-Mix 94 g/kWh)", options: { bullet: true, breakLine: true } },
    { text: "HVO 0.55 kg/l (Annahme)", options: { bullet: true, breakLine: true } },
    { text: "Graue Emissionen PV/Speicher anteilig", options: { bullet: true, breakLine: true } },
    { text: "Systemgrenze inkl. Abtransport", options: { bullet: true } },
  ], { x: 8.4, y: 1.85, w: 4.1, h: 4.6, fontSize: 14, color: C.text1, paraSpaceAfter: 8, objectName: "Methode Text" });

  s = content("Ergebnisse Wankdorf", "Off-Grid ist machbar, aber teurer und nicht CO₂-frei");
  const og = [["800 kWh", "Speicher, 300 kW"], ["100 kWp", "mobile PV (≈ 550 m²)"], ["150 kVA", "HVO-Aggregat als Backup"], ["3'584 l", "HVO über 6 Wochen"], ["+ 62k", "CHF vs. Diesel-Referenz"], ["100 %", "der Monte-Carlo-Läufe ohne Ausfall"]];
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + (i % 3) * 2.2, y = 1.6 + Math.floor(i / 3) * 2.45;
    card(s, C, x, y, 2.0, 2.2, "Offgrid " + i);
    txt(s, og[i][0], { x: x + 0.2, y: y + 0.3, w: 1.7, h: 0.8, fontSize: 26, bold: true, color: C.accent1, objectName: "Offgrid Zahl " + i });
    txt(s, og[i][1], { x: x + 0.2, y: y + 1.15, w: 1.65, h: 0.9, fontSize: 14, color: C.text1, objectName: "Offgrid Text " + i });
  }
  shot(s, "tool_offgrid.png", 7.3, 1.5, 5.4, "Screenshot Off-Grid", "Projektverlauf Off-Grid mit Aggregateinsatz je Tag");
  txt(s, "Regen- und Wintertage bestimmen die Aggregatlaufzeit. PV deckt in Frühling/Sommer einen Grossteil.",
    { x: 7.3, y: 5.75, w: 5.4, h: 0.8, fontSize: 13, color: C.accent6, objectName: "Caption Offgrid" });

  s = content("Ergebnisse Wankdorf", "Robustheit: Jede Auslegung wird über 20 Szenarien geprüft");
  card(s, C, 0.6, 1.6, 6.0, 4.9, "Robust Methode");
  txt(s, [
    { text: "Vorgehen", options: { bold: true, fontSize: 18, breakLine: true } },
    { text: "Steuerziel aus Bisektion über 4 Wetterrealisationen + 5 % Marge", options: { bullet: true, breakLine: true } },
    { text: "20 Läufe mit neuer Wetterfolge und Lastvariabilität (σ = 0.15)", options: { bullet: true, breakLine: true } },
    { text: "Kennzahlen P5 / P50 / P95: Spitze, Netzbezug, Stillstand, Treibstoff", options: { bullet: true, breakLine: true } },
    { text: "Bewertung: > 95 % robust · 80–95 % knapp · < 80 % nicht robust", options: { bullet: true, breakLine: true } },
    { text: "Ohne Lastmanagement überlastet der 400-A-Anschluss an jedem Arbeitstag: 0 %", options: { bullet: true, bold: true } },
  ], { x: 0.9, y: 1.85, w: 5.5, h: 4.5, fontSize: 15, color: C.text1, paraSpaceAfter: 10, objectName: "Robust Text" });
  const sc = scen(["e_netz", "e_ohne_lm", "e_pv_bess", "voll_e_zwl", "offgrid"]);
  s.addChart(pres.charts.BAR, [{ name: "Läufe ohne Ausfall %", labels: sc.map(z => SHORT[z.key]), values: sc.map(z => Math.round(z.mc * 100)) }], Object.assign(chartBase(C), {
    x: 6.9, y: 1.5, w: 5.8, h: 5.1, barDir: "bar", chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd", showLegend: false, valAxisMaxVal: 100, valAxisMinVal: 0,
    showTitle: true, title: "Monte-Carlo: Läufe ohne Ausfall (%)", catAxisOrientation: "maxMin", objectName: "Diagramm Robustheit",
  }));

  divider("Anwendung", "04  Anwendung", "Bedienung · Szenarienvergleich · Grenzen · Roadmap");

  s = content("Anwendung", "Bedienung: links konfigurieren, rechts Ergebnisse lesen");
  shot(s, "tool_flotte.png", 0.6, 1.45, 6.9, "Screenshot Oberfläche", "Oberfläche mit Flotten-Editor und Systembild");
  const bd = [["Projekt & Bauphase", "Projekt-/Szenarioname; Tiefbau – Aushub aktiv, Verbau/Rohbau/Ausbau vorbereitet"], ["Gruppen & Sub-Icons", "8 Themen, je Untergruppen mit aktuellem Wert; Komponenten ein-/ausschalten"], ["Flotte", "Bagger und LKW einzeln aus Katalog, Specs pro Zeile anpassbar"],
    ["Konfiguration", "Systembild: Klick öffnet links die Parameter, Auswahl links wird rechts orange markiert"], ["Export", "Bericht HTML/PDF, Szenarien speichern und vergleichen"]];
  for (let i = 0; i < 5; i++) {
    const y = 1.5 + i * 1.02;
    txt(s, bd[i][0], { x: 7.85, y, w: 4.85, h: 0.4, fontSize: 16, bold: true, color: C.accent1, objectName: "Bedienung Titel " + i });
    txt(s, bd[i][1], { x: 7.85, y: y + 0.4, w: 4.85, h: 0.55, fontSize: 13, color: C.text1, objectName: "Bedienung Text " + i });
  }

  s = content("Anwendung", "Szenarien speichern und nebeneinander vergleichen");
  shot(s, "tool_cmp.png", 0.6, 1.45, 6.9, "Screenshot Vergleich", "Szenarienvergleich mit Tabelle aller Vorlagen");
  card(s, C, 7.85, 1.6, 4.85, 5.0, "Vergleich Nutzen");
  txt(s, [
    { text: "Einsatz im Projekt", options: { bold: true, fontSize: 18, breakLine: true } },
    { text: "Varianten für Offerte und Bauherrschaft dokumentieren", options: { bullet: true, breakLine: true } },
    { text: "Anschlussgesuch ewb mit Lastprofil begründen", options: { bullet: true, breakLine: true } },
    { text: "Speicher mieten oder nicht: Sweep zeigt Kostenoptimum", options: { bullet: true, breakLine: true } },
    { text: "CO₂-Ausweis mit transparenter Methode", options: { bullet: true, breakLine: true } },
    { text: "Eigene Kostenpositionen ergänzen (z.B. Radwaschanlage)", options: { bullet: true } },
  ], { x: 8.1, y: 1.85, w: 4.4, h: 4.6, fontSize: 14, color: C.text1, paraSpaceAfter: 8, objectName: "Vergleich Text" });

  s = content("Anwendung", "Grenzen des Prototyps und Validierung");
  const gr = [["FaTriangleExclamation", "Vereinfachungen", ["Regelbasierter Dispatch ohne Vorausschau", "15-min-Mittel, keine Sekundenspitzen", "Logistik als stationärer Fluss", "PV Clear-Sky × Tagestyp", "Tarife als Projektmittel"]],
    ["FaClipboardCheck", "Validierung", ["Telemetrie der E-Bagger (kWh/h, SoC)", "Lastgang am Baustromverteiler", "Offerte ewb für Anschluss", "GPS-Umlaufzeiten der Transporteure", "Abgleich mit HSLU-Piloten"]]];
  for (let i = 0; i < 2; i++) {
    const x = 0.6 + i * 6.2;
    card(s, C, x, 1.6, 5.9, 3.9, gr[i][1]);
    await iconCircle(s, C, gr[i][0], x + 0.3, 1.85, 0.7, gr[i][1] + " Icon");
    txt(s, gr[i][1], { x: x + 1.2, y: 1.95, w: 4.4, h: 0.5, fontSize: 20, bold: true, color: C.text1, objectName: gr[i][1] + " Titel" });
    txt(s, gr[i][2].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < 4 } })), { x: x + 0.3, y: 2.85, w: 5.3, h: 3.4, fontSize: 15, color: C.text1, paraSpaceAfter: 10, objectName: gr[i][1] + " Liste" });
  }

  txt(s, "Alle Daten im Prototyp sind synthetisch, aber repräsentativ. Jede Annahme ist im Tool unter «Annahmen & Normen» mit Quelle dokumentiert und änderbar.",
    { x: 0.6, y: 5.8, w: 12.1, h: 0.7, fontSize: 16, bold: true, color: C.text1, objectName: "Hinweis Daten" });

  s = pres.addSlide({ masterName: "Abschluss", sectionTitle: "Anwendung" });
  s.addText("Roadmap und nächste Schritte", { placeholder: "title" });
  const rm = [["Q1", "Validieren", "Messdaten Wankdorf einspielen, Parameter kalibrieren"], ["Q2", "Bauphasen", "Spezialtiefbau, Rohbau mit Kran, Ausbau als Profilfolge"],
    ["Q3", "Daten", "Meteo/PVGIS, Tarif-Schnittstellen, Maschinenbibliothek"], ["Q4", "Betrieb", "Live-Daten, Ladeplanung, Anbindung Baulogistik"]];
  for (let i = 0; i < 4; i++) {
    const x = 0.8 + i * 3.0;
    s.addShape("ellipse", { x, y: 2.6, w: 0.9, h: 0.9, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "Roadmap Kreis " + i });
    txt(s, rm[i][0], { x, y: 2.6, w: 0.9, h: 0.9, fontSize: 20, bold: true, color: C.background1, align: "center", valign: "middle", objectName: "Roadmap Q " + i });
    txt(s, rm[i][1], { x, y: 3.75, w: 2.7, h: 0.5, fontSize: 20, bold: true, color: C.background1, objectName: "Roadmap Titel " + i });
    txt(s, rm[i][2], { x, y: 4.3, w: 2.7, h: 1.3, fontSize: 15, color: C.background2, objectName: "Roadmap Text " + i });
  }
  txt(s, "Tool online: mibolla.github.io/ebaustelle-planner · Dokumentation: Kurzanleitung · Produkt · Methodik · Marktrecherche",
    { x: 0.8, y: 6.3, w: 11.7, h: 0.4, fontSize: 12, color: C.accent6, objectName: "Links" });

  await pres.writeFile({ fileName: OUT + "E-Baustellen-Planer_Detail.pptx" });
  await applyTheme(OUT + "E-Baustellen-Planer_Detail.pptx", THEME);
}

(async () => { await buildMgmt(); await buildDetail(); console.log("fertig"); })().catch(e => { console.error(e); process.exit(1); });
