from __future__ import annotations
import calendar, html, logging, re, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import feedparser
import requests

from .models import Item, Source

log = logging.getLogger(__name__)
UA = "Mozilla/5.0 (compatible; personal-news-dashboard/1.0)"
_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")
# Wire datelines like "BANJUL, Dec 6 (Reuters) - " or "Dec 6 - " at the start of a summary.
_DATELINE = re.compile(r"^(?:[A-Z][A-Z .'-]{2,40},\s*)?(?:[A-Z][a-z]{2,8}\.? \d{1,2},?\s*)?(?:\([^)]{2,30}\)\s*)?[-–—]{1,2}\s+")
# Things in news feeds that are not news: show listings, photo galleries, opinion, price-target notes.
_JUNK = re.compile(r"^(\d{1,2}/\d{1,2}:|photos? of the|here's the latest|watch:|live:|listen:|podcast|opinion:|"
                   r"quiz:|crossword)|price target|stock target|upgrades .* to (buy|outperform)|downgrades ", re.I)
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'“])")


def strip_html(s: str) -> str:
    s = _TAG.sub(" ", s or "")
    s = html.unescape(s)
    s = _TAG.sub(" ", s)  # tags that were entity-encoded
    s = s.replace('\\"', '"')  # some feeds double-escape quotes
    return _WS.sub(" ", s).strip()


def first_sentences(text: str, n: int = 3, max_chars: int = 400) -> str:
    parts = _SENT.split(text)
    out = " ".join(parts[:n]).strip()
    if len(out) > max_chars:
        out = out[:max_chars].rsplit(" ", 1)[0] + "…"
    return out


def _date(entry, now: datetime) -> datetime:
    for key in ("published_parsed", "updated_parsed"):
        t = entry.get(key)
        if t:
            try:
                d = datetime.fromtimestamp(calendar.timegm(t), tz=timezone.utc)
                return min(d, now)  # feeds sometimes publish future dates
            except (OverflowError, ValueError):
                pass
    return now


def parse_feed(raw: bytes, source: Source, now: datetime) -> list[Item]:
    try:
        parsed = feedparser.parse(raw)
    except Exception:
        return []
    items = []
    for e in parsed.entries:
        title = strip_html(e.get("title", ""))
        url = e.get("link", "")
        if not title or not url.startswith(("http://", "https://")) or _JUNK.search(title):
            continue
        raw_summary = strip_html(e.get("summary", "") or e.get("description", ""))
        if raw_summary.lower().startswith(title.lower()):  # some feeds repeat the headline first
            raw_summary = raw_summary[len(title):].lstrip(" -–—:.|")
        summary = first_sentences(_DATELINE.sub("", raw_summary))
        items.append(Item(title=title, url=url, summary=summary, source=source.name,
                          published=_date(e, now), region=source.region, continent=source.continent,
                          sector=source.sector, filter=source.filter,
                          keywords_required=source.keywords_required))
    return items


def clean(items: list[Item], now: datetime, max_age_hours: int = 48) -> list[Item]:
    cutoff = now - timedelta(hours=max_age_hours)
    seen: set[str] = set()
    out = []
    for i in sorted(items, key=lambda x: x.published, reverse=True):
        key = i.url.split("?")[0].rstrip("/")
        tkey = (i.source, i.title.lower())
        if i.published < cutoff or key in seen or str(tkey) in seen:
            continue
        seen.add(key); seen.add(str(tkey))
        out.append(i)
    return out


def fetch_one(source: Source, now: datetime) -> tuple[list[Item], dict]:
    start = time.time()
    try:
        r = requests.get(source.url, timeout=15, headers={"User-Agent": UA})
        r.raise_for_status()
        items = parse_feed(r.content, source, now)
        status = {"ok": bool(items), "count": len(items),
                  "error": None if items else "no items parsed"}
    except Exception as e:  # any failure is recorded, never raised
        items, status = [], {"ok": False, "count": 0, "error": type(e).__name__}
    status["ms"] = int((time.time() - start) * 1000)
    return items, status


def fetch_all(sources: list[Source], now: datetime) -> tuple[list[Item], dict[str, dict]]:
    items: list[Item] = []
    health: dict[str, dict] = {}
    with ThreadPoolExecutor(16) as ex:
        for src, (its, st) in zip(sources, ex.map(lambda s: fetch_one(s, now), sources)):
            items.extend(its)
            health[src.name] = st | {"url": src.url}
    return items, health
