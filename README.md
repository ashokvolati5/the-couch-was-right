# The Couch Was Right

Every fan yells "GO FOR IT" at the TV. This project grades every fourth-down decision of the 2026 NFL season to find out when the couch was right, and how many wins coaches gave away on decisions no box score records.

## How it works

1. **Data.** At build time, `pipeline/analysis.py` downloads nflverse play-by-play for 2022–2026.
2. **Model.** A gradient-boosted win-probability model is trained to reproduce nflverse's pre-snap `vegas_wp`, so we can evaluate hypothetical game states. Separate models estimate 4th-down conversion rates, field-goal make rates by distance, and punt outcomes.
3. **Grading.** For every 2026 fourth down (excluding the final two minutes of games, end-of-half and blowouts), we compute the win probability of going for it, punting, and kicking. The cost of a decision is the gap between the best option and the coach's choice. Summed, that's "wins left on the table."
4. **Site.** A static page in `public/` reads `public/data/story.json`: a play-along game, team report cards, standings, a field map and the multi-season trend.

## Run locally

```bash
pip install -r requirements.txt
python3 pipeline/analysis.py          # writes public/data/story.json
python3 -m http.server -d public 8000
```

## Deploy

Vercel runs `scripts/build.sh` on every deploy, so redeploying refreshes the data with the latest games.

Data: [nflverse](https://github.com/nflverse) (CC-BY 4.0). Not affiliated with the NFL or any team.

## Automatic weekly refresh

`.github/workflows/refresh-data.yml` pushes a timestamp commit every Tuesday and Friday during the season (after Monday and Thursday night games). Each push triggers a Vercel build, which downloads the latest nflverse data and re-grades every decision. If a build fails (for example, nflverse is briefly unavailable), Vercel keeps the previous version live. You can also run the workflow manually from the Actions tab. The season year switches automatically each September.
