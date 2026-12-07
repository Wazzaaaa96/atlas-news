"""Rolling 7-day memory of big stories, so the This Week view survives missed days."""
from __future__ import annotations
from datetime import datetime, timedelta

from .cluster import Cluster, near_duplicate, similar

MIN_SCORE_TO_REMEMBER = 5
WEEK = timedelta(days=7)


def update_history(history: dict, clusters: list[Cluster], heads: list[Cluster], now: datetime) -> dict:
    head_ids = {id(c) for c in heads}
    for c in clusters:
        if c.score < MIN_SCORE_TO_REMEMBER and id(c) not in head_ids:
            continue
        toks = c.lead_tokens
        key = next((k for k, e in history.items() if similar(toks, frozenset(e["tokens"]))), None)
        lead = c.lead
        if key is None:
            key = c.key or lead.url
            history[key] = {"tokens": sorted(toks), "title": lead.title, "url": lead.url,
                            "summary": lead.summary, "source": lead.source,
                            "sources": [], "continents": [], "first_seen": now.isoformat(),
                            "headline_hours": 0, "framings": []}
        e = history[key]
        e["sources"] = sorted(set(e["sources"]) | c.sources)
        e["continents"] = sorted(set(e["continents"]) | c.continents)
        e["last_seen"] = now.isoformat()
        if len(c.sources) >= len(e.get("_lead_sources", [])):  # keep the best-covered version's text
            e.update(title=lead.title, url=lead.url, summary=lead.summary or e["summary"], source=lead.source)
            e["_lead_sources"] = sorted(c.sources)
        if id(c) in head_ids:
            e["headline_hours"] += 1
        known = {f["source"] for f in e["framings"]}
        for f in c.framings():
            if f.source not in known and len(e["framings"]) < 8:
                e["framings"].append({"source": f.source, "region": f.region, "title": f.title, "url": f.url})
    cutoff = now - WEEK
    return {k: e for k, e in history.items() if datetime.fromisoformat(e["last_seen"]) >= cutoff}


def week_score(e: dict) -> int:
    return len(e["sources"]) + 2 * len(e["continents"]) + e["headline_hours"]


def week_top(history: dict, now: datetime, n: int = 15) -> list[dict]:
    ranked, toks = [], []
    for e in sorted(history.values(), key=week_score, reverse=True):
        t = frozenset(e["tokens"])
        if any(near_duplicate(t, o) for o in toks):
            continue  # same story tracked twice: keep the higher-ranked one
        toks.append(t); ranked.append(e)
        if len(ranked) == n:
            break
    return [{"title": e["title"], "url": e["url"], "summary": e["summary"], "source": e["source"],
             "sources_count": len(e["sources"]), "continents": e["continents"],
             "headline_hours": e["headline_hours"], "first_seen": e["first_seen"],
             "framings": e["framings"], "score": week_score(e)} for e in ranked]
