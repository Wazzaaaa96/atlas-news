from datetime import datetime, timezone, timedelta
from pipeline.build import merge_health

NOW = datetime(2026, 12, 7, 9, tzinfo=timezone.utc)


def test_health_warns_only_after_a_day_down():
    prev = {"A": {"last_ok": (NOW - timedelta(hours=3)).isoformat()},
            "B": {"last_ok": (NOW - timedelta(days=2)).isoformat()}}
    cur = {n: {"ok": False, "count": 0, "error": "Timeout"} for n in ("A", "B", "C")}
    out = merge_health(prev, cur, NOW)
    assert out["A"]["warn"] is False and out["B"]["warn"] is True and out["C"]["warn"] is True
