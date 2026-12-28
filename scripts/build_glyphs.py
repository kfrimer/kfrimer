"""
One-off helper: extracts the letter shapes used in the SVGs to assets/src/glyphs.json,
so generate_profile.py can draw text as paths (GitHub blocks web fonts inside SVGs).

  npm i @fontsource/tilt-neon @fontsource/hanken-grotesk && pip install fonttools brotli
  python scripts/build_glyphs.py path/to/node_modules/@fontsource
"""
import json, os, sys
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "src", "glyphs.json")
CHARS = [chr(c) for c in range(32, 127)] + list("áäčďéíĺľňóôŕšťúýžÁÄČĎÉÍĽŇÓÔŠŤÚÝŽ·–—&×")
FONTS = {"neon": ("tilt-neon", 400), "text": ("hanken-grotesk", 600), "bold": ("hanken-grotesk", 800)}

out = {}
for key, (name, weight) in FONTS.items():
    glyphs = {}
    for subset in ("latin", "latin-ext"):
        font = TTFont(f"{SRC}/{name}/files/{name}-{subset}-{weight}-normal.woff2")
        cmap, gs, upm = font.getBestCmap(), font.getGlyphSet(), font["head"].unitsPerEm
        for ch in CHARS:
            if ch in glyphs or ord(ch) not in cmap:
                continue
            g = cmap[ord(ch)]
            pen = SVGPathPen(gs, ntos=lambda v: f"{round(v)}")
            gs[g].draw(pen)
            glyphs[ch] = [round(gs[g].width * 1000 / upm), pen.getCommands()]
    out[key] = glyphs
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(OUT, os.path.getsize(OUT) // 1024, "KB")
