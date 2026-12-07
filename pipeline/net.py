"""One guarded HTTP GET for every outside source: size cap, total deadline, https/http only."""
from __future__ import annotations
import time
import requests

UA = "Mozilla/5.0 (compatible; personal-news-dashboard/1.0)"
MAX_BYTES = 5 * 1024 * 1024   # no feed or API answer we use is anywhere near this
DEADLINE_S = 30               # whole download, not just per read


class TooLarge(Exception):
    pass


class TooSlow(Exception):
    pass


def get(url: str, timeout: float = 15, max_bytes: int = MAX_BYTES, deadline: float = DEADLINE_S) -> requests.Response:
    if not url.startswith(("https://", "http://")):
        raise ValueError("only http(s) URLs are fetched")
    start = time.monotonic()
    r = requests.get(url, timeout=timeout, headers={"User-Agent": UA}, stream=True)
    try:
        r.raise_for_status()
        if int(r.headers.get("Content-Length") or 0) > max_bytes:
            raise TooLarge(url)
        buf = bytearray()
        for chunk in r.iter_content(64 * 1024):
            buf += chunk
            if len(buf) > max_bytes:
                raise TooLarge(url)
            if time.monotonic() - start > deadline:
                raise TooSlow(url)
        r._content = bytes(buf)  # lets callers keep using .content / .json()
        return r
    finally:
        r.close()
