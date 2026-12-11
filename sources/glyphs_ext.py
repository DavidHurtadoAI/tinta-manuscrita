"""Latin Extended-A, extra symbols and spacing accents."""
import math
import pathops
from pen import S, C, arc, render_glyph
from glyphs_lc import LC, foot, top_serif, entry, dot, O, ring, arch, X, A, D, UPY, BX
from glyphs_lc import ITALIC as _ITALIC0
from glyphs_uc import UC, ts, stem
from glyphs_sym import MARK, EX, P, COMMA, mv, mirror, rot180, CX as _CX

CAP = 700
INT = pathops.PathOp.INTERSECTION


def _band(strokes, y0, y1):
    g = render_glyph(strokes)
    p = pathops.Path()
    g.draw(p.getPen(), None)
    r = pathops.Path(); pen = r.getPen()
    pen.moveTo((-2000, y0)); pen.lineTo((-2000, y1)); pen.lineTo((3000, y1)); pen.lineTo((3000, y0)); pen.closePath()
    s = pathops.op(p, r, INT)
    return s.bounds


_cache = {}


def anchor(base, kind):
    key = (base, kind)
    if key in _cache:
        return _cache[key]
    st = BASES[base]
    upper = base[0].isupper()
    if kind == "top":
        y0, y1 = ((CAP - 120, CAP + 30) if upper else (X - 120, X + 40))
        b = _band(st, y0, y1)
        v = (b[0] + b[2]) / 2
    elif kind == "bottom":
        b = _band(st, -15, 70)
        v = (b[0] + b[2]) / 2
    elif kind == "ogonek":
        b = _band(st, -15, 60)
        v = b[2] - 48
        if base == "U":
            v = (b[0] + b[2]) / 2 + 45
    _cache[key] = v
    return v


# extra marks
MARK["caron"] = [S((-70, 112), C(0, 5), (70, 112), w=0.66, p=(0.8, 0.8))]
MARK["breve"] = [S((-68, 112), (-58, 66), (-32, 32), (0, 22), (32, 32), (58, 66), (68, 112), w=0.62, p=(0.7, 0.7))]
MARK["dotaccent"] = [dot(0, 40)]
MARK["hungarumlaut"] = mv(MARK["acute"], -40 - 9 * BX, 0, 0.9, 0.95) + mv(MARK["acute"], 44 + 9 * BX, 0, 0.9, 0.95)
OGONEK = [S((12, 22), (-28, -40), (-18, -102), (28, -128), (66, -116), w=0.62, p=(0.95, 0.6))]
COMMA_BELOW = mv(COMMA, -110, -118 - 22 * BX, 0.95, 0.95)
COMMA_TURNED = rot180(mv(COMMA, -110, 0, 0.9, 0.9), 0, 50)
VCARON = mv(COMMA, -110, 0, 0.95, 0.95)  # origin at its dot

BASES = dict(LC)
BASES.update(UC)
BASES["dotlessj"] = LC["dotlessj"]

G = {}


def top(base, mark, name):
    upper = base[0].isupper()
    x = anchor(base, "top")
    if base == "g":
        x = 255
    if upper:
        G[name] = BASES[base] + mv(MARK[mark], x, (805 if base == "A" else 785) + UPY, 1, 0.82)
    else:
        G[name] = BASES[base] + mv(MARK[mark], x, 580 + UPY)


def below(base, marks, name):
    x = anchor(base, "bottom")
    G[name] = BASES[base] + mv(marks, x, -14 if base[0].isupper() else 0)


TOPS = {
    "macron": "A a E e I dotlessi O o U u",
    "breve": "A a E e G g I dotlessi O o U u",
    "acute": "C c L N n R r S s W w Z z",
    "circumflex": "C c G g J dotlessj S s W w Y y",
    "dotaccent": "C c E e G g Z z",
    "caron": "C c D E e N n R r S s T Z z",
    "tilde": "I dotlessi U u",
    "ring": "U u",
    "hungarumlaut": "O o U u",
    "grave": "W w Y y",
    "dieresis": "W w",
}
NAME = {"dotlessi": "i", "dotlessj": "j"}
for mark, bases in TOPS.items():
    for b in bases.split():
        top(b, mark, NAME.get(b, b) + mark)
G["Idotaccent"] = UC["I"] + mv(MARK["dotaccent"], anchor("I", "top"), 785 + UPY, 1, 0.82)
G["Ydieresis"] = UC["Y"] + mv(MARK["dieresis"], anchor("Y", "top"), 785 + UPY, 1, 0.82)
# ascender letters
G["hcircumflex"] = LC["h"] + mv(MARK["circumflex"], 145, 818 + UPY, 1, 0.82)
G["Hcircumflex"] = UC["H"] + mv(MARK["circumflex"], 390, 785 + UPY, 1, 0.82)
G["lacute"] = LC["l"] + mv(MARK["acute"], 150, 818 + UPY, 1, 0.82)
G["Lacute"] = UC["L"] + mv(MARK["acute"], 170, 785 + UPY, 1, 0.82)
G["dcaron"] = LC["d"] + mv(VCARON, 600 + 24 * BX, 715)
G["lcaron"] = LC["l"] + mv(VCARON, 300 + 24 * BX, 715)
G["tcaron"] = LC["t"] + mv(VCARON, 252 + 24 * BX, 645)
G["Lcaron"] = UC["L"] + mv(VCARON, 335 + 24 * BX, 655)
# ogonek
for b in "A a E e I U u".split():
    G[b + "ogonek"] = BASES[b] + mv(OGONEK, anchor(b, "ogonek"), 0)
G["iogonek"] = LC["i"] + mv(OGONEK, anchor("dotlessi", "ogonek"), 0)
# comma / cedilla below
for b, n in [("G", "uni0122"), ("K", "uni0136"), ("k", "uni0137"), ("L", "uni013B"), ("l", "uni013C"),
             ("N", "uni0145"), ("n", "uni0146"), ("R", "uni0156"), ("r", "uni0157"),
             ("S", "uni0218"), ("s", "uni0219"), ("T", "uni021A"), ("t", "uni021B")]:
    below(b, COMMA_BELOW, n)
for b, n in [("S", "Scedilla"), ("s", "scedilla"), ("T", "uni0162"), ("t", "uni0163")]:
    below(b, MARK["cedilla"], n)
G["uni0123"] = LC["g"] + mv(COMMA_TURNED, 255, 545 + 24 * BX + (18 if _ITALIC0 else 0))
# bars and slashes
G["Dcroat"] = EX["Eth"]
G["dcroat"] = LC["d"] + [S((392, 648), (585, 650), w=0.78)]
G["Hbar"] = UC["H"] + [S((60, 548), (722, 550), w=0.78)]
G["hbar"] = LC["h"] + [S((52, 648), (252, 650), w=0.78)]
G["Tbar"] = UC["T"] + [S((205, 362), (448, 364), w=0.78)]
G["tbar"] = LC["t"] + [S((70, 302), (212, 304), w=0.75)]
G["Lslash"] = UC["L"] + [S((55, 272), (268, 442), w=0.66)]
G["lslash"] = LC["l"] + [S((42, 332), (242, 482), w=0.66)]
G["Ldot"] = UC["L"] + [dot(340 + 22 * BX, 352)]
G["ldot"] = LC["l"] + [dot(275 + 24 * BX, 382)]
G["IJ"] = UC["I"] + mv(UC["J"], 282)
G["ij"] = LC["i"] + mv(LC["j"], 262)
G["napostrophe"] = mv(P["quoteright"], -10) + mv(LC["n"], 170)
G["kgreenlandic"] = [entry(140, X, 30)] + LC["k"][1:]
G["Eng"] = UC["N"][:2] + [S((630, 690), (630, 0), (612, -92), (556, -150), (486, -158), w=0.62, p=(0.95, 0.75))] + \
    UC["N"][3:]
G["eng"] = [entry(145, X, 30), foot(145),
            S((147, 355), (183, 425), (267, 482), (357, 484), (453, 435), (465, 330), (465, -120), (446, -196),
              (392, -238), (322, -232), p=(0.8, 0.75))]
G["longs"] = [S((368, 690), (358, 722), (300, 742), (232, 742), (172, 708), (146, 628), (140, 480), (140, 30),
                p=(0.9, 0.95)), foot(140, 55, 60)]
G["uni1E9E"] = [S((150, 12), (150, 540), (170, 640), (240, 690), (360, 700), C(512, 692), (340, 440), p=(0.95, 0.95)),
                S((342, 440), (462, 422), (550, 332), (565, 202), (510, 80), (400, 20), (268, 24), p=(0.9, 0.85)),
                foot(150, 55, 40)]
G["uni0237"] = LC["dotlessj"]

# spacing accents
for m in ["circumflex", "caron", "breve", "dotaccent", "ring", "tilde", "hungarumlaut"]:
    G[m] = mv(MARK[m], 150, 572)
G["ogonek"] = mv(OGONEK, 150, 0)

# symbols
G["minus"] = [S((90, 272), (490, 272), w=0.75)]
G["perthousand"] = O(175, 540, 95, 145) + O(450, 165, 78, 128) + O(680, 165, 78, 128) + [S((560, 705), (110, -5), w=0.65)]
G["dagger"] = [S((250, 702), (250, -150), w=0.72, p=(1, 0.6)), S((118, 472), (382, 472), w=0.75)]
G["daggerdbl"] = [S((250, 702), (250, -150), w=0.72, p=(1, 1)), S((118, 512), (382, 512), w=0.75),
                  S((118, 82), (382, 82), w=0.75)]
G["minute"] = [S((142, 722), (100, 520), w=0.75, t=1.3, p=(1, 0.5))]
G["second"] = G["minute"] + mv(G["minute"], 120)
TIL = [S((90, 0), (160, 70), (262, 52), (332, 12), (420, 0), (490, 70), w=0.7)]
G["approxequal"] = mv(TIL, 0, 320) + mv(TIL, 0, 160)
G["notequal"] = P["equal"] + [S((382, 472), (198, 70), w=0.6)]
G["lessequal"] = mv(P["less"], 0, 70, 1, 0.85) + [S((92, 40), (480, 40), w=0.75)]
G["greaterequal"] = mv(P["greater"], 0, 70, 1, 0.85) + [S((92, 40), (480, 40), w=0.75)]
AR = [S((80, 272), (520, 272), w=0.75), S((400, 384), C(532, 272), (400, 160), w=0.7)]
G["arrowright"] = AR
G["arrowleft"] = mirror(AR, 612)
G["arrowup"] = [s.mapped(lambda x, y: (y + 18, x - 30)) for s in AR]
G["arrowdown"] = [s.mapped(lambda x, y: (y + 18, 560 - x)) for s in AR]
G["uni2713"] = [S((90, 322), C(232, 42), (565, 662), w=0.9, p=(0.9, 0.7))]
G["uni2116"] = mv(UC["N"], 0, 0, 0.92, 1) + mv(LC["o"], 640, 300, 0.55, 0.62) + [S((660, 222 - 18 * BX), (900, 222 - 18 * BX), w=0.6)]
G["florin"] = [S((372, 690), (360, 722), (302, 742), (234, 742), (176, 708), (150, 628), (144, 480), (140, -100),
                 (115, -190), (60, -232), (8, -222), p=(0.9, 0.8)), S((55, 478), (300, 480), w=0.78)]
LEM = []
for i in range(24):
    t = 2 * math.pi * i / 24
    d = 1 + math.sin(t) ** 2
    LEM.append((330 + 265 * math.cos(t) / d, 262 + 265 * math.sin(t) * math.cos(t) / d * 1.25))
G["infinity"] = [S(*LEM, closed=True, w=0.8, p=(1, 1))]
G["fraction"] = [S((330, 705), (-80, -5), w=0.55)]
SPACES = {"uni2009": 170, "uni202F": 170}
EXTRA_CMAP = {0x0138: "kgreenlandic", 0x2190: "arrowleft", 0x2191: "arrowup", 0x2192: "arrowright",
              0x2193: "arrowdown", 0x2713: "uni2713", 0x2009: "uni2009", 0x202F: "uni202F",
              0x2010: "hyphen", 0x2011: "hyphen", 0x00A0: "space"}

from glyphs_lc import ITALIC as _IT
if _IT:
    from glyphs_lc_it import patch_ext as _pe
    _pe(G)

# ------------------------------------------------------------------ combining marks (2.300)
# Zero-width marks for the mark feature. Each one is drawn the way the precomposed letters
# draw it: lowercase size at x-height + 80, and a flatter ".case" form at cap height that
# ccmp swaps in after capitals. COMB_ANCHOR gives the attachment point in skeleton space.
TOP_COMB = {"gravecomb": "grave", "acutecomb": "acute", "uni0302": "circumflex", "tildecomb": "tilde",
            "uni0304": "macron", "uni0306": "breve", "uni0307": "dotaccent", "uni0308": "dieresis",
            "uni030A": "ring", "uni030B": "hungarumlaut", "uni030C": "caron"}
COMB, COMB_ANCHOR = {}, {}
for _n, _m in TOP_COMB.items():
    _y = 580 + UPY
    COMB[_n] = mv(MARK[_m], 0, _y)
    COMB_ANCHOR[_n] = ("top", (0, _y))
    _yc = 785 + UPY
    COMB[_n + ".case"] = (mv(MARK[_m], 0, _yc + 10, 0.95, 0.82) if _m == "ring" else mv(MARK[_m], 0, _yc, 1, 0.82))
    COMB_ANCHOR[_n + ".case"] = ("top", (0, _yc))
COMB["uni0326"] = mv(COMMA_BELOW, 0, 0)
COMB_ANCHOR["uni0326"] = ("bottom", (0, 0))
COMB["uni0327"] = mv(MARK["cedilla"], 0, 0)
COMB_ANCHOR["uni0327"] = ("bottom", (0, 0))
COMB["uni0328"] = mv(OGONEK, 0, 0)
COMB_ANCHOR["uni0328"] = ("ogonek", (0, 0))


def _band_safe(base, y0, y1):
    try:
        b = _band(BASES[base], y0, y1)
        if b and b[2] > b[0]:
            return (b[0] + b[2]) / 2
    except Exception:
        pass
    g = render_glyph(BASES[base]); g.recalcBounds(None)
    return (g.xMin + g.xMax) / 2


def _ymax(base):
    g = render_glyph(BASES[base]); g.recalcBounds(None)
    return g.yMax


# dotless i with ogonek, for soft-dotted i followed by marks above (ccmp)
G["iogonek.dotless"] = LC["dotlessi"] + mv(OGONEK, anchor("dotlessi", "ogonek"), 0)
BASES["iogonek.dotless"] = G["iogonek.dotless"]
# dotted circle: shows a mark on its own, and HarfBuzz uses it for broken sequences
G["uni25CC"] = [S((300 + 200 * math.cos(math.radians(a)) - 6, 270 + 200 * math.sin(math.radians(a)) + 7),
                  (300 + 200 * math.cos(math.radians(a)) + 5, 270 + 200 * math.sin(math.radians(a)) - 6),
                  w=0.4 if BX else 0.55, t=1.8 if BX else 2.6, p=(1, 1))
                for a in range(0, 360, 30)]          # 12 separate dots, also with the bold pen
BASES["uni25CC"] = G["uni25CC"]
EXTRA_CMAP[0x25CC] = "uni25CC"

# base glyph name -> {anchor kind: (x, y)} in skeleton space, measured now (before the
# build sets slant and bold transforms), the same way the precomposed letters are placed
BASE_ANCHORS = {}
_ASC = set("bdfhklt")
for _b in list("abcdefghklmnopqrstuvwxyz") + ["dotlessi", "dotlessj"] + list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    _up = _b[0].isupper() and len(_b) == 1
    if _up:
        _top = (_CX.get(_b, anchor(_b, "top")), (805 if _b == "A" else 785) + UPY)
        _bot = (anchor(_b, "bottom"), -14)
    elif _b in _ASC:
        _x = {"b": 145, "h": 145, "k": 145, "l": 150}.get(_b) or _band_safe(_b, 600, 760)
        _top = (_x, max(580, _ymax(_b) + 60) + UPY)
        _bot = (anchor(_b, "bottom"), 0)
    else:
        _top = (255 if _b == "g" else _CX.get(_b, anchor(_b, "top")), 580 + UPY)
        _bot = (anchor(_b, "bottom"), 0)
    BASE_ANCHORS[_b] = {"top": _top, "bottom": _bot, "ogonek": (anchor(_b, "ogonek"), 0)}
# dotted i and j: their marks above go on the dotless forms (ccmp); these cover marks below
for _b, _d in (("i", "dotlessi"), ("j", "dotlessj")):
    BASE_ANCHORS[_b] = dict(BASE_ANCHORS[_d], top=(BASE_ANCHORS[_d]["top"][0], 818 + UPY))
BASE_ANCHORS["iogonek.dotless"] = dict(BASE_ANCHORS["dotlessi"])
BASE_ANCHORS["uni25CC"] = {"top": (300, 580 + UPY), "bottom": (300, 0), "ogonek": (450, 0)}
