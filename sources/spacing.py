"""Own spacing from the shapes (area method, in the spirit of HT Letterspacer).
For each side the white needed is K minus the average depth of the profile inside the
zone (depth capped at D), so straight sides get more room and round or open sides less."""
import numpy as np
from profiles import _FP

BAND = 5


def _profile(glyph, z0, z1, slant=0.0):
    fp = _FP(None)
    glyph.draw(fp, None)
    if slant:
        fp.pts = [(x - slant * y, y) for x, y in fp.pts]
    nb = int((z1 - z0) // BAND)
    L = np.full(nb, np.inf); R = np.full(nb, -np.inf)
    for x, y in fp.pts:
        i = int((y - z0) // BAND)
        if 0 <= i < nb:
            L[i] = min(L[i], x); R[i] = max(R[i], x)
    return L, R


def sides(glyph, zone, depth, slant=0.0):
    """slant: tan of the italic angle; measured upright, values valid at y=0"""
    z0, z1 = zone
    L, R = _profile(glyph, z0, z1, slant)
    ok = np.isfinite(L)
    if not ok.any():
        return None
    xmin, xmax = L[ok].min(), R[ok].max()
    dl = np.where(ok, np.minimum(L - xmin, depth), depth)
    dr = np.where(ok, np.minimum(xmax - R, depth), depth)
    return xmin, xmax, float(dl.mean()), float(dr.mean())


ZONES = {"lc": (0, 500), "uc": (0, 700), "fig": (0, 700)}
DEPTH = {"lc": 95, "uc": 130, "fig": 130}
