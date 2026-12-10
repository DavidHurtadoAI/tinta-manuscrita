"""Automatic checks: broken/odd variants and colliding letter pairs.
usage: python3 audit.py FONT.ttf"""
import sys, math
import numpy as np
import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

FN = sys.argv[1]
f = TTFont(FN)
gs = f.getGlyphSet()
order = f.getGlyphOrder()
cmap = f.getBestCmap()
hm = f["hmtx"]


def gpath(name):
    p = pathops.Path()
    gs[name].draw(p.getPen())
    return p


# ---------------------------------------------------------- 1. variants
print("== variantes raras (referencia: dibujo limpio sin variación) ==")
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import pen as _pen
from glyph_sets import GLYPHS as _G, LIGATURES as _L
_ALL = dict(_G); _ALL.update(_L)
bases = [n for n in order if "." not in n and n != ".notdef"]
for b in bases:
    vs = [b] + [n for n in (b + ".alt1", b + ".alt2", b + ".alt3") if n in gs]
    st = _ALL.get(b)
    ref = None
    if isinstance(st, list):
        cg = _pen.render_glyph(st)
        cp_ = pathops.Path(); cg.draw(cp_.getPen(), None)
        ref = len(list(cp_.contours))
    info = []
    for n in vs:
        p = gpath(n)
        cs = list(p.contours)
        areas = [abs(c.area) for c in cs]
        info.append((n, len(cs), abs(p.area), min(areas) if areas else 0))
    if not info or info[0][2] == 0:
        continue
    nc0, a0 = (ref if ref is not None else info[0][1]), info[0][2]
    for n, nc, a, amin in info:
        msg = []
        if nc != nc0:
            msg.append(f"contornos {nc} (base {nc0})")
        if abs(a / a0 - 1) > 0.12:
            msg.append(f"área {a / a0:.2f}")
        if amin < 400:
            msg.append(f"mota de {amin:.0f}")
        if msg:
            print(" ", n, "; ".join(msg))

# ---------------------------------------------------------- 2. profiles
BAND = 10
Y0, Y1 = -320, 1000
NB = (Y1 - Y0) // BAND


def profiles(name):
    p = gpath(name)
    L = np.full(NB, np.inf); R = np.full(NB, -np.inf)
    pts = []
    for c in p.contours:
        for seg in c.segments:
            for q in seg[1]:
                pts.append(q)
    # dense sampling through the outline via flattening
    from fontTools.pens.basePen import BasePen

    class FP(BasePen):
        def __init__(s):
            super().__init__(None); s.pts = []; s.cur = None
        def _moveTo(s, q): s.cur = q; s.pts.append(q)
        def _lineTo(s, q):
            a = s.cur
            n = max(1, int(math.dist(a, q) / 4))
            s.pts += [(a[0] + (q[0] - a[0]) * i / n, a[1] + (q[1] - a[1]) * i / n) for i in range(1, n + 1)]
            s.cur = q
        def _qCurveToOne(s, q1, q2):
            a = s.cur
            n = max(2, int((math.dist(a, q1) + math.dist(q1, q2)) / 4))
            for i in range(1, n + 1):
                t = i / n
                s.pts.append(((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * q1[0] + t * t * q2[0],
                              (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * q1[1] + t * t * q2[1]))
            s.cur = q2
        def _curveToOne(s, q1, q2, q3):
            s._lineTo(q3)
        def _closePath(s): pass
    fp = FP(); gs[name].draw(fp)
    for x, y in fp.pts:
        i = int((y - Y0) // BAND)
        if 0 <= i < NB:
            L[i] = min(L[i], x); R[i] = max(R[i], x)
    return L, R


PROF = {}


def prof(n):
    if n not in PROF:
        PROF[n] = profiles(n)
    return PROF[n]


face = hb.Face(hb.Blob.from_file_path(FN)); hbf = hb.Font(face)


def kern(a, b):
    buf = hb.Buffer(); buf.add_str(a + b); buf.guess_segment_properties()
    hb.shape(hbf, buf, {"calt": False, "liga": False})
    return buf.glyph_positions[0].x_advance - hm[cmap[ord(a)]][0]


chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,;:!?¿¡'\"‘’“”«»()-–—/&@ñçáéíóú"
chars = [c for c in chars if ord(c) in cmap]
print("== parejas que se tocan (hueco mínimo < 10 unidades, en alguna combinación de variantes) ==")
bad = []
for a in chars:
    na = cmap[ord(a)]
    va = [na] + [na + s for s in (".alt1", ".alt2", ".alt3") if na + s in gs]
    for b in chars:
        nb = cmap[ord(b)]
        vb = [nb] + [nb + s for s in (".alt1", ".alt2", ".alt3") if nb + s in gs]
        k = kern(a, b)
        adv = hm[na][0] + k
        worst = 1e9
        for x in va:
            _, Ra = prof(x)
            for y in vb:
                Lb, _ = prof(y)
                # compare each band with neighbours to catch diagonals
                g = np.inf
                for d in (-1, 0, 1):
                    Lbs = np.roll(Lb, d)
                    gap = (adv + Lbs) - Ra
                    gap = gap[np.isfinite(gap)]
                    if gap.size:
                        g = min(g, gap.min())
                worst = min(worst, g)
        if worst < 10:
            bad.append((worst, a + b, k))
bad.sort()
for w, pr, k in bad:
    print(f"  {pr!r}: hueco {w:.0f}  (kern {k})")
print("total", len(bad))
