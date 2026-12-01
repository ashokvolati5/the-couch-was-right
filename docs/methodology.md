# Methodology

How every fourth down is graded, in enough detail to reproduce or challenge it. All code is in `pipeline/analysis.py`.

## The question

For each fourth down: *which choice (go for it, punt, or kick a field goal) gave the team the best chance to win the game?*

The **cost** of a decision is the win probability of the best option minus the win probability of the option the coach chose. A correct call costs 0. Win probability adds up to expected wins, so summing costs over a season gives **wins left on the table**.

A **clear call** is one where the best option beats the next-best by at least 2 percentage points.

## Which plays are graded

All regular-season fourth downs of the current season where the offense ran a play (`run` or `pass`, including fakes), punted, or attempted a field goal. Excluded:

- Plays wiped out by penalty (`no_play`), kneels and spikes
- The final 2 minutes of the game (`game_seconds_remaining <= 120`) and the final 20 seconds of either half. End-game clock management needs more detailed modeling than this project does.
- Overtime
- Blowouts: pre-snap win probability under 2% or over 98%

As of the week 12 build, that is 2,118 decisions.

## Win-probability model

We need a win probability for game states that didn't happen ("what if they had converted?"), so we can't just read nflverse's `wp` column. Instead we train a model that reproduces nflverse's pre-snap `vegas_wp` and can be evaluated at any hypothetical state.

- **Algorithm:** scikit-learn `HistGradientBoostingRegressor` on the log-odds of `vegas_wp` (500 iterations, learning rate 0.08, 48 leaves, at least 200 samples per leaf).
- **Training data:** a 260,000-play sample of all plays from the five loaded seasons with `vegas_wp` between 0.5% and 99.5%. Because the target is a pre-snap estimate rather than the final result, current-season plays can be included without leaking outcomes.
- **Features**, from the offense's point of view: score differential, game seconds left, half seconds left, second-half flag, yard line, down, distance, timeouts (both teams), point spread, home flag, score differential scaled by time left, spread scaled by time left.
- **Monotonic constraints** keep the model sane: more points, a better spread, more of your own timeouts, and being closer to the end zone never lower win probability.
- **Timeouts only count late in the second half** (last 10 minutes). An earlier version let "opponent has 0 timeouts in the 2nd quarter" push win probability up as though the game were ending. Elsewhere, both teams are treated as having 3.

### Validation

Measured on current-season plays and recomputed every build (shown on the site):

| Metric (2026 plays, week 12 build) | Our model | nflverse `vegas_wp` |
|---|---|---|
| Log loss vs. actual game results | 0.4725 | 0.4689 |
| Brier score | 0.1566 | 0.1551 |
| Mean absolute gap to nflverse | 1.5 points | — |

On graded fourth downs specifically, the mean gap to nflverse's estimate is about 1.7 points.

## The three futures of each fourth down

Each option is a weighted average of the win probability of the states it can lead to. When possession changes, we evaluate the new state from the other team's side and take 1 minus that.

### Go for it

- **Conversion probability:** logistic regression trained on all 3rd- and 4th-down runs and passes from previous seasons (distance 20 or less, pre-snap win probability 5–95%, more than 2 minutes left in the half). Features: log of distance, a 1-yard flag, yard line and yard line squared, a goal-to-go flag, a 4th-down flag, and the point spread. Predictions are made with the 4th-down flag on.
- **If it works:** the ball ends up beyond the line to gain by an amount drawn from the real distribution of extra yards on successful conversions at that distance (19 quantiles; distance buckets 1, 2, 3, 4–6, 7–10, 11+). If that reaches the end zone it's a touchdown (+7, assuming the extra point), followed by a kickoff. Otherwise it's 1st and 10 (or goal) at the new spot, about 6 seconds later.
- **If it fails:** the opponent takes over at the line of scrimmage.

### Field goal

- **Make probability:** logistic regression on kick distance and its square, trained on previous seasons' attempts. Distance = yard line + 17. Kicks over 68 yards are treated as 0%, and the option isn't offered at all for kicks over 63 yards.
- **Make:** +3, then a kickoff. **Miss:** the opponent takes over at the spot of the kick, or their 20 if that's closer to their goal.

### Punt

- **Where the opponent starts:** the real distribution of next-possession start spots after punts from previous seasons, in 5-yard bins of the line of scrimmage (10 quantiles). This includes touchbacks, returns and coffin-corner kicks as they actually happened.
- Punting is not offered inside the opponent's 30.

### Kickoffs

After any score, the receiving team starts at the median spot from this season's real kickoffs. Under the current rules that is the 30-yard line (`ko_yl` in the data).

## Grades and rankings

- **Team grade:** ranked by wins left on the table, smallest first: ranks 1–4 get A, 5–10 B, 11–20 C, 21–27 D, 28–32 F. It's a curve, relative to the rest of the league this season.
- **"Making the best call every time is worth about X–Y":** actual wins plus wins left on the table. This is expected value, not a promise those games would have been won.
- **One-score games given away:** losses or ties by 8 points or fewer where the team's fourth-down costs in that game added up to at least 4 points of win chance.

## The fear map

Every yard line and distance from 1 to 10, evaluated at one neutral state: tied, first half, 10 minutes left in the half (40 minutes left in the game), 3 timeouts each, even spread, home team. Cells are averaged into 5-yard columns. The "what coaches did" view is the share of this season's real fourth downs in each 5-yard column and distance where the team went for it (shown when there are at least 3 plays).

## The trend

For each of the five seasons: among clear go-for-it spots (going for it beat both kicking options by at least 2 points), the share where the team went for it. The current season is "so far." Earlier seasons are graded with the same models, which have seen those seasons in training, so treat the trend as directional.

## Quiz and "This week" selection

- **Quiz pool (league):** memorable 2026 spots (2nd quarter or later, score within 10) that were clear calls by at least 3 points. Mostly decisions the coach got wrong, plus some correct go-for-its and correct punts for balance.
- **Team pool:** each team's 12 clearest decisions (best option ahead by 1.5 to 50 points), mixed with that team's quiz items and costliest calls.
- **Week N on the couch:** the 3 costliest decisions of the latest week and the single biggest correct go-for-it.

## Known limitations

- **Simpler than state-of-the-art models** like [nfl4th](https://www.nfl4th.com/): no team- or player-specific conversion rates, no kicker quality, no weather or roof effects on kicks, and no modeling of penalties, sacks or turnovers inside a fourth-down attempt beyond what the conversion rate captures.
- **No end-game modeling.** The last two minutes are excluded rather than modeled.
- **Two-point conversions, timeouts and other decisions are not graded.** Only the go/punt/kick choice is.
- **Win probabilities are estimates.** A 4-point edge means the call wins slightly more often over many tries, not that it would have worked this time. The site says this explicitly.

## Data credit

Play-by-play and schedules from [nflverse](https://github.com/nflverse), CC-BY 4.0.
