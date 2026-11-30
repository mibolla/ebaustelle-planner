/* E-Baustellen-Planer – Frontend */
"use strict";

// ------------------------------------------------------------------ API: Server (Flask) oder statisch (Python im Browser via Pyodide)
const STATIC = !!window.EBS_STATIC;
let pyWorker = null, pyReady = null, pySeq = 0;
const pyPending = new Map();
function pyCall(fn, args) {
  if (!pyWorker) {
    pyWorker = new Worker("py-worker.js");
    pyWorker.onmessage = e => {
      const m = e.data;
      if (m.type === "ready") { const el = document.getElementById("pyLoad"); if (el) el.remove(); return; }
      if (m.type === "progress") { const el = document.getElementById("pyLoadMsg"); if (el) el.textContent = m.text; return; }
      const p = pyPending.get(m.id); if (!p) return;
      pyPending.delete(m.id);
      m.error ? p.reject(new Error(m.error)) : p.resolve(m.result);
    };
  }
  const id = ++pySeq;
  return new Promise((resolve, reject) => { pyPending.set(id, { resolve, reject }); pyWorker.postMessage({ id, fn, args }); });
}
const mkRes = (body, ok = true, type = "json") => ({
  ok, status: ok ? 200 : 501,
  json: async () => (type === "json" ? JSON.parse(body) : body),
  text: async () => body,
  blob: async () => new Blob([body], { type: type === "json" ? "application/json" : "text/html" }),
});
function lsScen() { try { return JSON.parse(localStorage.getItem("ebs_scenarios") || "[]"); } catch (e) { return []; } }
function lsScenSave(list) { try { localStorage.setItem("ebs_scenarios", JSON.stringify(list)); } catch (e) { /* ignore */ } }
async function apiFetch(url, opts = {}) {
  if (!STATIC) return fetch(url, opts);
  const body = opts.body ? JSON.parse(opts.body) : {};
  const path = url.replace(/^\/api\//, "");
  if (path === "meta") return mkRes(await pyCall("meta", {}));
  if (path === "run") return mkRes(await pyCall("run", { params: body.params || {}, robust: body.robust !== false }));
  if (path === "sweep") return mkRes(await pyCall("sweep", { params: body.params || {} }));
  if (path === "report") {
    if (body.format === "pdf") return mkRes("", false);   // PDF: Browser-Druckdialog
    return mkRes(await pyCall("report", body), true, "html");
  }
  if (path.startsWith("scenarios")) {
    const list = lsScen();
    if ((opts.method || "GET") === "GET") return mkRes(JSON.stringify(list));
    if (opts.method === "POST") {
      const sid = (body.name || "Szenario").replace(/[^a-zA-Z0-9_-]+/g, "_").slice(0, 60) || "szenario";
      const now = new Date(); const saved = now.toISOString().slice(0, 16).replace("T", " ");
      const rest = list.filter(x => x.id !== sid);
      rest.push(Object.assign({}, body, { id: sid, saved }));
      lsScenSave(rest); return mkRes(JSON.stringify({ id: sid }));
    }
    if (opts.method === "DELETE") { const id = decodeURIComponent(path.split("/")[1] || ""); lsScenSave(list.filter(x => x.id !== id)); return mkRes(JSON.stringify({ ok: true })); }
  }
  return mkRes("{}", false);
}

const S = {
  meta: null, params: {}, defaults: {}, group: "baustelle", res: null,
  day: "typ", daySel: 0, charts: {}, timer: null, reqId: 0, cmp: [],
};
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const fmt = (v, d = 0) => (v == null || isNaN(v)) ? "–" :
  new Intl.NumberFormat("de-CH", { minimumFractionDigits: d, maximumFractionDigits: d }).format(v);
const chf = v => "CHF " + fmt(v);
const hhmm = h => `${String(Math.floor(h)).padStart(2, "0")}:${String(Math.round((h % 1) * 60)).padStart(2, "0")}`;
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

const COL = {
  grund: "#94a3b8", bagger: "#3b82f6", lkw: "#8b5cf6", bessC: "#67e8f9", bessD: "#10b981",
  pv: "#f59e0b", netz: "#1e293b", gen: "#ef4444", limit: "#dc2626", ziel: "#f97316",
};
const WICON = { sonnig: "☀️", bewoelkt: "⛅", regen: "🌧️" };
const WTXT = { sonnig: "Sonnig", bewoelkt: "Bewölkt", regen: "Regen" };

const ICONS = {
  site: '<path d="M3 20h18M5 20V9l7-5 7 5v11M9 20v-6h6v6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  excavator: '<path d="M3 18h11M4 18v-3h8l1-4h3M16 11l4-6 1 1-3 7M6 21a2 2 0 1 0 0-4h6a2 2 0 1 0 0 4z"/>',
  truck: '<path d="M2 7h11v9H2zM13 10h4l4 4v2h-8M6 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM17 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z"/>',
  bolt: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  chf: '<rect x="3" y="6" width="18" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M7 9v6M17 9v6"/>',
  leaf: '<path d="M5 19c8 0 14-6 14-14C11 5 5 11 5 19zM5 19l7-7"/>',
  plug: '<path d="M9 2v5M15 2v5M6 7h12v4a6 6 0 0 1-12 0zM12 17v5"/>',
  cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 9h6v6H9zM9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
  panel: '<path d="M4 4h16l-2 10H6zM4 9h15M12 4v10M9 14l-1 6M15 14l1 6M7 20h10"/>',
  battery: '<rect x="3" y="7" width="16" height="10" rx="2"/><path d="M21 11v2M7 10v4M11 10v4M15 10v4"/>',
  cube: '<path d="M12 3 3 7.5v9L12 21l9-4.5v-9zM3 7.5 12 12l9-4.5M12 12v9"/>',
  layers: '<path d="M12 3 2 8l10 5 10-5zM2 13l10 5 10-5M2 17.5 12 22l10-4.5"/>',
  gate: '<path d="M3 21V8l9-5 9 5v13M7 21v-8h10v8M7 17h10"/>',
  pin: '<path d="M12 22s7-6.5 7-12a7 7 0 0 0-14 0c0 5.5 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M7 14h3M7 17h3M14 14h3"/>',
  coffee: '<path d="M4 9h13v5a6 6 0 0 1-6 6h-1a6 6 0 0 1-6-6zM17 11h1.5a2.5 2.5 0 0 1 0 5H17M8 3v3M12 3v3"/>',
  gauge: '<path d="M4 18a8 8 0 1 1 16 0M12 18l4-6M8 18h8"/>',
  route: '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3.5 3.5 0 0 0 0-7H9a3.5 3.5 0 0 1 0-7h7"/>',
  cloud: '<path d="M7 17a4.5 4.5 0 1 1 .9-8.9A6 6 0 0 1 19 10a3.5 3.5 0 0 1-1 7zM9 20l-1 2M13 20l-1 2M17 20l-1 2"/>',
  dice: '<rect x="4" y="4" width="16" height="16" rx="3"/><circle cx="9" cy="9" r="1.2"/><circle cx="15" cy="15" r="1.2"/><circle cx="15" cy="9" r="1.2"/><circle cx="9" cy="15" r="1.2"/>',
  frame: '<path d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4"/><circle cx="12" cy="12" r="3"/>',
  building: '<path d="M4 21V5l8-3 8 3v16M4 21h16M9 9h1M14 9h1M9 13h1M14 13h1M10 21v-4h4v4"/>',
  crane: '<path d="M6 21V4M6 4h15M6 4 2 8h4M10 4v3M18 4v5M16.5 9h3v3h-3zM3 21h6"/>',
  mixer: '<path d="M2 16h3l2-5h7l3 5h3M14 11l2-5 4 2-2 5M6 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM17 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z"/>',
  tools: '<path d="M14.5 6.5a3.5 3.5 0 0 0-4.6 4.4L4 16.8 7.2 20l5.9-5.9a3.5 3.5 0 0 0 4.4-4.6l-2 2-2.3-.6-.6-2.3z"/>',
  drill: '<path d="M8 3h8v6H8zM10 9v4h4V9M12 13v8M10 17l2 4 2-4"/>',
  pump: '<circle cx="9" cy="13" r="5"/><path d="M9 8V3h6M14 13h7M19 10v6"/>',
  fuel: '<path d="M4 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16M3 21h12M6 8h6M14 10h2a2 2 0 0 1 2 2v4a1.5 1.5 0 0 0 3 0V8l-3-3"/>',
  plus: '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M12 8v8M8 12h8"/>',
  engine: '<rect x="3" y="8" width="14" height="10" rx="1.5"/><path d="M17 11h3v4h-3M7 8V5h6v3M7 13h6M10 11v4"/>',
};

// ------------------------------------------------------------------ init
async function init() {
  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.font.size = 11.5;
  Chart.defaults.color = css("--muted");
  Chart.defaults.borderColor = css("--line");
  S.meta = await (await apiFetch("/api/meta")).json();
  S.meta.params.forEach(p => { S.defaults[p.key] = structuredClone(p.default); });
  S.params = structuredClone(S.defaults);
  try {
    const saved = JSON.parse(localStorage.getItem("ebs_params") || "null");
    if (saved) Object.assign(S.params, saved);
  } catch (e) { /* ohne Speicher weiter */ }
  // Deep-Links: ?preset=e_pv_bess&tab=kosten&group=energie&day=max
  const q = new URLSearchParams(location.search);
  if (q.get("preset") && S.meta.presets[q.get("preset")]) {
    S.params = Object.assign(structuredClone(S.defaults), structuredClone(S.meta.presets[q.get("preset")].p));
  } else if (q.get("preset") === "default") {
    S.params = structuredClone(S.defaults);
  }
  if (q.get("group")) S.group = q.get("group");
  if (q.get("sub")) S.sub = { [S.group]: q.get("sub") };
  buildPresetSelect();
  if (q.get("preset") && S.meta.presets[q.get("preset")]) $("#presetSelect").value = q.get("preset");
  try { S.phase = localStorage.getItem("ebs_phase") || "aushub"; } catch (e) { S.phase = "aushub"; }
  if (q.get("phase")) S.phase = q.get("phase");
  if (!S.meta.phases.some(x => x.id === S.phase)) S.phase = "aushub";
  renderPhaseSel();
  buildGroupTabs();
  renderGroup();
  bindUi();
  initResizer();
  initProjectName();
  initCtx();
  if (q.get("day")) { S.day = q.get("day"); $$("#daySeg button").forEach(x => x.classList.toggle("active", x.dataset.day === S.day)); }
  { const b = $(`#tabs button[data-tab="${q.get("tab") || "konfig"}"]`); if (b) b.click(); }
  await run();
  if (q.get("sweep")) runSweep();
  if (q.get("home")) openOverview();
  if (q.get("ctx")) $("#ctx").classList.add("open");
  if (q.get("cmp")) comparePresets();
}

function buildPresetSelect() {
  const sel = $("#presetSelect");
  sel.innerHTML = `<option value="">— eigene Konfiguration —</option>` +
    Object.entries(S.meta.presets).map(([k, v]) => `<option value="${k}">${v.name}</option>`).join("");
  sel.onchange = () => {
    const pr = S.meta.presets[sel.value];
    if (!pr) return;
    S.params = Object.assign(structuredClone(S.defaults), structuredClone(pr.p));
    setScenarioName(pr.name);
    applyLinkedPresets();
    renderGroup(); buildGroupTabs(); run();
    toast(`Vorlage geladen: ${pr.name}`);
  };
}

function changedCount(group) {
  return S.meta.params.filter(p => p.group === group && !same(S.params[p.key], S.defaults[p.key])).length;
}
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

// ------------------------------------------------------------------ Bauphasen
function renderPhaseSel() {
  const ph = S.meta.phases, cur = ph.find(x => x.id === S.phase);
  const grp = b => `<div class="ph-grp"><span>${b}</span><div class="ph-btns">${ph.filter(x => x.bereich === b).map(x =>
    `<button data-ph="${x.id}" class="${x.id === S.phase ? "active" : ""}" title="${esc(x.desc)}${x.status === "geplant" ? " (in Vorbereitung)" : ""}">${x.label}${x.status === "geplant" ? `<span class="soon">geplant</span>` : ""}</button>`).join("")}</div></div>`;
  $("#phaseSel").innerHTML = `<div class="ph-label">Bauphase</div><div class="ph-row">${grp("Tiefbau")}${grp("Hochbau")}</div>`;
  $$("#phaseSel button").forEach(b => b.onclick = () => setPhase(b.dataset.ph));
  $("#phaseSub").textContent = `${cur.bereich} – ${cur.label}`;
  const active = cur.status === "aktiv";
  $("#groupTabs").hidden = !active;
  const ban = $("#phaseBanner");
  ban.hidden = active;
  if (!active) ban.innerHTML = `Bauphase <b>${cur.bereich} – ${cur.label}</b> ist im Prototyp noch nicht berechnet. Die Ergebnisse unten gelten weiterhin für <a href="#" id="toAushub">Tiefbau – Aushub</a>.`;
  const ta = $("#toAushub"); if (ta) ta.onclick = e => { e.preventDefault(); setPhase("aushub"); };
}
function setPhase(id) {
  S.phase = id;
  try { localStorage.setItem("ebs_phase", id); } catch (e) { /* ignore */ }
  renderPhaseSel(); renderGroup();
}
function renderPhasePreview(cur) {
  $("#groupHead").innerHTML = `<h2>${cur.bereich} – ${cur.label}</h2><p>${esc(cur.desc)}</p>`;
  $("#params").innerHTML = `<div class="phase-preview">
    <div class="pp-note">In Vorbereitung: Für diese Bauphase sind Maschinen und Logistik anders. Die Konfiguration ist unten skizziert und wird in einer nächsten Version berechnet.</div>
    <div class="section-label">Themen dieser Bauphase</div>
    <div class="pp-grid">${cur.topics.map(([ic, t, d]) => `<div class="pp-t"><span class="ic"><svg viewBox="0 0 24 24">${ICONS[ic] || ""}</svg></span>
      <div><b>${t}</b><span>${d}</span><br><span class="tag">geplant</span></div></div>`).join("")}</div>
    <button class="btn ghost" style="margin-top:14px;width:100%" id="ppBack">Zurück zu Tiefbau – Aushub</button></div>`;
  $("#ppBack").onclick = () => setPhase("aushub");
}

// Hervorhebung in der Konfiguration (rechts) passend zur Auswahl links
function sendHL(group, sub) {
  const fr = $("#ovFrame");
  if (fr && fr.contentWindow) fr.contentWindow.postMessage({ type: "ebs-hl", group, sub: sub || "" }, "*");
}
function currentHL() {
  if (S.phase && S.phase !== "aushub") return sendHL("", "");
  const subs = (S.meta.subgroups || {})[S.group];
  sendHL(S.group, subs ? ((S.sub || {})[S.group] || subs[0].id) : "");
}

function buildGroupTabs() {
  $("#groupTabs").innerHTML = S.meta.groups.map(g => {
    const n = changedCount(g.id);
    return `<button data-g="${g.id}" class="${g.id === S.group ? "active" : ""}">
      <svg viewBox="0 0 24 24">${ICONS[g.icon] || ""}</svg>${g.label}${n ? `<span class="dot">${n}</span>` : ""}</button>`;
  }).join("");
  $$("#groupTabs button").forEach(b => {
    b.onclick = () => { S.group = b.dataset.g; S.costFocus = null; buildGroupTabs(); renderGroup(); };
    b.onmouseenter = () => sendHL(b.dataset.g, "");
    b.onmouseleave = currentHL;
  });
}

// ------------------------------------------------------------------ parameter rendering
function renderGroup() {
  const cur = (S.meta.phases || []).find(x => x.id === S.phase);
  if (cur && cur.status !== "aktiv") return renderPhasePreview(cur);
  if (S.group === "kosten") return renderCostSheet();
  const g = S.meta.groups.find(x => x.id === S.group);
  $("#groupHead").innerHTML = `<h2>${g.label}</h2><p>${g.desc}</p>`;
  let ps = S.meta.params.filter(p => p.group === S.group && !p.hidden);
  const subs = (S.meta.subgroups || {})[S.group];
  let subHtml = "", enableHtml = "", disabled = false, sg = null;
  if (subs) {
    S.sub = S.sub || {};
    if (!S.sub[S.group]) S.sub[S.group] = subs[0].id;
    sg = subs.find(x => x.id === S.sub[S.group]) || subs[0];
    subHtml = `<div class="subnav" style="grid-template-columns:repeat(${subs.length},minmax(0,1fr))">${subs.map(x => {
      const st = subStatus(x);
      return `<button data-sub="${x.id}" class="${x.id === sg.id ? "active" : ""} ${st.on ? "on" : "off"} ${st.warn ? "warn" : ""}">
        <span class="sub-ic"><svg viewBox="0 0 24 24">${ICONS[x.icon] || ""}</svg></span>
        <span class="sub-l">${x.label}</span><span class="sub-s">${st.text}</span></button>`;
    }).join("")}</div>
      <div class="sub-head"><b>${sg.title || sg.label}</b><p>${sg.desc}</p></div>`;
    if (sg.enable) {
      const on = subStatus(sg).on;
      disabled = !on;
      enableHtml = `<div class="param enable ${on ? "is-on" : ""}"><div class="param-top">
        <div class="param-label"><span>${sg.enable.label}</span></div>
        <label class="switch"><input type="checkbox" id="subEnable" ${on ? "checked" : ""}><span></span></label></div>
        ${on ? "" : `<div class="derived">Deaktiviert – einschalten, um die Parameter zu bearbeiten.</div>`}</div>`;
    }
    ps = ps.filter(p => p.sub === sg.id && !(sg.enable && sg.enable.bool === p.key)
      && (!p.only || p.only === S.params.bezugsmodell));
    if (sg.id === "netz" && S.params.netzmodus === "offgrid") {
      ps = ps.filter(p => !["anschluss_a", "cosphi", "spannung_v", "reserve_anschluss"].includes(p.key));
    }
  }
  let prim = disabled ? [] : ps.filter(p => p.primary), sec = disabled ? [] : ps.filter(p => !p.primary);
  if (!prim.length && sec.length) { prim = sec; sec = []; }   // Untergruppe ohne Hauptparameter: alles direkt zeigen
  const nSecChanged = sec.filter(p => !same(S.params[p.key], S.defaults[p.key])).length;
  const box = $("#params");
  const emptyNote = sg && !disabled && !prim.length && !sec.length
    ? `<div class="sub-note">Diese Werte werden jetzt pro Fahrzeug festgelegt: <a href="#" data-jumpg="bagger.flotte">Bagger → Flotte</a> und <a href="#" data-jumpg="lkw.flotte">Transport → Flotte</a>.</div>` : "";
  const offNote = sg && sg.id === "netz" && S.params.netzmodus === "offgrid"
    ? `<div class="sub-note">Off-Grid: Kein Netzanschluss. Versorgung über <a href="#" data-jump="pv">PV</a>, <a href="#" data-jump="bess">Batterie</a> und <a href="#" data-jump="gen">Aggregat</a>.</div>` : "";
  box.innerHTML = `${subHtml}${enableHtml}${offNote}${emptyNote}
    ${prim.length ? `<div class="section-label"><span class="pill">Haupt</span> Hauptparameter</div>` : ""}
    <div id="pPrim"></div>
    ${sec.length ? `<details class="secondary" ${nSecChanged || (sg && sg.id === "route") ? "open" : ""}>
      <summary>Weitere Annahmen (Standardwerte) · ${sec.length}${nSecChanged ? ` · ${nSecChanged} geändert` : ""}</summary>
      <div id="pSec"></div></details>` : ""}`;
  if (S.group === "lkw" && sg && sg.id === "route") $("#pPrim").insertAdjacentHTML("beforebegin", routeViz());
  prim.forEach(p => $("#pPrim").appendChild(paramEl(p)));
  sec.forEach(p => $("#pSec").appendChild(paramEl(p)));
  $$("#params .subnav button").forEach(b => {
    b.onclick = () => { S.sub[S.group] = b.dataset.sub; renderGroup(); };
    b.onmouseenter = () => sendHL(S.group, b.dataset.sub);
    b.onmouseleave = currentHL;
  });
  $$("#params [data-jump]").forEach(a => a.onclick = e => { e.preventDefault(); S.sub[S.group] = a.dataset.jump; renderGroup(); });
  $$("#params [data-jumpg]").forEach(a => a.onclick = e => { e.preventDefault(); const [g, sb] = a.dataset.jumpg.split("."); S.group = g; S.sub[g] = sb; buildGroupTabs(); renderGroup(); });
  const en = $("#subEnable");
  if (en) en.onchange = () => toggleSub(sg, en.checked);
  addCostStrip();
  derivedHints();
  currentHL();
}

// ------------------------------------------------------------------ Routen-Visualisierung (alle Parameter des Umlaufs)
function routeViz() {
  const p = S.params, l = S.res && S.res.logistik;
  const fahrt = 60 * p.distanz_km / p.geschwindigkeit_kmh;
  const beladen = l ? l.belade_min : 7;
  const segs = [["Beladen", beladen, "#3b82f6", "aus Mulde ÷ Bagger m³/h"], ["Rangieren", p.rangier_min, "#94a3b8", "Rangieren/Wechsel"],
    ["Fahrt beladen", fahrt, "#475569", `${fmt(p.distanz_km)} km ÷ ${fmt(p.geschwindigkeit_kmh)} km/h`], ["Abkippen", p.entlade_min, "#f59e0b", "Abkippen/Wartezeit"],
    ["Rückfahrt", fahrt, "#cbd5e1", "leer zurück"]];
  const tot = segs.reduce((a, x) => a + x[1], 0);
  let x = 0;
  const bars = segs.map(([n, v, c, h]) => { const w = 340 * v / tot; const r = `<rect x="${x.toFixed(1)}" y="92" width="${w.toFixed(1)}" height="22" fill="${c}"><title>${n}: ${fmt(v, 1)} min (${h})</title></rect>`
    + (w > 26 ? `<text x="${(x + w / 2).toFixed(1)}" y="107" font-size="10.5" text-anchor="middle" fill="${c === "#cbd5e1" ? "#0f1b2a" : "#fff"}" font-weight="600">${fmt(v)}</text>` : ""); x += w; return r; }).join("");
  const leg = segs.map(([n, v, c, h], i) => `<div><i style="background:${c}"></i><b>${n}</b> ${fmt(v, 1)} min<span>${h}</span></div>`).join("");
  return `<div class="route-viz">
    <svg viewBox="0 0 340 122" width="100%">
      <rect x="0" y="14" width="78" height="34" rx="8" fill="#f6efe6" stroke="#d6c3a5"/><text x="39" y="35" font-size="11" text-anchor="middle" font-weight="600" fill="#0f1b2a">Baustelle</text>
      <rect x="262" y="14" width="78" height="34" rx="8" fill="#f1f5f9" stroke="#94a3b8"/><text x="301" y="35" font-size="11" text-anchor="middle" font-weight="600" fill="#0f1b2a">Deponie</text>
      <line x1="84" y1="26" x2="256" y2="26" stroke="#475569" stroke-width="2" marker-end="url(#rv)"/>
      <line x1="256" y1="38" x2="84" y2="38" stroke="#94a3b8" stroke-width="2" stroke-dasharray="4 3" marker-end="url(#rv)"/>
      <defs><marker id="rv" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#64748b"/></marker></defs>
      <text x="170" y="19" font-size="11" text-anchor="middle" font-weight="700" fill="#0f1b2a">${fmt(p.distanz_km)} km · ${fmt(p.geschwindigkeit_kmh)} km/h</text>
      <text x="170" y="56" font-size="10" text-anchor="middle" fill="#5d6b7c">beladen hin · leer zurück</text>
      <text x="0" y="84" font-size="10.5" fill="#5d6b7c">Umlauf pro LKW</text><text x="340" y="84" font-size="11" text-anchor="end" font-weight="700" fill="#0f1b2a">${fmt(tot)} min</text>
      ${bars}
    </svg><div class="rv-leg">${leg}</div></div>`;
}

// ------------------------------------------------------------------ Kostenblatt
// Abschnitte: Thema, Parameter, Kostenpositionen (für Summen)
const COST_SECTIONS = [
  { id: "strom", label: "Strom & Netz", icon: "bolt", topic: "energie", sub: "netz",
    keys: ["strom_energie_rp", "strom_netz_rp", "strom_abgaben_rp", "leistungspreis", "verteiler_miete_woche", "anschluss_einmalig"],
    match: x => ["Energie", "Leistung", "Netzanschluss"].includes(x.kategorie) && !/Depot/.test(x.name) },
  { id: "treibstoff", label: "Treibstoff", icon: "fuel", topic: "bagger", sub: "diesel",
    keys: ["diesel_chf_l", "hvo_chf_l"], match: x => x.kategorie === "Treibstoff" },
  { id: "bagger", label: "Bagger", icon: "excavator", topic: "bagger", sub: "flotte", fleet: "bagger_flotte",
    keys: ["maschinist_chf_h", "antransport_chf"], match: x => x.kategorie === "Maschinen" },
  { id: "transport", label: "Transport", icon: "truck", topic: "lkw", sub: "flotte", fleet: "lkw_flotte",
    keys: ["lsva_rp_tkm", "lsva_elektro_rabatt", "strom_depot_rp"], match: x => x.kategorie === "Transport" || /Depot/.test(x.name) },
  { id: "anlagen", label: "Anlagen (Speicher, PV, Lader, Aggregat)", icon: "battery", topic: "energie", sub: "bess",
    keys: ["bezugsmodell", "bess_miete_kwh_woche", "bess_capex_kwh", "pv_miete_kwp_woche", "pv_capex_kwp", "lader_miete_woche", "lader_capex",
           "genset_miete_kva_woche", "lebensdauer_jahre", "auslastung_jahr", "transport_installation"], match: x => x.kategorie === "Komponenten" },
  { id: "eigene", label: "Eigene Positionen", icon: "plus", topic: null,
    keys: ["custom_kosten"], match: x => !["Energie", "Leistung", "Netzanschluss", "Treibstoff", "Maschinen", "Transport", "Komponenten"].includes(x.kategorie) },
];
const SUB2SEC = { strom: "strom", treibstoff: "treibstoff", fahrzeuge: "bagger", komponenten: "anlagen", eigene: "eigene" };
function costTotal(sec) {
  if (!S.res) return null;
  return S.res.eco.positionen.filter(sec.match).reduce((a, x) => a + x.chf, 0);
}
const kchf = v => v == null ? "…" : v >= 10000 ? `CHF ${fmt(v / 1000)}k` : `CHF ${fmt(v)}`;
function costRow(p) {
  const v = S.params[p.key], ch = !same(v, S.defaults[p.key]);
  const tip = esc([p.help, p.source ? "Quelle/Annahme: " + p.source : "", "Standard: " + fmtDefault(p)].filter(Boolean).join("\n"));
  if (p.type === "select") return `<div class="cr ${ch ? "ch" : ""}"><span class="cr-l" title="${tip}">${p.label}</span>
      <div class="seg cr-seg">${p.options.map(o => `<button data-k="${p.key}" data-v="${o.value}" class="${String(o.value) === String(v) ? "active" : ""}">${o.label}</button>`).join("")}</div></div>`;
  if (p.type === "table") return `<div class="cr cr-tab ${ch ? "ch" : ""}"><span class="cr-l" title="${tip}">${p.label}</span>
      <div class="cr-grid">${Object.entries(v).map(([a, x]) => `<label>${a} A<span class="cr-in"><input type="number" step="250" data-k="${p.key}" data-t="${a}" value="${x}"><em>CHF</em></span></label>`).join("")}</div></div>`;
  return `<div class="cr ${ch ? "ch" : ""}"><span class="cr-l" title="${tip}">${p.label}${ch ? ` <button class="cr-reset" data-reset="${p.key}" title="Standard">↺</button>` : ""}</span>
      <span class="cr-in"><input type="number" step="${p.step}" min="${p.min}" max="${p.max}" data-k="${p.key}" value="${v}"><em>${p.unit}</em></span></div>`;
}
function fleetCostRows(sec) {
  const isB = sec.fleet === "bagger_flotte", kat = isB ? S.meta.bagger_katalog : S.meta.lkw_katalog;
  const rows = S.params[sec.fleet] || [];
  const fields = isB ? [["miete_tag", "CHF/Tag"], ["maschinist_chf_h", "Maschinist CHF/h"], ["antransport_chf", "Antransport CHF"]] : [["chf_h", "CHF/h inkl. Fahrer"], ["gesamtgewicht_t", "t (LSVA)"]];
  return `<div class="cr-fleet">${rows.map((r, i) => {
    const base = kat[r.typ] || {};
    return `<div class="crf-row"><span class="crf-n">${r.anzahl} ×</span><span class="crf-l" title="${esc(base.label || r.typ)}">${esc(base.label || r.typ)}</span>
      ${fields.map(([k, u]) => { const def = base[k] ?? S.params[k]; const val = r[k] ?? "";
        return `<label class="crf-f">${u}<span class="cr-in ${val !== "" ? "ch" : ""}"><input type="number" data-fleet="${sec.fleet}" data-i="${i}" data-fk="${k}" value="${val}" placeholder="${def ?? ""}"></span></label>`; }).join("")}</div>`;
  }).join("")}<div class="muted small">Leer = Katalogwert bzw. Standard. Weitere Fahrzeugdaten unter <a href="#" data-topic="${sec.topic}.flotte">${sec.label} → Flotte</a>.</div></div>`;
}
function renderCostSheet() {
  const g = S.meta.groups.find(x => x.id === "kosten");
  $("#groupHead").innerHTML = `<h2>${g.label}</h2><p>Alle Kosteneingaben auf einem Blatt, gruppiert nach Thema. Summen aus der aktuellen Berechnung.</p>`;
  const total = S.res ? S.res.eco.total : null;
  const want = S.costFocus;
  const pIdx = Object.fromEntries(S.meta.params.map(p => [p.key, p]));
  const kauf = S.params.bezugsmodell === "kauf";
  const nav = `<div class="subnav cost-nav" style="grid-template-columns:repeat(3,minmax(0,1fr))">${COST_SECTIONS.map(sec =>
    `<button data-sec="${sec.id}" class="on ${want === sec.id ? "active" : ""}"><span class="sub-ic"><svg viewBox="0 0 24 24">${ICONS[sec.icon] || ""}</svg></span>
      <span class="sub-l">${sec.label.split(" (")[0]}</span><span class="sub-s">${kchf(costTotal(sec))}</span></button>`).join("")}</div>`;
  const secs = COST_SECTIONS.map(sec => {
    const keys = sec.keys.filter(k => pIdx[k] && (!pIdx[k].only || pIdx[k].only === S.params.bezugsmodell));
    const t = costTotal(sec);
    return `<section class="cost-sec ${want === sec.id ? "focus" : ""}" id="cs-${sec.id}">
      <div class="cs-head"><span class="cs-ic"><svg viewBox="0 0 24 24">${ICONS[sec.icon] || ""}</svg></span>
        <b>${sec.label}</b><span class="cs-tot">${kchf(t)}${total && t != null ? ` <small>${fmt(t / total * 100)} %</small>` : ""}</span>
        ${sec.topic ? `<a href="#" class="cs-link" data-topic="${sec.topic}.${sec.sub}" title="Zum Thema">Thema →</a>` : ""}</div>
      ${sec.fleet ? fleetCostRows(sec) : ""}
      ${sec.fleet && keys.length && sec.id === "bagger" ? `<div class="cs-subh">Standardsätze (gelten, wo pro Bagger leer)</div>` : ""}
      ${sec.fleet && sec.id === "transport" ? `<div class="cs-subh">Abgaben und Depotstrom</div>` : ""}
      <div class="cs-rows">${keys.map(k => pIdx[k].type === "custom" ? "" : costRow(pIdx[k])).join("")}</div>
      ${sec.id === "eigene" ? `<div id="customHost"></div>` : ""}
    </section>`;
  }).join("");
  $("#params").innerHTML = `${nav}<div class="cost-total">Total Projektkosten <b>${kchf(total)}</b>${S.res ? ` · ${fmt(S.res.eco.chf_m3, 1)} CHF/m³` : ""}</div>${secs}`;
  const host = $("#customHost");
  if (host) host.appendChild(paramEl(pIdx.custom_kosten));
  $$("#params .cost-nav button").forEach(b => b.onclick = () => { S.costFocus = b.dataset.sec; renderCostSheet(); });
  $$("#params [data-topic]").forEach(a => a.onclick = e => { e.preventDefault(); const [tg, sb] = a.dataset.topic.split("."); S.group = tg; S.sub = S.sub || {}; S.sub[tg] = sb; buildGroupTabs(); renderGroup(); });
  $$("#params .cs-rows input[data-k]").forEach(inp => inp.onchange = () => {
    const p = pIdx[inp.dataset.k];
    if (inp.dataset.t) { const t = structuredClone(S.params[p.key]); t[inp.dataset.t] = +inp.value; set(p.key, t); }
    else set(p.key, Math.min(p.max ?? Infinity, Math.max(p.min ?? -Infinity, +inp.value)));
  });
  $$("#params .cr-seg button").forEach(b => b.onclick = () => {
    const p = pIdx[b.dataset.k]; const o = p.options.find(o => String(o.value) === b.dataset.v); set(p.key, o.value); renderCostSheet(); });
  $$("#params [data-reset]").forEach(b => b.onclick = () => { set(b.dataset.reset, structuredClone(S.defaults[b.dataset.reset])); renderCostSheet(); });
  $$("#params input[data-fleet]").forEach(inp => inp.onchange = () => {
    const arr = structuredClone(S.params[inp.dataset.fleet]); const r = arr[+inp.dataset.i];
    if (inp.value === "") delete r[inp.dataset.fk]; else r[inp.dataset.fk] = +inp.value;
    set(inp.dataset.fleet, arr);
  });
  if (want) { const el = $("#cs-" + want); if (el) el.scrollIntoView({ block: "start", behavior: "smooth" }); }
  currentHL();
}
// Kostenleiste am Ende eines Themas (Thema → Kosten)
const TOPIC2SEC = { bagger: ["bagger", "treibstoff"], lkw: ["transport"], energie: ["strom", "anlagen"] };
function addCostStrip() {
  const secs = TOPIC2SEC[S.group];
  if (!secs) return;
  const parts = secs.map(id => COST_SECTIONS.find(x => x.id === id));
  const el = document.createElement("div");
  el.className = "cost-strip";
  el.innerHTML = `<span class="cs-ic"><svg viewBox="0 0 24 24">${ICONS.chf}</svg></span><div>${parts.map(sec =>
    `<div><span>Kosten ${sec.label.split(" (")[0]}</span> <b>${kchf(costTotal(sec))}</b> <a href="#" data-cs="${sec.id}">bearbeiten →</a></div>`).join("")}</div>`;
  $("#params").appendChild(el);
  $$("a[data-cs]", el).forEach(a => a.onclick = e => { e.preventDefault(); S.costFocus = a.dataset.cs; S.group = "kosten"; buildGroupTabs(); renderGroup(); });
}

// Status je Untergruppe (Kurzwert unter dem Sub-Icon)
function subStatus(x, group = S.group) {
  const p = S.params, off = p.netzmodus === "offgrid", el = p.bagger_antrieb === "elektrisch";
  const r = S.res;
  const on = (text, ok = true, warn = false) => ({ on: ok, text, warn });
  switch (`${group}.${x.id}`) {
    case "baustelle.grube": return on(`${fmt(p.volumen_m3)} m³`);
    case "baustelle.material": return on(`${fmt(p.dichte_t_m3, 1)} t/m³`);
    case "baustelle.platz": return on(`${p.zufahrten} Zuf. · ${p.lkw_warteplaetze} Pl.`);
    case "baustelle.standort": return on(`${fmt(p.breitengrad, 2)}° N`);
    case "ablauf.bauzeit": return on(`${p.dauer_wochen} Wo. · ${p.tage_pro_woche} T`);
    case "ablauf.arbeitszeit": return on(`${hhmm(p.arbeitsbeginn)}–${hhmm(p.arbeitsende)}`);
    case "ablauf.pausen": return on(`${p.mittag_dauer_min}′${p.znueni ? " + Znüni" : ""}`);
    case "bagger.flotte": { const fl = p.bagger_flotte || [], kb = S.meta.bagger_katalog;
      const n = fl.reduce((a, r) => a + (+r.anzahl || 0), 0), ne = fl.reduce((a, r) => a + ((kb[r.typ] || {}).antrieb === "elektrisch" ? (+r.anzahl || 0) : 0), 0);
      return on(`${n} × ${ne === n ? "elektr." : ne ? "gemischt" : "Diesel"}`); }
    case "bagger.batterie": { const rp = S.res ? S.res.params : p; return on(rp.bagger_anzahl_e ? "Laden" : "nur E-Bagger", !!rp.bagger_anzahl_e); }
    case "bagger.leistung": return on(`σ ${fmt(p.bagger_lastvariabilitaet, 2)}`);
    case "bagger.diesel": return on(`Ref. ${fmt(p.bagger_diesel_arbeit_lh, 1)} l/h`);
    case "lkw.flotte": { const n = (p.lkw_flotte || []).reduce((a, x) => a + (+x.anzahl || 0), 0);
      return on(p.lkw_auto ? (r ? `auto · ${r.logistik.lkw}` : "auto") : `${n} LKW`); }
    case "lkw.route": return on(`${fmt(p.distanz_km)} km`);
    case "lkw.elkw": { const ne = r ? r.logistik.lkw_e : 0; return on(ne ? `${ne} E-LKW` : "keine", ne > 0); }
    case "lkw.diesel": return on(`Ref. ${fmt(p.lkw_diesel_l100)} l/100`);
    case "wetter.saison": return on({ winter: "Winter", fruehling: "Frühling", sommer: "Sommer", herbst: "Herbst" }[p.saison]);
    case "wetter.wetter": return on(`☀ ${p.anteil_sonnig} % · ☂ ${p.anteil_regen} %`);
    case "wetter.robust": return on(`${p.mc_laeufe} Läufe`);
    case "co2.strom": return on(`${fmt(p.strom_g_kwh)} g/kWh`);
    case "co2.treibstoff": return on(`${fmt(p.diesel_ttw + p.diesel_wtt, 2)} kg/l`);
    case "co2.grenze": return on(p.scope_lkw ? "inkl. LKW" : "ohne LKW");
    case "energie.netz": return on(off ? "Off-Grid" : `${p.anschluss_a} A`, true, off && !(p.bess_kwh > 0) && !(p.genset_kva > 0));
    case "energie.ems": return on(p.lademanagement ? "aktiv" : "aus", !!p.lademanagement);
    case "energie.pv": return on(p.pv_kwp > 0 ? `${fmt(p.pv_kwp)} kWp` : "aus", p.pv_kwp > 0);
    case "energie.bess": return on(p.bess_kwh > 0 ? `${fmt(p.bess_kwh)} kWh` : "aus", p.bess_kwh > 0);
    case "energie.gen": return on(p.genset_kva > 0 ? `${fmt(p.genset_kva)} kVA` : "aus", p.genset_kva > 0);
    case "kosten.strom": return on(`${fmt(p.strom_energie_rp + p.strom_netz_rp + p.strom_abgaben_rp, 1)} Rp`);
    case "kosten.treibstoff": return on(`${fmt(p.diesel_chf_l, 2)} CHF/l`);
    case "kosten.fahrzeuge": return on(`LSVA ${fmt(p.lsva_rp_tkm, 2)} Rp`);
    case "kosten.komponenten": return on(p.bezugsmodell === "kauf" ? "Kauf" : "Miete");
    case "kosten.eigene": { const n = (p.custom_kosten || []).length; return on(n ? `${n} Pos.` : "keine", n > 0); }
  }
  return on("");
}
// Komponente ein-/ausschalten; letzte Werte werden gemerkt
function toggleSub(sg, on) {
  S.subMem = S.subMem || {};
  const e = sg.enable;
  if (e.bool) {
    set(e.bool, on);
  } else if (on) {
    const vals = S.subMem[sg.id] || e.on;
    Object.entries(vals).forEach(([k, v]) => { S.params[k] = v; });
    set(Object.keys(vals)[0], vals[Object.keys(vals)[0]]);
  } else {
    S.subMem[sg.id] = Object.fromEntries(Object.keys(e.on).map(k => [k, S.params[k]]));
    Object.keys(e.on).forEach(k => { S.params[k] = 0; });
    set(Object.keys(e.on)[0], 0);
  }
  renderGroup(); buildGroupTabs();
}

function paramEl(p) {
  const el = document.createElement("div");
  const v = S.params[p.key];
  const changed = !same(v, S.defaults[p.key]);
  el.className = `param ${p.primary ? "primary" : ""} ${changed ? "changed" : ""}`;
  el.dataset.key = p.key;
  const tip = [p.help, p.source ? "Quelle/Annahme: " + p.source : "", "Standard: " + fmtDefault(p)].filter(Boolean).join("\n");
  const label = `<div class="param-label"><span>${p.label}</span><span class="info" title="${esc(tip)}">i</span>
      ${changed ? `<button class="reset" title="Auf Standard zurücksetzen">↺</button>` : ""}</div>`;

  if (p.type === "number") {
    el.innerHTML = `<div class="param-top">${label}
      <div class="num"><button class="stepper" data-d="-1">−</button><input type="number" step="${p.step}" value="${v}">
      <span class="unit">${p.unit}</span><button class="stepper" data-d="1">+</button></div></div>
      <input type="range" min="${p.min}" max="${p.max}" step="${p.step}" value="${v}"><div class="derived"></div>`;
    const num = $("input[type=number]", el), rng = $("input[type=range]", el);
    const setv = (x, live) => {
      x = Math.min(p.max, Math.max(p.min, +x));
      x = +(+x).toFixed(6);
      num.value = x; rng.value = x; set(p.key, x, live);
    };
    rng.oninput = () => setv(rng.value, true);
    rng.onchange = () => setv(rng.value);
    num.onchange = () => setv(num.value);
    $$(".stepper", el).forEach(b => b.onclick = () => setv(+num.value + (+b.dataset.d) * p.step));
  } else if (p.type === "select") {
    const opts = p.options;
    if (opts.length <= 3 && opts.every(o => String(o.label).length < 28)) {
      el.innerHTML = `${label}<div class="seg">${opts.map(o =>
        `<button data-v="${o.value}" class="${String(o.value) === String(v) ? "active" : ""}">${o.label}</button>`).join("")}</div>`;
      $$(".seg button", el).forEach(b => b.onclick = () => {
        const o = opts.find(o => String(o.value) === b.dataset.v);
        set(p.key, o.value); renderGroup();
      });
    } else {
      el.innerHTML = `${label}<select>${opts.map(o =>
        `<option value="${o.value}" ${String(o.value) === String(v) ? "selected" : ""}>${o.label}</option>`).join("")}</select>
        <div class="derived"></div>`;
      $("select", el).onchange = e => {
        const o = opts.find(o => String(o.value) === e.target.value);
        set(p.key, o.value); renderGroup();
      };
    }
  } else if (p.type === "bool") {
    el.innerHTML = `<div class="param-top">${label}<label class="switch"><input type="checkbox" ${v ? "checked" : ""}><span></span></label></div>`;
    $("input", el).onchange = e => { set(p.key, e.target.checked); renderGroup(); };
  } else if (p.type === "table") {
    el.innerHTML = `${label}<div class="tbl-inputs">${Object.entries(v).map(([k, x]) =>
      `<label>${k} A<input type="number" data-k="${k}" value="${x}" step="500"></label>`).join("")}</div>`;
    $$("input", el).forEach(i => i.onchange = () => {
      const t = structuredClone(S.params[p.key]); t[i.dataset.k] = +i.value; set(p.key, t);
    });
  } else if (p.type === "fleet_bagger" || p.type === "fleet_lkw") {
    renderFleet(el, p, label);
  } else if (p.type === "custom") {
    el.innerHTML = `${label}<div class="derived">Positionen werden in der Kostenaufstellung separat ausgewiesen.</div>
      <div id="customRows"></div><button class="btn ghost small" style="margin-top:8px" id="addCustom">+ Position hinzufügen</button>`;
    const rows = $("#customRows", el);
    const units = [["einmalig", "einmalig"], ["pro_woche", "pro Woche"], ["pro_tag", "pro Arbeitstag"], ["pro_m3", "pro m³"], ["pro_kwh", "pro kWh Netz"]];
    (v || []).forEach((c, i) => {
      const r = document.createElement("div");
      r.className = "custom-row";
      r.innerHTML = `<input placeholder="Bezeichnung" value="${esc(c.name || "")}" data-f="name">
        <input type="number" placeholder="CHF" value="${c.betrag ?? ""}" data-f="betrag">
        <select data-f="einheit">${units.map(([a, b]) => `<option value="${a}" ${c.einheit === a ? "selected" : ""}>${b}</option>`).join("")}</select>
        <button title="Entfernen">✕</button>`;
      $$("[data-f]", r).forEach(inp => inp.onchange = () => {
        const arr = structuredClone(S.params[p.key]);
        arr[i][inp.dataset.f] = inp.dataset.f === "betrag" ? +inp.value : inp.value;
        set(p.key, arr);
      });
      $("button", r).onclick = () => { const arr = structuredClone(S.params[p.key]); arr.splice(i, 1); set(p.key, arr); renderGroup(); };
      rows.appendChild(r);
    });
    $("#addCustom", el).onclick = () => {
      const arr = structuredClone(S.params[p.key] || []);
      arr.push({ name: "Neue Position", betrag: 1000, einheit: "einmalig", kategorie: "Eigene" });
      set(p.key, arr); renderGroup();
    };
  }
  const rs = $(".reset", el);
  if (rs) rs.onclick = () => { set(p.key, structuredClone(S.defaults[p.key])); applyLinkedPresets(p.key); renderGroup(); };
  return el;
}

// ------------------------------------------------------------------ Flotten-Editor (Fahrzeuge einzeln)
S.fleetOpen = S.fleetOpen || {};
function renderFleet(el, p, label) {
  const isB = p.type === "fleet_bagger";
  const kat = isB ? S.meta.bagger_katalog : S.meta.lkw_katalog;
  const felder = isB ? S.meta.bagger_felder : S.meta.lkw_felder;
  const rows = structuredClone(S.params[p.key] || []);
  const opts = sel => ["elektrisch", "diesel"].map(a => `<optgroup label="${a === "elektrisch" ? "Elektrisch" : "Diesel"}">${
    Object.entries(kat).filter(([, v]) => v.antrieb === a).map(([k, v]) =>
      `<option value="${k}" ${k === sel ? "selected" : ""}>${esc(v.label)}${v.klasse ? " · " + v.klasse : ""}</option>`).join("")}</optgroup>`).join("");
  const spec = (r) => {
    const v = Object.assign({}, kat[r.typ] || {});
    if (isB) { if (v.maschinist_chf_h === undefined) v.maschinist_chf_h = S.params.maschinist_chf_h; if (v.antransport_chf === undefined) v.antransport_chf = S.params.antransport_chf; }
    felder.forEach(([k]) => { if (r[k] !== undefined && r[k] !== "") v[k] = +r[k]; });
    return v;
  };
  const summary = v => isB
    ? (v.antrieb === "elektrisch" ? `${fmt(v.batterie_kwh)} kWh · ${fmt(v.ladeleistung_kw)} kW Laden · ${fmt(v.m3h)} m³/h`
                                  : `${fmt(v.diesel_lh, 1)} l/h · ${fmt(v.m3h)} m³/h`)
      + `<br>${fmt(v.miete_tag)} CHF/Tag · Maschinist ${fmt(v.maschinist_chf_h)} CHF/h · Antransport ${fmt(v.antransport_chf)} CHF`
    : `${fmt(v.nutzlast_t, 1)} t · ${fmt(v.volumen_m3, 1)} m³ · ` + (v.antrieb === "elektrisch"
        ? `${fmt(v.batterie_kwh)} kWh · ${fmt(v.verbrauch_kwh_km, 2)} kWh/km` : `${fmt(v.diesel_l100)} l/100 km`) + ` · ${fmt(v.chf_h)} CHF/h`;
  const total = rows.reduce((a, r) => a + (+r.anzahl || 0), 0);
  const nE = rows.reduce((a, r) => a + ((kat[r.typ] || {}).antrieb === "elektrisch" ? (+r.anzahl || 0) : 0), 0);
  const auto = !isB && S.params.lkw_auto;
  const rl = S.res && S.res.logistik;
  let foot = isB ? `Total ${total} Bagger · ${nE} elektrisch · ${total - nE} Diesel`
    : (auto ? `Mischverhältnis aus den Anzahlen · automatisch dimensioniert: <b>${rl ? rl.lkw : "…"} LKW</b>${rl ? ` (${rl.typen.filter(t => t.n).map(t => t.n + "× " + esc((kat[t.typ] || {}).label || t.typ)).join(", ")})` : ""}`
            : `Total ${total} LKW · ${nE} elektrisch${rl ? ` · optimal wären ${rl.lkw_benoetigt}` : ""}`);
  el.innerHTML = `${label}
    <div class="fleet">${rows.map((r, i) => {
      const v = spec(r), key = p.key + i, open = S.fleetOpen[key];
      const changed = felder.some(([k]) => r[k] !== undefined && r[k] !== "");
      return `<div class="fl-row ${v.antrieb === "elektrisch" ? "e" : "d"}" data-i="${i}">
        <div class="fl-top">
          <span class="fl-badge">${v.antrieb === "elektrisch" ? "E" : "D"}</span>
          <select class="fl-typ">${opts(r.typ)}</select>
          <div class="fl-n"><button data-d="-1">−</button><input type="number" min="0" max="60" value="${+r.anzahl || 0}"><button data-d="1">+</button></div>
          <button class="fl-gear ${open ? "on" : ""}" title="Spezifikationen anpassen">⚙</button>
          <button class="fl-del" title="Entfernen">✕</button>
        </div>
        <div class="fl-sum">${summary(v)} <span class="tag ${(kat[r.typ] || {}).q === "H" ? "p" : ""}" title="${esc((kat[r.typ] || {}).quelle || "")}">${(kat[r.typ] || {}).q === "H" ? "Herstellerangabe" : "Richtwert"}</span>${changed ? ` <span class="tag warn">angepasst</span>` : ""}</div>
        ${open ? `<div class="fl-spec">${felder.filter(([k]) => !(v.antrieb === "elektrisch" ? ["diesel_lh", "diesel_l100"] : ["batterie_kwh", "ladeleistung_kw", "verbrauch_kwh_km"]).includes(k))
          .map(([k, lab, u, st]) => `<label>${lab}<span><input type="number" step="${st}" data-k="${k}" value="${r[k] ?? ""}" placeholder="${(kat[r.typ] || {})[k] ?? S.params[k] ?? ""}"><em>${u}</em></span></label>`).join("")}
          <button class="fl-reset">Katalogwerte</button></div>` : ""}
      </div>`;
    }).join("")}
    <button class="btn ghost small fl-add">+ ${isB ? "Bagger" : "LKW-Typ"} hinzufügen</button>
    <div class="derived fl-foot">${foot}</div></div>`;
  const save = arr => { set(p.key, arr); renderGroup(); };
  $$(".fl-row", el).forEach(rowEl => {
    const i = +rowEl.dataset.i;
    $(".fl-typ", rowEl).onchange = e => { const a = structuredClone(rows); a[i] = { typ: e.target.value, anzahl: a[i].anzahl }; save(a); };
    const inp = $(".fl-n input", rowEl);
    inp.onchange = () => { const a = structuredClone(rows); a[i].anzahl = Math.max(0, Math.round(+inp.value || 0)); save(a); };
    $$(".fl-n button", rowEl).forEach(b => b.onclick = () => { const a = structuredClone(rows); a[i].anzahl = Math.max(0, (+a[i].anzahl || 0) + (+b.dataset.d)); save(a); });
    $(".fl-gear", rowEl).onclick = () => { S.fleetOpen[p.key + i] = !S.fleetOpen[p.key + i]; renderGroup(); };
    $(".fl-del", rowEl).onclick = () => { const a = structuredClone(rows); a.splice(i, 1); save(a.length ? a : rows); };
    $$(".fl-spec input", rowEl).forEach(x => x.onchange = () => {
      const a = structuredClone(rows); if (x.value === "") delete a[i][x.dataset.k]; else a[i][x.dataset.k] = +x.value; save(a); });
    const rs = $(".fl-reset", rowEl); if (rs) rs.onclick = () => { const a = structuredClone(rows); a[i] = { typ: a[i].typ, anzahl: a[i].anzahl }; save(a); };
  });
  $(".fl-add", el).onclick = () => {
    const a = structuredClone(rows);
    a.push({ typ: isB ? "liebherr_r920e_hc" : "earocs400", anzahl: 1 });
    S.fleetOpen[p.key + (a.length - 1)] = false; save(a);
  };
}

function fmtDefault(p) {
  const d = p.default;
  if (p.type === "bool") return d ? "Ja" : "Nein";
  if (p.type === "select") return (p.options.find(o => o.value === d) || {}).label || d;
  if (p.type === "table" || p.type === "custom") return "siehe Tabelle";
  return `${fmt(d, p.step < 1 ? 2 : 0)} ${p.unit}`;
}
const esc = s => String(s).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");

function set(key, value, live = false) {
  S.params[key] = value;
  applyLinkedPresets(key);
  const el = $(`.param[data-key="${key}"]`);
  if (el) el.classList.toggle("changed", !same(value, S.defaults[key]));
  $("#presetSelect").value = "";
  try { localStorage.setItem("ebs_params", JSON.stringify(S.params)); } catch (e) { /* ignore */ }
  derivedHints();
  $$("#params .subnav button").forEach(b => {
    const x = ((S.meta.subgroups || {})[S.group] || []).find(z => z.id === b.dataset.sub);
    if (x) { const st = subStatus(x); $(".sub-s", b).textContent = st.text; b.classList.toggle("on", st.on); b.classList.toggle("off", !st.on); }
  });
  if (!live) buildGroupTabs();
  schedule(live ? 600 : 250);
}

function applyLinkedPresets(key) {
  const p = S.params;
  // Bagger-/LKW-Modelle: siehe Flotten-Editor
  if (key === "elkw_preset") {
    const l = S.meta.lkw_presets[p.elkw_preset];
    if (l) p.elkw_batterie_kwh = l.elkw_batterie_kwh;
  }
  if (key === "strom_co2_preset") {
    const c = S.meta.strom_co2_presets[p.strom_co2_preset];
    if (c) p.strom_g_kwh = c.value;
  }
}

function derivedHints() {
  const p = S.params;
  const d = (k, txt) => { const el = $(`.param[data-key="${k}"] .derived`); if (el) el.textContent = txt; };
  d("tiefe_m", `Volumen aus Geometrie: ${fmt(p.laenge_m * p.breite_m * p.tiefe_m)} m³ (Eingabe: ${fmt(p.volumen_m3)} m³)`);
  d("volumen_m3", `≈ ${fmt(p.volumen_m3 * p.dichte_t_m3)} t · ${fmt(p.volumen_m3 * p.auflockerung)} m³ lose`);
  d("bagger_batterie_kwh", `Nutzbar ≈ ${fmt(p.bagger_batterie_kwh * (1 - p.bagger_soc_min))} kWh`);
  d("bagger_preset", (S.meta.bagger_presets[p.bagger_preset] || {}).quelle || "");
  d("elkw_preset", (S.meta.lkw_presets[p.elkw_preset] || {}).quelle || "");
  d("bess_kwh", p.bess_kwh ? `C-Rate ${fmt(p.bess_kw / p.bess_kwh, 2)} · ${fmt(p.bess_kw)} kW` : "kein Speicher");
  d("dauer_wochen", `${p.dauer_wochen * p.tage_pro_woche} Arbeitstage · ${fmt(p.volumen_m3 / (p.dauer_wochen * p.tage_pro_woche))} m³/Tag`);
  d("pv_kwp", p.pv_kwp ? `Flächenbedarf ≈ ${fmt(p.pv_kwp * 5.5)} m² (von ${fmt(p.installationsflaeche_m2)} m²)` : "");
  d("arbeitsende", `Präsenzzeit ${fmt(p.arbeitsende - p.arbeitsbeginn, 2)} h`);
  if (S.res) {
    const l = S.res.logistik;
    d("lkw_anzahl", p.lkw_anzahl > 0
      ? `Optimal: ${l.lkw_benoetigt} LKW · mit ${p.lkw_anzahl} LKW: ${l.arbeitstage_eff} Arbeitstage (geplant ${l.tage_geplant}), Auslastung ${fmt(l.lkw_auslastung * 100)} %`
      : `Automatisch: ${l.lkw_benoetigt} LKW für ${l.tage_geplant} Arbeitstage`);
  }
}

// ------------------------------------------------------------------ run
function schedule(ms) {
  clearTimeout(S.timer);
  S.timer = setTimeout(run, ms);
}
async function run() {
  const id = ++S.reqId;
  $("#busy").classList.add("on");
  try {
    const r = await apiFetch("/api/run", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ params: S.params, robust: true }) });
    const res = await r.json();
    if (id !== S.reqId) return;
    S.res = res;
    render();
  } catch (e) {
    toast("Fehler bei der Berechnung: " + e.message);
  } finally {
    if (id === S.reqId) $("#busy").classList.remove("on");
  }
}

function render() {
  renderStatus(); renderKpis(); derivedHints();
  // Flotten-Fusszeile (automatische Dimensionierung) nachführen, ohne laufende Eingaben zu stören
  if (["bagger", "lkw", "energie", "kosten"].includes(S.group) && !$("#params").contains(document.activeElement)) {
    const f = S.costFocus; S.costFocus = null; renderGroup(); S.costFocus = f;
  }
  $$("#params .subnav button").forEach(b => {
    const subs = (S.meta.subgroups || {})[S.group] || [];
    const x = subs.find(z => z.id === b.dataset.sub);
    if (x) $(".sub-s", b).textContent = subStatus(x).text;
  });
  const t = $(".tabs button.active").dataset.tab;
  renderTab(t);
}
function renderTab(t) {
  if (!S.res) return;
  ({ profil: renderProfil, projekt: renderProjekt, logistik: renderLogistik, kosten: renderKosten,
     co2: renderCo2, dim: () => {}, szen: renderScenList, annahmen: renderAnnahmen, konfig: loadOverview })[t]();
}

// ------------------------------------------------------------------ status + KPIs
function renderStatus() {
  const r = S.res, k = r.kpi;
  const chips = [];
  if (k.feasible) chips.push(`<span class="chip ok">✓ Betrieb ohne Stillstand und Überlast möglich</span>`);
  else chips.push(`<span class="chip bad">✕ Versorgung nicht ausreichend – Hinweise beachten</span>`);
  r.hinweise.forEach(h => {
    const c = { warn: "warn", info: "info", ok: "ok" }[h.level] || "info";
    if (h.level !== "ok") chips.push(`<span class="chip ${c}">${h.text}</span>`);
  });
  const nc = r.compliance.filter(c => !c.ok).length;
  chips.push(nc ? `<span class="chip warn">⚖ ${nc} Normenhinweis(e)</span>` : `<span class="chip ok">⚖ Arbeitszeit &amp; Baulärm plausibel</span>`);

  $("#status").innerHTML = chips.join("");
}

function renderKpis() {
  const r = S.res, k = r.kpi, e = r.eco, l = r.logistik, p = r.params;
  const off = p.netzmodus === "offgrid";
  const tageArbeit = k.arbeitstage || 1;
  const eTag = (k.bagger_laden + k.lkw_laden) / tageArbeit;
  const dk = e.total - e.ref.kosten;
  const tiles = [
    off ? { l: "Versorgung", v: "Off-Grid", s: `Aggregat ${fmt(k.aggregat_l)} l ${p.genset_kraftstoff.toUpperCase()}`, a: true }
        : { l: "Anschluss empf.", v: `${k.empf_anschluss_a}<small>A</small>`, s: `gewählt ${p.anschluss_a} A`, a: true },
    { l: "Netzspitze", v: `${fmt(k.netz_peak)}<small>kW</small>`, s: off ? "kein Netz" : `Ziel ${fmt(k.ziel_kw)} kW` },
    { l: "Laden / Tag", v: `${fmt(eTag)}<small>kWh</small>`, s: k.lkw_laden > 0 ? `Bagger ${fmt(k.bagger_laden / tageArbeit)} · LKW ${fmt(k.lkw_laden / tageArbeit)}` : "nur Bagger" },
    { l: "Speicher", v: p.bess_kwh ? `${fmt(p.bess_kwh)}<small>kWh</small>` : "–", s: p.bess_kwh ? `${fmt(p.bess_kw)} kW · PV ${fmt(p.pv_kwp)} kWp` : (p.pv_kwp ? `PV ${fmt(p.pv_kwp)} kWp` : "kein Speicher") },
    { l: `LKW · ${l.lkw_manuell ? "manuell" : "auto"}`, v: `${l.lkw}<small>LKW</small>`, click: "lkw",
      s: l.lkw_manuell
        ? `opt. ${l.lkw_benoetigt} · <span class="delta ${l.arbeitstage_eff > l.tage_geplant ? "bad" : "good"}">${l.arbeitstage_eff} Tage</span>`
        : `Umlauf ${fmt(l.umlauf_min)} min` },
    { l: "Kosten", v: `${fmt(e.total / 1000)}<small>kCHF</small>`, s: `<span class="delta ${dk > 0 ? "bad" : "good"}">${dk > 0 ? "+" : ""}${fmt(dk / 1000)}k</span> vs. Diesel` },
    { l: "CO₂", v: `${fmt(e.co2_total, 1)}<small>t CO₂e</small>`, s: `<span class="delta ${e.co2_reduktion > 0 ? "good" : "bad"}">−${fmt(e.co2_reduktion * 100)} %</span> vs. Diesel` },
    { l: "CO₂-Vermeidung", a2: true, v: e.vermeidung_chf_t == null ? "–" : `${fmt(e.vermeidung_chf_t)}<small>CHF/t</small>`,
      s: e.vermeidung_chf_t == null ? "keine Einsparung" : (e.vermeidung_chf_t < 0 ? "spart Kosten und CO₂" : `${fmt(e.co2_vermieden_t, 1)} t vermieden`) },
    { l: "Robustheit", v: r.mc ? `${fmt(r.mc.anteil_ok * 100)}<small>%</small>` : "–", s: r.mc ? `${r.mc.n} Läufe ohne Ausfall` : "" },
  ];
  $("#kpis").innerHTML = tiles.map(t => `<div class="kpi ${t.a ? "accent" : ""} ${t.a2 ? "accent2" : ""} ${t.click ? "clickable" : ""}" ${t.click ? `data-goto="${t.click}" title="Anzahl LKW ändern"` : ""}>
    <div class="k-label">${t.l}</div><div class="k-val">${t.v}</div><div class="k-sub" title="${esc(String(t.s).replace(/<[^>]+>/g, ""))}">${t.s}</div></div>`).join("");
  $$("#kpis [data-goto]").forEach(el => el.onclick = () => {
    S.group = el.dataset.goto; buildGroupTabs(); renderGroup();
    const inp = $('.param[data-key="lkw_anzahl"] input[type=number]');
    if (inp) { inp.scrollIntoView({ block: "center", behavior: "smooth" }); inp.focus(); inp.select(); }
  });
}

// ------------------------------------------------------------------ charts helpers
function mk(id, cfg) {
  if (S.charts[id]) S.charts[id].destroy();
  // Hover-Logik: bei liegenden Balken entlang der y-Achse suchen, sonst entlang x
  const o = cfg.options = cfg.options || {};
  const horiz = o.indexAxis === "y";
  o.interaction = Object.assign({}, o.interaction || {}, { mode: "index", intersect: false, axis: horiz ? "y" : "x" });
  o.plugins = o.plugins || {};
  o.plugins.tooltip = Object.assign({ mode: "index", intersect: false, axis: horiz ? "y" : "x" }, o.plugins.tooltip || {});
  S.charts[id] = new Chart($("#" + id), cfg);
  return S.charts[id];
}
const labels96 = Array.from({ length: 96 }, (_, i) => hhmm(i / 4));
const baseOpts = (y = "kW", extra = {}) => Object.assign({
  responsive: true, maintainAspectRatio: false, animation: false,
  interaction: { mode: "index", intersect: false },
  plugins: { legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true } },
    tooltip: { callbacks: { label: c => `${c.dataset.label}: ${fmt(c.parsed.y, 1)} ${y}` } } },
  scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 13 } },
            y: { beginAtZero: true, title: { display: true, text: y } } },
}, extra);

// Plugin: Pausen grau hinterlegen
const pausePlugin = {
  id: "pauses",
  beforeDatasetsDraw(chart, args, opts) {
    if (!opts || !opts.mask) return;
    const { ctx, chartArea: a, scales: { x } } = chart;
    ctx.save(); ctx.fillStyle = opts.color || "rgba(148,163,184,.13)";
    opts.mask.forEach((m, i) => {
      if (!m) return;
      const x0 = x.getPixelForValue(i) - (x.width / 96) / 2;
      ctx.fillRect(x0, a.top, x.width / 96, a.bottom - a.top);
    });
    ctx.restore();
  },
};
Chart.register(pausePlugin);

// ------------------------------------------------------------------ Tab: Tagesprofil
function dayIndex() {
  const r = S.res;
  if (S.day === "typ") return r.sim.typ_tag;
  if (S.day === "max") return r.sim.max_tag;
  return Math.min(S.daySel, r.sim.daily.length - 1);
}
function renderProfil() {
  const r = S.res, sr = r.sim.series, d = dayIndex(), dd = r.sim.daily[d];
  const sl = k => sr[k].slice(d * 96, d * 96 + 96);
  const wd = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"][dd.wochentag];
  $("#daySlider").max = r.sim.daily.length - 1;
  $("#dayInfo").innerHTML = `Tag ${d + 1} (${wd}) · ${WICON[dd.wetter]} ${WTXT[dd.wetter]} · ${dd.arbeitstag ? "Arbeitstag" : "arbeitsfrei"} ·
    Netz ${fmt(dd.netz_kwh)} kWh · Spitze ${fmt(dd.netz_peak)} kW · PV ${fmt(dd.pv_kwh)} kWh`;
  const pauseMask = r.plan.work.map((w, i) => dd.arbeitstag && !w && i >= r.params.arbeitsbeginn * 4 && i < r.params.arbeitsende * 4 ? 1 : 0);
  const G = r.sim.G, T = r.sim.T, off = r.params.netzmodus === "offgrid";
  const area = (label, data, c) => ({ label, data, backgroundColor: c + "cc", borderColor: c, borderWidth: 0, fill: true, stack: "v", pointRadius: 0, tension: .15, order: 2 });
  const line = (label, data, c, w = 2, dash) => ({ label, data, borderColor: c, backgroundColor: c, borderWidth: w, borderDash: dash, pointRadius: 0, fill: false, stack: label, tension: .15, order: 0 });
  const ds = [
    area("Grundlast", sl("grund"), COL.grund),
    area("Bagger laden", sl("bagger_laden"), COL.bagger),
    area("E-LKW laden", sl("lkw_laden"), COL.lkw),
    area("Speicher laden", sl("bess_laden"), COL.bessC),
    line("Netzbezug", sl("netz"), css("--text") || COL.netz, 2.2),
    line("PV-Erzeugung", sl("pv"), COL.pv, 1.8),
    line("Speicher entladen", sl("bess_entladen"), COL.bessD, 1.8),
    line("Aggregat", sl("aggregat"), COL.gen, 1.8),
  ];
  if (!off) {
    ds.push(line(`Anschlussgrenze ${fmt(G)} kW`, Array(96).fill(G), COL.limit, 1.2, [6, 4]));
    if (T < G - 0.5) ds.push(line(`Steuerziel ${fmt(T)} kW`, Array(96).fill(T), COL.ziel, 1.2, [3, 3]));
  }
  const filtered = ds.filter(x => x.data.some(v => v > 0.01));
  const ymax = Math.max(...filtered.filter(x => !String(x.label).startsWith("Anschluss")).flatMap(x => x.data)) * 1.25;
  mk("chDay", { type: "line", data: { labels: labels96, datasets: filtered },
    options: baseOpts("kW", { plugins: Object.assign(baseOpts().plugins, { pauses: { mask: pauseMask } }),
      scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 13 } },
        y: { stacked: true, beginAtZero: true, suggestedMax: ymax, title: { display: true, text: "kW" } } } }) });

  const socDs = [];
  if (r.params.bagger_antrieb === "elektrisch") socDs.push(line("Bagger (Ø)", sl("bagger_soc").map(v => v * 100), COL.bagger));
  if (r.params.bess_kwh > 0) socDs.push(line("Batteriespeicher", sl("bess_soc").map(v => v * 100), COL.bessD));
  mk("chSoc", { type: "line", data: { labels: labels96, datasets: socDs },
    options: baseOpts("%", { plugins: Object.assign(baseOpts("%").plugins, { pauses: { mask: pauseMask } }),
      scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 9 } }, y: { min: 0, max: 100, title: { display: true, text: "SoC %" } } } }) });
  mk("chZug", { type: "bar", data: { labels: labels96, datasets: [{ label: r.params.bagger_antrieb === "elektrisch" ? "Entnahme aus Bagger-Batterie" : "Mech. Leistungsbedarf (Diesel)", data: sl("bagger_zug"), backgroundColor: COL.bagger + "aa", barPercentage: 1, categoryPercentage: 1 }] },
    options: baseOpts("kW", { plugins: Object.assign(baseOpts().plugins, { pauses: { mask: pauseMask }, legend: { display: true, position: "bottom" } }), scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 9 } }, y: { beginAtZero: true } } }) });

  // Tagesplan + Zusammenfassung
  const pl = r.plan;
  $("#dayTable").innerHTML = `<h3>Tagesablauf und Tagesbilanz</h3>
    <div class="stat-row">
      <div class="stat"><div class="s-l">Arbeitszeit</div><div class="s-v">${hhmm(r.params.arbeitsbeginn)}–${hhmm(r.params.arbeitsende)}</div></div>
      <div class="stat"><div class="s-l">Produktive Baggerzeit</div><div class="s-v">${fmt(pl.prod_h, 2)} h</div></div>
      <div class="stat"><div class="s-l">Pausen</div><div class="s-v" style="font-size:13px">${pl.pausen.map(x => `${x[0]} ${hhmm(x[1])} (${x[2]}′)`).join(" · ")}</div></div>
      <div class="stat"><div class="s-l">Bagger-Energie (aus Batterie)</div><div class="s-v">${fmt(dd.bagger_kwh)} kWh</div></div>
    </div>
    <div class="stat-row">
      <div class="stat"><div class="s-l">Netzbezug</div><div class="s-v">${fmt(dd.netz_kwh)} kWh</div></div>
      <div class="stat"><div class="s-l">PV genutzt</div><div class="s-v">${fmt(dd.pv_genutzt_kwh)} kWh</div></div>
      <div class="stat"><div class="s-l">Aggregat</div><div class="s-v">${fmt(dd.aggregat_kwh)} kWh</div></div>
      <div class="stat"><div class="s-l">Min. SoC Bagger / Speicher</div><div class="s-v">${fmt(dd.bagger_soc_min * 100)} % / ${r.params.bess_kwh ? fmt(dd.bess_soc_min * 100) + " %" : "–"}</div></div>
    </div>`;
}

// ------------------------------------------------------------------ Tab: Projekt
function renderProjekt() {
  const r = S.res, dd = r.sim.daily;
  const lab = dd.map(x => `T${x.tag + 1}`);
  mk("chProjekt", { type: "bar", data: { labels: lab, datasets: [
    { label: "Netzbezug", data: dd.map(x => x.netz_kwh), backgroundColor: "#475569", stack: "e" },
    { label: "PV genutzt", data: dd.map(x => x.pv_genutzt_kwh), backgroundColor: COL.pv, stack: "e" },
    { label: "Aggregat", data: dd.map(x => x.aggregat_kwh), backgroundColor: COL.gen, stack: "e" },
    { label: "Spitze (kW)", data: dd.map(x => x.netz_peak), type: "line", borderColor: COL.ziel, backgroundColor: COL.ziel, yAxisID: "y2", pointRadius: 2, borderWidth: 1.5 },
  ] }, options: baseOpts("kWh", { scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, title: { display: true, text: "kWh/Tag" } },
    y2: { position: "right", beginAtZero: true, grid: { display: false }, title: { display: true, text: "kW" } } } }) });
  const ws = $("#weatherStrip");
  ws.style.gridTemplateColumns = `repeat(${dd.length}, 1fr)`;
  ws.innerHTML = dd.map(x => `<span title="Tag ${x.tag + 1}: ${WTXT[x.wetter]}${x.arbeitstag ? "" : " (frei)"}" style="opacity:${x.arbeitstag ? 1 : .35}">${WICON[x.wetter]}</span>`).join("");

  const mc = r.mc;
  if (!mc) return;
  const off = r.params.netzmodus === "offgrid";
  $("#mcInfo").textContent = `${mc.n} Läufe mit zufälligem Wetter und Lastvariabilität bei festem Steuerziel ${fmt(r.kpi.ziel_kw)} kW.`;
  const row = (l, a, u, d = 0) => `<tr><td>${l}</td><td class="r">${fmt(a[0], d)}</td><td class="r">${fmt(a[1], d)}</td><td class="r">${fmt(a[2], d)}</td><td>${u}</td></tr>`;
  $("#mcTable").innerHTML = `<div class="stat-row" style="grid-template-columns:1fr 1fr">
    <div class="stat"><div class="s-l">Läufe ohne Ausfall</div><div class="s-v" style="color:${mc.anteil_ok > .95 ? "var(--ok)" : mc.anteil_ok > .8 ? "var(--warn)" : "var(--bad)"}">${fmt(mc.anteil_ok * 100)} %</div></div>
    <div class="stat"><div class="s-l">Bewertung</div><div class="s-v" style="font-size:13px">${mc.anteil_ok > .95 ? "robust ausgelegt" : mc.anteil_ok > .8 ? "knapp – Reserve erhöhen" : "nicht robust"}</div></div></div>
    <table class="t"><tr><th>Grösse</th><th class="r">P5</th><th class="r">P50</th><th class="r">P95</th><th></th></tr>
    ${off ? "" : row("Netzbezugsspitze", mc.peak, "kW")}
    ${row("Netzbezug gesamt", mc.netz_kwh, "kWh")}
    ${row("Bagger-Stillstand", mc.stillstand, "h", 1)}
    ${r.params.genset_kva ? row("Aggregat-Treibstoff", mc.aggregat_l, "l") : ""}</table>`;
  const vals = off ? mc.runs.map(x => x.aggregat_l) : mc.runs.map(x => x.peak);
  const lo = Math.min(...vals), hi = Math.max(...vals), nb = 12, w = (hi - lo) / nb || 1;
  const bins = Array(nb).fill(0);
  vals.forEach(v => bins[Math.min(nb - 1, Math.floor((v - lo) / w))]++);
  mk("chMc", { type: "bar", data: { labels: bins.map((_, i) => fmt(lo + w * (i + .5), 1)), datasets: [{ label: off ? "Aggregat l" : "Spitze kW", data: bins, backgroundColor: COL.bagger + "bb" }] },
    options: baseOpts("Läufe", { plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: off ? "Treibstoff [l]" : "Netzbezugsspitze [kW]" }, grid: { display: false } }, y: { beginAtZero: true, title: { display: true, text: "Anzahl Läufe" } } } }) });
}

// ------------------------------------------------------------------ Tab: Logistik
function renderLogistik() {
  const l = S.res.logistik, p = S.res.params;
  const fahr = l.fahr_min / 2;
  $("#umlauf").innerHTML = `<div class="stat-row">
    <div class="stat"><div class="s-l">Ladung pro LKW</div><div class="s-v">${fmt(l.last_t, 1)} t</div><div class="small muted">begrenzt durch ${l.last_limit}</div></div>
    <div class="stat"><div class="s-l">Fahrten total</div><div class="s-v">${fmt(l.fahrten)}</div></div>
    <div class="stat"><div class="s-l">Umlaufzeit</div><div class="s-v">${fmt(l.umlauf_min)} min</div></div>
    <div class="stat"><div class="s-l">Fahrten/LKW/Tag</div><div class="s-v">${fmt(l.fahrten_pro_lkw_tag, 1)}</div></div></div>`;
  mk("chUmlauf", { type: "bar", data: { labels: ["Umlauf"], datasets: [
    ["Beladen", l.belade_min, COL.bagger], ["Rangieren", p.rangier_min, "#64748b"], ["Fahrt beladen", fahr, "#475569"],
    ["Abkippen", p.entlade_min, COL.pv], ["Rückfahrt leer", fahr, "#94a3b8"]].map(([a, b, c]) => ({ label: a, data: [b], backgroundColor: c })) },
    options: baseOpts("min", { indexAxis: "y", scales: { x: { stacked: true, title: { display: true, text: "Minuten" } }, y: { stacked: true, grid: { display: false } } } }) });
  mk("chKap", { type: "bar", data: { labels: ["Soll (Bauprogramm)", "Bagger / Ladestellen", "Zufahrten", "LKW-Flotte"],
    datasets: [{ label: "Fahrten pro Stunde", data: [l.fahrten_h_soll, l.kap_bagger_h, l.kap_zufahrt_h, l.kap_lkw_h],
      backgroundColor: ["#0e7c66", COL.bagger, "#64748b", COL.lkw] }] },
    options: baseOpts("Fahrten/h", { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, title: { display: true, text: "Fahrten pro Stunde" } }, y: { grid: { display: false } } } }) });
  const ok = l.tage_noetig <= l.tage_geplant * 1.001;
  $("#engpass").innerHTML = `<p style="margin-top:8px"><span class="chip ${ok ? "ok" : "warn"}">${ok ? "Bauprogramm einhaltbar" : "Engpass: " + l.engpass}</span>
    <span class="muted small"> Benötigt ${fmt(l.tage_noetig, 1)} von ${l.tage_geplant} Arbeitstagen · inkl. Wetter ≈ ${fmt(S.res.kpi.tage_mit_wetter, 1)} Tage</span></p>`;
  const rows = [
    ["Masse Aushub", fmt(l.masse_t) + " t"], ["Ladung fest pro LKW", fmt(l.last_fest_m3, 1) + " m³"],
    ["Fahrten pro Tag (Soll)", fmt(l.fahrten_tag_soll, 1)], ["Fahrten pro Stunde (Soll)", fmt(l.fahrten_h_soll, 1)],
    ["Benötigte LKW (automatisch)", l.lkw_benoetigt], ["Eingesetzte LKW", `${l.lkw} (davon ${l.lkw_e} elektrisch)`],
    ["Bagger-Auslastung", fmt(l.bagger_auslastung * 100) + " %"], ["km pro LKW und Tag", fmt(l.km_lkw_tag)],
    ["Energiebedarf E-LKW pro Tag", l.lkw_e ? fmt(l.e_bedarf_elkw_tag) + " kWh" : "–"],
    ["Zwischenlade-Defizit pro E-LKW", l.lkw_e ? fmt(l.elkw_defizit_tag) + " kWh" : "–"],
    ["Fahrleistung total", fmt(S.res.eco.km_total) + " km"],
  ];
  $("#logTable").innerHTML = `<h3>Kennzahlen Baulogistik</h3><table class="t">${rows.map(r => `<tr><td>${r[0]}</td><td class="r">${r[1]}</td></tr>`).join("")}</table>`;
}

// ------------------------------------------------------------------ Tab: Kosten
const KCOL = { Energie: "#0e7c66", Leistung: "#12a385", Netzanschluss: "#64748b", Maschinen: COL.bagger, Transport: "#475569",
  Treibstoff: COL.gen, Komponenten: COL.bessD, Eigene: COL.lkw };
function renderKosten() {
  const e = S.res.eco;
  const cats = Object.keys(e.kategorien);
  const ref = e.ref;
  const p = S.res.params;
  const t = ref.teile || {};
  const refCats = { Maschinen: t.Maschinen || 0, Treibstoff: t.Treibstoff || 0, Transport: (t.Transport || 0) + (t.LSVA || 0),
    Energie: t["Energie & Netz"] || 0 };
  const allCats = [...new Set([...cats, ...Object.keys(refCats)])];
  mk("chKosten", { type: "bar", data: { labels: ["Szenario", "Diesel-Referenz"], datasets: allCats.map(c => ({
    label: c, data: [e.kategorien[c] || 0, refCats[c] || 0], backgroundColor: KCOL[c] || "#94a3b8" })) },
    options: baseOpts("CHF", { indexAxis: "y", plugins: { legend: { position: "bottom", labels: { boxWidth: 10 } }, tooltip: { callbacks: { label: c => `${c.dataset.label}: ${chf(c.parsed.x)}` } } },
      scales: { x: { stacked: true, ticks: { callback: v => fmt(v / 1000) + "k" } }, y: { stacked: true, grid: { display: false } } } }) });
  const en = e.positionen.filter(x => !["Transport", "Maschinen"].includes(x.kategorie));
  mk("chKostenEnergie", { type: "bar", data: { labels: en.map(x => x.name), datasets: [{ label: "CHF", data: en.map(x => x.chf), backgroundColor: en.map(x => KCOL[x.kategorie] || "#94a3b8") }] },
    options: baseOpts("CHF", { indexAxis: "y", plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => chf(c.parsed.x) } } }, scales: { x: { beginAtZero: true, ticks: { callback: v => fmt(v / 1000) + "k" } }, y: { grid: { display: false }, ticks: { font: { size: 11 } } } } }) });
  $("#kostenTable").innerHTML = `<div class="card-head"><h3>Kostenpositionen</h3><span class="muted small">Eigene Positionen: Gruppe «Kosten» → Weitere Annahmen</span></div>
    <table class="t"><tr><th>Kategorie</th><th>Position</th><th>Berechnung</th><th class="r">CHF</th></tr>
    ${e.positionen.map(x => `<tr><td><span class="tag">${x.kategorie}</span></td><td>${x.name}</td><td class="muted">${x.hinweis || ""}</td><td class="r">${fmt(x.chf)}</td></tr>`).join("")}
    <tr class="sum"><td></td><td>Total Szenario</td><td class="muted">${fmt(e.chf_m3, 2)} CHF/m³</td><td class="r">${fmt(e.total)}</td></tr>
    <tr><td></td><td>Diesel-Referenz</td><td class="muted">${fmt(ref.kosten / p.volumen_m3, 2)} CHF/m³ · Maschinen ${fmt((ref.teile || {}).Maschinen || 0)} · LKW ${fmt((ref.teile || {}).Transport || 0)} · <b>LSVA ${fmt((ref.teile || {}).LSVA || 0)}</b> (${fmt(ref.km || 0)} km × 32 t × ${fmt(p.lsva_rp_tkm, 2)} Rp) · Treibstoff ${fmt((ref.teile || {}).Treibstoff || 0)} · Energie & Netz ${fmt((ref.teile || {})["Energie & Netz"] || 0)}</td><td class="r">${fmt(ref.kosten)}</td></tr>
    <tr><td></td><td>Differenz</td><td class="muted">CO₂-Vermeidungskosten: ${e.ref.co2 - e.co2_total > 0.1 ? fmt((e.total - ref.kosten) / (e.ref.co2 - e.co2_total)) + " CHF/t" : "–"}</td><td class="r">${fmt(e.total - ref.kosten)}</td></tr></table>`;
}

// ------------------------------------------------------------------ Tab: CO2
function renderCo2() {
  const e = S.res.eco, p = S.res.params;
  const ent = Object.entries(e.co2).filter(([, v]) => v > 0.0005);
  const C = ["#475569", COL.bagger, COL.gen, COL.lkw, COL.pv, COL.bessD, "#94a3b8"];
  mk("chCo2", { type: "bar", data: { labels: ["Szenario", "Diesel-Referenz"], datasets: [
    ...ent.map(([k, v], i) => ({ label: k, data: [v, 0], backgroundColor: C[i % C.length] })),
    { label: "Referenz Bagger Diesel", data: [0, e.ref.bagger_l * (p.diesel_ttw + p.diesel_wtt) / 1000], backgroundColor: "#cbd5e1" },
    { label: "Referenz LKW Diesel", data: [0, p.scope_lkw ? e.ref.lkw_l * (p.diesel_ttw + p.diesel_wtt) / 1000 : 0], backgroundColor: "#e2e8f0" },
  ] }, options: baseOpts("t CO₂e", { plugins: { legend: { position: "bottom", labels: { boxWidth: 10 } }, tooltip: { callbacks: { label: c => `${c.dataset.label}: ${fmt(c.parsed.y, 2)} t` } } },
    scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, title: { display: true, text: "t CO₂e" } } } }) });
  const fd = p.diesel_ttw + p.diesel_wtt;
  $("#co2Method").innerHTML = `
    <p class="muted">Emissionen = Σ Aktivität × Emissionsfaktor. Systemgrenze: Betrieb auf der Baustelle${p.scope_lkw ? " + Abtransport" : ""}${p.graue_einbeziehen ? " + anteilige graue Emissionen PV/Speicher" : ""}.</p>
    <div class="formula">Diesel:  Liter × (${fmt(p.diesel_ttw, 2)} TtW + ${fmt(p.diesel_wtt, 2)} WtT) = Liter × ${fmt(fd, 2)} kg/l<br>
    Strom:   kWh × ${fmt(p.strom_g_kwh)} g/kWh<br>
    HVO:     Liter × ${fmt(p.hvo_kg_l, 2)} kg/l<br>
    ${p.graue_einbeziehen ? `PV:      kWh genutzt × ${fmt(p.pv_g_kwh)} g/kWh<br>Speicher: kWh × ${fmt(p.bess_grau_kg_kwh)} kg/kWh × Projektwochen / (${p.lebensdauer_jahre} J × 52)` : ""}</div>
    <table class="t"><tr><th>Quelle</th><th class="r">t CO₂e</th><th class="r">Anteil</th></tr>
    ${ent.map(([k, v]) => `<tr><td>${k}</td><td class="r">${fmt(v, 2)}</td><td class="r">${fmt(v / e.co2_total * 100)} %</td></tr>`).join("")}
    <tr class="sum"><td>Total</td><td class="r">${fmt(e.co2_total, 2)}</td><td class="r">${fmt(e.co2_kg_m3, 2)} kg/m³</td></tr>
    <tr><td>Diesel-Referenz</td><td class="r">${fmt(e.ref.co2, 2)}</td><td class="r">−${fmt(e.co2_reduktion * 100)} %</td></tr></table>`;
  const quick = ["strom_co2_preset", "strom_g_kwh", "diesel_ttw", "diesel_wtt", "scope_lkw", "graue_einbeziehen"];
  $("#co2Quick").innerHTML = `<h3>Faktoren direkt anpassen</h3><p class="muted small">Änderungen wirken sofort; alle Faktoren auch in der Gruppe «CO₂».</p><div class="grid3" id="co2QuickGrid" style="margin:10px 0 0"></div>`;
  quick.forEach(k => $("#co2QuickGrid").appendChild(paramEl(S.meta.params.find(p => p.key === k))));
}

// ------------------------------------------------------------------ Tab: Dimensionierung
async function runSweep() {
  $("#btnSweep").disabled = true;
  $("#sweepOut").innerHTML = `<span class="chip info">Berechne Varianten… (ca. 10–20 s)</span>`;
  try {
    const r = await (await apiFetch("/api/sweep", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ params: S.params }) })).json();
    const off = S.params.netzmodus === "offgrid";
    const b = r.best;
    $("#sweepOut").innerHTML = b ? `<p><span class="chip ok">Empfehlung</span> Kostengünstigste robuste Variante: <b>${b.bess_kwh ? fmt(b.bess_kwh) + " kWh / " + fmt(b.bess_kw) + " kW Speicher" : "kein Speicher"}</b>
      ${off ? "" : ` mit Anschluss <b>${b.anschluss_a} A</b> (Spitze ${fmt(b.peak)} kW)`} · ${chf(b.kosten)} · ${fmt(b.co2, 1)} t CO₂e
      <button class="btn small" id="applyBest" style="margin-left:8px">Übernehmen</button></p>` : `<span class="chip bad">Keine zulässige Variante im Suchraum</span>`;
    if (b) $("#applyBest").onclick = () => {
      S.params.bess_kwh = b.bess_kwh; S.params.bess_kw = b.bess_kw; if (!off) S.params.anschluss_a = b.anschluss_a;
      renderGroup(); buildGroupTabs(); run(); toast("Dimensionierung übernommen");
    };
    mk("chSweep", { type: "bar", data: { labels: r.bess.map(x => fmt(x.bess_kwh) + " kWh"), datasets: [
      { label: "Projektkosten (kCHF)", data: r.bess.map(x => x.kosten / 1000), backgroundColor: r.bess.map(x => x.ok ? "#0e7c66bb" : "#dc262688"), yAxisID: "y" },
      off ? { label: "Aggregat (l)", data: r.bess.map(x => x.aggregat_l), type: "line", borderColor: COL.gen, yAxisID: "y2", pointRadius: 3 }
          : { label: "min. Anschluss (A)", data: r.bess.map(x => x.anschluss_a), type: "line", borderColor: COL.ziel, yAxisID: "y2", pointRadius: 3, stepped: true },
    ] }, options: baseOpts("", { plugins: { legend: { position: "bottom" }, title: { display: true, text: "Speichergrösse → Kosten und minimaler Anschluss" } },
      scales: { x: { grid: { display: false } }, y: { title: { display: true, text: "kCHF" } }, y2: { position: "right", grid: { display: false }, title: { display: true, text: off ? "Liter" : "A" } } } }) });
    if (!off) mk("chSweepA", { type: "bar", data: { labels: r.anschluss.map(x => x.anschluss_a + " A"), datasets: [
      { label: "Netzbezugsspitze (kW)", data: r.anschluss.map(x => x.peak), backgroundColor: r.anschluss.map(x => x.ok ? COL.bagger + "bb" : "#dc262688") },
      { label: "Anschlussleistung (kW)", data: r.anschluss.map(x => x.kw), type: "line", borderColor: COL.limit, borderDash: [5, 4], pointRadius: 2 },
    ] }, options: baseOpts("kW", { plugins: { legend: { position: "bottom" }, title: { display: true, text: "Anschlussstufe (ohne Speicheränderung)" } } }) });
  } finally { $("#btnSweep").disabled = false; }
}

// ------------------------------------------------------------------ Tab: Szenarien
function summaryOf(res) {
  const k = res.kpi, e = res.eco;
  return { kosten: e.total, chf_m3: e.chf_m3, co2: e.co2_total, red: e.co2_reduktion, peak: k.netz_peak,
    anschluss: res.params.netzmodus === "offgrid" ? "Off-Grid" : `${res.params.anschluss_a} A (empf. ${k.empf_anschluss_a} A)`,
    bess: res.params.bess_kwh, pv: res.params.pv_kwp, lkw: res.logistik.lkw, lkw_e: res.logistik.lkw_e,
    netz_kwh: k.netz_kwh, diesel_l: e.diesel_l, aggregat_l: k.aggregat_l, still: k.stillstand_h,
    robust: res.mc ? res.mc.anteil_ok : null, ok: k.feasible,
    kat: e.kategorien, ref_kosten: e.ref.kosten, co2kat: e.co2, ref_co2: e.ref.co2, vermeidung: e.vermeidung_chf_t,
    ref_kat: e.ref.kat, ref_co2kat: e.ref.co2kat, ref_peak: e.ref.peak_kw, ref_diesel_l: e.ref.diesel_l,
    offgrid: res.params.netzmodus === "offgrid", anschluss_a: res.params.anschluss_a, anschluss_kw: k.anschluss_kw,
    empf_a: k.empf_anschluss_a, empf_kw: k.empf_anschluss_kw, ueberlast: k.ueberlast_max };
}
// Diesel-Referenz eines Szenarios (gleiche Baustelle und Flotte, alles Diesel) als eigener Vergleichseintrag
function refSummary(sum) {
  return { kosten: sum.ref_kosten, co2: sum.ref_co2, red: 0, peak: sum.ref_peak ?? null, anschluss: "63 A (Bauanschluss)",
    bess: 0, pv: 0, lkw: sum.lkw, lkw_e: 0, diesel_l: sum.ref_diesel_l, aggregat_l: 0, still: 0, robust: null, ok: true,
    kat: sum.ref_kat, ref_kosten: sum.ref_kosten, co2kat: sum.ref_co2kat, ref_co2: sum.ref_co2, vermeidung: null,
    offgrid: false, anschluss_a: 63, empf_a: 63, isRef: true };
}
function fleetText(pp) {
  const lbl = (rows, cat) => (rows || []).map(r => `${r.anzahl ?? 1} × ${((cat || {})[r.typ] || {}).label || r.typ}`).join(", ");
  return [lbl(pp.bagger_flotte, S.meta.bagger_katalog), lbl(pp.lkw_flotte, S.meta.lkw_katalog)].filter(Boolean).join(" · ") || "Eigene Konfiguration";
}
async function renderScenList() {
  const list = await (await apiFetch("/api/scenarios")).json();
  S.saved = list;
  $("#scenList").innerHTML = list.length ? list.map(s => `<div class="scen-item">
      <input type="checkbox" data-id="${s.id}" checked>
      <div class="grow"><b>${esc(s.name)}</b> <span class="muted small">· ${s.saved || ""}</span>
      <div class="muted small">${esc(fleetText(s.params))} · Kennzahlen im Vergleich unten (aktuelles Modell)</div></div>
      <button class="btn ghost small" data-load="${s.id}">Laden</button>
      <button class="del" data-del="${s.id}" title="Löschen">✕</button></div>`).join("")
    : `<p class="muted">Noch keine gespeicherten Szenarien. Verglichen werden die aktuelle Konfiguration und alle Vorlagen; «Speichern» oben fügt eigene Varianten hinzu.</p>`;
  $$("[data-load]").forEach(b => b.onclick = () => {
    const s = list.find(x => x.id === b.dataset.load);
    S.params = Object.assign(structuredClone(S.defaults), s.params); setScenarioName(s.name); renderGroup(); buildGroupTabs(); run(); toast(`Geladen: ${s.name}`);
  });
  $$("[data-del]").forEach(b => b.onclick = async () => {
    await apiFetch("/api/scenarios/" + b.dataset.del, { method: "DELETE" }); renderScenList();
  });
  // Standard: beim Öffnen alles vergleichen (aktuell + Vorlagen + gespeicherte), neu nur wenn sich etwas geändert hat
  const key = JSON.stringify([S.params, list.map(x => x.id + x.saved)]);
  if (S.cmpKey !== key) { S.cmpKey = key; await compareAll(); }
  else if (S.cmp.length) renderCompare();
}
async function compareSelected() {
  const ids = $$("#scenList input:checked").map(i => i.dataset.id);
  const sel = (S.saved || []).filter(s => ids.includes(s.id));
  const cur = summaryOf(S.res);
  S.cmp = [];
  // Referenzbild: Diesel-Variante derselben Baustelle und Flotte (Basis für +/− % und CHF/t)
  if (cur.ref_kat) S.cmp.push({ name: "Diesel-Referenz (gleiche Baustelle und Flotte)", short: "Diesel-Ref. (Aktuell)",
    desc: "Automatische Diesel-Variante der aktuellen Konfiguration: Diesel-Bagger und Diesel-LKW mit gleicher Logistik, inkl. LSVA", sum: refSummary(cur) });
  S.cmp.push({ name: "Aktuelle Konfiguration", short: "Aktuell", desc: "Aktuelle Einstellungen im Editor", sum: cur });
  const selBase = S.cmp[0];
  for (const s of sel) {
    S.cmp.push({ name: s.name, short: s.name.length > 20 ? s.name.slice(0, 19) + "…" : s.name,
      desc: `Gespeichertes Szenario${s.saved ? " · " + s.saved : ""} · mit aktuellem Modell neu gerechnet`, sum: await savedSummary(s) });
  }
  S.cmp = normalizeToBase(S.cmp, selBase && selBase.sum.isRef ? selBase : null);
  renderCompare();
}
// Gespeicherte Szenarien: nur die Eingaben gelten, Ergebnisse immer mit dem aktuellen Modell (vergleichbar)
async function savedSummary(s) {
  S.savedSum = S.savedSum || {};
  const key = JSON.stringify(s.params);
  if (!S.savedSum[key]) S.savedSum[key] = summaryOf(await runParams(Object.assign(structuredClone(S.defaults), s.params)));
  return S.savedSum[key];
}
// Vergleich: alle Prozentwerte, Reduktionen und CHF/t gegen EINE angezeigte Diesel-Referenz (Basis)
function normalizeToBase(cmp, base) {
  if (!base) return cmp;
  const bk = base.sum.kosten, bc = base.sum.co2;
  return cmp.map(x => {
    const sm = Object.assign({}, x.sum, { ref_kosten: bk, ref_co2: bc, red: bc > 0 ? 1 - x.sum.co2 / bc : 0 });
    sm.vermeidung = (bc - x.sum.co2) > 0.1 ? (x.sum.kosten - bk) / (bc - x.sum.co2) : null;
    return Object.assign({}, x, { sum: sm });
  });
}
async function runParams(params) {
  return (await apiFetch("/api/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ params, robust: true }) })).json();
}
// Alle Szenarien vergleichen: aktuelle Konfiguration + alle Vorlagen + alle gespeicherten Szenarien.
// Vorlagen hängen nur von den Standardwerten ab und werden einmal gerechnet (Cache).
async function compareAll() {
  const btn = $("#btnCmpPresets"); if (btn) btn.disabled = true;
  const saved = S.saved || [];
  const n = Object.keys(S.meta.presets).length + saved.length + 1;
  $("#cmpTable").innerHTML = `<span class="chip info">Berechne ${n} Szenarien…</span>`;
  try {
    S.presetSum = S.presetSum || {};
    const cmp = [];
    if (S.res) cmp.push({ name: "Aktuelle Konfiguration" + (reportName() !== "Aktuelle Konfiguration" ? ` (${reportName()})` : ""), short: "Aktuell",
      desc: "Aktuelle Einstellungen im Editor", sum: summaryOf(S.res) });
    for (const [k, v] of Object.entries(S.meta.presets)) {
      if (!S.presetSum[k]) S.presetSum[k] = summaryOf(await runParams(Object.assign(structuredClone(S.defaults), v.p)));
      cmp.push({ key: k, name: v.name, short: v.short || v.name, desc: v.desc, sum: S.presetSum[k] });
    }
    for (const s of saved) {
      cmp.push({ name: s.name, short: s.name.length > 20 ? s.name.slice(0, 19) + "…" : s.name,
        desc: `Gespeichertes Szenario${s.saved ? " · " + s.saved : ""} · mit aktuellem Modell neu gerechnet`, sum: await savedSummary(s) });
    }
    // Basis: Vorlage «Referenz Diesel» (Diesel-Zwilling des Standards)
    const base = cmp.find(x => x.key === "diesel_ref");
    S.cmp = normalizeToBase(cmp, base);
    renderCompare();
  } finally { if (btn) btn.disabled = false; }
}
const comparePresets = () => { S.presetSum = {}; return compareAll(); };
function renderCompare() {
  const c = S.cmp;
  const rows = [
    ["Netzanschluss", x => x.anschluss], ["Netzbezugsspitze", x => fmt(x.peak) + " kW"], ["Speicher / PV", x => `${fmt(x.bess)} kWh / ${fmt(x.pv)} kWp`],
    ["LKW (davon elektrisch)", x => `${x.lkw} (${x.lkw_e})`], ["Netzbezug", x => fmt(x.netz_kwh) + " kWh"],
    ["Diesel gesamt", x => fmt(x.diesel_l) + " l"], ["Aggregat-Treibstoff", x => fmt(x.aggregat_l) + " l"],
    ["Bagger-Stillstand", x => fmt(x.still, 1) + " h"], ["Robustheit (MC)", x => x.robust == null ? "–" : fmt(x.robust * 100) + " %"],
    ["Gesamtkosten", x => `<b>${chf(x.kosten)}</b>`], ["Kosten pro m³", x => fmt(x.chf_m3, 2) + " CHF"],
    ["CO₂", x => `<b>${fmt(x.co2, 1)} t</b>`], ["CO₂-Reduktion vs. Diesel", x => fmt(x.red * 100) + " %"],
    ["CO₂-Vermeidungskosten", x => x.vermeidung == null ? "–" : `<b>${fmt(x.vermeidung)} CHF/t</b>`],
    ["Status", x => x.ok ? `<span class="sbadge ok" title="Betrieb ohne Stillstand und Überlast">✓ machbar</span>` : `<span class="sbadge bad" title="Überlast, Stillstand oder Versorgungslücke">✕ Überlast</span>`],
  ];
  $("#cmpTable").innerHTML = `<h3>Vergleich</h3><div style="overflow-x:auto"><table class="t"><tr><th></th>${c.map(x => `<th class="r">${esc(x.short || x.name)}<span class="info-mini" title="${esc(x.name + (x.desc ? " – " + x.desc : ""))}">i</span></th>`).join("")}</tr>
    ${rows.map(([l, f]) => `<tr><td>${l}</td>${c.map(x => `<td class="r">${f(x.sum)}</td>`).join("")}</tr>`).join("")}</table></div>`;
  const lab = c.map(x => x.name.length > 22 ? x.name.slice(0, 21) + "…" : x.name);
  renderChips(c);
  renderCostStack(c);
  renderCo2Stack(c);
  renderNetCompare(c);
}

// Gestapelte Kostenstruktur je Szenario + Seitenleiste mit Totalen
const COST_GROUPS = [
  ["Transport", ["Transport"], "#64748b"],
  ["Maschinen", ["Maschinen"], "#3b82f6"],
  ["Treibstoff", ["Treibstoff"], "#ef4444"],
  ["Energie & Netz", ["Energie", "Leistung", "Netzanschluss"], "#0e7c66"],
  ["Speicher/PV/Lader", ["Komponenten"], "#f59e0b"],
];
function renderCostStack(c) {
  const card = $("#cmpCostCard");
  const rows = c.filter(x => x.sum && x.sum.kat);
  card.hidden = !rows.length;
  if (!rows.length) return;
  const known = new Set(COST_GROUPS.flatMap(g => g[1]));
  const groups = COST_GROUPS.slice();
  const extra = [...new Set(rows.flatMap(x => Object.keys(x.sum.kat)).filter(k => !known.has(k)))];
  if (extra.length) groups.push(["Eigene Positionen", extra, "#8b5cf6"]);
  const val = (x, ks) => ks.reduce((a, k) => a + (x.sum.kat[k] || 0), 0);
  const lab = cmpLabels(rows);
  setBarMeta("chCmpStack", rows, rows.map(x => {
    const d = (x.sum.kosten / x.sum.ref_kosten - 1) * 100;
    return Math.abs(d) < 0.1 ? `${fmt(x.sum.kosten / 1000)}k · Referenz` : `${fmt(x.sum.kosten / 1000)}k · ${d >= 0 ? "+" : "−"}${fmt(Math.abs(d))} %`;
  }));
  $("#cmpCostWrap").style.height = Math.max(220, 60 + rows.length * 34) + "px";
  mk("chCmpStack", { type: "bar",
    data: { labels: lab, datasets: groups.map(([n, ks, col]) => ({ label: n, data: rows.map(x => val(x, ks) / 1000), backgroundColor: col, barPercentage: .75 })) },
    options: baseOpts("kCHF", { indexAxis: "y",
      plugins: { legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true } },
        title: { display: false },
        tooltip: { callbacks: { label: t => `${t.dataset.label}: ${fmt(t.parsed.x)} kCHF (${fmt(t.parsed.x * 1000 / rows[t.dataIndex].sum.kosten * 100)} %)`,
          footer: items => `Total: ${chf(rows[items[0].dataIndex].sum.kosten)}` } } },
      scales: { x: { stacked: true, position: "top", beginAtZero: true, ticks: { callback: v => fmt(v) } },
        y: { stacked: true, grid: { display: false } } } }) });

  // Kernaussage: grösster Block und Anteil Energie
  const tot = rows.reduce((a, x) => a + x.sum.kosten, 0);
  const share = groups.map(([n, ks]) => [n, rows.reduce((a, x) => a + val(x, ks), 0) / tot]).sort((a, b) => b[1] - a[1]);
  const en = share.find(x => x[0] === "Energie & Netz");
  $("#cmpCostMsg").textContent = `Grösster Kostenblock: ${share[0][0]} (Ø ${fmt(share[0][1] * 100)} %)` +
    (en ? ` · Energie & Netz: Ø ${fmt(en[1] * 100)} %` : "");

  // Seitenleiste: Diesel-Referenz + Totale mit Abweichung
  const ref = rows[0].sum.ref_kosten;
  const k = v => `CHF ${fmt(v / 1000)}k`;
  const items = [`<div class="cs-item ref"><div class="cs-val">${k(ref)}</div><div class="cs-name">Diesel-Referenz (automatisch)</div></div>`];
  rows.forEach(x => {
    const d = (x.sum.kosten / ref - 1) * 100;
    if (Math.abs(d) < 0.1) return;   // entspricht der Diesel-Referenz
    const cls = Math.abs(d) < 0.5 ? "" : d > 0 ? "up" : "down";
    items.push(`<div class="cs-item"><div class="cs-val">${k(x.sum.kosten)}</div>
      <div class="cs-name">${esc(x.name)} <span class="cs-delta ${cls}">(${d >= 0 ? "+" : "−"}${fmt(Math.abs(d))} %)</span></div></div>`);
  });
  const side = $("#cmpCostSide"); if (side) side.innerHTML = items.join("");
}

// Szenario-Chips mit Info-Popover
function scenInfo(x) {
  const z = x.sum;
  const rows = [
    ["Netz", z.offgrid ? "Off-Grid" : `${z.anschluss_a} A (empf. ${z.empf_a} A)`],
    ["Spitze", `${fmt(z.peak)} kW`],
    ["Speicher / PV", `${fmt(z.bess)} kWh / ${fmt(z.pv)} kWp`],
    ["LKW", `${z.lkw} (${z.lkw_e} elektrisch)`],
    ["Kosten", chf(z.kosten)],
    ["CO₂", `${fmt(z.co2, 1)} t (−${fmt(z.red * 100)} %)`],
  ];
  return `<b>${esc(x.name)}</b>${esc(x.desc || "")}<div class="kv">${rows.map(([a, b]) => `<span>${a}</span><span>${b}</span>`).join("")}</div>`;
}
function renderChips(c) {
  const el = $("#cmpChips");
  el.hidden = !c.length;
  el.innerHTML = c.map((x, i) => `<span class="scen-chip">${esc(x.short || x.name)}
    <span class="info" tabindex="0" aria-label="Info zu ${esc(x.name)}">i</span><span class="pop">${scenInfo(x)}</span></span>`).join("");
}

// Gemeinsame Helfer für die Vergleichskarten
const cmpLabels = rows => rows.map(x => x.short || x.name);
// Totale am Balkenende + volle Namen im Tooltip
const BAR_META = {};
function setBarMeta(id, rows, totals) { BAR_META[id] = { names: rows.map(x => x.name), totals }; }
Chart.register({
  id: "barTotals",
  beforeUpdate(chart) {
    const m = BAR_META[chart.canvas.id];
    if (m && m.totals && chart.options.scales && chart.options.scales.x) {
      chart.options.scales.x.grace = "4%";
      const ctx = chart.ctx; ctx.save(); ctx.font = "400 13px Inter, system-ui, sans-serif";
      const w = Math.max(0, ...m.totals.map(t => ctx.measureText(t).width)); ctx.restore();
      chart.options.layout.padding = { top: 0, left: 0, bottom: 0, right: Math.ceil(w) + 14 };
    }
  },
  afterDatasetsDraw(chart) {
    const m = BAR_META[chart.canvas.id];
    if (!m || !m.totals) return;
    const { ctx } = chart;
    ctx.save();
    ctx.font = "400 13px Inter, system-ui, sans-serif";
    ctx.fillStyle = css("--text");
    ctx.textBaseline = "middle";
    chart.data.labels.forEach((_, i) => {
      let xmax = null, y = null;
      chart.data.datasets.forEach((ds, di) => {
        const meta = chart.getDatasetMeta(di);
        if (meta.hidden || !meta.data[i]) return;
        const el = meta.data[i];
        if (xmax === null || el.x > xmax) { xmax = el.x; y = el.y; }
      });
      if (xmax !== null) ctx.fillText(m.totals[i], xmax + 6, y);
    });
    ctx.restore();
  },
});
Chart.defaults.plugins.tooltip.callbacks.title = items => {
  const m = items.length && BAR_META[items[0].chart.canvas.id];
  return m ? m.names[items[0].dataIndex] : (items[0] ? items[0].label : "");
};
function hbarOpts(title, unit, fmtTick, tooltip) {
  return baseOpts(unit, { indexAxis: "y",
    plugins: { legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true } },
      title: { display: !!title, text: title, font: { size: 13, weight: "600" }, color: css("--text") },
      tooltip: { callbacks: tooltip } },
    scales: { x: { stacked: true, position: "top", beginAtZero: true, ticks: { callback: v => tickFmt(v, fmtTick) } },
      y: { stacked: true, grid: { display: false } } } });
}
// Kleine Achsenwerte (z.B. 0.2 t) nicht auf ganze Zahlen runden
function tickFmt(v, f) { return Math.abs(v) < 10 && Math.abs(v - Math.round(v)) > 1e-6 ? fmt(v, 1) : (f ? f(v) : fmt(v)); }
function sideItem(val, name, delta, goodWhenNegative = true, ref = false) {
  let d = "";
  if (delta != null) {
    const cls = Math.abs(delta) < 0.5 ? "" : (delta < 0) === goodWhenNegative ? "down" : "up";
    d = ` <span class="cs-delta ${cls}">(${delta >= 0 ? "+" : "−"}${fmt(Math.abs(delta))} %)</span>`;
  }
  return `<div class="cs-item ${ref ? "ref" : ""}"><div class="cs-val">${val}</div><div class="cs-name">${name}${d}</div></div>`;
}

// CO2 gestapelt nach Quelle
const CO2_GROUPS = [
  ["LKW Diesel", ["LKW Diesel"], "#64748b"],
  ["Bagger Diesel", ["Bagger (Diesel)"], "#ef4444"],
  ["Netzstrom", ["Netzstrom Baustelle"], "#0e7c66"],
  ["E-LKW Strom (Depot)", ["E-LKW Strom Depot"], "#8b5cf6"],
  ["Aggregat", ["Aggregat"], "#f97316"],
  ["Graue Emissionen PV/Speicher", ["PV grau", "Speicher grau"], "#f59e0b"],
];
function renderCo2Stack(c) {
  const rows = c.filter(x => x.sum && x.sum.co2kat);
  $("#cmpCo2Card").hidden = !rows.length;
  if (!rows.length) return;
  const val = (x, ks) => ks.reduce((a, k) => a + (x.sum.co2kat[k] || 0), 0);
  const groups = CO2_GROUPS.filter(([, ks]) => rows.some(x => val(x, ks) > 0.005));
  $("#cmpCo2Wrap").style.height = Math.max(220, 60 + rows.length * 34) + "px";
  setBarMeta("cmpCo2Chart", rows, rows.map(x => {
    const d = (x.sum.co2 / x.sum.ref_co2 - 1) * 100;
    return Math.abs(d) < 0.1 ? `${fmt(x.sum.co2, 1)} t · Referenz` : `${fmt(x.sum.co2, 1)} t · ${d >= 0 ? "+" : "−"}${fmt(Math.abs(d))} %`;
  }));
  mk("cmpCo2Chart", { type: "bar",
    data: { labels: cmpLabels(rows), datasets: groups.map(([n, ks, col]) => ({ label: n, data: rows.map(x => val(x, ks)), backgroundColor: col, barPercentage: .75 })) },
    options: hbarOpts("", "t", v => fmt(v), {
      label: t => `${t.dataset.label}: ${fmt(t.parsed.x, 1)} t (${fmt(t.parsed.x / rows[t.dataIndex].sum.co2 * 100)} %)`,
      footer: items => `Total: ${fmt(rows[items[0].dataIndex].sum.co2, 1)} t CO₂e` }) });
  const tot = rows.reduce((a, x) => a + x.sum.co2, 0);
  const share = groups.map(([n, ks]) => [n, rows.reduce((a, x) => a + val(x, ks), 0) / tot]).sort((a, b) => b[1] - a[1]);
  const best = rows.reduce((a, x) => x.sum.co2 < a.sum.co2 ? x : a, rows[0]);
  $("#cmpCo2Msg").textContent = `Grösste Quelle: ${share[0][0]} (Ø ${fmt(share[0][1] * 100)} %) · tiefste Emissionen: ${best.name} (${fmt(best.sum.co2, 1)} t)`;
  const ref = rows[0].sum.ref_co2;
  const items = [sideItem(`${fmt(ref, 1)} t`, "Diesel-Referenz (automatisch)", null, true, true)];
  rows.forEach(x => {
    const d = (x.sum.co2 / ref - 1) * 100;
    if (Math.abs(d) < 0.1) return;
    items.push(sideItem(`${fmt(x.sum.co2, 1)} t`, esc(x.short || x.name) + (x.sum.vermeidung != null ? ` · <b>${fmt(x.sum.vermeidung)} CHF/t</b>` : ""), d, true));
  });
  const side = $("#cmpCo2Side"); if (side) side.innerHTML = items.join("");
}

// Netzanschluss: gewählte Anschlussleistung vs. Netzbezugsspitze
function renderNetCompare(c) {
  const rows = c.filter(x => x.sum && x.sum.anschluss_kw != null);
  $("#cmpNetCard").hidden = !rows.length;
  if (!rows.length) return;
  $("#cmpNetWrap").style.height = Math.max(240, 70 + rows.length * 44) + "px";
  BAR_META["cmpNetChart"] = { names: rows.map(x => x.name) };
  const opts = hbarOpts("Netzbezugsspitze vs. Anschlussleistung (kW)", "kW", v => fmt(v), {
    label: t => {
      const x = rows[t.dataIndex].sum;
      if (t.datasetIndex === 0) return `Netzbezugsspitze: ${fmt(x.peak)} kW`;
      if (t.datasetIndex === 1) return x.offgrid ? "Off-Grid: kein Netzanschluss" : `Empfohlen: ${x.empf_a} A ≈ ${fmt(x.empf_kw)} kW`;
      return x.offgrid ? "" : `Gewählt: ${x.anschluss_a} A ≈ ${fmt(x.anschluss_kw)} kW`;
    } });
  opts.scales.x.stacked = false; opts.scales.y.stacked = false;
  mk("cmpNetChart", { type: "bar",
    data: { labels: cmpLabels(rows), datasets: [
      { label: "Netzbezugsspitze", data: rows.map(x => x.sum.peak), backgroundColor: rows.map(x => x.sum.ueberlast > 0.5 ? "#dc2626" : "#3b82f6"), barPercentage: .9, categoryPercentage: .8 },
      { label: "Empfohlener Anschluss", data: rows.map(x => x.sum.offgrid ? 0 : x.sum.empf_kw), backgroundColor: "#0e7c66", barPercentage: .9, categoryPercentage: .8 },
      { label: "Gewählter Anschluss", data: rows.map(x => x.sum.offgrid ? 0 : x.sum.anschluss_kw), backgroundColor: "#cbd5e1", barPercentage: .9, categoryPercentage: .8 },
    ] }, options: opts });
  const over = rows.filter(x => x.sum.ueberlast > 0.5);
  const oversized = rows.filter(x => !x.sum.offgrid && x.sum.anschluss_a > x.sum.empf_a);
  $("#cmpNetMsg").textContent = (over.length ? `Überlast in ${over.length} Szenario(s) (rot) · ` : "Kein Szenario überlastet · ") +
    (oversized.length ? `${oversized.length} Szenario(s) mit grösserem Anschluss als nötig` : "alle Anschlüsse passend dimensioniert");
  $("#cmpNetSide").innerHTML = rows.map(x => {
    const z = x.sum;
    if (z.offgrid) return sideItem("Off-Grid", `${esc(x.short || x.name)} · kein Netzanschluss`);
    const flag = z.ueberlast > 0.5 ? ` <span class="cs-delta up">Überlast</span>`
      : z.anschluss_a > z.empf_a ? ` <span class="cs-delta warn">gewählt ${z.anschluss_a} A (grösser als nötig)</span>`
      : ` <span class="cs-delta down">gewählt ${z.anschluss_a} A</span>`;
    return `<div class="cs-item"><div class="cs-val">${z.empf_a} A <small style="font-size:13px;font-weight:500;color:var(--muted)">· Spitze ${fmt(z.peak)} kW</small></div>
      <div class="cs-name">${esc(x.short || x.name)}${flag}</div></div>`;
  }).join("");
}

// ------------------------------------------------------------------ Tab: Annahmen
function renderAnnahmen() {
  const r = S.res;
  $("#compliance").innerHTML = r.compliance.map(c => {
    const st = !c.ok ? "bad" : c.warn ? "warn" : "ok";
    return `<div class="check"><div class="ic ${st}">${st === "ok" ? "✓" : st === "warn" ? "!" : "✕"}</div><div><b>${c.norm}</b><div class="muted">${c.text}</div></div></div>`;
  }).join("");
  $("#assumptions").innerHTML = S.meta.groups.map(g => {
    const ps = S.meta.params.filter(p => p.group === g.id && p.type !== "custom");
    return `<h3 style="margin-top:14px">${g.label}</h3><table class="t"><tr><th>Parameter</th><th>Typ</th><th class="r">Wert</th><th class="r">Standard</th><th>Quelle / Annahme</th></tr>
      ${ps.map(p => {
        const v = S.params[p.key], ch = !same(v, S.defaults[p.key]);
        const show = x => p.type === "bool" ? (x ? "Ja" : "Nein") : p.type === "select" ? ((p.options.find(o => String(o.value) === String(x)) || {}).label || x)
          : p.type === "table" ? Object.entries(x).map(([a, b]) => `${a}A: ${fmt(b)}`).join(", ") : `${fmt(x, p.step < 1 ? 2 : 0)} ${p.unit}`;
        return `<tr><td>${ch ? "● " : ""}${p.label}</td><td><span class="tag ${p.primary ? "p" : ""}">${p.primary ? "Haupt" : "Standard"}</span></td>
          <td class="r">${show(v)}</td><td class="r muted">${show(S.defaults[p.key])}</td><td class="muted small">${p.source || ""}</td></tr>`;
      }).join("")}</table>`;
  }).join("");
}

const TAB_DESC = {
  konfig: "<b>Baustelle auf einen Blick</b> – Element anklicken, um es links zu bearbeiten.",
  profil: "<b>Tagesprofil</b> – Lastgang in 15-min-Schritten für einen Tag: wer wann Strom braucht und woher er kommt.",
  projekt: "<b>Projektverlauf & Robustheit</b> – Energie pro Tag über die ganze Bauzeit und Prüfung über viele Wetter-/Lastszenarien.",
  logistik: "<b>Logistik</b> – LKW-Umlauf, Durchsatz und Engpass von Baustelle, Zufahrt und Flotte.",
  kosten: "<b>Kosten</b> – Kostenstruktur des Szenarios im Vergleich zur Diesel-Referenz, alle Positionen.",
  co2: "<b>CO₂</b> – Emissionen nach Quelle, Methode und Faktoren; direkt anpassbar.",
  dim: "<b>Dimensionierung</b> – Welche Speichergrösse und welcher Netzanschluss sind am günstigsten und robust?",
  szen: "<b>Szenarien</b> – Gespeicherte Varianten und Vorlagen nebeneinander: Kosten, CO₂, Netzanschluss.",
  annahmen: "<b>Annahmen & Normen</b> – Prüfung gegen ArG, LMV, Baulärm und alle Parameter mit Quelle.",
};
function setTabDesc(t) { const el = $("#tabDesc"); if (el) el.innerHTML = TAB_DESC[t] || ""; }

// ------------------------------------------------------------------ UI bindings
function bindUi() {
  setTabDesc("profil");
  $$("#tabs button").forEach(b => b.onclick = () => {
    $$("#tabs button").forEach(x => x.classList.toggle("active", x === b));
    setTabDesc(b.dataset.tab);
    $("#btnHome").classList.toggle("active", b.dataset.tab === "konfig");
    $$(".tab").forEach(t => t.hidden = t.id !== "tab-" + b.dataset.tab);
    renderTab(b.dataset.tab);
  });
  $$("#daySeg button").forEach(b => b.onclick = () => {
    S.day = b.dataset.day;
    $$("#daySeg button").forEach(x => x.classList.toggle("active", x === b));
    $("#daySlider").hidden = S.day !== "sel";
    renderProfil();
  });
  $("#daySlider").oninput = e => { S.daySel = +e.target.value; renderProfil(); };
  $("#btnReset").onclick = () => { S.params = structuredClone(S.defaults); $("#presetSelect").value = ""; renderGroup(); buildGroupTabs(); run(); toast("Standardwerte geladen"); };
  $("#btnSave").onclick = async () => {
    const name = prompt("Name des Szenarios:", reportName() !== "Aktuelle Konfiguration" ? reportName() : "Mein Szenario");
    if (name) setScenarioName(name);
    if (!name) return;
    await apiFetch("/api/scenarios", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, project: projectName(), params: S.params, summary: S.res ? summaryOf(S.res) : null }) });
    toast(`Szenario «${name}» gespeichert`);
    if (!$("#tab-szen").hidden) renderScenList();
  };
  $("#btnSweep").onclick = runSweep;
  $("#btnHome").onclick = () => (konfigActive() ? closeOverview() : openOverview());
  $$(".js-home").forEach(a => a.onclick = e => { e.preventDefault(); goStart(); });
  // Export: über das Menü «Export»

  window.addEventListener("message", e => {
    if (!e.data || e.data.type !== "ebs-goto" || e.source !== $("#ovFrame").contentWindow) return;
    gotoParam(String(e.data.target || ""));
  });
  $("#btnCmp").onclick = compareSelected;
  $("#btnCmpPresets").onclick = comparePresets;
  $("#btnMore").onclick = e => { e.stopPropagation(); $("#menuPop").classList.toggle("open"); };
  document.addEventListener("click", () => $("#menuPop").classList.remove("open"));
  $$("#menuPop button").forEach(b => b.onclick = () => exportAct(b.dataset.act));
  $("#fileImport").onchange = async e => {
    const f = e.target.files[0]; if (!f) return;
    try {
      const d = JSON.parse(await f.text());
      S.params = Object.assign(structuredClone(S.defaults), d.params || d);
      if (d.project) syncProject(String(d.project));
      if (d.scenario) setScenarioName(String(d.scenario));
      renderGroup(); buildGroupTabs(); run(); toast("Parameter importiert");
    } catch (err) { toast("Datei konnte nicht gelesen werden"); }
  };
}
// ------------------------------------------------------------------ Projektname (editierbar)
const PROJ_DEFAULT = "Bsp. Wankdorf";
function projectName() {
  const el = $("#projName");
  return (el && el.textContent.trim()) || PROJ_DEFAULT;
}
function syncProject(v) {
  const head = $("#projName"), inp = $("#inProject");
  if (head && head.textContent !== v) head.textContent = v;
  if (inp && inp.value !== v) inp.value = v;
  try { localStorage.setItem("ebs_project", v); } catch (e) { /* ignore */ }
  document.title = `E-Baustellen-Planer – ${v}`;
}
function initCtx() {
  const ctx = $("#ctx"), btn = $("#ctxBtn");
  btn.onclick = e => { e.stopPropagation(); const o = !ctx.classList.contains("open"); ctx.classList.toggle("open", o); btn.setAttribute("aria-expanded", o);
    if (o) setTimeout(() => $("#inProject").focus(), 0); };
  document.addEventListener("click", e => { if (!ctx.contains(e.target)) { ctx.classList.remove("open"); btn.setAttribute("aria-expanded", false); } });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && ctx.classList.contains("open")) { ctx.classList.remove("open"); btn.focus(); } });
  const sub = $("#scenSub"); if (sub) sub.textContent = reportName();
}
function initProjectName() {
  const el = $("#projName");
  const inp = $("#inProject"), sc = $("#inScenario");
  try { sc.value = localStorage.getItem("ebs_scenario") || ""; } catch (e) { /* ignore */ }
  const pr = new URLSearchParams(location.search).get("preset");
  if (pr && S.meta.presets[pr]) sc.value = S.meta.presets[pr].name;
  inp.addEventListener("input", () => { const h = $("#projName"); if (h) h.textContent = inp.value; });
  inp.addEventListener("change", () => { syncProject(inp.value.replace(/\s+/g, " ").trim().slice(0, 80) || PROJ_DEFAULT); if (konfigActive()) loadOverview(); toast("Projektname gespeichert"); });
  inp.addEventListener("keydown", e => { if (e.key === "Enter") inp.blur(); });
  sc.addEventListener("input", () => { $("#scenSub").textContent = sc.value.trim() || reportName(); });
  sc.addEventListener("change", () => { setScenarioName(sc.value.replace(/\s+/g, " ").trim()); if (konfigActive()) loadOverview(); toast("Szenarioname gespeichert"); });
  sc.addEventListener("keydown", e => { if (e.key === "Enter") sc.blur(); });
  try {
    let v = localStorage.getItem("ebs_project");
    if (v === "Wankdorf City Neubau, Losinger Marazzi") { v = PROJ_DEFAULT; localStorage.setItem("ebs_project", v); }  // alter Standardname
    if (v) el.textContent = v;
  } catch (e) { /* ignore */ }
  syncProject(projectName());
  el.addEventListener("keydown", e => {
    if (e.key === "Enter") { e.preventDefault(); el.blur(); }
    if (e.key === "Escape") { try { el.textContent = localStorage.getItem("ebs_project") || PROJ_DEFAULT; } catch (x) { el.textContent = PROJ_DEFAULT; } el.blur(); }
  });
  el.addEventListener("paste", e => { e.preventDefault(); document.execCommand("insertText", false, (e.clipboardData.getData("text") || "").replace(/\s+/g, " ")); });
  el.addEventListener("blur", () => {
    const v = el.textContent.replace(/\s+/g, " ").trim().slice(0, 80) || PROJ_DEFAULT;
    syncProject(v);
    if (konfigActive()) loadOverview();
    toast("Projektname gespeichert");
  });
}

// ------------------------------------------------------------------ Seitenleiste verschiebbar
function initResizer() {
  const r = $("#resizer"), root = document.documentElement;
  const DEF = 400, MIN = 300;
  const maxW = () => Math.min(900, Math.round(window.innerWidth * 0.6));
  const apply = w => {
    w = Math.round(Math.max(MIN, Math.min(maxW(), w)));
    root.style.setProperty("--panel-w", w + "px");
    r.setAttribute("aria-valuenow", w);
    return w;
  };
  const save = w => { try { localStorage.setItem("ebs_panel_w", String(w)); } catch (e) { /* ignore */ } };
  let saved = DEF;
  try { saved = +localStorage.getItem("ebs_panel_w") || DEF; } catch (e) { /* ignore */ }
  const qp = +new URLSearchParams(location.search).get("panel");
  if (qp) saved = qp;
  apply(saved);
  r.setAttribute("aria-valuemin", MIN);
  r.setAttribute("aria-valuemax", maxW());

  r.addEventListener("pointerdown", e => {
    e.preventDefault();
    r.setPointerCapture(e.pointerId);
    document.body.classList.add("resizing");
    const move = ev => apply(ev.clientX);
    const up = ev => {
      r.releasePointerCapture(ev.pointerId);
      r.removeEventListener("pointermove", move);
      r.removeEventListener("pointerup", up);
      document.body.classList.remove("resizing");
      save(apply(ev.clientX));
    };
    r.addEventListener("pointermove", move);
    r.addEventListener("pointerup", up);
  });
  r.addEventListener("dblclick", () => save(apply(DEF)));
  r.addEventListener("keydown", e => {
    const cur = parseInt(getComputedStyle(root).getPropertyValue("--panel-w")) || DEF;
    const step = e.shiftKey ? 50 : 10;
    if (e.key === "ArrowLeft") { e.preventDefault(); save(apply(cur - step)); }
    if (e.key === "ArrowRight") { e.preventDefault(); save(apply(cur + step)); }
    if (e.key === "Home") { e.preventDefault(); save(apply(DEF)); }
  });
  window.addEventListener("resize", () => apply(parseInt(getComputedStyle(root).getPropertyValue("--panel-w")) || DEF));
}

// ------------------------------------------------------------------ Gesamtübersicht / Bericht
function reportName() {
  const v = ($("#inScenario") && $("#inScenario").value.trim()) || "";
  if (v) return v;
  const o = $("#presetSelect").selectedOptions[0];
  return o && o.value ? o.text : "Aktuelle Konfiguration";
}
function setScenarioName(v) {
  const el = $("#inScenario"); if (!el) return;
  el.value = v || "";
  const sub = $("#scenSub"); if (sub) sub.textContent = v || "Aktuelle Konfiguration";
  try { localStorage.setItem("ebs_scenario", el.value); } catch (e) { /* ignore */ }
}
async function fetchReport(format) {
  return apiFetch("/api/report", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ params: S.params, name: reportName(), project: projectName(), format }) });
}
// Konfiguration (= Bericht) als Ergebnis-Tab; aktualisiert sich nach jeder Berechnung
let ovTimer = null;
function konfigActive() { const b = $('#tabs button[data-tab="konfig"]'); return b && b.classList.contains("active"); }
async function loadOverview() {
  const frame = $("#ovFrame");
  if (!frame.srcdoc) $("#ovLoad").classList.add("on");
  try {
    const html = await (await fetchReport("html")).text();
    frame.onload = () => {
      const doc = frame.contentDocument;
      if (!doc) return;
      const fit = () => { frame.style.height = doc.documentElement.scrollHeight + "px"; };
      fit();
      try { new ResizeObserver(fit).observe(doc.body); } catch (e) { /* ältere Browser */ }
      currentHL();
    };
    frame.srcdoc = html;
    if ($("#ovInfo")) $("#ovInfo").textContent = reportName();
  } catch (e) { toast("Konfiguration konnte nicht erstellt werden"); }
  finally { $("#ovLoad").classList.remove("on"); }
}
function openOverview() {
  const b = $('#tabs button[data-tab="konfig"]');
  if (b) b.click();
}
// Startansicht: Übersicht schliessen, erste Gruppe und erster Ergebnis-Tab, nach oben scrollen (Parameter bleiben)
function goStart() {
  closeOverview();
  S.group = S.meta.groups[0].id;
  S.sub = {};
  buildGroupTabs(); renderGroup();
  const first = $('#tabs button[data-tab="konfig"]');
  if (first && !first.classList.contains("active")) first.click();
  S.day = "typ";
  $$("#daySeg button").forEach(x => x.classList.toggle("active", x.dataset.day === "typ"));
  $("#daySlider").hidden = true;
  if (S.res) renderProfil();
  window.scrollTo({ top: 0, behavior: "smooth" });
  $("#panel").scrollTo({ top: 0, behavior: "smooth" });
  history.replaceState(null, "", location.pathname);
}
// Aus der Übersicht zu einer Gruppe/Untergruppe im Editor springen
function gotoParam(target) {
  const [g, sub] = target.split(".");
  if (!S.meta.groups.some(x => x.id === g)) return;
  if (S.phase !== "aushub") setPhase("aushub");
  S.group = g;
  S.sub = S.sub || {};
  if (sub) S.sub[g] = sub;
  buildGroupTabs(); renderGroup();
  const panel = $("#panel");
  panel.scrollTo({ top: 0, behavior: "smooth" });
  panel.classList.remove("flash"); void panel.offsetWidth; panel.classList.add("flash");
  const subs = (S.meta.subgroups || {})[g] || [];
  const sg = subs.find(x => x.id === (sub || (subs[0] || {}).id));
  toast(`Bearbeiten: ${S.meta.groups.find(x => x.id === g).label}${sg ? " → " + (sg.title || sg.label) : ""}`);
}
function closeOverview() {
  if (konfigActive()) $('#tabs button[data-tab="profil"]').click();
}
async function exportReport(format) {
  toast(format === "pdf" ? "PDF wird erstellt…" : "HTML-Bericht wird erstellt…");
  const r = await fetchReport(format);
  const fname = `Konfigurationsbericht_${reportName().replace(/[^\wäöüÄÖÜ-]+/g, "_")}.${format}`;
  if (format === "pdf" && !r.ok) {
    // Fallback ohne Chrome auf dem Server: HTML öffnen und Druckdialog nutzen
    const html = await (await fetchReport("html")).text();
    const w = window.open("", "_blank");
    if (w) { w.document.write(html); w.document.close(); setTimeout(() => { w.document.querySelectorAll("details").forEach(d => d.open = true); w.print(); }, 500); }
    toast("PDF-Erzeugung nicht verfügbar – Druckdialog geöffnet");
    return;
  }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await r.blob());
  a.download = fname; a.click();
}

function download(name, text, type) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name; a.click();
}
function exportAct(act) {
  if (act === "json") download("ebaustelle_parameter.json", JSON.stringify({ project: projectName(), scenario: reportName(), params: S.params }, null, 1), "application/json");
  if (act === "import") $("#fileImport").click();
  if (act === "rep-html") exportReport("html");
  if (act === "rep-pdf") exportReport("pdf");
  if (act === "print") { $$(".tab").forEach(t => t.hidden = false); setTimeout(() => { window.print(); $$("#tabs button.active")[0].click(); }, 300); }
  if (act === "csv" && S.res) {
    const sr = S.res.sim.series, keys = Object.keys(sr), n = sr.netz.length;
    const lines = ["tag;zeit;" + keys.join(";")];
    for (let i = 0; i < n; i++) lines.push(`${Math.floor(i / 96) + 1};${hhmm((i % 96) / 4)};` + keys.map(k => String(sr[k][i]).replace(".", ",")).join(";"));
    download("lastgang_15min.csv", lines.join("\n"), "text/csv");
  }
}
function toast(msg) {
  const t = $("#toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 2200);
}

init();
