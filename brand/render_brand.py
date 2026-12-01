"""Render the PNG brand assets from the outlined SVGs and the brand fonts.

Writes:  public/logo.png   the lockup at 2x (for READMEs, slides, chat)
         public/og.png     1200 x 630 link-preview image

Run after brand/build_brand.py:   python3 brand/render_brand.py
Needs Playwright (pip install playwright) and Chrome at /usr/bin/google-chrome,
or set CHROME=/path/to/chrome.
"""
import asyncio, os, pathlib
from playwright.async_api import async_playwright

HERE = pathlib.Path(__file__).resolve().parent
PUB = HERE.parent / 'public'
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')

OG = f"""<!doctype html><html><head><style>
@font-face {{ font-family: 'Bric'; src: url('{(HERE / 'fonts' / 'bric48-sub.ttf').as_uri()}'); }}
html, body {{ margin: 0; }}
body {{ width: 1200px; height: 630px; background: #FFD43B; color: #1B1464; position: relative; overflow: hidden; }}
.dots {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(27,20,100,.08) 2px, transparent 2.2px); background-size: 22px 22px; }}
.turf {{ position: absolute; left: 0; right: 0; bottom: 0; height: 150px; background: #00A86B; clip-path: polygon(0 40%, 100% 0, 100% 100%, 0 100%); }}
.line {{ position: absolute; left: 0; bottom: 118px; width: 1210px; height: 12px; background: #F5B700; transform: rotate(-2.6deg); transform-origin: 0 50%; }}
.logo {{ position: absolute; left: 44px; top: 40px; width: 760px; }}
h1 {{ position: absolute; left: 72px; top: 330px; margin: 0; font: 800 54px/1.04 'Bric'; letter-spacing: -0.02em; max-width: 1040px; }}
.url {{ position: absolute; right: 48px; bottom: 34px; font: 800 26px 'Bric'; color: #FFFDF5; }}
</style></head><body>
<div class="dots"></div><div class="turf"></div><div class="line"></div>
<img class="logo" src="{(PUB / 'logo.svg').as_uri()}">
<h1>We graded every NFL fourth down.<br>Were you right to yell at the TV?</h1>
<div class="url">the-couch-was-right.vercel.app</div>
</body></html>"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox', '--allow-file-access-from-files'])
        # logo.png: the lockup at 2x
        svg = (PUB / 'logo.svg').read_text()
        vb = svg.split('viewBox="')[1].split('"')[0].split()
        w, h = int(float(vb[2])), int(float(vb[3]))
        pg = await b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2)
        await pg.goto((PUB / 'logo.svg').as_uri())
        await pg.screenshot(path=str(PUB / 'logo.png'), omit_background=True)
        # og.png
        tmp = HERE / '_og.html'
        tmp.write_text(OG)
        pg = await b.new_page(viewport={'width': 1200, 'height': 630})
        await pg.goto(tmp.as_uri())
        await pg.evaluate('document.fonts.ready')
        ok = await pg.evaluate("document.fonts.check(\"800 54px 'Bric'\")")
        await pg.screenshot(path=str(PUB / 'og.png'))
        tmp.unlink()
        print('wrote logo.png', f'{w * 2}x{h * 2}', '| og.png 1200x630 | brand font loaded:', ok)
        await b.close()

asyncio.run(main())
