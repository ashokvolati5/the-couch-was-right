# Architecture

The whole system is deliberately small: one Python script that produces one JSON file, and one static page that reads it. There is no server, database or API at runtime.

## Data flow

```
                     ┌──────────────────────────────────────────────┐
  GitHub Action      │  Vercel build (scripts/build.sh)             │
  (Tue + Fri)  ──push──▶  1. pip install -r requirements.txt        │
                     │  2. python3 pipeline/analysis.py              │
  You: git push ─────▶     ├─ download nflverse play-by-play (5 yrs)│
                     │     ├─ download nflverse schedule (games.csv) │
                     │     ├─ train models, grade every 4th down     │
                     │     └─ write public/data/story.json           │
                     │  3. publish public/ as a static site          │
                     └──────────────────────────────────────────────┘
                                         │
                                         ▼
                     Browser: index.html + style.css + app.js
                              fetch('/data/story.json') → render everything
```

## Components

### Pipeline (`pipeline/analysis.py`)

A single script, run top to bottom. In order:

1. **Season detection.** The current NFL season is the calendar year from September onward, otherwise the previous year. It loads that season plus the four before it.
2. **Download.** nflverse play-by-play parquet files from `github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{year}.parquet`. Only the ~37 columns the pipeline needs are read, which keeps memory low on the build machine. If the current season's file doesn't exist yet (early September), it is skipped and the previous season is graded.
3. **Models.** A win-probability model, a fourth-down conversion model, a field-goal model, and empirical punt and kickoff outcomes. See [methodology.md](methodology.md).
4. **Grading.** Every graded fourth down gets three win probabilities (go, punt, field goal), a best option, and a cost.
5. **Story outputs.** League totals, 32 team report cards, the quiz pool, the latest week's calls, the field map, the multi-season trend, and each team's next game.
6. **Write** `public/data/story.json` (about 370 KB, gzip-compressed in transit by Vercel).

Runtime: about 45–50 seconds on Vercel's standard build machine.

### Build script (`scripts/build.sh`)

Installs the Python dependencies (with fallbacks for environments where pip needs `--break-system-packages` or `--user`), runs the pipeline, and fails the build if `story.json` is empty. A failed build never replaces the live site.

### Static site (`public/`)

Plain HTML, CSS and JavaScript with no framework and no front-end build step. `app.js` fetches `story.json` once and renders every section from it. Fonts load from Google Fonts. Everything else is self-hosted. See [frontend.md](frontend.md).

### Hosting (Vercel)

- Project: `the-couch-was-right` (team `ashok-volati`), linked to GitHub repo `ashokvolati5/the-couch-was-right`, production branch `main`.
- `vercel.json` sets `framework: null`, the build command, and `outputDirectory: public`, and gives `/data/*` a short cache (5 minutes in browsers, 1 hour at the edge).
- Production URL: https://the-couch-was-right.vercel.app

### Scheduled refresh (`.github/workflows/refresh-data.yml`)

Runs Tuesdays and Fridays at 11:17 UTC (after Monday and Thursday night games), only in September through February. It commits a timestamp to `.refresh-stamp` and pushes; Vercel sees the push and rebuilds, which pulls fresh data. It can also be run manually from the repo's Actions tab.

### QA (`qa/e2e.py`)

A Playwright suite that serves a copy of the site locally and drives it in Chromium. It checks data integrity and every interactive feature at four screen widths and with reduced motion. See [operations.md](operations.md#qa).

## Why this shape

- **Build-time data, static runtime.** The data only changes a few times a week, so computing it at build time means the site is instant, free to host, and has nothing to break at runtime.
- **Fail safe.** If nflverse is down or the pipeline errors, the build fails and Vercel keeps serving the last good version.
- **No secrets.** The pipeline reads public data; the refresh job uses GitHub's built-in token. There are no API keys to rotate.
