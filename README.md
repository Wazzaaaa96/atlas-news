# Atlas · personal world news dashboard

Free, self-updating news dashboard. Every hour a GitHub Action reads ~60 RSS feeds from every
region plus official alert feeds, groups stories, ranks them, and publishes a static page to GitHub Pages.
Nothing runs on your own device.

![screenshot](docs/screenshot.png)

## Sections
- **Alert strip**: red-level UN disaster alerts (GDACS), M6.5+ quakes (USGS), WHO outbreak notices. Hidden on calm days.
- **Today / This Week**: This Week ranks the past 7 days by coverage; opens automatically if you've been away 2+ days.
- **Top headlines**: stories covered by outlets on 3+ continents, with "how the world frames it".
- **Around the world**: 8 regions; map on desktop, swipeable buttons on phone.
- **Your sectors**: AI, Markets (live figures), Students & Immigration (Germany · Global · Pathways),
  Health, Science (Space · Physics · Maths · Other, launch countdown), Renewable energy.
- **Footer**: every source and whether it's working.

## Change sources
Edit `sources.yaml` on GitHub (pencil icon) and commit. The next hourly run uses it.
Keyword filters, the Pathways country watchlist, German deadlines and market symbols live there too.

## Install on your phone
Open the site, then Share → *Add to Home Screen* (iPhone) or ⋮ → *Install app* (Android).

## Run locally (optional)
```
pip install -r requirements.txt
python -m pytest -q
python -m pipeline.build && python -m http.server -d site
```
