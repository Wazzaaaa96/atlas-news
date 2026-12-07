import { buildMap, raiseLabel, REGION_NAME } from "./map.js";
import { MAP_REGIONS } from "./map-data.js";

const $ = (s, root = document) => root.querySelector(s);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text; // feed text is never parsed as HTML
  return e;
};
const safeUrl = (u) => (/^https?:\/\//i.test(u || "") ? u : "#");
const link = (text, url, cls) => {
  const a = el("a", cls, text);
  a.href = safeUrl(url); a.target = "_blank"; a.rel = "noopener";
  return a;
};

// Fixed order for the continent strip, west to east.
const CONTINENTS = ["north-america", "south-america", "europe", "mena", "africa", "asia", "oceania"];
const CONTINENT_LABEL = {
  "north-america": "North America", "south-america": "South America", europe: "Europe",
  mena: "Middle East", africa: "Africa", asia: "Asia", oceania: "Oceania",
};
const SHORT_REGION = {
  "north-america": "N. America", "latin-america": "Latin America", europe: "Europe", mena: "Middle East",
  "sub-saharan-africa": "Africa", "south-asia": "South Asia", "east-asia": "East Asia", "sea-oceania": "SE Asia",
};
const plateNo = (r) => MAP_REGIONS.indexOf(r) + 1;
const reports = (n) => `${n} ${n === 1 ? "report" : "reports"}`;
const SECTORS = [
  ["students", "Students & immigration", ["germany", "global", "pathways"]],
  ["ai", "Artificial Intelligence", null],
  ["markets", "Markets", null],
  ["science", "Science", ["space", "physics", "maths", "other"]],
  ["health", "Health", null],
  ["renewables", "Renewables", null],
];
const FILTER_LABEL = { all: "All", germany: "Germany", global: "Global", pathways: "Pathways",
  space: "Space", physics: "Physics", maths: "Maths", other: "Other" };

function ago(iso) {
  const m = Math.round((Date.now() - new Date(iso)) / 60000);
  if (m < 1) return "now";
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h} h ago`;
  return `${Math.round(h / 24)} d ago`;
}
const two = (n) => String(n).padStart(2, "0");
const clock = (iso) => { const d = new Date(iso); return `${two(d.getHours())}:${two(d.getMinutes())}`; };
const clockUTC = (iso) => { const d = new Date(iso); return `${two(d.getUTCHours())}:${two(d.getUTCMinutes())}`; };
const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const longDate = (iso) => { const d = new Date(iso); return `${DAYS[d.getDay()]} ${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}`; };

// Continent abbreviations, west to east; reported ones are engraved blue.
const CONT_ABBR = { "north-america": "NA", "south-america": "SA", europe: "EU", mena: "ME", africa: "AF", asia: "AS", oceania: "OC" };
function squares(continents) {
  const box = el("span", "conts");
  for (const c of CONTINENTS) box.append(el("span", continents.includes(c) ? "on" : null, CONT_ABBR[c]));
  const label = `Reported in ${continents.map((c) => CONTINENT_LABEL[c] || c).join(", ")}`;
  box.title = label; box.setAttribute("aria-label", label); box.setAttribute("role", "img");
  return box;
}

// Summaries from feeds are often cut mid-sentence with an ellipsis.
function cleanSummary(s) {
  s = String(s || "").trim();
  if (!/(\.\.\.|…)$/.test(s)) return s;
  const t = s.replace(/(\.\.\.|…)$/, "").trim();
  let cut = -1;
  for (const m of t.matchAll(/[.!?](?=\s|$)/g)) cut = m.index;
  if (cut + 1 >= 60) return t.slice(0, cut + 1);
  const w = t.lastIndexOf(" ");
  return (w > 0 ? t.slice(0, w) : t).replace(/[\s,;:\-–—]+$/, "") + "…";
}
const cleanTitle = (s) => String(s || "").replace(/(\S)-\s+/g, "$1 — ").replace(/\s+-\s+/g, " — ");

function framingsList(items) {
  const ul = el("ul", "framings");
  for (const f of items) {
    const li = el("li");
    const where = el("span", "where", SHORT_REGION[f.region] || f.region);
    where.append(el("i", null, f.source));
    li.append(where, link(f.title, f.url, "f-title"));
    ul.append(li);
  }
  return ul;
}

// Gazetteer row: headline, then source, reports, time and reach.
function gazRow(s, { rank = null } = {}) {
  const row = el(rank != null ? "li" : "article", `grow${rank != null ? " ranked" : ""}`);
  const body = el("div", "g-body");
  body.append(link(s.title, s.url, "title"));
  if (rank != null && s.summary) body.append(el("p", "summary", cleanSummary(s.summary)));
  const meta = el("div", "m");
  meta.append(el("b", null, s.source), document.createTextNode(` · ${reports(s.sources_count || 1)}`));
  if (s.published) meta.append(document.createTextNode(` · ${clock(s.published)}`));
  if (rank != null && s.headline_hours) meta.append(document.createTextNode(` · ${s.headline_hours} h in top stories`));
  if (s.continents?.length) {
    const c = el("span", "cont-count", `${s.continents.length} continents`);
    const label = `Reported in ${s.continents.map((x) => CONTINENT_LABEL[x] || x).join(", ")}`;
    c.title = label; c.setAttribute("aria-label", label);
    meta.append(document.createTextNode(" · "), c);
  }
  let d = null;
  if (s.framings?.length > 1) {
    d = el("details", "compare");
    d.append(el("summary", null, `Compare ${s.framings.length} headlines`), framingsList(s.framings));
    meta.append(document.createTextNode(" · "), d);
  }
  body.append(meta);
  if (rank != null) row.append(el("div", "c-rank", String(rank)));
  row.append(body);
  return row;
}

function leadStory(s) {
  const box = el("article", "lead");
  box.append(link(s.title, s.url, "title"));
  const left = el("div", "lead-text");
  if (s.summary) left.append(el("p", "summary", cleanSummary(s.summary)));
  const m = el("div", "m");
  m.append(el("b", null, s.source), document.createTextNode(` · ${reports(s.sources_count || 1)}`));
  if (s.published) {
    const off = new Date(s.published).getTimezoneOffset() !== 0;
    m.append(document.createTextNode(` · ${clock(s.published)}${off ? ` (UTC ${clockUTC(s.published)})` : ""}`));
  }
  if (s.continents?.length) m.append(document.createTextNode(" · "), squares(s.continents));
  left.append(m);
  const body = el("div", "lead-body");
  if (/^https:\/\//.test(s.image || "")) {
    const fig = el("figure", "lead-photo");
    const img = document.createElement("img");
    img.src = s.image; img.alt = ""; img.decoding = "async";
    img.referrerPolicy = "no-referrer";
    const drop = () => { fig.remove(); box.classList.remove("has-photo"); };
    img.addEventListener("error", drop);
    img.addEventListener("load", () => { if (img.naturalWidth < 700) drop(); }); // too small to stay sharp
    fig.append(img, el("figcaption", null, `Photograph via ${s.photo_source || s.source}`));
    body.append(fig);
    box.classList.add("has-photo");
  }
  body.append(left);
  if (s.framings?.length > 1) {
    const right = el("div", "lead-framings");
    right.append(el("p", "fell framings-title", "How other regions put it"));
    right.append(framingsList(s.framings.slice(0, 3)));
    (box.classList.contains("has-photo") ? left : body).append(right);
  }
  box.append(body);
  return box;
}

// Region row: headline, then source, time and reports.
function regionRow(s) {
  const row = el("article", "grow");
  const body = el("div", "g-body");
  body.append(link(s.title, s.url, "title"));
  if (s.summary) body.append(el("p", "summary", cleanSummary(s.summary)));
  const m = el("div", "m");
  m.append(el("b", null, s.source), document.createTextNode(` · ${reports(s.sources_count || 1)}${s.published ? ` · ${clock(s.published)}` : ""}`));
  body.append(m);
  row.append(body);
  return row;
}

// Sector row: headline link and a source line.
function sectorRow(s) {
  const row = el("article", "grow");
  const body = el("div", "g-body");
  body.append(link(s.title, s.url, "title"));
  const m = el("div", "m");
  m.append(el("b", null, s.source));
  if (s.published) m.append(document.createTextNode(` · ${ago(s.published)}`));
  body.append(m);
  row.append(body);
  return row;
}

function renderAlerts(alerts) {
  const box = $("#alerts");
  box.textContent = "";
  if (!alerts?.length) { box.hidden = true; return; }
  box.hidden = false;
  for (const a of alerts.slice(0, 4)) {
    const item = el("div", "alert");
    item.append(el("b", null, "Notice"), link(cleanTitle(a.title), a.url, "alert-link"), el("span", "src", `${a.source} · ${ago(a.time)}`));
    box.append(item);
  }
}

function renderHeadlines(hs) {
  const box = $("#headlines");
  box.textContent = "";
  if (!hs.length) { box.append(el("p", "empty", "No story has reached three continents yet. The next update is within the hour.")); return; }
  box.append(leadStory(hs[0]));
  if (hs.length > 1) {
    const rest = el("div", "gaz");
    hs.slice(1).forEach((h) => rest.append(gazRow(h)));
    box.append(rest);
  }
}

let currentRegion = null;
function renderRegions(data) {
  const counts = data.region_counts || {};
  const order = Object.keys(REGION_NAME).sort((a, b) => (counts[b] || 0) - (counts[a] || 0));
  if (!currentRegion) currentRegion = order[0];
  const pick = (r) => { currentRegion = r; paint(true); };
  buildMap($("#map"), counts, pick);
  const tabs = $("#region-tabs");
  tabs.textContent = "";
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  $("#map-total").textContent = `${total} stories on ${MAP_REGIONS.length} plates`;
  for (const r of MAP_REGIONS) {
    const n = counts[r] || 0;
    const b = el("button", "plate-btn");
    b.setAttribute("role", "tab");
    b.dataset.region = r;
    b.append(el("span", "pn", `Plate ${plateNo(r)}`), el("span", "nm", SHORT_REGION[r]), el("span", "ct", `${n} ${n === 1 ? "story" : "stories"}`));
    b.addEventListener("click", () => pick(r));
    tabs.append(b);
  }
  function paint(animate) {
    document.querySelectorAll("#map .region, #map .label").forEach((g) => g.classList.toggle("on", g.dataset.region === currentRegion));
    raiseLabel($("#map"), currentRegion);
    tabs.querySelectorAll(".plate-btn").forEach((t) => t.setAttribute("aria-selected", t.dataset.region === currentRegion));
    const panel = $("#region-panel");
    panel.textContent = "";
    const items = data.regions?.[currentRegion] || [];
    const head = el("div", "plate-title panel-head");
    head.append(el("h3", null, REGION_NAME[currentRegion]), el("span", "no", `Plate ${plateNo(currentRegion)} · ${items.length} ${items.length === 1 ? "entry" : "entries"}`));
    panel.append(head);
    if (!items.length) { panel.append(el("p", "empty", "Nothing new from here in the last 48 hours.")); return; }
    const list = el("div", "gaz region-list");
    const PAGE = 12;
    let shown = 0;
    const more = el("button", "more");
    const showMore = () => {
      items.slice(shown, shown + PAGE).forEach((s) => list.append(regionRow(s)));
      shown = Math.min(items.length, shown + PAGE);
      more.textContent = `Show ${Math.min(PAGE, items.length - shown)} more`;
      more.hidden = shown >= items.length;
    };
    more.addEventListener("click", showMore);
    panel.append(list, more);
    showMore();
    if (animate) { list.classList.remove("swap"); void list.offsetWidth; list.classList.add("swap"); }
  }
  paint(false);
}

const fmtPrice = (p) => (p >= 1000 ? Math.round(p).toLocaleString("en-US") : p.toFixed(p < 10 ? 4 : 2));

// Dotted-leader line: label ... value.
function leader(label, value, change, cls) {
  const row = el("div", `q${cls ? " " + cls : ""}`);
  row.append(el("span", "lbl", label), el("span", "dl"), el("span", "v", value));
  if (change !== undefined) row.append(el("span", "c", change));
  return row;
}

function quotes(m) {
  if (!m?.length) return null;
  const box = el("div", "extra-box quotes");
  box.title = "Change vs previous close";
  for (const q of m) {
    const c = q.change;
    box.append(leader(q.label, fmtPrice(q.price), c == null ? "" : `${c >= 0 ? "+" : "−"}${Math.abs(c).toFixed(2)}%`));
  }
  return box;
}

function launch(l) {
  if (!l) return null;
  const box = el("div", "extra-box");
  box.append(el("div", "extra-title", "Next launch"));
  const cd = el("span", "countdown");
  const tick = () => {
    const ms = new Date(l.time) - Date.now();
    if (ms <= 0) { cd.textContent = "Launch window open"; return; }
    const d = Math.floor(ms / 864e5), h = Math.floor(ms / 36e5) % 24, m = Math.floor(ms / 6e4) % 60;
    cd.textContent = `T−${d ? `${d}d ` : ""}${h}h ${two(m)}m`;
  };
  tick(); setInterval(tick, 30000);
  const row = el("div", "q");
  row.append(el("span", "lbl", l.name), el("span", "dl"));
  const v = el("span", "v"); v.append(cd);
  row.append(v);
  box.append(row);
  const sub = [l.provider, l.status, l.location].filter(Boolean).join(" · ");
  if (sub) box.append(el("div", "note", sub));
  return box;
}

function deadlines(ds) {
  if (!ds?.length) return null;
  const box = el("div", "extra-box");
  box.append(el("div", "extra-title", "Germany deadlines"));
  for (const d of ds) box.append(leader(d.label, `${d.days} days`));
  box.append(el("div", "note", "Typical dates, check your university"));
  return box;
}

function renderSectors(data) {
  const grid = $("#sectors");
  grid.textContent = "";
  for (const [idx, [key, label, filters]] of SECTORS.entries()) {
    const sec = data.sectors?.[key] || {};
    const block = el("section", "sector");
    block.append(el("h3", null, label));
    const tabs = filters ? el("div", "ftabs", null) : null;
    if (tabs) { tabs.setAttribute("role", "tablist"); block.append(tabs); }
    const extra = el("div", "extra");
    const list = el("div", "sector-list");
    block.append(extra, list);
    const show = (f) => {
      list.textContent = ""; extra.textContent = "";
      const items = sec[f] || [];
      let w = null;
      if (key === "markets") w = quotes(data.markets);
      if (key === "science" && (f === "space" || f === "all")) w = launch(data.launch);
      if (key === "students" && (f === "germany" || f === "all")) w = deadlines(data.deadlines);
      if (w) extra.append(w);
      if (!items.length) list.append(el("p", "empty", "Nothing new in the last two weeks."));
      items.slice(0, 5).forEach((s) => list.append(sectorRow(s)));
      tabs?.querySelectorAll(".ftab").forEach((t) => t.setAttribute("aria-selected", t.dataset.f === f));
    };
    if (tabs) {
      for (const f of ["all", ...filters]) {
        const b = el("button", "ftab", FILTER_LABEL[f]);
        b.setAttribute("role", "tab");
        b.dataset.f = f;
        b.addEventListener("click", () => show(f));
        tabs.append(b);
      }
    }
    show("all");
    grid.append(block);
  }
}

function renderWeek(week) {
  const box = $("#week");
  box.textContent = "";
  if (!week?.stories?.length) { box.append(el("p", "empty", "The weekly view fills in as the hourly updates run.")); return; }
  week.stories.forEach((s, i) => box.append(gazRow(s, { rank: i + 1 })));
}

function renderHealth(h) {
  const ul = $("#health");
  ul.textContent = "";
  const feeds = Object.entries(h?.feeds || {}).sort(([, a], [, b]) => (b.warn - a.warn) || (a.ok - b.ok) || 0);
  const bad = feeds.filter(([, s]) => s.warn).length;
  const ok = feeds.filter(([, s]) => s.ok).length;
  const sum = $("#health-summary");
  sum.textContent = "";
  sum.append(el("span", "sum-title", "Source status"),
    el("span", "sum-text", `${ok} of ${feeds.length} sources working${bad ? `, ${bad} down for over a day` : ""}`));
  sum.classList.toggle("warn", bad > 0);
  for (const [name, s] of feeds) {
    const li = el("li", s.ok ? "ok" : s.warn ? "warn" : "flaky");
    li.append(el("span", "dot"), el("span", "hname", name));
    if (!s.ok) li.append(el("span", "err", s.error || "failed"));
    ul.append(li);
  }
}

function setView(v) {
  $("#view-today").hidden = v !== "today";
  $("#view-week").hidden = v !== "week";
  document.querySelectorAll(".views button").forEach((b) => b.setAttribute("aria-selected", b.dataset.view === v));
}

function initialView() {
  const last = Number(localStorage.getItem("lastVisit") || 0);
  localStorage.setItem("lastVisit", String(Date.now()));
  return last && Date.now() - last >= 2 * 864e5 ? "week" : "today";
}

async function getJSON(path) {
  const r = await fetch(`${path}?t=${Math.floor(Date.now() / 300000)}`);
  if (!r.ok) throw new Error(path);
  return r.json();
}

async function main() {
  document.querySelectorAll(".views button").forEach((b) => b.addEventListener("click", () => { setView(b.dataset.view); window.scrollTo({ top: 0 }); }));
  setView(initialView());
  try {
    const [today, week, health] = await Promise.all([
      getJSON("data/today.json"), getJSON("data/week.json").catch(() => null), getJSON("data/health.json").catch(() => null),
    ]);
    // Keep the stamp honest while the page stays open, and say so if hourly updates have stalled.
    const stamp = () => {
      const late = Date.now() - new Date(today.generated) > 150 * 60000;
      $("#status").textContent = late ? `Last update ${ago(today.generated)}, the next one is late` : `Updated ${ago(today.generated)}`;
      $("#status").classList.toggle("late", late);
    };
    stamp(); setInterval(stamp, 60000);
    $("#status").title = new Date(today.generated).toLocaleString();
    $("#datestamp").textContent = longDate(today.generated);
    renderAlerts(today.alerts);
    renderHeadlines(today.headlines || []);
    renderRegions(today);
    renderSectors(today);
    renderWeek(week);
    renderHealth(health);
  } catch (e) {
    $("#status").textContent = "Could not load the latest update";
    console.error(e);
  }
}

main();
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});

// Keep an open tab current: reload when it comes back into view after the hourly update window,
// and every 30 minutes while it stays visible.
const loadedAt = Date.now();
const stale = () => Date.now() - loadedAt > 30 * 60000;
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && stale()) location.reload(); });
setInterval(() => { if (document.visibilityState === "visible" && stale()) location.reload(); }, 5 * 60000);
