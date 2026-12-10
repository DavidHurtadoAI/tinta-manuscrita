"""Own kerning from the shapes: compare the white between two glyphs with the white
between their reference letters (n for lowercase, H for capitals), inside the zone that
matters for the pair. Calibrated against Lora's professional kerning."""
import numpy as np
from profiles import _FP

Y0, Y1, BAND = -300, 900, 10
NB = (Y1 - Y0) // BAND


def prof_glyph(draw, glyphset=None):
    """draw(pen) -> L, R per band"""
    fp = _FP(glyphset)
    draw(fp)
    L = np.full(NB, np.inf); R = np.full(NB, -np.inf)
    for x, y in fp.pts:
        i = int((y - Y0) // BAND)
        if 0 <= i < NB:
            L[i] = min(L[i], x); R[i] = max(R[i], x)
    return L, R


def zone_for(ca, cb):
    """zone (y0, y1) from the two characters' categories"""
    lc = any(c and (c.islower() or c in "ıȷ") for c in (ca, cb))
    return (0, 500) if lc else (0, 700)


def eff_gap(Ra, adv, Lb, zone, cap):
    i0, i1 = (zone[0] - Y0) // BAND, (zone[1] - Y0) // BAND
    best = None
    for d in (-1, 0, 1):
        g = adv + np.roll(Lb, d)[i0:i1] - Ra[i0:i1]
        g = np.where(np.isfinite(g), np.minimum(g, cap), cap)
        best = g if best is None else np.minimum(best, g)
    return float(best.mean())


def ref_of(c):
    if c.isupper():
        return "H"
    if c.islower():
        return "n"
    if c.isdigit():
        return "H"
    return c


def predict(chars, prof, adv, cap=180, s=0.6, base_of=lambda c: c):
    """prof[c] = (L, R), adv[c] = advance. Returns {(a, b): kern}"""
    out = {}
    for a in chars:
        for b in chars:
            z = zone_for(a, b)
            e = eff_gap(prof[a][1], adv[a], prof[b][0], z, cap)
            ra, rb = ref_of(a), ref_of(b)
            if ra not in prof or rb not in prof:
                continue
            er = eff_gap(prof[ra][1], adv[ra], prof[rb][0], z, cap)
            out[(a, b)] = s * (er - e)
    return out
