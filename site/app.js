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
  ["students", "Students and immigration", ["germany", "global", "pathways"], true],
  ["ai", "AI", null, false],
  ["markets", "Markets", null, false],
  ["science", "Science", ["space", "physics", "maths", "other"], true],
  ["health", "Health", null, false],
  ["renewables", "Renewable energy", null, true],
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
const clock = (iso) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

function reach(continents) {
  const wrap = el("span", "reach");
  const dots = el("span", "reach-dots");
  for (const c of CONTINENTS) {
    const i = el("i", continents.includes(c) ? "on" : null);
    dots.append(i);
  }
  wrap.title = `Reported in ${continents.map((c) => CONTINENT_LABEL[c] || c).join(", ")}`;
  wrap.append(dots, el("span", null, `${continents.length}/7`));
  return wrap;
}

function dateline(s) {
  const d = el("div", "dateline mono");
  d.append(el("span", "src", s.source));
  if (s.published) d.append(el("span", null, ago(s.published)));
  if (s.sources_count > 1) d.append(el("span", null, `${s.sources_count} sources`));
  if (s.continents?.length) d.append(reach(s.continents));
  return d;
}

function story(s, { summary = true } = {}) {
  const node = el("article", "story");
  node.append(link(s.title, s.url, "title"));
  if (summary && s.summary) node.append(el("p", "summary", s.summary));
  node.append(dateline(s));
  return node;
}

function framingsList(items) {
  const ul = el("ul", "framings");
  for (const f of items) {
    const li = el("li");
    li.append(el("span", "where mono", SHORT_REGION[f.region] || f.region));
    const body = el("div");
    body.append(link(f.title, f.url), el("span", "by mono", f.source));
    li.append(body);
    ul.append(li);
  }
  return ul;
}

function leadStory(h) {
  const node = el("article", "story lead-story");
  const left = el("div");
  left.append(link(h.title, h.url, "title"));
  if (h.summary) left.append(el("p", "summary", h.summary));
  left.append(dateline(h));
  node.append(left);
  if (h.framings?.length > 1) {
    const right = el("div");
    right.append(el("p", "framings-title", "How the world reports it"));
    right.append(framingsList(h.framings.slice(0, 4)));
    node.append(right);
  }
  return node;
}

function withFramings(h) {
  const node = story(h);
  if (h.framings?.length > 1) {
    const d = el("details", "more-framings");
    d.append(el("summary", null, `How ${h.framings.length} regions report it`));
    d.append(framingsList(h.framings));
    node.append(d);
  }
  return node;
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
    const l = link(a.title, a.url, "alert");
    l.append(el("span", "mono", `${a.source} · ${clock(a.time)}`));
    list.append(l);
  }
  inner.append(list);
  box.append(inner);
}

function renderHeadlines(hs) {
  const box = $("#headlines");
  box.textContent = "";
  if (!hs.length) { box.append(el("p", "empty", "No story has reached three continents yet. The next update is within the hour.")); return; }
  box.append(leadStory(hs[0]));
  hs.slice(1).forEach((h) => box.append(withFramings(h)));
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
    const b = el("button", "tab");
    b.setAttribute("role", "tab");
    b.dataset.region = r;
    b.append(el("span", null, REGION_NAME[r]), el("span", "mono", String(counts[r] || 0)));
    b.addEventListener("click", () => pick(r));
    tabs.append(b);
  }
  function paint(scroll) {
    document.querySelectorAll("#map .region, #map .label").forEach((g) => g.classList.toggle("on", g.dataset.region === currentRegion));
    tabs.querySelectorAll(".tab").forEach((t) => {
      const on = t.dataset.region === currentRegion;
      t.setAttribute("aria-selected", on);
      if (on && scroll) t.scrollIntoView({ block: "nearest", inline: "center" });
    });
    const panel = $("#region-panel");
    panel.textContent = "";
    panel.append(el("h3", null, REGION_NAME[currentRegion]));
    const items = data.regions?.[currentRegion] || [];
    if (!items.length) { panel.append(el("p", "empty", "Nothing new from here in the last 48 hours.")); return; }
    const list = el("div", "region-list");
    const PAGE = 12;
    let shown = 0;
    const more = el("button", "more");
    const showMore = () => {
      items.slice(shown, shown + PAGE).forEach((s) => list.append(story(s)));
      shown = Math.min(items.length, shown + PAGE);
      more.textContent = `Show ${Math.min(PAGE, items.length - shown)} more`;
      more.hidden = shown >= items.length;
    };
    more.addEventListener("click", showMore);
    panel.append(list, more);
    showMore();
  }
  paint(false);
}

const fmtPrice = (p) => (p >= 1000 ? Math.round(p).toLocaleString("en-US") : p.toFixed(p < 10 ? 4 : 2));

function quotes(m) {
  if (!m?.length) return null;
  const box = el("div", "quotes");
  for (const q of m) {
    box.append(el("span", "lbl", q.label), el("span", "px mono", fmtPrice(q.price)));
    const c = q.change;
    box.append(el("span", `chg mono ${c == null ? "" : c >= 0 ? "up" : "down"}`,
      c == null ? "" : `${c >= 0 ? "+" : "−"}${Math.abs(c).toFixed(2)}%`));
  }
  box.title = "Change vs previous close";
  return box;
}

function launch(l) {
  if (!l) return null;
  const box = el("div", "panel");
  box.append(el("div", "lbl", "Next launch"), el("div", "name", l.name));
  const cd = el("div", "countdown");
  const tick = () => {
    const ms = new Date(l.time) - Date.now();
    if (ms <= 0) { cd.textContent = "Launch window open"; return; }
    const d = Math.floor(ms / 864e5), h = Math.floor(ms / 36e5) % 24, m = Math.floor(ms / 6e4) % 60;
    cd.textContent = `T−${d ? ` ${d}d` : ""} ${h}h ${String(m).padStart(2, "0")}m`;
  };
  tick(); setInterval(tick, 30000);
  box.append(cd);
  const sub = [l.provider, l.status].filter(Boolean).join(" · ");
  if (sub) box.append(el("div", "sub mono", sub));
  return box;
}

function deadlines(ds) {
  if (!ds?.length) return null;
  const box = el("div", "panel");
  for (const d of ds) {
    const row = el("div", "deadline");
    row.append(el("span", "mono", `${d.days} d`), el("span", null, d.label));
    box.append(row);
  }
  box.append(el("div", "sub mono", "Typical dates, check your university"));
  return box;
}

function renderSectors(data) {
  const grid = $("#sectors");
  grid.textContent = "";
  for (const [key, label, filters, wide] of SECTORS) {
    const sec = data.sectors?.[key] || {};
    const card = el("section", `card${wide ? " wide" : ""}`);
    card.append(el("h3", null, label));
    const tabs = filters ? el("div", "tabs small") : null;
    if (tabs) card.append(tabs);
    const extra = el("div", "extra");
    const list = el("div", "card-list");
    card.append(extra, list);
    const show = (f) => {
      list.textContent = ""; extra.textContent = "";
      const items = sec[f] || [];
      if (!items.length) list.append(el("p", "empty", "Nothing new in the last two weeks."));
      items.forEach((s) => list.append(story(s)));
      let w = null;
      if (key === "markets") w = quotes(data.markets);
      if (key === "science" && (f === "space" || f === "all")) w = launch(data.launch);
      if (key === "students" && (f === "germany" || f === "all")) w = deadlines(data.deadlines);
      if (w) extra.append(w);
      tabs?.querySelectorAll(".tab").forEach((t) => t.setAttribute("aria-selected", t.dataset.f === f));
    };
    if (tabs) {
      for (const f of ["all", ...filters]) {
        const b = el("button", "tab", FILTER_LABEL[f]);
        b.dataset.f = f;
        b.addEventListener("click", () => show(f));
        tabs.append(b);
      }
    }
    show("all");
    grid.append(card);
  }
}

function renderWeek(week) {
  const box = $("#week");
  box.textContent = "";
  if (!week?.stories?.length) { box.append(el("p", "empty", "The weekly view fills in as the hourly updates run.")); return; }
  week.stories.forEach((s, i) => {
    const li = el("li");
    li.append(el("span", "rank mono", String(i + 1).padStart(2, "0")));
    const node = withFramings(s);
    if (s.headline_hours) $(".dateline", node).append(el("span", null, `${s.headline_hours} h in headlines`));
    li.append(node);
    box.append(li);
  });
}

function renderHealth(h) {
  const ul = $("#health");
  ul.textContent = "";
  const feeds = Object.entries(h?.feeds || {}).sort(([, a], [, b]) => (b.warn - a.warn) || (a.ok - b.ok) || 0);
  const bad = feeds.filter(([, s]) => s.warn).length;
  const ok = feeds.filter(([, s]) => s.ok).length;
  const sum = $("#health-summary");
  sum.textContent = `Sources, ${ok} of ${feeds.length} working${bad ? `, ${bad} down for over a day` : ""}`;
  sum.classList.toggle("warn", bad > 0);
  for (const [name, s] of feeds) {
    const li = el("li", s.ok ? "ok" : s.warn ? "warn" : "flaky");
    li.append(el("span", "dot"), el("span", null, name));
    if (!s.ok) li.append(el("span", "err mono", s.error || "failed"));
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
    const status = $("#status");
    status.textContent = `Updated ${ago(today.generated)}`;
    status.title = new Date(today.generated).toLocaleString();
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
