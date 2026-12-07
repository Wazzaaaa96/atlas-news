// Simplified world map: hand-drawn low-poly regions, [lon, lat] pairs, equirectangular.
// Accurate enough to recognise and click; not meant for geography lessons.
export const REGION_SHAPES = {
  "north-america": [
    [[-168,66],[-140,70],[-95,72],[-80,73],[-62,60],[-55,50],[-66,45],[-75,38],[-81,31],[-80,25],[-90,29],[-97,26],[-106,31],[-117,32],[-124,40],[-124,48],[-135,58],[-152,58],[-165,60]],
    [[-55,60],[-45,60],[-20,70],[-20,82],[-60,82],[-72,77]],
  ],
  "latin-america": [
    [[-117,32],[-106,31],[-97,26],[-97,20],[-90,21],[-87,21],[-88,16],[-83,10],[-77,8],[-62,11],[-50,2],[-35,-5],[-39,-14],[-48,-26],[-58,-36],[-65,-42],[-68,-55],[-74,-50],[-72,-35],[-70,-18],[-81,-5],[-80,1],[-78,7],[-86,13],[-92,15],[-105,20],[-110,24],[-114,31]],
    [[-85,22],[-74,20],[-77,19],[-84,21]],
  ],
  "europe": [
    [[-10,36],[-9,43],[-2,44],[-5,48],[2,51],[8,54],[8,57],[5,58],[5,62],[14,68],[25,71],[40,68],[60,68],[100,77],[140,72],[180,68],[180,62],[160,58],[140,54],[135,48],[120,52],[90,50],[87,49],[80,43],[60,50],[50,47],[40,45],[28,41],[26,38],[22,37],[18,40],[13,38],[12,44],[8,44],[3,42],[-5,36]],
    [[-6,50],[2,51],[0,53],[-2,56],[-5,58],[-6,55],[-5,52]],
    [[-10,52],[-6,52],[-6,55],[-10,54]],
    [[-24,64],[-14,64],[-14,66],[-22,66]],
  ],
  "mena": [
    [[-17,15],[-17,21],[-13,28],[-6,36],[10,37],[11,33],[20,31],[28,31],[35,36],[28,37],[26,41],[41,41],[48,39],[54,37],[61,37],[62,30],[61,25],[57,25],[52,24],[55,17],[52,15],[43,12],[38,15],[23,15],[15,13],[0,15]],
  ],
  "sub-saharan-africa": [
    [[-17,15],[0,15],[15,13],[23,15],[38,15],[43,12],[51,11],[40,-2],[40,-15],[35,-24],[32,-29],[20,-35],[18,-30],[12,-18],[13,-6],[9,4],[-5,5],[-13,8],[-17,13]],
    [[44,-13],[50,-15],[47,-25],[43,-22]],
  ],
  "south-asia": [
    [[61,25],[62,30],[61,37],[71,37],[75,36],[79,33],[81,30],[88,28],[92,28],[97,28],[95,22],[92,21],[90,22],[87,21],[80,15],[77,8],[72,20],[68,23]],
    [[80,9],[82,7],[81,6],[80,7]],
  ],
  "east-asia": [
    [[75,36],[74,40],[80,43],[87,49],[90,50],[120,52],[135,48],[131,43],[127,40],[121,40],[122,30],[118,24],[108,21],[101,22],[97,28],[92,28],[88,28],[81,30],[79,33]],
    [[126,38],[129,37],[129,35],[126,34]],
    [[130,31],[131,34],[136,35],[140,36],[142,40],[141,45],[145,44],[142,39],[140,35],[135,33]],
    [[120,22],[122,25],[121,25]],
  ],
  "sea-oceania": [
    [[92,21],[95,22],[97,28],[101,22],[108,21],[109,12],[106,9],[103,10],[100,13],[101,6],[104,1],[100,3],[98,8],[98,16],[94,17]],
    [[95,5],[98,4],[106,-6],[102,-4]],
    [[109,1],[117,7],[119,1],[116,-4],[110,-3]],
    [[105,-6],[114,-7],[106,-7]],
    [[120,18],[122,18],[126,7],[122,7]],
    [[119,-1],[123,1],[121,-5]],
    [[131,-1],[141,-3],[150,-10],[141,-9],[138,-8]],
    [[114,-22],[114,-34],[117,-35],[129,-32],[135,-35],[140,-38],[150,-38],[153,-28],[146,-19],[142,-11],[136,-12],[130,-12],[122,-17]],
    [[172,-35],[178,-38],[174,-41],[171,-46],[167,-46],[173,-41]],
  ],
};

// Label anchor per region (lon, lat).
export const REGION_LABEL = {
  "north-america": [-100, 50], "latin-america": [-60, -12], "europe": [20, 52],
  "mena": [25, 26], "sub-saharan-africa": [22, -5], "south-asia": [78, 22],
  "east-asia": [105, 36], "sea-oceania": [133, -24],
};

export const REGION_NAME = {
  "north-america": "North America", "latin-america": "Latin America", "europe": "Europe",
  "mena": "Middle East & N. Africa", "sub-saharan-africa": "Sub-Saharan Africa",
  "south-asia": "South Asia", "east-asia": "East Asia", "sea-oceania": "SE Asia & Oceania",
};

const X = (lon) => lon + 180;
const Y = (lat) => 90 - lat;

export function buildMap(svg, counts, onPick) {
  const NS = "http://www.w3.org/2000/svg";
  svg.setAttribute("viewBox", "0 6 360 142");
  svg.textContent = "";
  const max = Math.max(1, ...Object.values(counts));
  for (const [region, polys] of Object.entries(REGION_SHAPES)) {
    const g = document.createElementNS(NS, "g");
    g.classList.add("region");
    g.dataset.region = region;
    g.setAttribute("tabindex", "0");
    g.setAttribute("role", "button");
    g.setAttribute("aria-label", `${REGION_NAME[region]}: ${counts[region] || 0} stories`);
    g.style.setProperty("--heat", ((counts[region] || 0) / max).toFixed(2));
    for (const poly of polys) {
      const p = document.createElementNS(NS, "polygon");
      p.setAttribute("points", poly.map(([lo, la]) => `${X(lo)},${Y(la)}`).join(" "));
      g.appendChild(p);
    }
    const [lo, la] = REGION_LABEL[region];
    const badge = document.createElementNS(NS, "g");
    badge.classList.add("badge");
    const c = document.createElementNS(NS, "circle");
    c.setAttribute("cx", X(lo)); c.setAttribute("cy", Y(la)); c.setAttribute("r", 6);
    const t = document.createElementNS(NS, "text");
    t.setAttribute("x", X(lo)); t.setAttribute("y", Y(la) + 2.2);
    t.textContent = counts[region] || 0;
    badge.append(c, t);
    g.appendChild(badge);
    g.addEventListener("click", () => onPick(region));
    g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(region); } });
    svg.appendChild(g);
  }
}
