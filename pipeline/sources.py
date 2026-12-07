from __future__ import annotations
import yaml
from .models import Source, REGIONS


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_sources(path: str) -> list[Source]:
    cfg = load_config(path)
    out: list[Source] = []
    for region, feeds in (cfg.get("regions") or {}).items():
        if region not in REGIONS:
            raise ValueError(f"unknown region: {region}")
        for f in feeds:
            out.append(Source(name=f["name"], url=f["url"], region=region))
    for sector, feeds in (cfg.get("sectors") or {}).items():
        for f in feeds:
            out.append(Source(name=f["name"], url=f["url"], sector=sector,
                              filter=f.get("filter"), keywords_required=bool(f.get("keywords_required"))))
    return out
