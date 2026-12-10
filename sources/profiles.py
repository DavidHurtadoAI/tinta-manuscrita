"""Left/right ink profiles of glyphs in 10-unit horizontal bands."""
import math
import numpy as np
from fontTools.pens.basePen import BasePen

BAND = 10
Y0, Y1 = -340, 1040
NB = (Y1 - Y0) // BAND


class _FP(BasePen):
    def __init__(s, gs):
        super().__init__(gs); s.pts = []; s.cur = None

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

    def _curveToOne(s, q1, q2, q3): s._lineTo(q3)

    def _closePath(s): pass


def profile(gs, name):
    L = np.full(NB, np.inf); R = np.full(NB, -np.inf)
    fp = _FP(gs); gs[name].draw(fp)
    for x, y in fp.pts:
        i = int((y - Y0) // BAND)
        if 0 <= i < NB:
            L[i] = min(L[i], x); R[i] = max(R[i], x)
    return L, R


def envelope(gs, names):
    Ls, Rs = zip(*[profile(gs, n) for n in names])
    return np.min(Ls, axis=0), np.max(Rs, axis=0)


def min_gap(Ra, adv, Lb):
    g = np.inf
    for d in (-1, 0, 1):
        gap = (adv + np.roll(Lb, d)) - Ra
        gap = gap[np.isfinite(gap)]
        if gap.size:
            g = min(g, float(gap.min()))
    return g
