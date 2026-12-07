import json
import re
from pathlib import Path

DATA = Path(__file__).parent.parent / "site" / "map-data.js"


def dots():
    js = DATA.read_text()
    regions = json.loads(re.search(r"MAP_REGIONS = (\[.*?\]);", js).group(1))
    flat = json.loads(re.search(r"DOTS = (\[.*?\]);", js).group(1))
    for i in range(0, len(flat), 3):
        yield flat[i] - 180, 80 - flat[i + 1], regions[flat[i + 2]]


def test_regions_stay_on_their_continents():
    for lon, lat, r in dots():
        assert not (r == "europe" and -160 < lon < -30), (lon, lat)       # e.g. French Guiana
        assert not (r == "europe" and lat < 30), (lon, lat)               # e.g. the Sahel
        assert not (r == "sub-saharan-africa" and lat > 25), (lon, lat)
        assert not (r == "latin-america" and lon > -20), (lon, lat)


def test_every_region_has_dots():
    seen = {r for _, _, r in dots()}
    assert len(seen) == 8
