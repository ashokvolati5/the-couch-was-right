# Operations

Everything needed to deploy, keep the data fresh, test, and fix things.

## Where things live

| What | Where |
|---|---|
| Live site | https://the-couch-was-right.vercel.app |
| Code | https://github.com/ashokvolati5/the-couch-was-right (branch `main`) |
| Hosting | Vercel project `the-couch-was-right`, team `ashok-volati`: https://vercel.com/ashok-volati/the-couch-was-right |
| Data source | nflverse play-by-play releases and `nfldata/data/games.csv` (both public, no keys) |

## Deploying

Push to `main`. Vercel builds and deploys to production automatically, usually in about 1.5 minutes. Every build runs the full pipeline, so every deploy also refreshes the data.

Build settings come from `vercel.json`: no framework, build command `bash scripts/build.sh`, output directory `public`.

If a build fails, the previous deployment stays live. To roll back a bad deploy, use the Vercel dashboard (Deployments → choose an earlier one → Promote to Production), or revert the commit and push.

## Weekly data refresh (automatic)

`.github/workflows/refresh-data.yml` runs:

- **Tuesdays 11:17 UTC** (early Tuesday morning US time), after Monday Night Football
- **Fridays 11:17 UTC**, after Thursday Night Football
- Only September through February

Each run writes the current time to `.refresh-stamp`, commits as `github-actions[bot]`, and pushes. The push triggers a Vercel build, which downloads the latest nflverse data. nflverse updates play-by-play nightly during the season, so Tuesday's run includes the whole weekend.

**Run it now:** GitHub → the repo's **Actions** tab → **Refresh NFL data** → **Run workflow**.

**Note:** GitHub disables scheduled workflows in repositories with no activity for 60 days. The refresh commits count as activity during the season. If it gets disabled over the summer, re-enable it from the Actions tab before September.

## Season rollover

Nothing to do. From September 1 the pipeline treats the new calendar year as the current season and loads it plus the previous four. If the new season's play-by-play file doesn't exist yet, the pipeline skips it and keeps grading the previous season until it appears. Season labels on the site come from the data.

## QA

`qa/e2e.py` serves a folder locally and drives it with Chromium through Playwright. It runs 104 checks:

- **Data integrity:** 32 teams; team totals sum to the league total; every quiz decision's best option, cost and score are consistent; records match game lists; probabilities are within 0–1
- **The game:** 5 full rounds (scorebug, scores, choices, reveal, meters, tags), final score, play again, sharing
- **Every section:** counter, trophies, this week's cards, all 32 report cards, next-game line, report sharing, standings collapse and expand, the fear map's toggle, hover and arrow keys, the trend, methodology
- **Your team:** rounds switch, the URL updates, it's remembered on return, it's highlighted in standings, and `#team=` links work for both fresh visits and open tabs
- **Drive tracker:** visibility, markers, the end zone at the bottom, jumping to a section
- **Keyboard, four screen widths** (no sideways scrolling), **reduced motion**, and **no JavaScript errors or junk text** ("undefined", "NaN")

Run it against a local build:

```bash
pip install playwright        # Chrome must be installed; the script uses /usr/bin/google-chrome
python3 pipeline/analysis.py  # writes public/data/story.json
python3 qa/e2e.py public
```

To test exactly what production serves, download the live `/data/story.json` into a copy of `public/data/` and point the script at that folder. Screenshots at each width are saved to `/tmp/qa_<width>.png`.

## Troubleshooting

| Symptom | Likely cause | What to do |
|---|---|---|
| Site shows "The season data didn't load" | `story.json` missing or broken in the deployment | Check the latest deployment's build log in Vercel; redeploy |
| Build fails at "downloading …parquet" | nflverse release temporarily unavailable or renamed | Wait and redeploy; the live site is unaffected. If the URL changed, update `load()` in `pipeline/analysis.py` |
| Build log says `schedule unavailable` | The schedule CSV couldn't be fetched | Non-fatal: report cards just hide "Next up". Check the URL in `next_games()` |
| Data didn't update on Tuesday | Workflow disabled, or nflverse hadn't published yet | Check the Actions tab; run the workflow manually |
| Build fails during `pip install` | Package or Python version change on Vercel's build image | Pin versions in `requirements.txt` or adjust `scripts/build.sh` |
| Numbers look off after a rules change (e.g., kickoff rules) | Model inputs drawn from older seasons | Kickoff start position already comes from the current season. Revisit punt and conversion training windows in `pipeline/analysis.py` |

## Useful build-log lines

The pipeline prints its own sanity checks, visible in the Vercel build log:

- `WP validation on 2026 (held out): {...}`: model quality vs. nflverse
- `mean |our wp - nflverse vegas_wp| on graded 4th downs: 0.017`: should stay around 0.02 or below
- Neutral-state checks like `4th&1 at yl50: go 0.514 fg 0.458 punt 0.478`: going for it on 4th & 1 at midfield should beat punting
- `couch {...}`, `trend [...]`: the headline numbers
- `next games for 32 teams`: the schedule loaded
- `story.json: N bytes`: written successfully

## Costs

Free tiers cover everything: Vercel Hobby hosting and builds, GitHub Actions minutes for two short runs a week, and public nflverse data.
