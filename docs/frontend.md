# Front end

The site is three files in `public/` with no framework and no build step: `index.html` (structure and static copy), `style.css` (design system, layout, motion) and `app.js` (everything rendered from `story.json`). Open `index.html` through any static server to work on it.

## How `app.js` is organized

`app.js` is one IIFE. It fetches `/data/story.json`, stores it in `D`, and calls `init()`, which runs each section's renderer:

| Function | Renders |
|---|---|
| `game()` | The opening game: scorebug, field graphic (`drawField`), situation, the yell buttons, the reveal with win-chance meters, the 5-round score and sharing. `poolFor(team)` picks rounds from the chosen team's decisions, or from the league quiz. |
| `invisible()` | Wins-left counter, trophy icons and the three facts |
| `week()` | "Week N on the couch" cards (`weekCard`) |
| `teamPicker()`, `selectTeam(t, scroll)` | Team buttons and the report card (grade, stats, next game, weekly strip, given-away games, worst and boldest calls, share) |
| `standings()`, `standingsView()` | Standings bars, average marker, top/bottom-5 collapse |
| `fearMap()` | The 20×10 map, its two views, hover and arrow-key reading |
| `trend()` | The multi-season line chart and the flinch copy |
| `method()` | Fills validation and update date into the methodology section |
| `motion()`, `driveTracker()` | Scroll transitions and the drive bar (see Motion) |

Shared helpers at the top: `TEAMS` (names), `COLORS` (primary team colors), `tc`/`onTc` (team color and a readable text color on it), `first` (coach first name), `pct`/`pts` formatting, `esc` (HTML escaping; all data-derived text goes through it), `share`, `toast`, `fmtGame`, and `store` (localStorage wrapped in try/catch).

### State that persists

- **Your team** is saved in `localStorage` under `couchTeam`, and reflected in the URL as `#team=XXX`. A `#team=` link takes priority over the saved team, and changing the hash in an open tab switches teams.
- Nothing else is stored, and there are no cookies or analytics.

## Design system

Defined as CSS custom properties at the top of `style.css`.

| Token | Value | Used for |
|---|---|---|
| `--foam` | `#FFD43B` | Foam-finger yellow: hero, team section, highlights |
| `--foam-deep` | `#F5B700` | The first-down line along section edges, the down marker |
| `--ink` | `#1B1464` | Broadcast indigo: all text, outlines, hard shadows (instead of black) |
| `--ink-soft` | `#4B4791` | Secondary text |
| `--turf` / `--turf-deep` | `#00A86B` / `#00804F` | "The couch was right", go-for-it, correct calls (`--turf-deep` wherever text sits on it) |
| `--flag` / `--flag-text` | `#E8114B` / `#C4003C` | Challenge-flag red for coach mistakes and wins lost (`--flag-text` for red text, to meet contrast) |
| `--sky` | `#7CC6FE` | Kicking, and the "This week" section background |
| `--paper` | `#FFFDF5` | Card and page background |

**Type:** Bungee for scoreboard numbers, scorebug and the wordmark only. Bricolage Grotesque for everything else. The type scale is `--step--1` to `--step-4`.

**Shape language:** thick indigo outlines, hard offset shadows, pill buttons, and slight rotations on stickers and cards. Team colors appear in the scorebug, field end zones, team buttons, the report card's top band, and standings swatches.

**Brand assets:** `logo.svg` (full lockup), `logo-mark.svg` (the couch-and-foam-finger mark, also the favicon), `logo.png`, and `og.png` (1200×630 link-preview image, referenced by the Open Graph and Twitter tags).

**No team logos** are used, on purpose: they are licensed trademarks. Team colors and abbreviations carry identity instead.

## Motion

All motion is added by `motion()` only when the visitor hasn't asked their device to reduce motion. It works by adding a `motion` class to `<html>`, and every hidden-before-reveal state is scoped under `.motion`, so without JavaScript or with reduced motion everything is simply visible.

- **Slanted section edges:** each `.chapter` is clipped on a 5vw diagonal (alternating direction) and overlaps the previous one. `::before` draws the yellow first-down line along the cut, which scales in when the section enters.
- **Replay wipes:** each chapter gets a `.stinger` with three skewed color bands (colors set per section with `--b1`–`--b3`). When a chapter's top passes the middle of the screen, the bands sweep across and the content is uncovered with a matching left-to-right `clip-path` animation. After 1.5 seconds the chapter gets `done`, which removes the clipping.
- **Stamped headlines:** `h2` text is split into words that drop in one after another (the full text stays available to screen readers through `aria-label`).
- **Data reveals:** standings bars grow in sequence, fear-map squares fill from your own goal line toward theirs, trophies pop in, and the trend line draws itself, then its points.
- **Drive tracker:** a fixed bar at the top of the screen with a ball that moves with scroll progress, one marker per chapter (clickable to jump), a "First down!" pop when passing a marker, and "Touchdown!" at the bottom.
- **The game:** the yell shout and screen shake when you make a call, and the win-chance meters filling.

## Accessibility

- Text contrast meets WCAG AA (4.5:1); `--flag-text` and `--turf-deep` exist for that reason.
- Visible focus rings everywhere; skip link to the story; `aria-live` on the game and the map readout.
- Team buttons expose `aria-pressed`. The fear map is a single tab stop navigated with the arrow keys.
- Reduced motion turns off all animation (see above).
- Layout tested at 375, 768, 1024 and 1440 px wide. On phones the field graphic zooms in around the ball, and the fear map scrolls sideways at full size.

## Common changes

- **Copy:** static text is in `index.html`; anything with a number is in `app.js` next to the section's renderer.
- **Colors:** change the tokens in `:root`. Keep text on colored backgrounds at 4.5:1 contrast or more.
- **Team colors:** the `COLORS` map in `app.js`.
- **A new section:** add a `<section class="chapter yourname" data-chapter="Label">` inside `<main>`. It automatically gets the slanted edge, a wipe, a drive-tracker marker, and its place in the stacking order (`main > .chapter:nth-of-type(n)` z-index rules go up to 7; add one more if you add an eighth). Set `--b1`–`--b3` and `--edge` for its colors.
- After any change, run the QA suite (see [operations.md](operations.md#qa)).
