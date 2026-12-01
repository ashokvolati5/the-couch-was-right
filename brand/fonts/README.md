# Brand font subsets

Subsets of the two brand typefaces, containing only the glyphs the logo and the
link-preview image use. `brand/build_brand.py` turns them into vector outlines so
the logo looks identical everywhere, even where the fonts aren't installed.

| File | Typeface | Instance | Glyphs |
|---|---|---|---|
| `bungee-sub.ttf` | Bungee (David Jonathan Ross) | Regular | THE COUCH, #1 |
| `bric24-sub.ttf` | Bricolage Grotesque (Mathieu Triay) | ExtraBold 800, optical size 24, width 100 | "was right" |
| `bric48-sub.ttf` | Bricolage Grotesque | ExtraBold 800, optical size 48, width 100 | link-preview headline |

Source: the Google Fonts repository (github.com/google/fonts, `ofl/bungee` and
`ofl/bricolagegrotesque`). Both fonts are licensed under the SIL Open Font
License 1.1, which permits subsetting, embedding and redistribution.
To add characters, re-subset from the full fonts with `pyftsubset`.
