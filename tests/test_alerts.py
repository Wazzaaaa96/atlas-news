from datetime import datetime, timezone
from pathlib import Path
from pipeline.alerts import parse_gdacs, parse_usgs, parse_who

NOW = datetime(2026, 12, 7, 9, tzinfo=timezone.utc)


def test_gdacs_keeps_recent_red_only():
    a = parse_gdacs(Path("tests/fixtures/gdacs.xml").read_bytes(), NOW)
    assert [x["title"] for x in a] == ["Red alert for tropical cyclone X in Philippines"]


def test_usgs_strong_quakes_only():
    t = int(NOW.timestamp() * 1000) - 3600_000
    data = {"features": [
        {"properties": {"mag": 7.0, "place": "off Chile", "time": t, "url": "https://u/1", "alert": None}},
        {"properties": {"mag": 5.1, "place": "Nevada", "time": t, "url": "https://u/2", "alert": None}},
        {"properties": {"mag": 5.9, "place": "Turkey", "time": t, "url": "https://u/3", "alert": "red"}},
    ]}
    titles = [x["title"] for x in parse_usgs(data, NOW)]
    assert titles == ["M7.0 earthquake: off Chile", "M5.9 earthquake: Turkey"]


def test_who_recent_only_and_tolerant():
    data = {"value": [
        {"Title": "Marburg virus disease - Country A", "PublicationDate": "2026-12-06T10:00:00Z", "UrlName": "marburg-a"},
        {"Title": "Old one", "PublicationDate": "2026-11-01T10:00:00Z", "UrlName": "old"},
        {"bad": 1},
    ]}
    out = parse_who(data, NOW)
    assert len(out) == 1 and out[0]["url"].endswith("/marburg-a")
    assert parse_who({"weird": True}, NOW) == []


def test_next_launch_skips_past():
    from pipeline.extras import parse_next_launch
    data = {"results": [{"name": "Past", "net": "2026-12-01T00:00:00Z"},
                        {"name": "Falcon 9 | Starlink", "net": "2026-12-08T03:00:00Z", "lsp_name": "SpaceX",
                         "location": "Florida", "status": {"abbrev": "Go"}}]}
    l = parse_next_launch(data, NOW)
    assert l["name"] == "Falcon 9 | Starlink" and l["status"] == "Go"
