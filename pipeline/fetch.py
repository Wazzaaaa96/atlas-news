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


_IMG_SRC = re.compile(r'<img[^>]+src=["\'](https://[^"\']+)', re.I)
_IMG_EXT = re.compile(r"\.(jpe?g|png|webp)(\?|$)", re.I)


def _image(e) -> str | None:
    """Best-effort photo URL from common RSS/Atom image fields. Only https, never tracking pixels."""
    cands = []
    for m in (e.get("media_content") or []):
        if m.get("medium") in (None, "image") or str(m.get("type", "")).startswith("image"):
            cands.append((int(m.get("width") or 0), m.get("url")))
    for m in (e.get("media_thumbnail") or []):
        cands.append((int(m.get("width") or 0), m.get("url")))
    for l in (e.get("links") or []) + (e.get("enclosures") or []):
        if str(l.get("type", "")).startswith("image") or (l.get("rel") == "enclosure" and _IMG_EXT.search(l.get("href", ""))):
            cands.append((0, l.get("href")))
    html = e.get("summary", "") or ""
    for c in (e.get("content") or []):
        html += c.get("value", "")
    m = _IMG_SRC.search(html)
    if m:
        cands.append((0, m.group(1)))
    ok = []
    for w, url in cands:
        if url and url.startswith("https://") and not re.search(r"pixel|1x1|spacer|feedburner|doubleclick", url, re.I):
            url = sharpen(url)
            ok.append((max(w, url_width(url)), url))
    if not ok:
        return None
    w, url = max(ok, key=lambda c: c[0])
    return url if w == 0 or w >= MIN_PHOTO_WIDTH else None


MIN_PHOTO_WIDTH = 700  # anything narrower looks blurry at lead-story size

_WIDTH_HINTS = [re.compile(p) for p in (
    r"[/:_,=]w[:_=]?(\d{3,4})\b",        # w:1024, w_830, w=900
    r"[?&]width=(\d{3,4})\b",            # ?width=862
    r"/(\d{3,4})x\d{0,4}/",              # /800x0/, /414x217/
    r"/standard/(\d{3,4})/",              # BBC /standard/240/
    r"[-_](\d{3,4})x\d{3,4}\.",          # name-1200x800.jpg
)]


def url_width(url: str) -> int:
    """Width hinted in the image URL by common news CDNs, 0 if unknown."""
    for p in _WIDTH_HINTS:
        m = p.search(url)
        if m:
            return int(m.group(1))
    return 0


def sharpen(url: str) -> str:
    """Ask CDNs that size images by URL for a larger rendition."""
    url = re.sub(r"(ichef\.bbci\.co\.uk/(?:ace|news)/standard/)\d{2,4}/", r"\g<1>976/", url)
    url = re.sub(r"(i\.guim\.co\.uk/.*?[?&]width=)\d+", r"\g<1>1200", url) if "s=" not in url else url
    url = re.sub(r"(wp-content/uploads/.+?)-\d{2,4}x\d{2,4}(\.(?:jpe?g|png|webp))", r"\1\2", url)
    return url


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
                          keywords_required=source.keywords_required, image=_image(e)))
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
