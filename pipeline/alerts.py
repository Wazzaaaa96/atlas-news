"""Official warning feeds. Only serious items pass, so the strip stays empty on calm days."""
from __future__ import annotations
from datetime import datetime, timedelta, timezone

import feedparser
import requests

from .fetch import UA, _date, strip_html

GDACS = "https://www.gdacs.org/xml/rss.xml"
USGS = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson"
WHO = ("https://www.who.int/api/news/diseaseoutbreaknews"
       "?$orderby=PublicationDate%20desc&$top=10")
QUAKE_MIN_MAG = 6.5


def _alert(kind, title, url, when, source):
    return {"kind": kind, "title": title, "url": url, "time": when.isoformat(), "source": source}


def parse_gdacs(raw: bytes, now: datetime, max_age_h: int = 48) -> list[dict]:
    out = []
    for e in feedparser.parse(raw).entries:
        level = (e.get("gdacs_alertlevel") or "").strip().lower()
        when = _date(e, now)
        if level == "red" and now - when <= timedelta(hours=max_age_h):
            out.append(_alert("disaster", strip_html(e.get("title", "")), e.get("link", ""), when, "GDACS (UN)"))
    return out


def parse_usgs(data: dict, now: datetime, max_age_h: int = 24) -> list[dict]:
    out = []
    for f in data.get("features", []):
        p = f.get("properties") or {}
        mag, alert = p.get("mag") or 0, (p.get("alert") or "").lower()
        when = datetime.fromtimestamp((p.get("time") or 0) / 1000, tz=timezone.utc)
        if (mag >= QUAKE_MIN_MAG or alert in ("orange", "red")) and now - when <= timedelta(hours=max_age_h):
            out.append(_alert("earthquake", f"M{mag:.1f} earthquake: {p.get('place', 'unknown location')}",
                              p.get("url", ""), when, "USGS"))
    return out


def parse_who(data: dict, now: datetime, max_age_days: int = 3) -> list[dict]:
    out = []
    for v in data.get("value", []) if isinstance(data, dict) else []:
        try:
            when = datetime.fromisoformat(v["PublicationDate"].replace("Z", "+00:00"))
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            if now - when <= timedelta(days=max_age_days):
                url = f"https://www.who.int/emergencies/disease-outbreak-news/item/{v['UrlName']}"
                out.append(_alert("outbreak", v["Title"], url, when, "WHO"))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return out


def fetch_alerts(now: datetime) -> tuple[list[dict], dict[str, dict]]:
    alerts, health = [], {}
    jobs = [("GDACS alerts", GDACS, lambda r: parse_gdacs(r.content, now)),
            ("USGS earthquakes", USGS, lambda r: parse_usgs(r.json(), now)),
            ("WHO outbreak news", WHO, lambda r: parse_who(r.json(), now))]
    for name, url, parse in jobs:
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": UA})
            r.raise_for_status()
            found = parse(r)
            alerts.extend(found)
            health[name] = {"ok": True, "count": len(found), "error": None, "url": url}
        except Exception as e:
            health[name] = {"ok": False, "count": 0, "error": type(e).__name__, "url": url}
    alerts.sort(key=lambda a: a["time"], reverse=True)
    return alerts, health
