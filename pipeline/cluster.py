from __future__ import annotations
import re
from dataclasses import dataclass, field

from collections import Counter

from .geo import PLACES, place_of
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
    """Everything already shown on the page: headline words and distinctive names (e.g. Eisenkot, Nvidia)."""
    def __init__(self):
        self.items: list[frozenset] = []
        self.names: set[str] = set()

    def dup(self, t: frozenset, title: str = "") -> bool:
        if any(near_duplicate(t, o) for o in self.items):
            return True
        return bool(title) and bool(_names(title) & self.names)

    def add(self, t: frozenset, title: str = "") -> None:
        self.items.append(t)
        if title:
            self.names |= _names(title)


def _names(title: str) -> set[str]:
    return {n for n in proper_nouns(title) if len(n) >= 5}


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
    def image_item(self) -> Item | None:
        """The lead if it has a photo, else the newest item from any outlet that attached one."""
        from .fetch import url_width
        imgs = [i for i in self.items if i.image]
        if not imgs:
            return None
        # Sharpest known photo wins; the lead's own photo breaks ties, then the newest.
        return max(imgs, key=lambda i: (url_width(i.image), i is self.lead, i.published))

    @property
    def image(self) -> str | None:
        return self.image_item.image if self.image_item else None

    @property
    def lead_tokens(self) -> frozenset:
        return self.toks[self.items.index(self.lead)]

    def framings(self) -> list[Item]:
        """One item per region, newest first — 'how the world frames it'."""
        seen, out = set(), []
        lead = self.lead_tokens
        for k, i in sorted(enumerate(self.items), key=lambda x: x[1].published, reverse=True):
            i = self.items[k]
            if not (self.toks[k] & lead):
                continue  # safety net: never show a headline that shares nothing with the story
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
            # Join when the headline matches the story's first headline, or two of its headlines.
            # Matching just one member lets unrelated stories chain together.
            toks = clusters[cid].toks
            if similar(t, toks[0]) or sum(1 for o in toks if similar(t, o)) >= 2:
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


_PROPER = re.compile(r"(?<![\w'’])([A-Z][a-z]{3,}(?:[A-Z][a-z]+)?)(?:['’]s)?(?![\w])")
COMMON_CAPS = set("""President Minister Prime Government Court Police Army Military Party Council Senate Congress
Parliament Ministry Supreme Federal National International United State States World Global Report Reports
Update Live Watch Video Photos Breaking Analysis Opinion Editorial January February March April June July
August September October November December Monday Tuesday Wednesday Thursday Friday Saturday Sunday
Chief Leader Former New First Last After Before Over Under With From Into About Says Said Year Week Today
The This That These Those What When Where Which While Why How Here There More Most Some Many Three Four Five
Seven Eight Nine Tens Dozens Hundreds Thousands Experts Officials People Women Children Families Pilot""".split())


# Place names are shared by many different stories (Gaza, Paris), so they never merge clusters on their own.
PLACE_WORDS = {w.strip().lower() for v in PLACES.values() for w in v.split("|") if w.strip()}


def proper_nouns(title: str) -> set[str]:
    """Capitalised names in a headline, e.g. Eisenkot, Hormuz."""
    return {_stem(m.lower()) for m in _PROPER.findall(title)
            if m not in COMMON_CAPS and m.lower() not in PLACE_WORDS}


def merge_by_rare_names(clusters: list[Cluster], min_mentions: int = 3, max_clusters: int = 3) -> list[Cluster]:
    """Second pass: join clusters that share a distinctive name (e.g. 'Eisenkot') even when the rest of
    the headline is worded differently. A name is distinctive when it appears in >= min_mentions headlines
    but in no more than max_clusters clusters, so busy names like Trump or Gaza never merge stories."""
    where: dict[str, list[int]] = {}
    for cid, c in enumerate(clusters):
        if len(c.items) < 2:
            continue  # a single headline is too weak a signal to pull into another story
        counts = Counter(w for i in c.items for w in proper_nouns(i.title))
        for w, n in counts.items():
            if n >= 2 and n * 2 >= len(c.items):  # the name is central to this cluster
                where.setdefault(w, []).extend([cid] * n)
    parent = list(range(len(clusters)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for w, cids in where.items():
        distinct = sorted(set(cids))
        if len(cids) >= min_mentions and 2 <= len(distinct) <= max_clusters:
            root = find(distinct[0])
            for other in distinct[1:]:
                r = find(other)
                if r != root:
                    parent[r] = root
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
        seen.add(h.lead_tokens, h.title)
    out: dict[str, list[Cluster]] = {r: [] for r in REGIONS}
    rest = [c for c in clusters if id(c) not in head_ids and c.place]
    rest.sort(key=lambda c: (c.score, max(i.published for i in c.items)), reverse=True)
    for c in rest:
        if len(out[c.place]) < per_region and not seen.dup(c.lead_tokens, c.title):
            seen.add(c.lead_tokens, c.title)
            out[c.place].append(c)
    return out


def region_counts(clusters: list[Cluster], heads: list[Cluster]) -> dict[str, int]:
    head_ids = {id(c) for c in heads}
    counts = {r: 0 for r in REGIONS}
    for c in clusters:
        if id(c) not in head_ids and c.place:
            counts[c.place] += 1
    return counts
