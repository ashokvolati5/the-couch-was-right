"""Build the brand SVGs with text converted to outlines.

The logo uses two typefaces (Bungee and Bricolage Grotesque). Live <text> in an
SVG only renders correctly where those fonts are installed, so this script draws
every letter as a vector path from the font files in brand/fonts/, applying the
fonts' own kerning. The result looks identical in every browser, app and chat.

Writes:  public/logo-mark.svg   the couch + foam finger mark (also the favicon)
         public/logo.svg        the full lockup: mark + THE COUCH + "was right"

Run:     python3 brand/build_brand.py      (needs fontTools)
Then:    python3 brand/render_brand.py     (PNG exports; needs Playwright + Chrome)
"""
import os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'public')
INK, FOAM, FLAG, TURF, TURF_DEEP, PAPER = '#1B1464', '#FFD43B', '#E8114B', '#00A86B', '#00804F', '#FFFDF5'


class Face:
    def __init__(self, file):
        self.font = TTFont(os.path.join(HERE, 'fonts', file))
        self.gs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upem = self.font['head'].unitsPerEm
        self.hmtx = self.font['hmtx']
        self.kern = self._kerning()

    def _kerning(self):
        """Pair kerning (x-advance adjustments) from GPOS PairPos lookups."""
        pairs = {}
        if 'GPOS' not in self.font:
            return pairs
        for lookup in self.font['GPOS'].table.LookupList.Lookup:
            for st in lookup.SubTable:
                if lookup.LookupType == 9:
                    if st.ExtensionLookupType != 2:
                        continue
                    st = st.ExtSubTable
                elif lookup.LookupType != 2:
                    continue
                cov = st.Coverage.glyphs
                if st.Format == 1:
                    for g1, ps in zip(cov, st.PairSet):
                        for pvr in ps.PairValueRecord:
                            v = getattr(pvr.Value1, 'XAdvance', 0) if pvr.Value1 else 0
                            if v:
                                pairs.setdefault((g1, pvr.SecondGlyph), v)
                elif st.Format == 2:
                    c1 = st.ClassDef1.classDefs if st.ClassDef1 else {}
                    c2 = st.ClassDef2.classDefs if st.ClassDef2 else {}
                    seconds = set(self.cmap.values())
                    for g1 in cov:
                        r1 = st.Class1Record[c1.get(g1, 0)]
                        for g2 in seconds:
                            rec = r1.Class2Record[c2.get(g2, 0)]
                            v = getattr(rec.Value1, 'XAdvance', 0) if rec.Value1 else 0
                            if v:
                                pairs.setdefault((g1, g2), v)
        return pairs

    def layout(self, text, size, tracking=0.0):
        """Return [(glyphName, x)] in font units and the total advance in px."""
        names = [self.cmap[ord(ch)] for ch in text]
        x, out = 0, []
        for i, n in enumerate(names):
            out.append((n, x))
            x += self.hmtx[n][0] + tracking * self.upem
            if i + 1 < len(names):
                x += self.kern.get((n, names[i + 1]), 0)
        x -= tracking * self.upem
        return out, x * size / self.upem

    def path(self, text, size, x0, baseline, anchor='start', tracking=0.0):
        """SVG path data for text at (x0, baseline) in px, plus its ink bounds."""
        glyphs, width = self.layout(text, size, tracking)
        if anchor == 'middle':
            x0 -= width / 2
        s = size / self.upem
        pen = SVGPathPen(self.gs)
        bpen = BoundsPen(self.gs)
        for n, gx in glyphs:
            t = (s, 0, 0, -s, x0 + gx * s, baseline)
            self.gs[n].draw(TransformPen(pen, t))
            self.gs[n].draw(TransformPen(bpen, t))
        return pen.getCommands(), width, bpen.bounds


bungee = Face('bungee-sub.ttf')
bric = Face('bric24-sub.ttf')


def mark_group():
    """The couch + foam finger, drawn in a 120 x 114 box."""
    one, _, _ = bungee.path('#1', 15, 63, 51.5, anchor='middle')
    return f'''<g stroke="{INK}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">
    <path d="M28 16 L37 25 M21 32 L33 35 M94 14 L85 24 M101 31 L89 35" fill="none"/>
    <g transform="rotate(-8 62 36)">
      <rect x="54" y="2" width="15" height="38" rx="7.5" fill="{FLAG}"/>
      <rect x="43" y="26" width="39" height="40" rx="10" fill="{FLAG}"/>
      <rect x="35" y="35" width="16" height="13" rx="6.5" fill="{FLAG}"/>
      <path d="{one}" fill="{PAPER}" stroke="none"/>
    </g>
    <g transform="translate(0 12)">
      <rect x="16" y="50" width="88" height="28" rx="11" fill="{TURF_DEEP}"/>
      <rect x="22" y="70" width="76" height="18" rx="6" fill="{TURF}"/>
      <path d="M60 71 v16" fill="none" stroke-width="3"/>
      <rect x="6" y="58" width="20" height="32" rx="9" fill="{TURF_DEEP}"/>
      <rect x="94" y="58" width="20" height="32" rx="9" fill="{TURF_DEEP}"/>
      <path d="M14 90 v8 M106 90 v8" fill="none" stroke-width="5"/>
    </g>
  </g>'''


def write(name, svg):
    with open(os.path.join(OUT, name), 'w') as f:
        f.write(svg)
    print('wrote', name, len(svg), 'bytes')


# ---- Mark (favicon) -------------------------------------------------------
write('logo-mark.svg', f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 114" role="img" aria-label="The Couch Was Right">
  {mark_group()}
</svg>
''')

# ---- Lockup ---------------------------------------------------------------
# Wordmark spec (mirrors the site header): "THE COUCH" in Bungee; "was right" in
# Bricolage Grotesque ExtraBold (optical size 24), paper on turf, in a sticker
# tilted -4 degrees with a hard ink shadow.
MARK_SCALE = 1.12
mx, my = 24, 16
text_x = mx + 120 * MARK_SCALE + 26
top_d, top_w, top_b = bungee.path('THE COUCH', 46, text_x, 80)
tag_size = 32
tag_d, tag_w, tag_b = bric.path('was right', tag_size, 0, 0)
pad_x, pad_top, pad_bot = 20, 10, 12
cap = tag_b[3] - tag_b[1]  # ink height of the tag text
sticker_w = tag_w + pad_x * 2
sticker_h = (-tag_b[1]) + pad_top + pad_bot + max(0, tag_b[3])
sx, sy = text_x + 2, 96
tag_d2, _, _ = bric.path('was right', tag_size, sx + pad_x, sy + pad_top + (-tag_b[1]))
W = int(max(text_x + top_w, sx + sticker_w + 8) + 28)
H = 172
write('logo.svg', f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="The Couch Was Right">
  <rect width="{W}" height="{H}" rx="28" fill="{FOAM}"/>
  <g transform="translate({mx} {my}) scale({MARK_SCALE})">
    {mark_group()}
  </g>
  <path d="{top_d}" fill="{INK}"/>
  <g transform="rotate(-4 {sx + sticker_w / 2:.1f} {sy + sticker_h / 2:.1f})">
    <rect x="{sx + 6}" y="{sy + 6}" width="{sticker_w:.1f}" height="{sticker_h:.1f}" rx="10" fill="{INK}"/>
    <rect x="{sx}" y="{sy}" width="{sticker_w:.1f}" height="{sticker_h:.1f}" rx="10" fill="{TURF_DEEP}" stroke="{INK}" stroke-width="4"/>
    <path d="{tag_d2}" fill="{PAPER}"/>
  </g>
</svg>
''')
