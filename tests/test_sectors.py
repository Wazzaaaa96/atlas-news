from datetime import datetime, timezone, timedelta, date
from pipeline.sectors import build_sectors, next_deadlines
from pipeline.models import Item

NOW = datetime(2026, 12, 7, 9, tzinfo=timezone.utc)
CFG = {
    "filters": {
        "science": {"space": ["rocket", "nasa"], "physics": ["quantum"], "maths": ["theorem"]},
        "students": {"germany": ["student", "visa"], "pathways": ["citizenship", "visa"]},
    },
    "pathways_watchlist": ["canada", "germany"],
}


def si(title, sector, filt=None, req=False, mins=0, summary=""):
    return Item(title=title, url=f"https://x/{abs(hash(title))}", summary=summary, source="S",
                published=NOW - timedelta(minutes=mins), sector=sector, filter=filt, keywords_required=req)


def test_science_keywords_route_to_filters():
    out = build_sectors([si("New quantum computer record", "science"),
                         si("Mathematician proves old theorem", "science"),
                         si("Frog species discovered", "science")], CFG)
    sc = out["science"]
    assert sc["physics"][0]["title"].startswith("New quantum")
    assert sc["maths"][0]["title"].startswith("Mathematician")
    assert sc["other"][0]["title"].startswith("Frog")
    assert len(sc["all"]) == 3


def test_keywords_required_filters_out_unrelated():
    out = build_sectors([si("Bundestag debates rail strike", "students", "germany", True),
                         si("New student visa rules for Germany", "students", "germany", True)], CFG)
    titles = [i["title"] for i in out["students"]["germany"]]
    assert titles == ["New student visa rules for Germany"]


def test_pathways_needs_watchlist_country():
    out = build_sectors([si("Canada changes citizenship test", "students", "pathways"),
                         si("Ruritania changes citizenship test", "students", "pathways")], CFG)
    assert [i["title"] for i in out["students"]["pathways"]] == ["Canada changes citizenship test"]


def test_max_five_newest():
    out = build_sectors([si(t, "ai", mins=n) for n, t in enumerate(["Alpha chip launch", "Beta robot demo", "Gamma lawsuit filed", "Delta funding round", "Epsilon benchmark record", "Zeta policy draft", "Eta startup sold"])], CFG)
    assert len(out["ai"]["all"]) == 5
    assert out["ai"]["all"][0]["title"].startswith("Alpha")


def test_next_deadlines_wrap_year():
    d = next_deadlines([{"date": "01-15", "label": "A"}, {"date": "07-15", "label": "B"}], date(2026, 12, 7))
    assert d[0] == {"date": "2027-01-15", "label": "A", "days": 39}
