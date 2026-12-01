# Front end

The site is three files in `public/` with no framework and no build step: `index.html` (structure and static copy), `style.css` (design system, layout, motion) and `app.js` (everything rendered from `story.json`). Open `index.html` through any static server to work on it.

## How `app.js` is organized

`app.js` is one IIFE. It fetches `/data/story.json`, stores it in `D`, and calls `init()`, which runs each section's renderer:

| Function | Renders |
|---|---|
| `picker()` | The "Your team" dropdown: a branded listbox (team color chip, Bungee code, full name) that drives a hidden `<select>`. Supports arrow keys, Home/End, type-to-jump, Enter, Escape and click-outside. |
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

**Type system.** Two families, four roles, one scale. Use the tokens; don't add one-off sizes or weights.

| Role | Font | Tokens | Used for |
|---|---|---|---|
| Scoreboard | Bungee | `--display`, sizes `--score-s` / `-m` / `-l` / `-xl` | Anything you'd see on a stadium scoreboard: scorebug, scores, stat numbers, grades, team codes, drive-bar pops, the "THE COUCH" wordmark |
| Headline | Bricolage Grotesque 800 | `--w-head`, `--head-track` (-0.02em), `--step-2`–`--step-4` | h1, h2, verdicts, card titles, the "was right" tag |
| Label | Bricolage 700 (pills 800) | `--w-label`, `--step--1` (pills `--step--2`) | Meta lines ("Week 6 vs TB, Q2 7:15"), buttons, legends, pill tags |
| Body | Bricolage 400 (secondary 500) | `--w-body`, `--w-meta`, `--step-0`, `--step-1` | Reading text |

Numbers use tabular figures everywhere; Bricolage's optical size follows the font size automatically, except the wordmark tag, which is pinned to optical size 24 to match the logo files.

**Layout.** Every section's content sits in one centered column (`--content`, 1120px). Section intros and single elements are centered; long-form text (methodology, report cards, facts) is left-aligned inside its centered block.

**Shape language:** thick indigo outlines, hard offset shadows, pill buttons, and slight rotations on stickers and cards. Team colors appear in the scorebug, field end zones, team buttons, the report card's top band, and standings swatches.

**Brand assets:** `logo.svg` (full lockup), `logo-mark.svg` (the couch-and-foam-finger mark, also the favicon), `logo.png`, and `og.png` (1200×630 link-preview image, referenced by the Open Graph and Twitter tags). All text in the SVGs is converted to vector outlines from the real brand fonts, so the logo looks identical everywhere. To change them, edit and run `brand/build_brand.py` (SVGs) then `brand/render_brand.py` (PNGs); the font subsets live in `brand/fonts/`.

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
