"""Small live widgets: market figures and the next rocket launch. Each returns None on failure."""
from __future__ import annotations
from datetime import datetime

import requests

from .fetch import UA

YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5d&interval=1d"
LAUNCHES = "https://ll.thespacedevs.com/2.2.0/launch/upcoming/?limit=5&mode=list"


def fetch_markets(symbols: list[dict]) -> list[dict] | None:
    out = []
    for s in symbols:
        try:
            r = requests.get(YAHOO.format(sym=requests.utils.quote(s["symbol"])), timeout=15,
                             headers={"User-Agent": UA})
            r.raise_for_status()
            res = r.json()["chart"]["result"][0]
            meta = res["meta"]
            closes = [c for c in res["indicators"]["quote"][0].get("close", []) if c is not None]
            price = meta["regularMarketPrice"]
            # chartPreviousClose is the close before the 5-day window, not yesterday's: use the daily closes.
            prev = closes[-2] if len(closes) >= 2 else meta.get("previousClose")
            change = (price - prev) / prev * 100 if prev else None
            out.append({"label": s["label"], "price": price,
                        "change": round(change, 2) if change is not None else None})
        except Exception:
            continue
    return out or None


def parse_next_launch(data: dict, now: datetime) -> dict | None:
    for l in data.get("results", []):
        try:
            net = datetime.fromisoformat(l["net"].replace("Z", "+00:00"))
        except (KeyError, ValueError, AttributeError):
            continue
        if net > now:
            return {"name": l.get("name", "Launch"), "time": net.isoformat(),
                    "provider": l.get("lsp_name"), "location": l.get("location"),
                    "status": (l.get("status") or {}).get("abbrev") if isinstance(l.get("status"), dict) else l.get("status")}
    return None


def fetch_next_launch(now: datetime) -> dict | None:
    try:
        r = requests.get(LAUNCHES, timeout=15, headers={"User-Agent": UA})
        r.raise_for_status()
        return parse_next_launch(r.json(), now)
    except Exception:
        return None
