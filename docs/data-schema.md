# `story.json` reference

The pipeline writes everything the site needs to `public/data/story.json`. It is regenerated on every build and is not committed to git (`public/data/` is in `.gitignore`).

All win probabilities are fractions from 0 to 1. "Points of win chance" on the site are these values × 100. Team codes are nflverse abbreviations (`LA` is the Rams, `LAC` the Chargers, `LV` the Raiders, `WAS` Washington).

## Top level

| Key | Type | Description |
|---|---|---|
| `season` | int | Season being graded, e.g. `2026` |
| `updated` | string | Date of the most recent game in the data, `YYYY-MM-DD` |
| `validation` | object | Win-probability model quality, see below |
| `couch` | object | League-wide headline numbers |
| `teams` | object | One report card per team, keyed by team code |
| `coaches` | array | Per-coach totals (a team can have more than one coach in a season) |
| `quiz` | array of Decision | League quiz pool for the opening game |
| `latest` | object | The latest week's notable calls |
| `next` | object | Each team's next unplayed regular-season game, keyed by team code. Empty `{}` if the schedule download failed |
| `fieldmap` | object | Data for the fear map |
| `trend` | array | One entry per loaded season |
| `worst_league` | array of Decision | The 12 costliest decisions this season |
| `bravest` | array of Decision | The 8 go-for-it decisions with the biggest edge over kicking |
| `ko_yl` | number | Median yards from the opponent's goal where drives start after a kickoff (70 = own 30) |

## `validation`

| Key | Description |
|---|---|
| `ours_logloss`, `ours_brier` | Our win-probability model vs. actual results on current-season plays |
| `nflverse_vegas_logloss`, `nflverse_vegas_brier` | The same metrics for nflverse's `vegas_wp` |
| `mean_abs_gap_vs_nflverse` | Average absolute difference between our model and nflverse's (0.0153 = 1.5 points) |
| `n_plays_2026` | Number of plays evaluated (the key name is fixed; it counts the current season) |

## `couch`

| Key | Description |
|---|---|
| `wins_left` | Sum of all decision costs this season (wins left on the table) |
| `wins_left_kicking` / `wins_left_going` | The part of `wins_left` from decisions where the coach kicked / went for it |
| `decisions` | Number of graded fourth downs |
| `weeks` | Latest week with data |
| `clear_go_spots` | Decisions where going for it beat both kicks by at least 2 points |
| `coach_kicked` | How many of those the coach kicked anyway |
| `avg_edge_when_kicked` | Average go-for-it edge in those kicked spots |
| `games_given` | Non-wins where the team's fourth-down costs in that game totaled at least 8 points (the site uses its own one-score rule; see below) |

## `teams[CODE]`

| Key | Description |
|---|---|
| `team` | Team code |
| `coaches` | Head coaches who made decisions this season, most decisions first |
| `decisions` | Graded fourth downs |
| `tax` | Wins left on the table |
| `wins`, `losses`, `ties` | Record in completed games |
| `clear_go`, `went_clear` | Clear go-for-it spots, and how many times they went |
| `go_attempts` | Fourth-down attempts among graded decisions |
| `right_calls` | Decisions that cost less than half a point |
| `weekly` | One entry per completed game: `week`, `opp`, `res` (`W`/`L`/`T`), `pf`, `pa`, `tax` (win chance given away in that game) |
| `worst` | The 5 costliest decisions (Decision) |
| `bold` | Up to 3 correct go-for-its with the biggest edge (Decision) |
| `pool` | The 12 clearest decisions, used for team-specific quiz rounds (Decision) |
| `given` | Non-wins with at least 8 points given away. The site instead shows one-score games (margin of 8 or less) with at least 4 points given away, computed from `weekly` |

## `coaches[]`

`coach`, `team` (primary team), `decisions`, `tax`, `clear_go`, `went_clear`, `go_attempts`.

## Decision

The shape used by `quiz`, `latest`, `worst_league`, `bravest` and the team lists.

| Key | Example | Description |
|---|---|---|
| `id` | `"2026_03_LA_DEN_4010"` | nflverse `game_id` + `_` + `play_id` |
| `week` | `3` | |
| `team`, `opp` | `"DEN"`, `"LA"` | Offense and defense |
| `coach` | `"Sean Payton"` | Offense's head coach |
| `home` | `true` | Offense is the home team |
| `clock` | `"Q4 07:10"` | Quarter and game clock |
| `qtr` | `4` | |
| `score` | `"Down 3"` | Offense's margin as text (`"Tied"`, `"Up 7"`) |
| `sd` | `-3` | Offense's margin as a number |
| `ps`, `ds` | `16`, `19` | Offense and defense scores at the snap (`null` if missing) |
| `ttg` | `2` | Yards to go |
| `yl` | `62` | Yards from the opponent's goal line |
| `field` | `"own 38"` | Field position as text (`"own 38"`, `"LA 22"`, `"midfield"`) |
| `choice` | `"punt"` | What the coach did: `go`, `punt` or `fg` |
| `best` | `"go"` | The option with the highest win probability |
| `go`, `punt`, `fg` | `0.3417`, `0.276`, `null` | Win probability for each option; `null` when the option isn't realistic (no field goals over 63 yards, no punts inside the opponent's 30) |
| `pconv` | `0.654` | Estimated conversion probability |
| `cost` | `0.0657` | Best option minus the chosen option |
| `desc` | `"(7:10) 16-J.Crawshaw punts 53 yards…"` | nflverse play description, cut to 170 characters |
| `converted` | `null` | For go-for-its, whether they got the first down or touchdown; `null` otherwise |

## `latest`

| Key | Description |
|---|---|
| `week` | The latest week with data |
| `worst` | The 3 costliest decisions that week |
| `brave` | The biggest correct go-for-it that week (0 or 1 items) |

## `next[CODE]`

From nflverse's `games.csv` schedule: `week`, `opp`, `home` (bool), `date` (`YYYY-MM-DD`), `time` (`HH:MM`, US Eastern, or `null`).

## `fieldmap`

| Key | Description |
|---|---|
| `cells` | One per yard line (`yl` 1–99) and distance (`ttg` 1–10, never more than `yl`): `best` option and `edge` (go win probability minus the best kick) at a neutral game state |
| `actual` | This season's real behavior: `ylb` (yard line bucket of 5, measured from the opponent's goal), `ttg` (1–10, where 10 means 10 or more), `n` plays, `go` share that went for it |

## `trend[]`

`season`, `clear_go` (clear go-for-it spots), `went` (share where the team went for it), `tax_per_team_season` (wins left on the table per team, scaled to 17 games).
