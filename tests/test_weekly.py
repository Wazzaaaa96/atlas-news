from datetime import datetime, timezone, timedelta
from pipeline.weekly import update_history, week_top
from pipeline.cluster import cluster
from pipeline.models import Item, CONTINENT

NOW = datetime(2026, 12, 7, 9, tzinfo=timezone.utc)


def story(title, now, pairs):
    return [Item(title=title, url=f"https://{s}/{abs(hash(title))}", summary="Sum.", source=s, published=now,
                 region=r, continent=CONTINENT[r]) for s, r in pairs]


THREE = [("BBC", "europe"), ("NHK", "east-asia"), ("CBC", "north-america")]


def test_headline_hours_accumulate_and_match_across_runs():
    h = {}
    for k in range(3):
        cs = cluster(story("UN climate summit ends with fossil fuel deal", NOW + timedelta(hours=k), THREE))
        h = update_history(h, cs, cs, NOW + timedelta(hours=k))
    assert len(h) == 1
    assert next(iter(h.values()))["headline_hours"] == 3


def test_entries_older_than_week_pruned():
    cs = cluster(story("Old summit story about trade tariffs", NOW, THREE))
    h = update_history({}, cs, cs, NOW)
    h = update_history(h, [], [], NOW + timedelta(days=8))
    assert h == {}


def test_week_top_ranks_by_coverage_and_time():
    big = story("Major quake hits Japan coast tsunami", NOW, THREE + [("AJ", "mena"), ("SCMP", "east-asia")])
    small = story("Trade deal signed between neighbours today", NOW, THREE)
    cs = cluster(big + small)
    h = update_history({}, cs, cs, NOW)
    top = week_top(h, NOW)
    assert top[0]["title"].startswith("Major quake") and top[0]["sources_count"] == 5


def test_empty_history_gives_empty_list():
    assert week_top({}, NOW) == []
