"""Fit a closed, densely sampled contour with few cubic Beziers (Schneider 1990),
with on-curve points at extremes and corners, as type designers draw them."""
import math
import numpy as np

MAX_ERR = 0.8


def _bez(ctrl, t):
    t = t[:, None]
    mt = 1 - t
    return mt ** 3 * ctrl[0] + 3 * mt * mt * t * ctrl[1] + 3 * mt * t * t * ctrl[2] + t ** 3 * ctrl[3]


def _bez_d1(ctrl, t):
    t = t[:, None]; mt = 1 - t
    return 3 * mt * mt * (ctrl[1] - ctrl[0]) + 6 * mt * t * (ctrl[2] - ctrl[1]) + 3 * t * t * (ctrl[3] - ctrl[2])


def _bez_d2(ctrl, t):
    t = t[:, None]; mt = 1 - t
    return 6 * mt * (ctrl[2] - 2 * ctrl[1] + ctrl[0]) + 6 * t * (ctrl[3] - 2 * ctrl[2] + ctrl[1])


def _chord(P):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return d / d[-1] if d[-1] > 0 else np.linspace(0, 1, len(P))


def _generate(P, u, t1, t2):
    p0, p3 = P[0], P[-1]
    b1 = 3 * u * (1 - u) ** 2
    b2 = 3 * u * u * (1 - u)
    A1 = t1[None, :] * b1[:, None]
    A2 = t2[None, :] * b2[:, None]
    C00 = np.sum(A1 * A1); C01 = np.sum(A1 * A2); C11 = np.sum(A2 * A2)
    base = _bez(np.array([p0, p0, p3, p3]), u)
    X = P - base
    X0 = np.sum(A1 * X); X1 = np.sum(A2 * X)
    det = C00 * C11 - C01 * C01
    seg = np.linalg.norm(p3 - p0)
    if abs(det) > 1e-12:
        a1 = (X0 * C11 - X1 * C01) / det
        a2 = (C00 * X1 - C01 * X0) / det
    else:
        a1 = a2 = seg / 3
    eps = 1e-6 * seg
    if a1 < eps or a2 < eps or a1 > 2 * seg or a2 > 2 * seg:
        a1 = a2 = seg / 3
    return np.array([p0, p0 + t1 * a1, p3 + t2 * a2, p3])


def _max_err(P, ctrl, u):
    d = np.linalg.norm(_bez(ctrl, u) - P, axis=1)
    i = int(np.argmax(d))
    return d[i], i


def _reparam(P, ctrl, u):
    q = _bez(ctrl, u) - P
    d1 = _bez_d1(ctrl, u); d2 = _bez_d2(ctrl, u)
    num = np.sum(q * d1, axis=1)
    den = np.sum(d1 * d1, axis=1) + np.sum(q * d2, axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        nu = np.where(np.abs(den) > 1e-12, u - num / den, u)
    nu = np.clip(nu, 0, 1)
    nu[0], nu[-1] = 0, 1
    if np.any(np.diff(nu) <= 0):
        return u
    return nu


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def fit_piece(P, t1, t2, err=MAX_ERR, depth=0):
    if len(P) == 2 or np.linalg.norm(P[-1] - P[0]) < 1e-6:
        d = np.linalg.norm(P[-1] - P[0]) / 3
        return [np.array([P[0], P[0] + t1 * d, P[-1] + t2 * d, P[-1]])]
    u = _chord(P)
    ctrl = _generate(P, u, t1, t2)
    e, split = _max_err(P, ctrl, u)
    if e < err:
        return [ctrl]
    if e < err * 6:
        for _ in range(6):
            u = _reparam(P, ctrl, u)
            ctrl = _generate(P, u, t1, t2)
            e, split = _max_err(P, ctrl, u)
            if e < err:
                return [ctrl]
    if depth > 40 or len(P) < 4:
        return [ctrl]
    split = min(max(split, 1), len(P) - 2)
    tc = _unit(P[split - 1] - P[split + 1])
    return fit_piece(P[:split + 1], t1, tc, err, depth + 1) + fit_piece(P[split:], -tc, t2, err, depth + 1)


def _splits(P):
    """indices of corners and of clear horizontal / vertical extremes"""
    n = len(P)
    idx = {}
    # corners
    k = 3
    for i in range(n):
        a = P[i] - P[i - k]; b = P[(i + k) % n] - P[i]
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na < 1e-9 or nb < 1e-9:
            continue
        c = np.dot(a, b) / (na * nb)
        if c < math.cos(math.radians(48)):
            idx[i] = ("corner", c)
    # keep only the sharpest of neighbouring corner candidates
    corners = sorted(idx)
    keep = {}
    for i in corners:
        best = min((j for j in corners if min((i - j) % n, (j - i) % n) <= k), key=lambda j: idx[j][1])
        keep[best] = "corner"
    # extremes
    W = 14
    for axis, kind in ((0, "x"), (1, "y")):
        v = P[:, axis]
        for i in range(n):
            win = np.array([v[(i + j) % n] for j in range(-W, W + 1)])
            if v[i] >= win.max() and v[i] - win.min() > 4 and v[i] > v[i - 1]:
                keep.setdefault(i, kind)
            elif v[i] <= win.min() and win.max() - v[i] > 4 and v[i] < v[i - 1]:
                keep.setdefault(i, kind)
    # avoid splits too close to each other
    out = []
    for i in sorted(keep):
        if out and i - out[-1][0] < 3:
            if keep[i] == "corner":
                out[-1] = (i, "corner")
            continue
        out.append((i, keep[i]))
    if len(out) >= 2 and (out[0][0] + n - out[-1][0]) < 3:
        out.pop()
    return out


def _tangent(P, i, kind, side):
    """side=+1: direction leaving the point forward; -1: backwards"""
    n = len(P)
    if kind == "x":                 # vertical tangent at a horizontal extreme
        d = P[(i + side * 2) % n] - P[i]
        return np.array([0.0, math.copysign(1.0, d[1] if abs(d[1]) > 1e-9 else 1.0)])
    if kind == "y":
        d = P[(i + side * 2) % n] - P[i]
        return np.array([math.copysign(1.0, d[0] if abs(d[0]) > 1e-9 else 1.0), 0.0])
    j = (i + side * 2) % n
    return _unit(P[j] - P[i])


def fit_contour(points, err=MAX_ERR):
    """points: closed list of (x, y). Returns start point and list of cubic segments (c1, c2, p)."""
    P = np.asarray(points, dtype=float)
    n = len(P)
    sp = _splits(P)
    if len(sp) < 2:
        sp = [(0, "corner"), (n // 2, "corner")]
    segs = []
    for a in range(len(sp)):
        i0, k0 = sp[a]
        i1, k1 = sp[(a + 1) % len(sp)]
        if i1 <= i0:
            piece = np.vstack([P[i0:], P[:i1 + 1]])
        else:
            piece = P[i0:i1 + 1]
        t1 = _tangent(P, i0, k0, +1)
        t2 = _tangent(P, i1, k1, -1)
        segs += fit_piece(piece, t1, t2, err)
    return segs
