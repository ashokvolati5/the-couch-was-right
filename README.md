<p align="center"><img src="public/logo.png" alt="The Couch Was Right" width="520"></p>

# The Couch Was Right

**Live:** https://the-couch-was-right.vercel.app

Every fan yells "GO FOR IT!" at the TV. This site grades every fourth-down decision of the current NFL season to find out when the couch was right, and how many wins coaches gave away on decisions no box score records.

Box scores and stats like EPA measure plays that happened. Nothing measures the play a coach chose not to run. A punt has no stat line and nobody gets blamed, but it can quietly cost a win. This project puts a number on that.

## What's on the site

| Section | What it does |
|---|---|
| **The game** (hero) | A real fourth down from this season, drawn on a broadcast-style field with the live score in a scorebug. You yell your call (go, punt or kick); then see what the coach did and what each choice was worth. Five rounds, then a score you can share. Pick your team and every round is your team's own fourth down. |
| **A punt never shows up in the box score** | League-wide wins left on the table, with the share that came from kicking when the math said go. |
| **Week N on the couch** | The costliest calls and the gutsiest call from the latest week of games. Refreshes automatically. |
| **Pick your team** | A report card for each of the 32 teams: grade, wins left on the table, record vs. the record good calls are worth, a game-by-game strip, one-score games given away, the worst and boldest calls, and the next game from the schedule. Shareable via `#team=XXX` links. |
| **The Couch Standings** | Wins left on the table for all 32 teams, with a league-average marker. |
| **The fear map** | Every field position and distance: what the math says vs. what coaches actually did this season. |
| **The flinch** | How often teams went for it in clear go-for-it spots, 2022 to today. |
| **How we graded it** | Plain-language methodology and the model's validation numbers. |

## How it works, in one paragraph

On every deploy, Vercel runs a Python pipeline that downloads the last five seasons of [nflverse](https://github.com/nflverse) play-by-play, trains a win-probability model, and estimates each fourth down's chance to win if the team goes for it, punts, or kicks. The gap between the best option and the coach's choice is the cost of that decision; summing those costs gives "wins left on the table." The results are written to one JSON file that a static page reads. A GitHub Action triggers a rebuild twice a week during the season, so the site updates itself with no manual steps.

## Repository layout

```
pipeline/analysis.py      Data download, models, grading, writes public/data/story.json
scripts/build.sh          Vercel build step: installs Python deps, runs the pipeline
public/                   The static site (no framework, no build step for the front end)
  index.html              Page structure and copy
  style.css               Design tokens, layout, motion
  app.js                  All interactivity and rendering from story.json
  logo.svg, logo-mark.svg, logo.png, og.png   Brand assets and the link-preview image
brand/                    Logo build scripts and brand font subsets (text outlined from the real fonts)
qa/e2e.py                 End-to-end QA suite (104 checks, Playwright + Chromium)
.github/workflows/        Scheduled data refresh
vercel.json               Build and output settings for Vercel
requirements.txt          Python dependencies for the pipeline
docs/                     Detailed documentation (start here for anything deeper)
```

## Documentation

| Doc | Read it for |
|---|---|
| [docs/architecture.md](docs/architecture.md) | How the pieces fit: data flow, build, hosting, refresh |
| [docs/methodology.md](docs/methodology.md) | The models and grading rules in detail, validation, limitations |
| [docs/data-schema.md](docs/data-schema.md) | Every field in `story.json` |
| [docs/frontend.md](docs/frontend.md) | Page sections, design system, motion, accessibility, how to change things |
| [docs/operations.md](docs/operations.md) | Deploying, the weekly refresh, QA, season rollover, troubleshooting |
| [CHANGELOG.md](CHANGELOG.md) | What changed and when |

## Run it locally

Requires Python 3.10+ and internet access (the pipeline downloads about 110 MB of play-by-play).

```bash
pip install -r requirements.txt
python3 pipeline/analysis.py            # about 1 minute; writes public/data/story.json
python3 -m http.server -d public 8000   # open http://localhost:8000
```

Run the QA suite (needs Playwright and Chrome):

```bash
pip install playwright
python3 qa/e2e.py public
```

## Deploy

Pushing to `main` deploys to production on Vercel (project `the-couch-was-right`, team `ashok-volati`). The build runs the pipeline, so every deploy pulls the latest games. See [docs/operations.md](docs/operations.md).

## Credits and license notes

- Play-by-play and schedule data: [nflverse](https://github.com/nflverse), licensed CC-BY 4.0. Credit is shown on the site.
- Team colors are used for recognition. No team logos or NFL marks are used, by design: they are licensed trademarks.
- Not affiliated with the NFL or any team.
