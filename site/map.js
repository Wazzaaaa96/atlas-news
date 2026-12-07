// Dotted world map. Dots come from tools/make_map.py (Natural Earth country shapes).
import { DOTS, MAP_W, MAP_H, DOT_R, MAP_REGIONS } from "./map-data.js";

// Label anchor per region (lon, lat).
export const REGION_LABEL = {
  "north-america": [-100, 50], "latin-america": [-60, -12], "europe": [30, 56],
  "mena": [18, 29], "sub-saharan-africa": [24, -8], "south-asia": [79, 15],
  "east-asia": [112, 42], "sea-oceania": [133, -24],
};

export const REGION_NAME = {
  "north-america": "North America", "latin-america": "Latin America", "europe": "Europe",
  "mena": "Middle East & N. Africa", "sub-saharan-africa": "Sub-Saharan Africa",
  "south-asia": "South Asia", "east-asia": "East Asia", "sea-oceania": "SE Asia & Oceania",
};

const LAT_MAX = 80;
const X = (lon) => lon + 180;
const Y = (lat) => LAT_MAX - lat;
const NS = "http://www.w3.org/2000/svg";

export function buildMap(svg, counts, onPick) {
  svg.setAttribute("viewBox", `0 0 ${MAP_W} ${MAP_H}`);
  svg.textContent = "";
  const vals = MAP_REGIONS.map((r) => counts[r] || 0);
  const order = [...MAP_REGIONS].sort((a, b) => (counts[a] || 0) - (counts[b] || 0));
  const rank = Object.fromEntries(order.map((r, i) => [r, i]));
  const grat = document.createElementNS(NS, "g");
  grat.classList.add("grat");
  let gd = "";
  for (let lon = -180; lon <= 180; lon += 30) gd += `M${X(lon)},0V${MAP_H}`;
  for (let lat = -60; lat <= LAT_MAX; lat += 20) gd += `M0,${Y(lat)}H${MAP_W}`;
  const gp = document.createElementNS(NS, "path");
  gp.setAttribute("d", gd);
  grat.appendChild(gp);
  svg.appendChild(grat);
  const groups = {};
  for (const region of MAP_REGIONS) {
    const g = document.createElementNS(NS, "g");
    g.classList.add("region");
    g.dataset.region = region;
    g.setAttribute("tabindex", "0");
    g.setAttribute("role", "button");
    g.setAttribute("aria-label", `${REGION_NAME[region]}: ${counts[region] || 0} stories`);
    g.style.setProperty("--heat", (0.3 + 0.7 * rank[region] / (MAP_REGIONS.length - 1)).toFixed(2)); // busiest region most opaque, stepped 0.3..1.0
    g.addEventListener("click", () => onPick(region));
    g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(region); } });
    groups[region] = g;
    svg.appendChild(g);
  }
  // One path per region is far lighter than thousands of <circle> nodes.
  const d = Object.fromEntries(MAP_REGIONS.map((r) => [r, []]));
  for (let i = 0; i < DOTS.length; i += 3) {
    const x = DOTS[i], y = DOTS[i + 1], r = MAP_REGIONS[DOTS[i + 2]];
    d[r].push(`M${x - DOT_R},${y}a${DOT_R},${DOT_R} 0 1,0 ${2 * DOT_R},0a${DOT_R},${DOT_R} 0 1,0 ${-2 * DOT_R},0`);
  }
  for (const region of MAP_REGIONS) {
    const p = document.createElementNS(NS, "path");
    p.classList.add("dots");
    p.setAttribute("d", d[region].join(""));
    groups[region].appendChild(p);
  }
  // Labels on top of all dots: short name and count; styling lives in style.css.
  const SHORT = { "north-america": "N. America", "latin-america": "Latin America", "europe": "Europe",
    "mena": "Middle East", "sub-saharan-africa": "Africa", "south-asia": "South Asia",
    "east-asia": "East Asia", "sea-oceania": "SE Asia" };
  for (const region of MAP_REGIONS) {
    const [lo, la] = REGION_LABEL[region];
    const txt = `Plate ${MAP_REGIONS.indexOf(region) + 1} · ${SHORT[region]} · ${counts[region] || 0}`;
    const label = document.createElementNS(NS, "g");
    label.classList.add("label");
    label.dataset.region = region;
    const w = 6 + txt.length * 2.15;
    const rect = document.createElementNS(NS, "rect");
    rect.setAttribute("x", X(lo) - w / 2); rect.setAttribute("y", Y(la) - 3.6);
    rect.setAttribute("width", w); rect.setAttribute("height", 7.2);
    const t = document.createElementNS(NS, "text");
    t.setAttribute("x", X(lo)); t.setAttribute("y", Y(la) + 1.1);
        t.textContent = txt;
    label.append(rect, t);
    label.addEventListener("click", () => onPick(region));
    svg.appendChild(label);
  }
}

// Selected label goes last in SVG order so no other label rect covers it.
export function raiseLabel(svg, region) {
  const l = svg.querySelector(`.label[data-region="${region}"]`);
  if (l) svg.appendChild(l);
}
