"""Family-wide finishing: Windows clipping metrics from the real extremes of the whole
family, integer-ppem flag for hinted fonts, STAT table, and unhinted WOFF2 for the web.
usage: python3 finalize_family.py FONT1.ttf FONT2.ttf ..."""
import sys, math, os
from fontTools.ttLib import TTFont
from fontTools.otlLib.builder import buildStatTable

files = sys.argv[1:]
fonts = [TTFont(f) for f in files]
ymax = ymin = 0
for f in fonts:
    g = f["glyf"]
    for n in f.getGlyphOrder():
        gl = g[n]
        if gl.numberOfContours:
            gl.recalcBounds(g)
            ymax = max(ymax, gl.yMax); ymin = min(ymin, gl.yMin)
win_a, win_d = int(math.ceil(ymax / 10) * 10 + 10), int(math.ceil(-ymin / 10) * 10 + 10)
win_a = max(win_a, fonts[0]["OS/2"].sTypoAscender)
win_d = max(win_d, -fonts[0]["OS/2"].sTypoDescender)
print("usWin", win_a, win_d)
AXES = [
    dict(tag="wght", name="Weight", ordering=0,
         values=[dict(value=400, name="Regular", flags=0x2, linkedValue=700), dict(value=700, name="Bold")]),
    dict(tag="ital", name="Italic", ordering=1,
         values=[dict(value=0, name="Roman", flags=0x2, linkedValue=1), dict(value=1, name="Italic")]),
]
for f, fn in zip(fonts, files):
    bold = bool(f["OS/2"].fsSelection & 0x20); ital = bool(f["OS/2"].fsSelection & 0x01)
    w = dict(value=700, name="Bold") if bold else dict(value=400, name="Regular", flags=0x2, linkedValue=700)
    it = dict(value=1, name="Italic") if ital else dict(value=0, name="Roman", flags=0x2, linkedValue=1)
    AXES = [dict(tag="wght", name="Weight", ordering=0, values=[w]),
            dict(tag="ital", name="Italic", ordering=1, values=[it])]
    os2 = f["OS/2"]
    os2.usWinAscent, os2.usWinDescent = win_a, win_d
    ver = os.environ.get("VERSION")
    if ver:
        f["head"].fontRevision = float(ver)
        for r in f["name"].names:
            if r.nameID == 5:
                r.string = f"Version {float(ver):.3f}"
            elif r.nameID == 3:
                parts = r.toUnicode().split(";")
                parts[0] = f"{float(ver):.3f}"
                r.string = ";".join(parts)
    if "meta" not in f:                 # design / supported languages: Latin script
        from fontTools.ttLib import newTable
        m = newTable("meta"); m.data = {"dlng": "Latn", "slng": "Latn"}
        f["meta"] = m
    if "fpgm" in f:
        f["head"].flags |= 1 << 3
    f["name"].names = [r for r in f["name"].names if r.platformID != 1]
    buildStatTable(f, AXES, elidedFallbackName=2, macNames=False)
    f.save(fn)
    # web version: same font without hinting
    w = TTFont(fn)
    for t in ["fpgm", "prep", "cvt ", "gasp"]:
        if t in w:
            del w[t]
    for n in w.getGlyphOrder():
        gl = w["glyf"][n]
        if hasattr(gl, "program"):
            gl.program.fromBytecode(b"")
    w["head"].flags &= ~(1 << 3)
    w.flavor = "woff2"
    w.save(fn.replace(".ttf", ".woff2"))
    print("ok", fn)
