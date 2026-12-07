# News Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A free, self-updating personal news dashboard: global headlines, regional map, personal sectors, weekly view, alert strip.

**Architecture:** An hourly GitHub Actions job runs a Python pipeline that reads RSS/JSON feeds listed in `sources.yaml`, clusters and ranks stories, and writes JSON into `site/data/`. The job commits the data (keeps the schedule alive, keeps 7-day history) and deploys `site/` to GitHub Pages. The page is static HTML/CSS/JS, installable as a PWA.

**Tech Stack:** Python 3.12, feedparser, PyYAML, requests, pytest; vanilla HTML/CSS/JS; inline SVG world map; GitHub Actions + Pages.

**Spec:** https://claude.ai/artifact/P5FkC6cWkFvedt4YkwW2oT ("News Dashboard: Design")

## Global Constraints

- Free forever: no API keys, no paid services.
- Nothing runs on the user's device beyond viewing the page.
- Hourly schedule; each run commits `site/data/`.
- A failing feed is logged and skipped, never fails the run.
- Headline = cluster covered by outlets in >= 3 continents (`HEADLINE_MIN_CONTINENTS = 3`); each outlet counts once per cluster.
- 8 regions: `north-america, latin-america, europe, mena, sub-saharan-africa, south-asia, east-asia, sea-oceania`.
- Sectors: `ai, markets, students` (filters `germany, global, pathways`), `health, science` (filters `space, physics, maths, other`), `renewables`. 5 newest items per sector filter.
- Items older than 48 h dropped from Today; This Week = 7 days, top 15.
- Times displayed in the viewer's local time.
- No AI-written summaries; summary = first 2-3 sentences of the most-cited source's description.

## Review Focus

1. A feed returns HTML/garbage or times out → skipped, recorded in `health.json`, run continues.
2. Feed item with no date → treated as fetch time, not dropped, not dated 1970.
3. Same outlet publishes 3 near-identical items → counts once toward source/continent totals.
4. Description contains HTML/entities → stripped to plain text before display (no XSS via `innerHTML`).
5. First run with no history → This Week falls back to the current data, no crash.

---

### Task 1: Sources file and item model

**Files:** Create `sources.yaml`, `pipeline/models.py`, `pipeline/sources.py`; Test `tests/test_sources.py`

**Interfaces:** Produces `Item(title, url, summary, source, region, continent, sectors: list[str], filters: list[str], published: datetime)`, `Source(name, url, kind, region, continent, sectors, filters)`, `load_sources(path) -> list[Source]`.

- [ ] Test: `load_sources` returns Source objects; every `region` is one of the 8 ids; unknown region raises `ValueError`.
- [ ] Implement; `sources.yaml` lists >= 3 outlets per region from >= 2 countries, plus sector feeds.
- [ ] Commit.

### Task 2: Fetch and clean

**Files:** `pipeline/fetch.py`; Test `tests/test_fetch.py` (uses saved fixture XML)

**Interfaces:** `parse_feed(raw: bytes, source: Source, now: datetime) -> list[Item]`; `fetch_all(sources) -> tuple[list[Item], dict[str, dict]]` (items, health by source name).

- [ ] Tests: HTML stripped from summary; missing date → `now`; items > 48 h dropped by `clean(items, now)`; duplicate URLs removed; garbage bytes → `[]`.
- [ ] Implement with feedparser; requests with 15 s timeout and a generic User-Agent; thread pool of 16.
- [ ] Commit.

### Task 3: Cluster and rank

**Files:** `pipeline/cluster.py`; Test `tests/test_cluster.py`

**Interfaces:** `cluster(items) -> list[Cluster]` where `Cluster(items, sources: set, continents: set, score)`; `headlines(clusters, n=10)`, `regional(clusters, headline_ids) -> dict[region, list[Cluster]]`.

- [ ] Tests: two titles about the same event from different outlets cluster; unrelated titles don't; same outlet thrice counts once; cluster with 3 continents is a headline, with 2 is not; regional excludes headline clusters.
- [ ] Implement: normalized title tokens minus stopwords, Jaccard >= 0.35 or >= 3 shared rare tokens joins a cluster; score = sources + 2 × continents.
- [ ] Commit.

### Task 4: Sectors, alerts, extras

**Files:** `pipeline/sectors.py`, `pipeline/alerts.py`, `pipeline/extras.py`; Tests `tests/test_sectors.py`, `tests/test_alerts.py`

**Interfaces:** `sectors(items) -> dict[sector, dict[filter, list[Item]]]`; `fetch_alerts() -> list[Alert]` (GDACS red, USGS M6.5+ past day, WHO DON past 3 days); `fetch_markets()`, `fetch_next_launch()` each return dict or `None` on failure.

- [ ] Tests: science item with "quantum" keyword lands in physics; "theorem" in maths; GDACS orange item excluded, red included.
- [ ] Implement; keyword rules live in `sources.yaml` under `filters:`.
- [ ] Commit.

### Task 5: Weekly view and build entrypoint

**Files:** `pipeline/weekly.py`, `pipeline/build.py`; Test `tests/test_weekly.py`

**Interfaces:** `update_history(path, clusters, now)`; `week_top(history, now, n=15)`; `python -m pipeline.build` writes `site/data/{today,week,health}.json`.

- [ ] Tests: hours-in-headlines accumulate across runs; entries > 7 days pruned; empty history → current headlines.
- [ ] Commit.

### Task 6: Page

**Files:** `site/index.html`, `site/style.css`, `site/app.js`, `site/map.svg`, `site/manifest.webmanifest`, `site/sw.js`, icons.

- [ ] Status bar, alert strip, Today/This Week switch (auto This Week if last visit >= 2 days, via localStorage), headlines with "how the world frames it" expand, map with region badges and panel, phone chip row, sector cards with filter buttons, footer with feed health.
- [ ] All text inserted with `textContent`, never `innerHTML`.
- [ ] Verify by running the build and screenshotting desktop and phone widths.
- [ ] Commit.

### Task 7: GitHub job

**Files:** `.github/workflows/update.yml`

- [ ] Cron `17 * * * *` + manual trigger; run tests, build, commit `site/data`, deploy Pages.
- [ ] Commit.
