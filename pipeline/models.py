from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime

REGIONS = {
    "north-america": "Americas", "latin-america": "Americas", "europe": "Europe",
    "mena": "Middle East & Africa", "sub-saharan-africa": "Africa",
    "south-asia": "Asia", "east-asia": "Asia", "sea-oceania": "Oceania & SE Asia",
}
# Continents used to decide if a story is "global". MENA counts as its own bloc so the
# Middle East can't satisfy the rule alone; the Americas count as one continent each side.
CONTINENT = {
    "north-america": "north-america", "latin-america": "south-america", "europe": "europe",
    "mena": "mena", "sub-saharan-africa": "africa", "south-asia": "asia",
    "east-asia": "asia", "sea-oceania": "oceania",
}


@dataclass
class Source:
    name: str
    url: str
    region: str | None = None      # set for world/regional feeds
    sector: str | None = None      # set for sector feeds
    filter: str | None = None      # fixed filter for a sector feed (e.g. "germany")
    keywords_required: bool = False

    @property
    def continent(self) -> str | None:
        return CONTINENT.get(self.region) if self.region else None


@dataclass
class Item:
    title: str
    url: str
    summary: str
    source: str
    published: datetime
    region: str | None = None
    continent: str | None = None
    sector: str | None = None
    filter: str | None = None
    keywords_required: bool = False
    image: str | None = None

    def to_json(self) -> dict:
        d = asdict(self)
        d["published"] = self.published.isoformat()
        d.pop("keywords_required")
        return d
