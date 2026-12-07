"""Entry point: python -m pipeline.build  → writes site/data/{today,week,health}.json"""
from __future__ import annotations
import json, logging, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from .alerts import fetch_alerts
from .cluster import Cluster, Seen, cluster, headlines, regional, region_counts
from .extras import fetch_markets, fetch_next_launch
from .fetch import clean, fetch_all
from .models import REGIONS
from .sectors import build_sectors, next_deadlines
from .sources import load_config, load_sources
from .weekly import update_history, week_top

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data"


def _read(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def headline_json(c: Cluster) -> dict:
    lead = c.lead
    return {"title": lead.title, "url": lead.url, "summary": lead.summary, "source": lead.source,
            "published": max(i.published for i in c.items).isoformat(),
            "sources_count": len(c.sources), "continents": sorted(c.continents),
            "image": c.image, "photo_source": c.image_item.source if c.image_item else None,
            "framings": [{"source": f.source, "region": f.region, "title": f.title, "url": f.url}
                         for f in c.framings()]}


def region_json(c: Cluster, region: str) -> dict:
    lead = c.lead
    return {"title": lead.title, "url": lead.url, "summary": lead.summary, "source": lead.source,
            "published": lead.published.isoformat(), "sources_count": len(c.sources), "image": c.image}


def merge_health(prev: dict, current: dict, now: datetime) -> dict:
    out = {}
    for name, st in current.items():
        last_ok = now.isoformat() if st["ok"] else (prev.get(name) or {}).get("last_ok")
        down_since_day = (not st["ok"]) and (last_ok is None or
                                             now - datetime.fromisoformat(last_ok) > timedelta(days=1))
        out[name] = st | {"last_ok": last_ok, "warn": down_since_day}
    return out


def build(now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc).replace(microsecond=0)
    cfg = load_config(str(ROOT / "sources.yaml"))
    sources = load_sources(str(ROOT / "sources.yaml"))

    raw, feed_health = fetch_all(sources, now)
    # World news must be fresh; sector feeds (maths, student policy) move slower, so keep 14 days.
    world = clean([i for i in raw if i.region], now, max_age_hours=48)
    items = world + clean([i for i in raw if i.sector], now, max_age_hours=14 * 24)
    clusters = cluster(world)
    heads = headlines(clusters)
    seen = Seen()  # one story appears once on the whole page
    regions = regional(clusters, heads, per_region=200, seen=seen)

    alerts, alert_health = fetch_alerts(now)
    history = update_history(_read(DATA / "history.json", {}), clusters, heads, now)

    today = {
        "generated": now.isoformat(),
        "alerts": alerts,
        "headlines": [headline_json(c) for c in heads],
        "regions": {r: [region_json(c, r) for c in cs] for r, cs in regions.items()},
        "region_counts": {r: len(cs) for r, cs in regions.items()},
        "sectors": build_sectors(items, cfg, seen=seen),
        "markets": fetch_markets(cfg.get("markets") or []),
        "launch": fetch_next_launch(now),
        "deadlines": next_deadlines(cfg.get("germany_deadlines") or [], now.date()),
    }
    health = {"generated": now.isoformat(),
              "feeds": merge_health(_read(DATA / "health.json", {}).get("feeds", {}),
                                    feed_health | alert_health, now)}
    week = {"generated": now.isoformat(), "stories": week_top(history, now)}

    ok_feeds = sum(1 for v in feed_health.values() if v["ok"])
    if ok_feeds < len(sources) // 2 or len(world) < 100:
        # Something is badly wrong (outage, network block). Keep the last good page up.
        raise SystemExit(f"refusing to publish: only {ok_feeds} feeds / {len(world)} world items")
    _write(DATA / "today.json", today)
    _write(DATA / "week.json", week)
    _write(DATA / "health.json", health)
    _write(DATA / "history.json", history)
    return {"items": len(items), "headlines": len(heads), "alerts": len(alerts),
            "feeds_ok": sum(1 for s in health["feeds"].values() if s["ok"]),
            "feeds_total": len(health["feeds"])}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    summary = build()
    print(json.dumps(summary))
    sys.exit(0)
