"""End-to-end QA for The Couch Was Right.

Usage: python3 qa/e2e.py <site_dir>
Serves <site_dir> locally (a copy of exactly what production serves, including
data/story.json) and drives it with Chromium. Prints PASS/FAIL per check.
"""
import asyncio, json, math, random, subprocess, sys, time
from playwright.async_api import async_playwright

SITE = sys.argv[1] if len(sys.argv) > 1 else 'public'
PORT = 8790
URL = f'http://localhost:{PORT}/'
results = []

def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail and not ok else ''))

def data_checks(d):
    check('data: season and update date present', d.get('season') and d.get('updated'))
    check('data: 32 teams', len(d['teams']) == 32, len(d['teams']))
    tot = sum(t['tax'] for t in d['teams'].values())
    check('data: team taxes sum to league total', abs(tot - d['couch']['wins_left']) < 0.05, f"{tot:.2f} vs {d['couch']['wins_left']}")
    check('data: kicking + going = total', abs(d['couch']['wins_left_kicking'] + d['couch']['wins_left_going'] - d['couch']['wins_left']) < 0.02)
    bad = []
    for q in d['quiz']:
        opts = {k: q[k] for k in ('go', 'punt', 'fg') if q[k] is not None}
        best = max(opts, key=opts.get)
        if best != q['best']: bad.append(('best', q['id']))
        if q['choice'] not in opts: bad.append(('choice-unavailable', q['id']))
        exp = opts[best] - opts.get(q['choice'], min(opts.values()))
        if abs(exp - q['cost']) > 0.002: bad.append(('cost', q['id'], exp, q['cost']))
        if q.get('ps') is None or q.get('ds') is None: bad.append(('score', q['id']))
        elif q['ps'] - q['ds'] != q['sd']: bad.append(('score-diff', q['id']))
        if not (1 <= q['yl'] <= 99 and 1 <= q['ttg'] <= 30): bad.append(('spot', q['id']))
    check('data: quiz items consistent (best=argmax, cost, scores match margin)', not bad, bad[:4])
    check('data: enough quiz items for 5 rounds', len(d['quiz']) >= 10, len(d['quiz']))
    for t, v in d['teams'].items():
        g = v['wins'] + v['losses'] + v['ties']
        if g != len(v['weekly']):
            check(f'data: {t} record matches games', False, f'{g} vs {len(v["weekly"])}'); break
    else:
        check('data: every team record matches its game list', True)
    check('data: trend has 5 seasons', len(d['trend']) == 5, len(d['trend']))
    check('data: field map populated', len(d['fieldmap']['cells']) > 900 and len(d['fieldmap']['actual']) > 100)
    probs = [x for q in d['quiz'] for x in (q['go'], q['punt'], q['fg']) if x is not None]
    check('data: win probabilities within 0-1', all(0 <= p <= 1 for p in probs))

async def text_has_junk(pg, sel='body'):
    txt = await pg.inner_text(sel)
    return [w for w in ('undefined', 'NaN', '[object', 'null') if w in txt]

async def main():
    d = json.load(open(f'{SITE}/data/story.json'))
    data_checks(d)
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '-d', SITE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            pg = await b.new_page(viewport={'width': 1360, 'height': 900})
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text else None)
            await pg.goto(URL, wait_until='networkidle')
            await pg.wait_for_timeout(500)

            # ---------- game ----------
            for rnd in range(1, 6):
                sb = await pg.locator('#scorebug > span').count()
                scores = await pg.locator('#scorebug em').all_inner_texts()
                sit = await pg.inner_text('#situation')
                check(f'game r{rnd}: scorebug has teams, scores, clock, down, week', sb == 5 and len(scores) == 2 and all(s.isdigit() for s in scores), f'{sb} {scores}')
                check(f'game r{rnd}: situation text', f'Round {rnd} of 5' in sit and '4th' in sit, sit[:80])
                vis = [await pg.locator(f'.yell-btn.{k}').is_visible() for k in ('go', 'punt', 'fg')]
                enabled = [k for k in ('go', 'punt', 'fg') if await pg.locator(f'.yell-btn.{k}').is_visible() and await pg.locator(f'.yell-btn.{k}').is_enabled()]
                check(f'game r{rnd}: at least two choices offered', len(enabled) >= 2, enabled)
                pick = random.choice(enabled)
                await pg.click(f'.yell-btn.{pick}')
                await pg.wait_for_timeout(1300)
                check(f'game r{rnd}: reveal shown, buttons hidden', await pg.locator('#reveal').is_visible() and not await pg.locator('#yell').is_visible())
                meters = await pg.locator('.meter').count()
                widths = await pg.eval_on_selector_all('.meter-fill', 'els => els.map(e => e.getBoundingClientRect().width)')
                check(f'game r{rnd}: one meter per option, bars filled', meters == len(enabled) and all(w > 5 for w in widths), f'{meters} {widths}')
                tags = await pg.locator('.meter .tag.you').count()
                check(f'game r{rnd}: your pick and the coach are tagged', tags == 1 and await pg.locator('.meter .tag.coach').count() == 1)
                check(f'game r{rnd}: no junk text in reveal', not await text_has_junk(pg, '#reveal'))
                await pg.click('#next')
                await pg.wait_for_timeout(400)
            check('game: final score card shown', await pg.locator('#final').is_visible())
            fs = await pg.inner_text('#finalScore')
            check('game: final score format', 'of 5' in fs, fs)
            await pg.click('#again'); await pg.wait_for_timeout(500)
            check('game: play again restarts at round 1', 'Round 1 of 5' in await pg.inner_text('#situation'))

            # ---------- invisible stat ----------
            await pg.evaluate("document.querySelector('.chapter.invisible').scrollIntoView({behavior:'instant'})")
            await pg.wait_for_timeout(1500)
            await pg.evaluate("document.querySelector('#winsLeft').scrollIntoView({behavior:'instant', block:'center'})")
            await pg.wait_for_timeout(2200)
            wl = await pg.inner_text('#winsLeft')
            check('box score: wins counter lands on league total', wl == f"{d['couch']['wins_left']:.1f}", wl)
            check('box score: trophies drawn', await pg.locator('.ghost').count() == math.ceil(d['couch']['wins_left']))
            check('box score: three facts', await pg.locator('#facts li').count() == 3)

            # ---------- this week ----------
            await pg.evaluate("document.querySelector('.chapter.week').scrollIntoView({behavior:'instant'})")
            await pg.wait_for_timeout(1800)
            wc = await pg.locator('.wcard').count()
            check('this week: costly and gutsy call cards', wc == len(d['latest']['worst']) + len(d['latest']['brave']), wc)
            check('this week: title names the week', f"Week {d['latest']['week']}" in await pg.inner_text('#weekTitle'))
            check('this week: no junk text', not await text_has_junk(pg, '#weekCards'))

            # ---------- drive tracker ----------
            check('drive: tracker visible after the hero', await pg.locator('#drive.show').count() == 1)
            check('drive: seven chapter markers', await pg.locator('.drive-mark').count() == 7)

            # ---------- teams ----------
            await pg.evaluate("document.querySelector('.chapter.team').scrollIntoView({behavior:'instant'})")
            await pg.wait_for_timeout(2000)
            fails = []
            for t in sorted(d['teams']):
                await pg.click(f'.team-btn:text-is("{t}")')
                await pg.wait_for_timeout(60)
                rep = pg.locator('#report')
                txt = await rep.inner_text()
                g = (await pg.inner_text('.grade')).strip()
                weeks = await pg.locator('.wk').count()
                v = d['teams'][t]
                junk = [w for w in ('undefined', 'NaN', '[object') if w in txt]
                if g not in 'ABCDF' or weeks != len(v['weekly']) or junk or v['coaches'][0] not in txt:
                    fails.append((t, g, weeks, junk))
            check('teams: all 32 report cards render (grade, coach, weeks, no junk)', not fails, fails[:3])
            grades = {}
            for t in d['teams']:
                order = sorted(d['teams'].values(), key=lambda x: x['tax'])
            await pg.click('.team-btn:text-is("PIT")'); await pg.wait_for_timeout(100)
            if d.get('next', {}).get('PIT'):
                check('teams: next game line', 'Next up: Week' in await pg.inner_text('.rp-next'))
            await pg.context.grant_permissions(['clipboard-read', 'clipboard-write'])
            await pg.click('#shareReport'); await pg.wait_for_timeout(300)
            clip = await pg.evaluate('navigator.clipboard.readText()')
            check('teams: share copies a link to that report card', '#team=PIT' in clip and 'PIT' in clip, clip[:80])
            check('teams: share shows a confirmation', 'Copied' in await pg.inner_text('#toast'))
            check('teams: pressed state follows selection', await pg.locator('.team-btn[aria-pressed="true"]').count() == 1)

            # ---------- standings ----------
            await pg.evaluate("document.querySelector('.chapter.standings').scrollIntoView({behavior:'instant'})")
            await pg.wait_for_timeout(2200)
            nums = [float(x.split()[0]) for x in await pg.locator('.bar:visible .bar-num').all_inner_texts()]
            check('standings: collapsed to top and bottom 5 (plus selected), sorted', 10 <= len(nums) <= 12 and nums == sorted(nums), len(nums))
            await pg.click('#barsMore'); await pg.wait_for_timeout(200)
            nums = [float(x.split()[0]) for x in await pg.locator('.bar:visible .bar-num').all_inner_texts()]
            check('standings: "Show all" reveals 32 sorted bars', len(nums) == 32 and nums == sorted(nums), len(nums))
            check('standings: league-average note shown', 'league average' in await pg.inner_text('.bars-avg'))
            ws = await pg.eval_on_selector_all('.bar:not([hidden]) .bar-fill', 'els => els.map(e => e.getBoundingClientRect().width)')
            check('standings: bars grew to size', min(ws) > 5, min(ws))
            await pg.click('.bar >> nth=0'); await pg.wait_for_timeout(900)
            first = sorted(d['teams'].values(), key=lambda x: x['tax'])[0]['team']
            check('standings: clicking a bar opens that team', await pg.locator(f'.team-btn[aria-pressed="true"]:text-is("{first}")').count() == 1)

            # ---------- fear map ----------
            await pg.evaluate("document.querySelector('.chapter.fear').scrollIntoView({behavior:'instant'})")
            await pg.wait_for_timeout(3200)
            cells = await pg.locator('#fearmap rect.cell').count()
            check('fear map: 200 squares', cells == 200, cells)
            ops = await pg.eval_on_selector_all('#fearmap rect.cell', 'els => els.map(e => +getComputedStyle(e).opacity)')
            check('fear map: squares revealed', min(ops) > 0.95, min(ops))
            f1 = await pg.eval_on_selector_all('#fearmap rect.cell', 'els => els.map(e => e.getAttribute("fill")).join("|")')
            await pg.click('.toggle button[data-view="coaches"]'); await pg.wait_for_timeout(500)
            f2 = await pg.eval_on_selector_all('#fearmap rect.cell', 'els => els.map(e => e.getAttribute("fill")).join("|")')
            check('fear map: toggle changes the view', f1 != f2)
            await pg.focus('#fearmap'); await pg.keyboard.press('ArrowRight'); await pg.keyboard.press('ArrowDown')
            kb = await pg.inner_text('#mapRead')
            check('fear map: arrow keys move through squares', '4th and 3 yards' in kb, kb[:60])
            check('fear map: squares are not 200 separate tab stops', await pg.locator('#fearmap rect[tabindex]').count() == 0)
            await pg.hover('#fearmap rect.cell >> nth=150'); await pg.wait_for_timeout(100)
            mr = await pg.inner_text('#mapRead')
            check('fear map: hover explains the square', '4th and' in mr and 'NaN' not in mr, mr[:90])

            # ---------- trend + method ----------
            await pg.evaluate("document.querySelector('.chapter.flinch').scrollIntoView({behavior:'instant'})")
            await pg.wait_for_timeout(3500)
            check('trend: five season points', await pg.locator('circle.trend-pt').count() == 5)
            off = await pg.eval_on_selector('.trend-line', 'e => parseFloat(getComputedStyle(e).strokeDashoffset) || 0')
            check('trend: line drawn', off < 1, off)
            ft = await pg.inner_text('#flinchLede')
            check('trend: copy filled in', '%' in ft and 'NaN' not in ft, ft[:80])
            await pg.evaluate("document.querySelector('.chapter.method').scrollIntoView({behavior:'instant'})")
            await pg.wait_for_timeout(1800)
            check('method: validation and date filled', 'points of nflverse' in await pg.inner_text('#valText') and len(await pg.inner_text('#updated')) > 6)

            # ---------- whole page ----------
            check('page: no junk text anywhere', not await text_has_junk(pg), await text_has_junk(pg))
            check('page: no JavaScript errors', not errs, errs[:3])
            await pg.evaluate("window.scrollTo({top: document.body.scrollHeight, behavior:'instant'})")
            await pg.wait_for_timeout(400)
            left = await pg.eval_on_selector('#driveBall', 'e => parseFloat(e.style.left)')
            check('drive: ball reaches the end zone at the bottom', left > 94, left)
            await pg.click('.drive-mark >> nth=1'); await pg.wait_for_timeout(1500)
            top = await pg.eval_on_selector('.chapter.week', 'e => e.getBoundingClientRect().top')
            check('drive: clicking a marker jumps to that section', abs(top - 48) < 60, top)

            # ---------- keyboard ----------
            await pg.goto(URL, wait_until='networkidle'); await pg.wait_for_timeout(400)
            await pg.focus('.yell-btn.go'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            foc = await pg.evaluate('document.activeElement.id')
            check('keyboard: Enter makes the call and focus moves to Next', await pg.locator('#reveal').is_visible() and foc == 'next', foc)

            # ---------- your team ----------
            await pg.goto(URL, wait_until='networkidle'); await pg.wait_for_timeout(300)
            await pg.click('#pickerBtn'); await pg.wait_for_timeout(100)
            check('picker: opens a branded list (not the native one)', await pg.locator('#pickerList').is_visible() and await pg.get_attribute('#pickerBtn', 'aria-expanded') == 'true')
            ff = await pg.eval_on_selector('#pickerList li:nth-child(2)', 'e => getComputedStyle(e).fontFamily')
            fc = await pg.eval_on_selector('#pickerList li:nth-child(2) .code', 'e => getComputedStyle(e).fontFamily')
            check('picker: options use the brand fonts', 'Bricolage' in ff and 'Bungee' in fc, (ff, fc))
            check('picker: 33 options (any team + 32)', await pg.locator('#pickerList li').count() == 33)
            await pg.click('#pickerList li[data-v="DET"]'); await pg.wait_for_timeout(300)
            check('picker: closes after choosing and shows the team', not await pg.locator('#pickerList').is_visible() and 'Detroit' in await pg.inner_text('#pickerBtn'))
            sb = await pg.inner_text('#scorebug')
            check('your team: rounds switch to that team', 'DET' in sb, sb[:40])
            check('your team: link updated for sharing', (await pg.evaluate('location.hash')) == '#team=DET')
            await pg.goto(URL, wait_until='networkidle'); await pg.wait_for_timeout(400)
            check('your team: remembered on return visit', await pg.eval_on_selector('#myTeam', 'e => e.value') == 'DET' and 'DET' in await pg.inner_text('#scorebug'))
            check('your team: highlighted in standings', await pg.locator('.bar.mine[data-team="DET"]').count() == 1)
            await pg.focus('#pickerBtn'); await pg.keyboard.press('ArrowDown'); await pg.wait_for_timeout(100)
            await pg.keyboard.type('chi'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(300)
            check('picker: keyboard (open, type "chi", Enter) picks Chicago', 'Chicago' in await pg.inner_text('#pickerBtn') and await pg.eval_on_selector('#myTeam', 'e => e.value') == 'CHI')
            focus_back = await pg.evaluate('document.activeElement.id')
            await pg.keyboard.press('ArrowDown'); await pg.wait_for_timeout(100); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(100)
            check('picker: Escape closes and returns focus', focus_back == 'pickerBtn' and not await pg.locator('#pickerList').is_visible() and await pg.evaluate('document.activeElement.id') == 'pickerBtn')
            await pg.click('#pickerBtn'); await pg.click('h2 >> nth=0', force=True); await pg.wait_for_timeout(100)
            check('picker: clicking outside closes it', not await pg.locator('#pickerList').is_visible())
            await pg.goto('about:blank'); await pg.goto(URL + '#team=KC', wait_until='networkidle'); await pg.wait_for_timeout(1500)
            check('deep link: #team=KC opens the Chiefs report card (fresh visit)', 'Kansas City' in await pg.inner_text('#report') and await pg.locator('#report').is_visible())
            await pg.evaluate("location.hash = 'team=SF'"); await pg.wait_for_timeout(800)
            check('deep link: changing the link in an open tab switches teams', 'San Francisco' in await pg.inner_text('#report'))
            await pg.evaluate("localStorage.clear()")
            # play through and share score
            for _ in range(5):
                await pg.goto(URL, wait_until='networkidle') if _ == 0 else None
                await pg.click('.yell-btn.go:not([disabled]), .yell-btn.punt:not([disabled])'); await pg.wait_for_timeout(250)
                await pg.click('#next'); await pg.wait_for_timeout(150)
            await pg.click('#shareScore'); await pg.wait_for_timeout(300)
            clip = await pg.evaluate('navigator.clipboard.readText()')
            check('share score: copies score text and link', 'for 5' in clip and 'vercel.app' in clip, clip[:90])

            # ---------- responsive ----------
            for w, h in [(375, 812), (768, 1024), (1024, 768), (1440, 900)]:
                rp = await b.new_page(viewport={'width': w, 'height': h})
                await rp.goto(URL, wait_until='networkidle'); await rp.wait_for_timeout(400)
                ov = await rp.evaluate('document.documentElement.scrollWidth - innerWidth')
                await rp.click('.yell-btn.go'); await rp.wait_for_timeout(1200)
                ov2 = await rp.evaluate('document.documentElement.scrollWidth - innerWidth')
                await rp.evaluate("document.querySelector('.chapter.team').scrollIntoView({behavior:'instant'})"); await rp.wait_for_timeout(1700)
                await rp.click('.team-btn >> nth=5'); await rp.wait_for_timeout(700)
                ov3 = await rp.evaluate('document.documentElement.scrollWidth - innerWidth')
                check(f'responsive {w}px: no sideways scrolling (hero, reveal, report)', max(ov, ov2, ov3) <= 1, (ov, ov2, ov3))
                tvis = await rp.evaluate("(() => { const t = document.querySelector('#toast'); const cs = getComputedStyle(t); return cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0; })()")
                check(f'responsive {w}px: hidden pop-up message is not visible', not tvis)
                await rp.screenshot(path=f'/tmp/qa_{w}.png')
                await rp.close()

            # ---------- reduced motion ----------
            ctx = await b.new_context(reduced_motion='reduce', viewport={'width': 1360, 'height': 900})
            rm = await ctx.new_page()
            await rm.goto(URL, wait_until='networkidle'); await rm.wait_for_timeout(300)
            has_motion = await rm.evaluate("document.documentElement.classList.contains('motion')")
            await rm.evaluate("document.querySelector('.chapter.standings').scrollIntoView({behavior:'instant'})"); await rm.wait_for_timeout(200)
            clip = await rm.eval_on_selector('.chapter.standings h2', 'e => getComputedStyle(e).clipPath')
            ws = await rm.eval_on_selector_all('.bar:not([hidden]) .bar-fill', 'els => els.map(e => e.getBoundingClientRect().width)')
            check('reduced motion: no animations, content visible immediately', not has_motion and clip in ('none', '') and min(ws) > 5, (has_motion, clip))
            await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    n_fail = sum(1 for _, ok, _ in results if not ok)
    print(f'\n{len(results) - n_fail}/{len(results)} checks passed')
    sys.exit(1 if n_fail else 0)

asyncio.run(main())
