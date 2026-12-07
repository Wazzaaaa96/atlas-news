from __future__ import annotations
from datetime import date

from .cluster import Seen, near_duplicate, tokens
from .models import Item

PER_FILTER = 5
FILTER_ORDER = {
    "science": ["space", "physics", "maths", "other"],
    "students": ["germany", "global", "pathways"],
}


def _matches(text: str, words: list[str]) -> bool:
    return any(w in text for w in words)


def _route(item: Item, cfg: dict) -> str | None:
    """Return the filter an item belongs to, or None to drop it."""
    rules = (cfg.get("filters") or {}).get(item.sector, {})
    text = f"{item.title} {item.summary}".lower()
    filt = item.filter
    if filt:
        if item.keywords_required and filt in rules and not _matches(text, rules[filt]):
            return None
        if filt == "pathways" and not _matches(text, cfg.get("pathways_watchlist") or []):
            return None
        return filt
    if item.sector == "science":
        for name in ("space", "physics", "maths"):
            if _matches(text, rules.get(name, [])):
                return name
        return "other"
    return None


def _pick(items: list[Item], n: int = PER_FILTER, seen: Seen | None = None) -> list[dict]:
    out, toks = [], []
    for i in sorted(items, key=lambda x: x.published, reverse=True):
        t = tokens(i.title)
        if any(near_duplicate(t, o) for o in toks) or (seen and seen.dup(t, i.title)):
            continue
        toks.append(t); out.append(i.to_json())
        if len(out) == n:
            break
    return out


def build_sectors(items: list[Item], cfg: dict, seen: Seen | None = None) -> dict[str, dict[str, list[dict]]]:
    buckets: dict[str, dict[str, list[Item]]] = {}
    for i in items:
        if not i.sector:
            continue
        f = _route(i, cfg)
        if i.filter and f is None:
            continue
        b = buckets.setdefault(i.sector, {"all": []})
        b["all"].append(i)
        if f:
            b.setdefault(f, []).append(i)
    out = {}
    for sector, b in buckets.items():
        out[sector] = {"all": _pick(b["all"], seen=seen)}
        for f in FILTER_ORDER.get(sector, []):
            out[sector][f] = _pick(b.get(f, []), seen=seen)
    return out


def next_deadlines(entries: list[dict], today: date, n: int = 2) -> list[dict]:
    out = []
    for e in entries:
        m, d = map(int, e["date"].split("-"))
        when = date(today.year, m, d)
        if when < today:
            when = date(today.year + 1, m, d)
        out.append({"date": when.isoformat(), "label": e["label"], "days": (when - today).days})
    return sorted(out, key=lambda x: x["date"])[:n]
