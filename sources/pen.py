"""Broad-nib pen engine: skeleton strokes -> inked outline (TrueType quadratic).

A glyph is a list of Stroke objects. Each stroke is a path of skeleton points
(pen centre line) drawn with an elliptical broad nib held at a fixed angle,
so thick/thin contrast comes from the stroke direction, like a real pen.
Hand variation acts on the skeleton (shape) and on the pen (angle, width,
pressure), then a light ink pass acts on the outline.
"""
import math, random, zlib
import pathops
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
import fit as _fit

NIB_W = 100.0     # nib width (font units)
NIB_T = 26.0      # nib thickness
NIB_ANG = 22.0    # pen angle, degrees

HAND = dict(
    skel_amp=7.0, skel_lmin=280, skel_lmax=560,   # shape wobble of the skeleton
    stroke_jit=4.0,                                # each stroke placed a bit off
    ang_jit=3.0, w_jit=0.04, p_jit=0.08,           # pen angle / width / pressure
    rot=0.8, slant=1.2, dy=6.0, scale=0.015,       # whole letter
    trem_amp=0.8, trem_lmin=60, trem_lmax=120,     # edge tremble
    bleed_amp=0.5, bleed_lmin=20, bleed_lmax=40,   # ink edge
    smooth=1.1, step=6.0,
    fit=True, fit_err=2.2,                        # clean contours: fitted curves, points at extremes
    base_slant=0.0,                               # italic angle (degrees)
    skel_sx=1.0, skel_sy=1.0, skel_yoff=0.0,      # weight compensation of the skeleton
    small_ring_w=1.0,                             # pen factor for small closed loops (bold %, ¤, °)
)


class Stroke:
    def __init__(self, pts, w=1.0, t=1.0, ang=None, p=(0.92, 0.92), closed=False):
        self.pts = [tuple(p_) for p_ in pts]
        self.w, self.t, self.ang, self.p, self.closed = w, t, ang, p, closed

    def moved(self, dx=0, dy=0, sx=1, sy=1, pen_scale=None):
        pts = []
        for q in self.pts:
            x, y = q[0] * sx + dx, q[1] * sy + dy
            pts.append((x, y, "c") if len(q) > 2 else (x, y))
        k = pen_scale if pen_scale is not None else (((sx + sy) / 2) ** 0.7 if (sx, sy) != (1, 1) else 1)
        return Stroke(pts, self.w * k, self.t * (0.5 + 0.5 * k), self.ang, self.p, self.closed)

    def mapped(self, fn):
        pts = []
        for q in self.pts:
            x, y = fn(q[0], q[1])
            pts.append((x, y, "c") if len(q) > 2 else (x, y))
        return Stroke(pts, self.w, self.t, self.ang, self.p, self.closed)


def S(*pts, **kw):
    return Stroke(pts, **kw)


def C(x, y):
    """corner point"""
    return (x, y, "c")


def arc(cx, cy, rx, ry, a0, a1, n=None):
    """points on an ellipse from angle a0 to a1 (degrees, 90 = top), either direction"""
    if n is None:
        n = max(3, int(abs(a1 - a0) / 18) + 1)
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


class Field:
    def __init__(self, rng, amp, lmin, lmax, n=5):
        self.w = []
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            k = 2 * math.pi / rng.uniform(lmin, lmax)
            self.w.append((k * math.cos(a), k * math.sin(a), rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 1.0)))
        self.amp = amp / math.sqrt(sum(w[3] ** 2 for w in self.w) / 2) if amp else 0

    def __call__(self, x, y):
        if not self.amp:
            return 0.0
        return self.amp * sum(m * math.sin(kx * x + ky * y + ph) for kx, ky, ph, m in self.w)


# ---------------------------------------------------------------- geometry
def _catmull(p0, p1, p2, p3, n):
    def tj(ti, a, b):
        return ti + max(math.dist(a, b), 1e-3) ** 0.5
    t0 = 0.0; t1 = tj(t0, p0, p1); t2 = tj(t1, p1, p2); t3 = tj(t2, p2, p3)
    out = []
    for i in range(1, n + 1):
        t = t1 + (t2 - t1) * i / n
        def lerp(a, b, ta, tb):
            return tuple((tb - t) / (tb - ta) * u + (t - ta) / (tb - ta) * v for u, v in zip(a, b))
        a1 = lerp(p0, p1, t0, t1); a2 = lerp(p1, p2, t1, t2); a3 = lerp(p2, p3, t2, t3)
        b1 = lerp(a1, a2, t0, t2); b2 = lerp(a2, a3, t1, t3)
        out.append(lerp(b1, b2, t1, t2))
    return out


def sample_path(pts, closed=False, res=4.0):
    """pts: list of (x,y) or (x,y,'c'). Returns dense polyline."""
    if closed:
        P = [q[:2] for q in pts]
        n = len(P)
        out = [P[0]]
        for i in range(n):
            p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
            m = max(2, int(math.dist(p1, p2) / res))
            out += _catmull(p0, p1, p2, p3, m)
        return out
    runs, cur = [], [pts[0][:2]]
    for q in pts[1:]:
        cur.append(q[:2])
        if len(q) > 2 and q[2] == "c":
            runs.append(cur); cur = [q[:2]]
    runs.append(cur)
    out = [runs[0][0]]
    for run in runs:
        if len(run) < 2:
            continue
        if len(run) == 2:
            a, b = run
            m = max(2, int(math.dist(a, b) / res))
            out += [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(1, m + 1)]
            continue
        ext = [tuple(2 * u - v for u, v in zip(run[0], run[1]))] + run + [tuple(2 * u - v for u, v in zip(run[-1], run[-2]))]
        for i in range(1, len(ext) - 2):
            m = max(2, int(math.dist(ext[i], ext[i + 1]) / res))
            out += _catmull(ext[i - 1], ext[i], ext[i + 1], ext[i + 2], m)
    return out


def _hull(points):
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


_UNIT = [(math.cos(2 * math.pi * i / 18), math.sin(2 * math.pi * i / 18)) for i in range(18)]


def _nib(x, y, w, t, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    a, b = w / 2, t / 2
    return [(x + a * u * ca - b * v * sa, y + a * u * sa + b * v * ca) for u, v in _UNIT]


def _smooth01(e0, e1, x):
    if e1 == e0:
        return 1.0
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def ink_stroke(path, poly, w, t, ang_deg, p, jit_ang=None):
    n = len(poly)
    if n < 2:
        poly = poly + [(poly[0][0] + 0.5, poly[0][1])]
        n = 2
    L = [0.0]
    for i in range(1, n):
        L.append(L[-1] + math.dist(poly[i - 1], poly[i]))
    tot = L[-1] or 1.0
    nibs = []
    for i, q in enumerate(poly):
        u = L[i] / tot
        f = (p[0] + (1 - p[0]) * _smooth01(0, 0.22, u)) * (p[1] + (1 - p[1]) * (1 - _smooth01(0.78, 1, u)))
        a = ang_deg + (jit_ang(u) if jit_ang else 0)
        nibs.append(_nib(q[0], q[1], w * f, t * (0.85 + 0.15 * f), math.radians(a)))
    for i in range(n - 1):
        h = _hull(nibs[i] + nibs[i + 1])
        if len(h) >= 3:
            path.append(h)


# ---------------------------------------------------------------- outline post-pass
class _Flatten(BasePen):
    def __init__(self, step):
        super().__init__(None); self.step = step; self.contours = []; self.cur = None

    def _pt(self): return self.cur[-1]

    def _add(self, fn, L, end):
        m = max(1, int(math.ceil(L / self.step)))
        for i in range(1, m):
            self.cur.append(fn(i / m))
        self.cur.append(end)

    def _moveTo(self, p): self.cur = [p]

    def _lineTo(self, p):
        a = self._pt(); self._add(lambda s: (a[0] + (p[0] - a[0]) * s, a[1] + (p[1] - a[1]) * s), math.dist(a, p), p)

    def _qCurveToOne(self, p1, p2):
        a = self._pt()
        self._add(lambda s: tuple((1 - s) ** 2 * u + 2 * (1 - s) * s * v + s * s * w for u, v, w in zip(a, p1, p2)),
                  math.dist(a, p1) + math.dist(p1, p2), p2)

    def _curveToOne(self, p1, p2, p3):
        a = self._pt()
        self._add(lambda s: tuple((1 - s) ** 3 * u + 3 * (1 - s) ** 2 * s * v + 3 * (1 - s) * s * s * w + s ** 3 * z
                                  for u, v, w, z in zip(a, p1, p2, p3)),
                  math.dist(a, p1) + math.dist(p1, p2) + math.dist(p2, p3), p3)

    def _closePath(self):
        if math.dist(self._pt(), self.cur[0]) > 0.5:
            self._lineTo(self.cur[0])
        self.cur.pop(); self.contours.append(self.cur); self.cur = None

    _endPath = _closePath


def _kernel(sigma):
    r = max(1, int(math.ceil(sigma * 2.5)))
    k = [math.exp(-(i * i) / (2 * sigma * sigma)) for i in range(-r, r + 1)]
    s = sum(k)
    return [v / s for v in k], r


def _jiggle(p, k, mag=0.03):
    q = pathops.Path()
    pen = q.getPen()
    r = random.Random(k)
    p.draw(_JigglePen(pen, r, mag))
    return q


class _JigglePen:
    def __init__(self, pen, r, mag=0.03):
        self.pen, self.r, self.mag = pen, r, mag

    def _j(self, pt):
        m = self.mag
        return (pt[0] + self.r.uniform(-m, m), pt[1] + self.r.uniform(-m, m))

    def moveTo(self, p): self.pen.moveTo(self._j(p))
    def lineTo(self, p): self.pen.lineTo(self._j(p))
    def qCurveTo(self, *ps): self.pen.qCurveTo(*[self._j(p) if p else p for p in ps])
    def curveTo(self, *ps): self.pen.curveTo(*[self._j(p) for p in ps])
    def closePath(self): self.pen.closePath()
    def endPath(self): self.pen.endPath()


def _simp(p):
    for k in range(6):
        try:
            q = _jiggle(p, k) if k else pathops.Path(p)
            q.simplify(clockwise=True)
            return q
        except pathops.PathOpsError:
            continue
    raise


def _tree(paths):
    paths = [p for p in paths]
    if not paths:
        return pathops.Path()
    while len(paths) > 1:
        nxt = []
        for i in range(0, len(paths), 2):
            if i + 1 < len(paths):
                a, b = paths[i], paths[i + 1]
                for k, mag in enumerate([0, 0.02, 0.1, 0.4]):
                    try:
                        nxt.append(pathops.op(a, b if mag == 0 else _jiggle(b, k, mag), pathops.PathOp.UNION,
                                              clockwise=True))
                        break
                    except pathops.PathOpsError:
                        continue
                else:
                    nxt.append(a)
            else:
                nxt.append(paths[i])
        paths = nxt
    return paths[0]


def _stroke_outline(path, bound):
    try:
        q = pathops.Path(path)
        q.simplify(clockwise=True)
        if abs(q.area) <= bound:
            return q
    except pathops.PathOpsError:
        pass
    return _tree(list(path.contours))


def _union_checked(outlines):
    areas = [abs(o.area) for o in outlines]
    allp = pathops.Path()
    for o in outlines:
        allp.addPath(o)
    try:
        q = pathops.Path(allp)
        q.simplify(clockwise=True)
        a = abs(q.area)
        if a <= sum(areas) * 1.001 + 1 and a >= max(areas) * 0.999 - 1:
            return q
    except pathops.PathOpsError:
        pass
    return _tree(outlines)


def _union(paths):
    allp = pathops.Path()
    for p in paths:
        allp.addPath(p)
    for k, mag in enumerate([0, 0.02, 0.05, 0.1, 0.2, 0.4, 0.8]):
        try:
            q = pathops.Path(allp) if mag == 0 else _jiggle(allp, k, mag)
            q.simplify(clockwise=True)
            return q
        except pathops.PathOpsError:
            continue
    acc = None
    for p in paths:
        q = _simp(p)
        if acc is None:
            acc = q
            continue
        for k in range(6):
            try:
                acc = pathops.op(acc, q if k == 0 else _jiggle(q, k), pathops.PathOp.UNION, clockwise=True)
                break
            except pathops.PathOpsError:
                continue
    return acc or pathops.Path()


def _resample(ring, step):
    """uniform resampling by arc length"""
    pts = list(ring)
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    n = len(pts)
    seg = [math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)]
    total = sum(seg)
    m = max(8, int(round(total / step)))
    d = total / m
    out, i, acc, t = [], 0, 0.0, 0.0
    for k in range(m):
        target = k * d
        while acc + seg[i] < target and i < n - 1:
            acc += seg[i]; i += 1
        u = (target - acc) / seg[i] if seg[i] else 0
        a, b = pts[i], pts[(i + 1) % n]
        out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


def _shapely_union(hulls, step):
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union
    polys = [Polygon(h) for h in hulls]
    u = unary_union(polys)
    geoms = getattr(u, "geoms", [u])
    out = []
    for g in geoms:
        if g.is_empty or g.area < 40:
            continue
        g = orient(g, sign=-1.0)          # exterior clockwise (TrueType), holes counter-clockwise
        out.append(_resample(g.exterior.coords, step))
        for hole in g.interiors:
            if Polygon(hole).area > 40:
                out.append(_resample(hole.coords, step))
    return out


# Designed alternates: each alternate has a coherent tendency (like writing the same
# letter a few times), plus a little per-letter variation around it.
STYLE = {
    1: dict(slant=1.1, sx=0.985, sy=1.0, dy=4, term=16, serif=0.88, bar_dy=9, w=1.0, ang=-1.5),
    2: dict(slant=-0.9, sx=1.02, sy=0.99, dy=-4, term=-4, serif=1.12, bar_dy=-8, w=1.035, ang=1.5),
    3: dict(slant=0.5, sx=1.0, sy=1.02, dy=2, term=8, serif=1.0, bar_dy=4, w=0.97, ang=0.0),
}


def design_for(name, v, strength=1.0):
    if not v:
        return None
    r = random.Random(zlib.crc32(f"{name}/design/{v}".encode()))
    b = STYLE[v]
    k = strength
    return dict(
        slant=(b["slant"] + r.uniform(-0.6, 0.6)) * k,
        sx=1 + (b["sx"] - 1 + r.uniform(-0.008, 0.008)) * k,
        sy=1 + (b["sy"] - 1 + r.uniform(-0.006, 0.006)) * k,
        dy=(b["dy"] + r.uniform(-3, 3)) * k,
        term=b["term"] * k, term_jit=7 * k,
        serif=1 + (b["serif"] - 1) * k, serif_jit=0.07 * k,
        bar_dy=b["bar_dy"] * k, bar_jit=4 * k,
        dot=(r.uniform(-14, 14) * k, r.uniform(-9, 9) * k),
        w=1 + (b["w"] - 1) * k, ang=b["ang"] * k,
        seed=f"{name}/design/{v}",
    )


def _apply_design(strokes, d):
    """Change the skeleton the way a second writing of the letter would."""
    r = random.Random(zlib.crc32(d["seed"].encode()) ^ 0x5A5A)
    allp = [q for st in strokes for q in st.pts]
    cx = (min(q[0] for q in allp) + max(q[0] for q in allp)) / 2
    out = []
    for st in strokes:
        pts = [list(q) for q in st.pts]
        xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
        wdt, hgt = max(xs) - min(xs), max(ys) - min(ys)
        if st.t >= 2.0 and wdt < 60 and hgt < 60:                      # dots
            for q in pts:
                q[0] += d["dot"][0]; q[1] += d["dot"][1]
        elif hgt < 40 and len(pts) >= 2:                                # serifs, feet, bars
            mx = (min(xs) + max(xs)) / 2
            if wdt < 260:
                f = d["serif"] + r.uniform(-d["serif_jit"], d["serif_jit"])
                dyy = r.uniform(-4, 4)
            else:
                f = 1 + r.uniform(-0.04, 0.04)
                dyy = d["bar_dy"] + r.uniform(-d["bar_jit"], d["bar_jit"])
                # only lift real crossbars, not the baseline / top strokes
                if min(ys) < 60 or max(ys) > 660:
                    dyy *= 0.3
                elif 460 < min(ys) < 520:
                    dyy *= 0.6
            for q in pts:
                q[0] = mx + (q[0] - mx) * f
                q[1] += dyy
        elif not st.closed and len(pts) >= 2:                           # terminals
            for i0, i1 in ((0, 1), (-1, -2)):
                a, b = pts[i0], pts[i1]
                L = math.dist(a[:2], b[:2]) or 1
                vertical = abs(a[0] - b[0]) < 0.2 * L
                if vertical and (a[1] < 50 or a[1] > 640 or -270 < a[1] < -190):
                    continue           # stem ends hide inside serifs: leave them
                e = d["term"] + r.uniform(-d["term_jit"], d["term_jit"])
                e = max(-6, min(24, e))
                a[0] += (a[0] - b[0]) / L * e
                a[1] += (a[1] - b[1]) / L * e
        out.append(Stroke([tuple(q) for q in pts], st.w * d["w"], st.t,
                          (st.ang + d["ang"]) if st.ang is not None else None, st.p, st.closed))
        if st.ang is None:
            out[-1]._dang = d["ang"]
    sl = math.tan(math.radians(d["slant"]))
    res = []
    for st in out:
        res.append(st.mapped(lambda x, y: (cx + (x - cx) * d["sx"] + sl * y, y * d["sy"] + d["dy"])))
        res[-1]._dang = getattr(st, "_dang", 0.0)
    return res


def render_glyph(strokes, seed=None, hand=None, shift=0.0, design=None):
    """strokes -> TTGlyph. seed None = clean (no hand variation)."""
    H = dict(HAND)
    if hand:
        H.update(hand)
    if H["skel_sx"] != 1.0 or H["skel_sy"] != 1.0 or H["skel_yoff"]:
        allp = [q for st in strokes for q in st.pts]
        cx0 = (min(q[0] for q in allp) + max(q[0] for q in allp)) / 2
        strokes = [st.mapped(lambda x, y: (cx0 + (x - cx0) * H["skel_sx"], H["skel_yoff"] + y * H["skel_sy"]))
                   for st in strokes]
    if design:
        strokes = _apply_design(strokes, design)
    clean = seed is None
    tslant = math.tan(math.radians(H["base_slant"]))
    rng = random.Random(0 if clean else zlib.crc32(str(seed).encode()))
    amp = 0 if clean else 1
    fx = Field(rng, H["skel_amp"] * amp, H["skel_lmin"], H["skel_lmax"])
    fy = Field(rng, H["skel_amp"] * amp, H["skel_lmin"], H["skel_lmax"])
    rot = math.radians(rng.uniform(-H["rot"], H["rot"]) * amp)
    sl = math.tan(math.radians(rng.uniform(-H["slant"], H["slant"]) * amp))
    gdy = rng.uniform(-H["dy"], H["dy"]) * amp
    sc = 1 + rng.uniform(-H["scale"], H["scale"]) * amp
    gang = rng.uniform(-H["ang_jit"], H["ang_jit"]) * amp
    gw = 1 + rng.uniform(-H["w_jit"], H["w_jit"]) * amp
    cr, sr = math.cos(rot), math.sin(rot)

    def xf(x, y):
        x2, y2 = x + fx(x, y), y + fy(x, y)
        x2 = x2 + sl * (y2 - 250)
        x2, y2 = (x2 - 250) * sc, (y2 - 250) * sc
        X_, Y_ = x2 * cr - y2 * sr + 250 + shift, x2 * sr + y2 * cr + 250 + gdy
        return X_ + tslant * Y_, Y_

    hulls = []
    for st in strokes:
        path = hulls
        ox, oy = (rng.uniform(-1, 1) * H["stroke_jit"] * amp, rng.uniform(-1, 1) * H["stroke_jit"] * amp)
        pts = []
        for q in st.pts:
            x, y = xf(q[0] + ox, q[1] + oy)
            pts.append((x, y, "c") if len(q) > 2 else (x, y))
        poly = sample_path(pts, st.closed)
        sa = (st.ang if st.ang is not None else NIB_ANG + getattr(st, "_dang", 0.0)) + gang + rng.uniform(-1.5, 1.5) * amp
        sw = NIB_W * st.w * gw * (1 + rng.uniform(-0.03, 0.03) * amp)
        if st.closed and H["small_ring_w"] != 1.0:
            xs_ = [q[0] for q in st.pts]
            if max(xs_) - min(xs_) < 270:
                sw *= H["small_ring_w"]
        pp = tuple(min(1.0, max(0.2, v + rng.uniform(-H["p_jit"], H["p_jit"]) * amp)) for v in st.p)
        ph = rng.uniform(0, 6.28)
        jit = (lambda u, ph=ph: 2.0 * math.sin(ph + u * 4.0)) if not clean else None
        ink_stroke(path, poly, sw, NIB_T * st.t, sa, pp, jit)
    contours = _shapely_union(hulls, H["step"])

    tr = Field(rng, H["trem_amp"] * amp, H["trem_lmin"], H["trem_lmax"], n=6)
    bl = Field(rng, H["bleed_amp"] * amp, H["bleed_lmin"], H["bleed_lmax"], n=7)
    ker, kr = _kernel(H["smooth"])
    out = TTGlyphPen(None)
    for pts in contours:
        n = len(pts)
        if n < 4:
            continue
        moved = []
        for i, p in enumerate(pts):
            a, b = pts[i - 1], pts[(i + 1) % n]
            tx, ty = b[0] - a[0], b[1] - a[1]
            tl = math.hypot(tx, ty) or 1
            off = tr(*p) + bl(*p)
            moved.append((p[0] - ty / tl * off, p[1] + tx / tl * off))
        sm = []
        for i in range(n):
            sx_ = sy_ = 0.0
            for j, kw in enumerate(ker):
                q = moved[(i + j - kr) % n]
                sx_ += kw * q[0]; sy_ += kw * q[1]
            sm.append((sx_, sy_))
        ar = 0.5 * sum(sm[i - 1][0] * sm[i][1] - sm[i][0] * sm[i - 1][1] for i in range(len(sm)))
        if abs(ar) < 150:
            continue
        if H.get("fit", True):
            segs = _fit.fit_contour(sm, H.get("fit_err", 2.2))
            qp = Cu2QuPen(out, max_err=0.5, reverse_direction=False)
            qp.moveTo(tuple(segs[0][0]))
            for c in segs:
                qp.curveTo(tuple(c[1]), tuple(c[2]), tuple(c[3]))
            qp.closePath()
            continue
        clean_pts = [(round(x), round(y)) for x, y in sm]
        clean_pts = [q for k_, q in enumerate(clean_pts) if k_ == 0 or q != clean_pts[k_ - 1]]
        if clean_pts[-1] == clean_pts[0]:
            clean_pts.pop()
        if len(clean_pts) < 4:
            continue
        a, b = clean_pts[-1], clean_pts[0]
        st = ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
        out.moveTo(st)
        out.qCurveTo(*clean_pts, st)
        out.closePath()
    return out.glyph()
