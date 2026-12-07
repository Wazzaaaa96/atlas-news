from __future__ import annotations
import re
from dataclasses import dataclass, field

from collections import Counter

from .geo import place_of
from .models import Item, REGIONS

HEADLINE_MIN_CONTINENTS = 3
STOP = set("""a an the and or but of in on at to for from by with as is are was were be been be has have had
it its this that these those after before over under into about against amid says said say new news live
update updates latest how why what who when where will would could can may might not no more than up out
his her their they he she we you our your just first last year years day days week weeks time video watch
photos report reports amid via vs after""".split())
_WORD = re.compile(r"[a-z0-9][a-z0-9'’-]*")


def _stem(w: str) -> str:
    w = w.strip("'’-")
    for suf in ("'s", "’s"):
        if w.endswith(suf):
            w = w[: -len(suf)]
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def tokens(title: str) -> frozenset[str]:
    return frozenset(_stem(w) for w in _WORD.findall(title.lower()) if w not in STOP and len(w) > 2)


def similar(a: frozenset, b: frozenset) -> bool:
    if not a or not b:
        return False
    shared = len(a & b)
    jac = shared / len(a | b)
    return (shared >= 3 and jac >= 0.2) or (shared >= 2 and jac >= 0.5)


def near_duplicate(a: frozenset, b: frozenset) -> bool:
    """Looser than `similar`: used to keep the same story from appearing twice on the page."""
    if not a or not b:
        return False
    shared = len(a & b)
    return shared >= 3 or (shared >= 2 and shared / min(len(a), len(b)) >= 0.4)


class Seen:
    """Token sets of everything already shown on the page."""
    def __init__(self):
        self.items: list[frozenset] = []

    def dup(self, t: frozenset) -> bool:
        return any(near_duplicate(t, o) for o in self.items)

    def add(self, t: frozenset) -> None:
        self.items.append(t)


@dataclass
class Cluster:
    items: list[Item] = field(default_factory=list)
    toks: list[frozenset] = field(default_factory=list)

    @property
    def sources(self) -> set[str]:
        return {i.source for i in self.items}

    @property
    def continents(self) -> set[str]:
        return {i.continent for i in self.items if i.continent}

    @property
    def regions(self) -> set[str]:
        return {i.region for i in self.items if i.region}

    @property
    def place(self) -> str | None:
        """Region the story is about; falls back to where most of its outlets are."""
        if not hasattr(self, "_place"):
            home = Counter(i.region for i in self.items if i.region).most_common(1)
            lead = self.lead
            self._place = place_of(lead.title, lead.summary, home[0][0] if home else None)
        return self._place

    @property
    def score(self) -> int:
        return len(self.sources) + 2 * len(self.continents)

    @property
    def lead(self) -> Item:
        """The item most similar to the rest: the best single headline for the story."""
        if len(self.items) <= 2:
            return max(self.items, key=lambda i: (len(i.summary) > 0, i.published))
        best = max(range(len(self.items)),
                   key=lambda k: sum(len(self.toks[k] & t) for t in self.toks))
        return self.items[best]

    @property
    def title(self) -> str:
        return self.lead.title

    @property
    def key(self) -> str:
        """Stable id across runs: the lead's most distinctive tokens."""
        return "-".join(sorted(self.lead_tokens)[:8])

    @property
    def lead_tokens(self) -> frozenset:
        return self.toks[self.items.index(self.lead)]

    def framings(self) -> list[Item]:
        """One item per region, newest first — 'how the world frames it'."""
        seen, out = set(), []
        for i in sorted(self.items, key=lambda x: x.published, reverse=True):
            if i.region and i.region not in seen:
                seen.add(i.region); out.append(i)
        return out


def cluster(items: list[Item]) -> list[Cluster]:
    clusters: list[Cluster] = []
    index: dict[str, list[int]] = {}  # token -> cluster ids, to avoid comparing everything
    for item in sorted(items, key=lambda x: x.published, reverse=True):
        t = tokens(item.title)
        cands = {cid for w in t for cid in index.get(w, ())}
        target = None
        for cid in sorted(cands):
            if any(similar(t, other) for other in clusters[cid].toks):
                target = cid
                break
        if target is None:
            target = len(clusters)
            clusters.append(Cluster())
        clusters[target].items.append(item)
        clusters[target].toks.append(t)
        for w in t:
            index.setdefault(w, [])
            if target not in index[w]:
                index[w].append(target)
    return merge_by_rare_names(clusters)


def merge_by_rare_names(clusters: list[Cluster], min_mentions: int = 4, purity: float = 0.9) -> list[Cluster]:
    """Second pass: join clusters that share a story-specific word (e.g. a person's name such as
    'Eisenkot') even when the rest of the headline is worded differently. A word is story-specific
    when it appears in >= min_mentions titles and >= 90% of them sit in the two clusters being joined."""
    where: dict[str, list[int]] = {}
    for cid, c in enumerate(clusters):
        for t in c.toks:
            for w in t:
                if len(w) >= 5 and not w.isdigit():
                    where.setdefault(w, []).append(cid)
    parent = list(range(len(clusters)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for w, cids in where.items():
        if len(cids) < min_mentions:
            continue
        counts = Counter(cids).most_common(2)
        if len(counts) == 2 and (counts[0][1] + counts[1][1]) / len(cids) >= purity and counts[1][1] >= 2:
            a, b = find(counts[0][0]), find(counts[1][0])
            if a != b:
                parent[b] = a
    merged: dict[int, Cluster] = {}
    for cid, c in enumerate(clusters):
        root = merged.setdefault(find(cid), Cluster())
        root.items.extend(c.items)
        root.toks.extend(c.toks)
    return list(merged.values())


def headlines(clusters: list[Cluster], n: int = 10) -> list[Cluster]:
    hs = [c for c in clusters if len(c.continents) >= HEADLINE_MIN_CONTINENTS]
    hs.sort(key=lambda c: (c.score, max(i.published for i in c.items)), reverse=True)
    return hs[:n]


def regional(clusters: list[Cluster], heads: list[Cluster], per_region: int = 30,
             seen: "Seen | None" = None) -> dict[str, list[Cluster]]:
    head_ids = {id(c) for c in heads}
    seen = seen or Seen()
    for h in heads:
        seen.add(h.lead_tokens)
    out: dict[str, list[Cluster]] = {r: [] for r in REGIONS}
    rest = [c for c in clusters if id(c) not in head_ids and c.place]
    rest.sort(key=lambda c: (c.score, max(i.published for i in c.items)), reverse=True)
    for c in rest:
        if len(out[c.place]) < per_region and not seen.dup(c.lead_tokens):
            seen.add(c.lead_tokens)
            out[c.place].append(c)
    return out


def region_counts(clusters: list[Cluster], heads: list[Cluster]) -> dict[str, int]:
    head_ids = {id(c) for c in heads}
    counts = {r: 0 for r in REGIONS}
    for c in clusters:
        if id(c) not in head_ids and c.place:
            counts[c.place] += 1
    return counts
