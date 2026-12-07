import { buildMap, REGION_NAME } from "./map.js";

const $ = (s, el = document) => el.querySelector(s);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text; // always textContent: feed text is never parsed as HTML
  return e;
};
const safeUrl = (u) => (/^https?:\/\//i.test(u || "") ? u : "#");

const CONTINENT_LABEL = {
  "north-america": "N. America", "south-america": "S. America", europe: "Europe", mena: "Middle East",
  africa: "Africa", asia: "Asia", oceania: "Oceania",
};
const SECTORS = [
  ["ai", "AI", null],
  ["markets", "Markets", null],
  ["students", "Students & Immigration", ["germany", "global", "pathways"]],
  ["health", "Health", null],
  ["science", "Science", ["space", "physics", "maths", "other"]],
  ["renewables", "Renewable energy", null],
];
const FILTER_LABEL = { all: "All", germany: "Germany", global: "Global", pathways: "Pathways",
  space: "Space", physics: "Physics", maths: "Maths", other: "Other" };

function ago(iso) {
  const m = Math.round((Date.now() - new Date(iso)) / 60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h} h ago`;
  return `${Math.round(h / 24)} d ago`;
}
const fmtTime = (iso) => new Date(iso).toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" });

function story(s, { rank, framings = true } = {}) {
  const node = $("#tpl-story").content.firstElementChild.cloneNode(true);
  const a = $(".title", node);
  a.textContent = s.title;
  a.href = safeUrl(s.url);
  if (rank) node.prepend(el("span", "rank", String(rank)));
  const sum = $(".summary", node);
  if (s.summary) sum.textContent = s.summary; else sum.remove();
  const meta = $(".meta", node);
  meta.append(el("span", "src", s.source));
  if (s.published) meta.append(el("span", null, ago(s.published)));
  if (s.sources_count > 1) meta.append(el("span", "pill", `${s.sources_count} sources`));
  if (s.continents?.length) {
    const c = el("span", "pill accent", `${s.continents.length} continents`);
    c.title = s.continents.map((k) => CONTINENT_LABEL[k] || k).join(", ");
    meta.append(c);
  }
  if (framings && s.framings?.length > 1) {
    const d = el("details", "framings");
    d.append(el("summary", null, "How the world frames it"));
    const ul = el("ul");
    for (const f of s.framings) {
      const li = el("li");
      li.append(el("span", "where", REGION_NAME[f.region] || f.region));
      const fa = el("a", null, f.title);
      fa.href = safeUrl(f.url); fa.target = "_blank"; fa.rel = "noopener";
      li.append(fa, el("span", "src", f.source));
      ul.append(li);
    }
    d.append(ul);
    node.append(d);
  }
  return node;
}

function renderAlerts(alerts) {
  const box = $("#alerts");
  box.textContent = "";
  if (!alerts?.length) { box.hidden = true; return; }
  box.hidden = false;
  box.append(el("span", "alert-tag", "Alert"));
  const list = el("div", "alert-list");
  for (const a of alerts.slice(0, 4)) {
    const link = el("a", `alert ${a.kind}`, a.title);
    link.href = safeUrl(a.url); link.target = "_blank"; link.rel = "noopener";
    link.title = `${a.source} · ${fmtTime(a.time)}`;
    list.append(link);
  }
  box.append(list);
}

function renderHeadlines(hs) {
  const box = $("#headlines");
  box.textContent = "";
  if (!hs.length) { box.append(el("p", "empty", "No story is big enough yet. Check back after the next update.")); return; }
  hs.forEach((h, i) => {
    const s = story(h);
    if (i === 0) s.classList.add("hero");
    box.append(s);
  });
}

let currentRegion = null;
function renderRegions(data) {
  const counts = data.region_counts || {};
  const order = Object.keys(REGION_NAME).sort((a, b) => (counts[b] || 0) - (counts[a] || 0));
  if (!currentRegion) currentRegion = order[0];
  const pick = (r) => { currentRegion = r; paint(); };
  buildMap($("#map"), counts, pick);
  const chips = $("#region-chips");
  chips.textContent = "";
  for (const r of order) {
    const b = el("button", "chip");
    b.setAttribute("role", "tab");
    b.dataset.region = r;
    b.append(el("span", null, REGION_NAME[r]), el("span", "count", String(counts[r] || 0)));
    b.addEventListener("click", () => pick(r));
    chips.append(b);
  }
  function paint() {
    document.querySelectorAll("#map .region, #map .badge").forEach((g) => g.classList.toggle("on", g.dataset.region === currentRegion));
    chips.querySelectorAll(".chip").forEach((c) => {
      const on = c.dataset.region === currentRegion;
      c.setAttribute("aria-selected", on);
      if (on) c.scrollIntoView({ block: "nearest", inline: "center", behavior: "smooth" });
    });
    const panel = $("#region-panel");
    panel.textContent = "";
    panel.append(el("h3", null, REGION_NAME[currentRegion]));
    const items = data.regions?.[currentRegion] || [];
    if (!items.length) panel.append(el("p", "empty", "Nothing new here right now."));
    const list = el("div", "region-list");
    const PAGE = 14;
    let shown = 0;
    const more = el("button", "more");
    const showMore = () => {
      items.slice(shown, shown + PAGE).forEach((s) => list.append(story(s, { framings: false })));
      shown = Math.min(items.length, shown + PAGE);
      more.textContent = `Show ${Math.min(PAGE, items.length - shown)} more`;
      more.hidden = shown >= items.length;
    };
    more.addEventListener("click", showMore);
    panel.append(list, more);
    showMore();
  }
  paint();
}

function marketsWidget(m) {
  if (!m?.length) return null;
  const box = el("div", "ticker");
  for (const q of m) {
    const row = el("div", "tick");
    row.append(el("span", "lbl", q.label));
    row.append(el("span", "px", q.price >= 1000 ? Math.round(q.price).toLocaleString() : q.price.toFixed(q.price < 10 ? 4 : 2)));
    if (q.change != null) {
      row.append(el("span", `chg ${q.change >= 0 ? "up" : "down"}`, `${q.change >= 0 ? "+" : ""}${q.change.toFixed(2)}%`));
    }
    box.append(row);
  }
  return box;
}

function launchWidget(l) {
  if (!l) return null;
  const box = el("div", "launch");
  box.append(el("div", "lbl", "Next launch"));
  box.append(el("div", "name", l.name));
  const cd = el("div", "countdown");
  const tick = () => {
    const ms = new Date(l.time) - Date.now();
    if (ms <= 0) { cd.textContent = "Launching now or done"; return; }
    const d = Math.floor(ms / 864e5), h = Math.floor(ms / 36e5) % 24, m = Math.floor(ms / 6e4) % 60;
    cd.textContent = `T− ${d ? d + "d " : ""}${h}h ${String(m).padStart(2, "0")}m`;
  };
  tick(); setInterval(tick, 30000);
  box.append(cd);
  const sub = [l.provider, l.status].filter(Boolean).join(" · ");
  if (sub) box.append(el("div", "sub", sub));
  return box;
}

function deadlinesWidget(ds) {
  if (!ds?.length) return null;
  const box = el("div", "deadlines");
  for (const d of ds) {
    const row = el("div", "deadline");
    row.append(el("span", "days", `${d.days}d`), el("span", null, d.label));
    box.append(row);
  }
  box.append(el("div", "sub", "Typical dates. Check your university."));
  return box;
}

function renderSectors(data) {
  const grid = $("#sectors");
  grid.textContent = "";
  for (const [key, label, filters] of SECTORS) {
    const sec = data.sectors?.[key] || {};
    const card = el("section", `card sector-${key}`);
    const head = el("div", "card-head");
    head.append(el("h3", null, label));
    card.append(head);
    const extra = el("div", "extra");
    card.append(extra);
    const list = el("div", "card-list");
    card.append(list);
    const tabs = filters ? ["all", ...filters] : null;
    const show = (f) => {
      list.textContent = "";
      extra.textContent = "";
      const items = sec[f] || [];
      if (!items.length) list.append(el("p", "empty", "Nothing new in the last 48 hours."));
      items.forEach((s) => list.append(story(s, { framings: false })));
      let w = null;
      if (key === "markets") w = marketsWidget(data.markets);
      if (key === "science" && (f === "space" || f === "all")) w = launchWidget(data.launch);
      if (key === "students" && (f === "germany" || f === "all")) w = deadlinesWidget(data.deadlines);
      if (w) extra.append(w);
      head.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-selected", c.dataset.f === f));
    };
    if (tabs) {
      const row = el("div", "chips small");
      for (const f of tabs) {
        const b = el("button", "chip", FILTER_LABEL[f]);
        b.dataset.f = f;
        b.addEventListener("click", () => show(f));
        row.append(b);
      }
      head.append(row);
    }
    show("all");
    grid.append(card);
  }
}

function renderWeek(week) {
  const box = $("#week");
  box.textContent = "";
  if (!week?.stories?.length) {
    box.append(el("p", "empty", "The weekly view fills up as the dashboard runs. Give it a day."));
    return;
  }
  week.stories.forEach((s, i) => {
    const li = el("li");
    const node = story(s, { rank: i + 1 });
    if (s.headline_hours) node.querySelector(".meta").append(el("span", "pill", `${s.headline_hours} h in headlines`));
    li.append(node);
    box.append(li);
  });
}

function renderHealth(h) {
  const ul = $("#health");
  ul.textContent = "";
  const feeds = Object.entries(h?.feeds || {}).sort(([, a], [, b]) => (b.warn - a.warn) || (a.ok - b.ok));
  const bad = feeds.filter(([, s]) => s.warn).length;
  const ok = feeds.filter(([, s]) => s.ok).length;
  $("#health-summary").textContent = `Sources: ${ok}/${feeds.length} working${bad ? ` · ${bad} down for over a day` : ""}`;
  if (bad) $("#health-summary").classList.add("warn");
  for (const [name, s] of feeds) {
    const li = el("li", s.ok ? "ok" : s.warn ? "warn" : "flaky");
    li.append(el("span", "dot"), el("span", null, name));
    if (!s.ok) li.append(el("span", "err", s.error || "failed"));
    ul.append(li);
  }
}

function setView(v) {
  $("#view-today").hidden = v !== "today";
  $("#view-week").hidden = v !== "week";
  document.querySelectorAll(".switch button").forEach((b) => b.setAttribute("aria-selected", b.dataset.view === v));
  window.scrollTo({ top: 0 });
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
  document.querySelectorAll(".switch button").forEach((b) => b.addEventListener("click", () => setView(b.dataset.view)));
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
    $("#status").textContent = "Couldn't load news. Showing nothing until the next update.";
    console.error(e);
  }
}

main();
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
