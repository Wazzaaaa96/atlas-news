# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
One primary reader: Art, a student living in Germany with family and interests spread across continents. They open the page once or twice a day (sometimes skipping days) on a phone and a laptop to learn what happened in the world and in the fields they follow, without doom-scrolling a dozen apps.

## Product Purpose
A single, self-updating world news page. Success: in two minutes the reader knows the day's biggest global stories, can drill into any region of the world, and has checked the sectors they care about, with nothing repeated and nothing missing for days.

## Positioning
Stories are merged across ~80 outlets from every continent; each story shows how many outlets and continents carry it and how different regions framed it. Regional news is literally about that region, never a repeat of the global headlines.

## Operating Context
Static site on GitHub Pages, rebuilt hourly by GitHub Actions. Installable as a PWA. Read on phone (primary on the go) and desktop. Free, no accounts, no tracking.

## Capabilities and Constraints
- Views: Today and This week (7-day stories ranked by coverage).
- Alert strip: GDACS red alerts, USGS M6.5+ quakes, WHO outbreak news; hidden when none.
- Top headlines (10, spanning at least 3 continents) with per-story outlet count, continent reach and regional framings.
- Clickable world map of 8 regions (North America, Latin America, Europe, Middle East & North Africa, Sub-Saharan Africa, South Asia, East Asia, Southeast Asia & Oceania); uncapped regional lists, paged.
- Sectors: Students & Immigration (Germany / Global / Pathways), AI, Markets (quotes strip), Science (Space / Physics / Maths / Other, next launch), Health, Renewables. Germany semester deadlines.
- Data: today.json, week.json, health.json produced by the Python pipeline. Feed text is inserted as text only.
- Feeds can carry thumbnails (media:content) but none are used yet.
- Footer shows source health.

## Brand Commitments
Name "Atlas". Logo: a globe. No AI-looking UI tells (glows, gradient text, emoji labels). The user asked for an aesthetic result that stays reliable and consistent.

## Evidence on Hand
Live data in site/data/*.json. No photography beyond what feeds provide.

## Product Principles
- No duplicates anywhere on the page.
- Global first, then the world by region, then personal sectors.
- Show where a story comes from, not just what it says.
- Fast and light on the device; works offline from cache.

## Accessibility & Inclusion
Readable on small phones, 44px touch targets, WCAG AA contrast.
