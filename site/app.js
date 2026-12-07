import { buildMap, REGION_NAME } from "./map.js";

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
const SECTORS = [
  ["students", "Students and immigration", ["germany", "global", "pathways"]],
  ["ai", "AI", null],
  ["markets", "Markets", null],
  ["science", "Science", ["space", "physics", "maths", "other"]],
  ["health", "Health", null],
  ["renewables", "Renewable energy", null],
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

// Seven squares, west to east; filled when the continent reports the story.
function squares(continents) {
  const dots = el("span", "squares");
  for (const c of CONTINENTS) dots.append(el("i", continents.includes(c) ? "on" : null));
  dots.title = `Reported in ${continents.map((c) => CONTINENT_LABEL[c] || c).join(", ")}`;
  return dots;
}
const outlets = (s) => `${s.sources_count || 1} ${s.sources_count === 1 ? "outlet" : "outlets"}`;

function reachCol(s, extra) {
  const col = el("div", "c-reach");
  col.append(el("div", "outlets", outlets(s)));
  if (s.continents?.length) {
    col.append(squares(s.continents), el("div", "continents", `${s.continents.length} of 7 continents`));
  }
  if (extra) col.append(el("div", "continents", extra));
  return col;
}

function framingsList(items) {
  const ul = el("ul", "framings");
  for (const f of items) {
    const li = el("li");
    li.append(el("span", "where", SHORT_REGION[f.region] || f.region));
    li.append(link(f.title, f.url, "f-title"), el("span", "by", f.source));
    ul.append(li);
  }
  return ul;
}

// One timetable row: [time or rank | listing | reach].
function timetableRow(s, { lead = false, rank = null } = {}) {
  const row = el(rank != null ? "li" : "article", `row${lead ? " lead" : ""}${rank != null ? " ranked" : ""}`);
  const first = el("div", rank != null ? "c-rank" : "c-time");
  if (rank != null) first.textContent = String(rank);
  else if (s.published) first.append(el("div", "t-local", clock(s.published)), el("div", "t-utc", `UTC ${clockUTC(s.published)}`));
  const list = el("div", "c-list");
  const meta = el("div", "meta-line");
  const bits = [];
  if (rank == null && s.published) bits.push(clock(s.published));
  bits.push(outlets(s));
  meta.append(el("span", null, bits.join(" · ")));
  if (s.continents?.length) meta.append(squares(s.continents));
  if (rank != null && s.headline_hours) meta.append(el("span", null, `${s.headline_hours} h in top stories`));
  list.append(meta, link(s.title, s.url, "title"));
  if (s.summary) list.append(el("p", "summary", s.summary));
  list.append(el("div", "src", s.source));
  if (s.framings?.length > 1) {
    if (lead) {
      const box = el("div", "lead-framings");
      box.append(el("h3", null, "How regions framed it"), framingsList(s.framings.slice(0, 3)));
      list.append(box);
    } else {
      const d = el("details", "compare");
      d.append(el("summary", null, `Compare ${s.framings.length} headlines`), framingsList(s.framings));
      list.append(d);
    }
  }
  row.append(first, list, reachCol(s, rank != null && s.headline_hours ? `${s.headline_hours} h in top stories` : null));
  return row;
}

// Compact listing row: [time | headline + summary | source].
function regionRow(s) {
  const row = el("article", "rrow");
  row.append(el("div", "r-time", s.published ? clock(s.published) : ""));
  const body = el("div", "r-body");
  body.append(link(s.title, s.url, "title"));
  if (s.summary) body.append(el("p", "summary", s.summary));
  row.append(body, el("div", "r-src", s.source));
  return row;
}

// Sector row: headline link and a muted source line.
function sectorRow(s) {
  const row = el("article", "srow");
  row.append(link(s.title, s.url, "title"));
  const bits = [s.source, s.published ? ago(s.published) : null].filter(Boolean).join(" · ");
  row.append(el("div", "src", bits));
  return row;
}

function renderAlerts(alerts) {
  const box = $("#alerts");
  box.textContent = "";
  if (!alerts?.length) { box.hidden = true; return; }
  box.hidden = false;
  const inner = el("div", "alerts-inner");
  inner.append(el("span", "alert-label", "Alert"));
  const list = el("div", "alert-list");
  for (const a of alerts.slice(0, 4)) {
    const item = el("span", "alert-item");
    item.append(link(a.title, a.url, "alert"), el("span", "src", `${a.source} · ${ago(a.time)}`));
    list.append(item);
  }
  inner.append(list);
  box.append(inner);
}

function renderHeadlines(hs) {
  const box = $("#headlines");
  box.textContent = "";
  if (!hs.length) { box.append(el("p", "empty", "No story has reached three continents yet. The next update is within the hour.")); return; }
  hs.forEach((h, i) => box.append(timetableRow(h, { lead: i === 0 })));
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
  for (const r of order) {
    const b = el("button", "freq-btn");
    b.setAttribute("role", "tab");
    b.dataset.region = r;
    b.append(el("span", "fname", REGION_NAME[r]), el("span", "fcount", String(counts[r] || 0)));
    b.addEventListener("click", () => pick(r));
    tabs.append(b);
  }
  function paint(animate) {
    document.querySelectorAll("#map .region, #map .label").forEach((g) => g.classList.toggle("on", g.dataset.region === currentRegion));
    tabs.querySelectorAll(".freq-btn").forEach((t) => t.setAttribute("aria-selected", t.dataset.region === currentRegion));
    const panel = $("#region-panel");
    panel.textContent = "";
    const items = data.regions?.[currentRegion] || [];
    const head = el("div", "panel-head");
    head.append(el("h3", null, REGION_NAME[currentRegion]), el("span", "count", `${items.length} ${items.length === 1 ? "story" : "stories"}`));
    panel.append(head);
    if (!items.length) { panel.append(el("p", "empty", "Nothing new from here in the last 48 hours.")); return; }
    const list = el("div", "region-list");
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

function quotes(m) {
  if (!m?.length) return null;
  const t = el("table", "quotes");
  t.title = "Change vs previous close";
  const body = el("tbody");
  for (const q of m) {
    const c = q.change;
    const tr = el("tr");
    tr.append(el("td", "lbl", q.label), el("td", "px", fmtPrice(q.price)),
      el("td", `chg ${c == null ? "" : c >= 0 ? "up" : "down"}`, c == null ? "" : `${c >= 0 ? "+" : "−"}${Math.abs(c).toFixed(2)}%`));
    body.append(tr);
  }
  t.append(body);
  return t;
}

function launch(l) {
  if (!l) return null;
  const box = el("div", "extra-box");
  box.append(el("div", "extra-title", "Next launch"));
  const row = el("div", "launch");
  const left = el("div");
  left.append(el("div", "name", l.name));
  const sub = [l.provider, l.status, l.location].filter(Boolean).join(" · ");
  if (sub) left.append(el("div", "src", sub));
  const cd = el("div", "countdown");
  const tick = () => {
    const ms = new Date(l.time) - Date.now();
    if (ms <= 0) { cd.textContent = "Launch window open"; return; }
    const d = Math.floor(ms / 864e5), h = Math.floor(ms / 36e5) % 24, m = Math.floor(ms / 6e4) % 60;
    cd.textContent = `T−${d ? `${d}d ` : ""}${h}h ${two(m)}m`;
  };
  tick(); setInterval(tick, 30000);
  row.append(left, cd);
  box.append(row);
  return box;
}

function deadlines(ds) {
  if (!ds?.length) return null;
  const box = el("div", "extra-box");
  box.append(el("div", "extra-title", "Germany deadlines"));
  for (const d of ds) {
    const row = el("div", "deadline");
    row.append(el("span", "days", `${d.days} days`), el("span", null, d.label));
    box.append(row);
  }
  box.append(el("div", "src note", "Typical dates, check your university"));
  return box;
}

function renderSectors(data) {
  const grid = $("#sectors");
  grid.textContent = "";
  for (const [key, label, filters] of SECTORS) {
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
  week.stories.forEach((s, i) => box.append(timetableRow(s, { rank: i + 1 })));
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
    const stamp = `Updated ${ago(today.generated)}`;
    for (const id of ["#status", "#status-phone"]) { $(id).textContent = stamp; $(id).title = new Date(today.generated).toLocaleString(); }
    $("#datestamp").textContent = longDate(today.generated);
    $("#edition").textContent = `Edition ${clock(today.generated)} local · ${clockUTC(today.generated)} UTC`;
    renderAlerts(today.alerts);
    renderHeadlines(today.headlines || []);
    renderRegions(today);
    renderSectors(today);
    renderWeek(week);
    renderHealth(health);
  } catch (e) {
    $("#status").textContent = $("#status-phone").textContent = "Could not load the latest update";
    console.error(e);
  }
}

main();
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
