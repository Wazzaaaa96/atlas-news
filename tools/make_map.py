"""Generate the dotted world map (site/map-data.js) from Natural Earth TopoJSON (world-atlas npm package).

Usage: python tools/make_map.py path/to/countries-50m.json
Run once; the output is committed. Data: Natural Earth via world-atlas (public domain / ISC).
"""
import json, sys

STEP = 1.8          # degrees between dots
LAT_MAX, LAT_MIN = 80, -56

R = {
 "north-america": "United States of America|Canada|Greenland|Bermuda|St. Pierre and Miquelon",
 "latin-america": "Mexico|Guatemala|Belize|Honduras|El Salvador|Nicaragua|Costa Rica|Panama|Cuba|Haiti|Dominican Rep.|Jamaica|Bahamas|Puerto Rico|Trinidad and Tobago|Colombia|Venezuela|Guyana|Suriname|Ecuador|Peru|Brazil|Bolivia|Paraguay|Chile|Argentina|Uruguay|Falkland Is.|Barbados|St. Lucia|Grenada|St. Vin. and Gren.|Antigua and Barb.|Dominica|St. Kitts and Nevis|Turks and Caicos Is.|Cayman Is.|Aruba|Curaçao|Br. Virgin Is.|U.S. Virgin Is.|S. Geo. and the Is.|Anguilla|British Virgin Is.|Saint Lucia|Montserrat|Sint Maarten|St-Barthélemy|St-Martin",
 "mena": "Morocco|W. Sahara|Algeria|Tunisia|Libya|Egypt|Sudan|Israel|Palestine|Lebanon|Syria|Jordan|Iraq|Iran|Saudi Arabia|Yemen|Oman|United Arab Emirates|Qatar|Bahrain|Kuwait|Turkey|Cyprus|N. Cyprus|Mauritania",
 "south-asia": "Siachen Glacier|India|Pakistan|Afghanistan|Bangladesh|Nepal|Bhutan|Sri Lanka|Maldives",
 "east-asia": "China|Mongolia|Japan|South Korea|North Korea|Taiwan|Hong Kong|Macao",
 "sub-saharan-africa": "Angola|Benin|Botswana|Burkina Faso|Burundi|Cabo Verde|Cameroon|Central African Rep.|Chad|Comoros|Congo|Côte d'Ivoire|Dem. Rep. Congo|Djibouti|Eq. Guinea|Eritrea|Ethiopia|Gabon|Gambia|Ghana|Guinea|Guinea-Bissau|Kenya|Lesotho|Liberia|Madagascar|Malawi|Mali|Mauritius|Mozambique|Namibia|Niger|Nigeria|Rwanda|S. Sudan|Saint Helena|Senegal|Seychelles|Sierra Leone|Somalia|Somaliland|South Africa|São Tomé and Principe|Tanzania|Togo|Uganda|Zambia|Zimbabwe|eSwatini",
 "sea-oceania": "Ashmore and Cartier Is.|American Samoa|Myanmar|Thailand|Laos|Cambodia|Vietnam|Malaysia|Singapore|Indonesia|Philippines|Brunei|Timor-Leste|Papua New Guinea|Australia|New Zealand|Fiji|Solomon Is.|Vanuatu|New Caledonia|Samoa|Tonga|Kiribati|Micronesia|Palau|Marshall Is.|Fr. Polynesia|Guam|N. Mariana Is.|Nauru|Tuvalu|Cook Is.|Niue|Wallis and Futuna Is.|Am. Samoa|Norfolk Island|Pitcairn Is.",
}
NAME2REG = {n: r for r, names in R.items() for n in names.split("|")}
# Remote territories that belong to no news region (and would scatter stray dots).
SKIP = {"Antarctica", "Br. Indian Ocean Ter.", "Indian Ocean Ter.", "Fr. S. Antarctic Lands", "Heard I. and McDonald Is."}


def decode(topo):
    sx, sy = topo["transform"]["scale"]; tx, ty = topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0; pts = []
        for dx, dy in arc:
            x += dx; y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(idx):
        out = []
        for i in idx:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(a[1:] if out else a)
        return out

    for g in topo["objects"]["countries"]["geometries"]:
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]] if g["type"] == "Polygon" else []
        yield g.get("properties", {}).get("name", ""), [[ring(r) for r in p] for p in polys]


def inside(x, y, ring):
    c = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def region_for(name, lon, lat):
    if name in SKIP:
        return None
    # Overseas parts of European states sit with their neighbours: French Guiana, the Dutch
    # Caribbean, Réunion and Mayotte.
    if name in ("France", "Netherlands") and lon < -30:
        return "latin-america"
    if name == "France" and lat < 0 and 30 < lon < 60:
        return "sub-saharan-africa"
    if name in NAME2REG:
        return NAME2REG[name]
    return "europe"  # every remaining country: Europe, Russia, the Caucasus, Central Asia


def main(path):
    topo = json.load(open(path))
    shapes = []
    for name, polys in decode(topo):
        for p in polys:
            # Shapes crossing the 180° line (Russia's far east, Fiji) wrap around the map and would
            # fill a whole row of dots. Shift their western half by +360 so they stay contiguous.
            if max(q[0] for q in p[0]) - min(q[0] for q in p[0]) > 180:
                p = [[(x + 360 if x < 0 else x, y) for x, y in r] for r in p]
            outer = p[0]
            xs = [q[0] for q in outer]; ys = [q[1] for q in outer]
            shapes.append((name, (min(xs), min(ys), max(xs), max(ys)), p))
    regions = ["north-america", "latin-america", "europe", "mena", "sub-saharan-africa", "south-asia", "east-asia", "sea-oceania"]
    dots = []
    lat = LAT_MAX
    row = 0
    while lat >= LAT_MIN:
        lon = -180 + (STEP / 2 if row % 2 else 0)  # offset rows: hex-like pattern
        while lon < 180:
            for name, (x0, y0, x1, y1), p in shapes:
                lx = lon + 360 if x1 > 180 and lon < 0 else lon
                if x0 <= lx <= x1 and y0 <= lat <= y1 and inside(lx, lat, p[0]) and not any(inside(lx, lat, h) for h in p[1:]):
                    r = region_for(name, lon, lat)
                    if r:
                        dots.append((round(lon + 180, 1), round(LAT_MAX - lat, 1), regions.index(r)))
                    break
            lon += STEP
        lat -= STEP * 0.866
        row += 1
    js = ("// Generated by tools/make_map.py from Natural Earth (world-atlas). Do not edit by hand.\n"
          f"export const MAP_W = 360, MAP_H = {LAT_MAX - LAT_MIN}, DOT_R = {STEP * 0.36:.2f};\n"
          f"export const MAP_REGIONS = {json.dumps(regions)};\n"
          f"export const DOTS = {json.dumps([c for d in dots for c in d], separators=(',', ':'))};\n")
    open("site/map-data.js", "w").write(js)
    print(len(dots), "dots", {r: sum(1 for d in dots if d[2] == i) for i, r in enumerate(regions)})


main(sys.argv[1])
