# Changelog

All dates are 2026 (US Arizona time). Each entry matches a commit on `main`.

## Nov 30 (evening)
- One type system across the product: four roles (scoreboard, headline, label, body), shared size and weight tokens; Bungee reserved for scoreboard elements.
- Logo, favicon and link-preview image rebuilt with text outlined from the real brand fonts (`brand/`), so they match the site everywhere.
- Custom on-brand team picker replaces the native dropdown, with full keyboard support.
- Centered layout: all sections share one centered content column.
- Fixed the hidden share-confirmation pop-up peeking above the bottom of the screen on iPhone; QA now checks it at every screen width.
- Full documentation: README plus `docs/` (architecture, methodology, data schema, front end, operations).

## Nov 30: Launch day

### Data and model
- Pipeline that downloads five seasons of nflverse play-by-play and grades every fourth down (go, punt, field goal) by win probability.
- Fixed an early bug where "opponent has 0 timeouts" in the first half inflated win probability; timeouts now only count late in the second half.
- Replaced an outcome-trained win-probability model with one trained to reproduce nflverse's pre-snap `vegas_wp`, which removed implausibly large single-play costs. Agreement with nflverse: 1.5 points on average.
- Final two minutes of each game excluded from grading.
- Added each team's score at the snap, the latest week's notable calls, per-team quiz pools, and each team's next game from the nflverse schedule.
- Season year is detected automatically each September.

### Site
- "The Couch Was Right" story site: the yell-your-call game, box-score chapter, team report cards, standings, fear map, the flinch trend, and methodology.
- Logo (couch with a foam finger) and favicon; link-preview image.
- Team colors throughout (no logos, by design); coaches called by first name.
- Broadcast-style transitions: replay wipes, slanted section edges with a first-down line, stamped headlines, data reveals, and a drive tracker with first-down and touchdown pops.
- Scorebug shows both teams' real scores at the snap.
- Your team: saved, shareable `#team=` links, team-specific game rounds, highlighted in standings.
- Share buttons for game scores and report cards.
- "Week N on the couch" section.
- Standings collapse to the top and bottom 5 with a league-average marker.
- Fear map: clearer diverging colors, arrow-key navigation, sideways scrolling on phones.
- Phone fixes: compact scorebug, zoomed field graphic.
- Accessibility: contrast fixes, reduced-motion support, keyboard use, screen-reader semantics for team buttons.

### Operations
- Deployed on Vercel with the pipeline running in the build.
- Twice-weekly automatic data refresh via GitHub Actions.
- End-to-end QA suite (97 checks), passing against production data.
