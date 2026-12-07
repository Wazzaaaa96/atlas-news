# Atlas · personal world news dashboard

**Live site: https://wazzaaaa96.github.io/atlas-news/**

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

## How it updates itself
1. Every hour (at :17 past), GitHub starts the job in `.github/workflows/update.yml` on its own servers.
2. The job reads every feed in `sources.yaml`, groups and ranks the stories, and writes the results to `site/data/`.
3. It saves those files back into this repository (that's the `data: update …` commits). This keeps the
   hourly schedule active, since GitHub pauses schedules on repositories with no activity for 60 days.
4. It publishes the `site/` folder to GitHub Pages. Opening the page loads the newest files.

Nothing runs on your devices, and it costs nothing: public repositories get GitHub Actions and Pages for free.
A run can be started by hand from the **Actions** tab → *Update news* → *Run workflow*.
If a feed breaks, the run carries on without it and the page footer shows it in red.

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
