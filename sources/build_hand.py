"""Build the hand-written font from pen skeletons.
usage: python3 build_hand.py OUT.ttf [n_variants]
Spacing is measured on the font's own shapes; kerning starts from Lora's and is corrected
for these shapes, plus a collision pass so no pair touches in any variant combination.
"""
import sys, os, json, math, unicodedata
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
import uharfbuzz as hb
import pen
from glyph_sets import GLYPHS, LIGATURES, FEA_EXTRA, EXTRA_CMAP, COMB, COMB_ANCHOR, BASE_ANCHORS

OUT = sys.argv[1] if len(sys.argv) > 1 else "Manuscrita.ttf"
NVAR = int(sys.argv[2]) if len(sys.argv) > 2 else 4
FAMILY = os.environ.get("FAMILY", "Tinta Manuscrita")
VERSION = 2.000
DESIGN = float(os.environ.get("DESIGN", "1.0"))
STYLE = os.environ.get("STYLE", "Regular")          # Regular, Bold, Italic, Bold Italic
BOLD, ITAL = "Bold" in STYLE, "Italic" in STYLE
if BOLD:
    pen.NIB_W, pen.NIB_T = 136.0, 34.0
    pen.HAND.update(skel_sx=1.05, skel_sy=0.97, skel_yoff=8.0, small_ring_w=0.8)
if ITAL:
    pen.HAND.update(base_slant=9.0)
    pen.NIB_ANG = 28.0
if os.environ.get("HANDP"):
    pen.HAND.update(json.loads(os.environ["HANDP"]))
TSL = math.tan(math.radians(pen.HAND["base_slant"]))
import spacing
OWN_SPACING = os.environ.get("OWN_SPACING", "1") == "1"
SP_K = {"lc": float(os.environ.get("K_LC", "86")), "uc": float(os.environ.get("K_UC", "106")),
        "fig": float(os.environ.get("K_FIG", "100"))}
SP_MIN = {"lc": -20, "uc": -15, "fig": 0}
SPACED = {}
CLEAN = {}
MATH = {"plus", "minus", "multiply", "divide", "equal", "less", "greater", "plusminus", "logicalnot",
        "approxequal", "notequal", "lessequal", "greaterequal"}
MATH_W = 600
if BOLD:
    pen.HAND["fit_err"] *= 1.3          # same relative precision on the wider pen

SRC = os.environ.get("LORA", "Lora-Regular.ttf")
lora = TTFont(SRC)
lcmap = lora.getBestCmap()
lname2cp = {}
for cp, n in lcmap.items():
    lname2cp.setdefault(n, cp)
lhm = lora["hmtx"]
lglyf = lora["glyf"]


def lora_sb(name):
    if name not in lhm.metrics:
        return 40, 40
    g = lglyf[name]; g.recalcBounds(lglyf)
    if not hasattr(g, "xMin"):
        return 0, lhm[name][0]
    return g.xMin, lhm[name][0] - g.xMax


SUF = [""] + [f".alt{i}" for i in range(1, NVAR)]
order, glyphs, metrics = [".notdef"], {}, {}
nd = TTGlyphPen(None)
for c in [((50, 0), (50, 700), (450, 700), (450, 0)), ((100, 50), (400, 50), (400, 650), (100, 650))]:
    nd.moveTo(c[0]); [nd.lineTo(p) for p in c[1:]]; nd.closePath()
glyphs[".notdef"] = nd.glyph(); metrics[".notdef"] = 500

# C, G and their accented forms: calmer hand at the arm ends (less tremble and bleed), same seeds
CALM_GLYPHS = {b + a for b in "CGcg" for a in ("", "cedilla", "acute", "circumflex", "dotaccent", "caron", "breve")} | {"uni0122", "uni0123"}
CALM = 0.45
CALM_HAND = {"trem_amp": pen.HAND["trem_amp"] * (1 - CALM), "bleed_amp": pen.HAND["bleed_amp"] * (1 - CALM),
             "skel_amp": pen.HAND["skel_amp"] * (1 - CALM * 0.75), "stroke_jit": pen.HAND["stroke_jit"] * (1 - CALM)}
cmap = {}
cyc = []
MARK_CX = -260          # zero-width marks sit over the previous letter even without GPOS
MARK_SHIFT = {}
names = list(GLYPHS.keys())
for name in names:
    strokes = GLYPHS[name]
    if strokes == "space" or isinstance(strokes, int):
        adv = strokes if isinstance(strokes, int) else (lhm[name][0] if name in lhm.metrics else 263)
        for s in SUF:
            order.append(name + s); glyphs[name + s] = TTGlyphPen(None).glyph(); metrics[name + s] = adv
    elif name in COMB:                  # combining mark: one form, zero advance
        clean = pen.render_glyph(strokes)
        clean.recalcBounds(None)
        shift = MARK_CX - (clean.xMin + clean.xMax) / 2
        MARK_SHIFT[name] = shift
        order.append(name); glyphs[name] = pen.render_glyph(strokes, seed=f"{name}/0", shift=shift)
        metrics[name] = 0
    else:
        clean = pen.render_glyph(strokes)
        clean.recalcBounds(None)
        lsb, rsb = lora_sb(name)
        cp = lname2cp.get(name) or next((c for c, n in EXTRA_CMAP.items() if n == name), None)
        cat = unicodedata.category(chr(cp)) if cp else "Ll"
        extra = {"Lu": 20, "Ll": 14, "Nd": 14}.get(cat, 10)
        lsb, rsb = lsb + extra, rsb + extra
        shift = lsb - clean.xMin
        adv = round(lsb + (clean.xMax - clean.xMin) + rsb)
        kind = {"Lu": "uc", "Lt": "uc", "Ll": "lc", "Lo": "lc", "Nd": "fig"}.get(cat)
        if OWN_SPACING and kind:
            sd = spacing.sides(clean, spacing.ZONES[kind], spacing.DEPTH[kind], TSL)
            if sd:
                xmin_z, xmax_z, fL, fR = sd
                K = SP_K[kind]
                l_ = max(SP_MIN[kind], K - fL); r_ = max(SP_MIN[kind], K - fR)
                shift = l_ - xmin_z
                adv = round((xmax_z + r_) - (xmin_z - l_))
                SPACED[name] = (round(l_), round(r_))
        if name in MATH:
            adv = MATH_W
            shift = (MATH_W - (clean.xMax - clean.xMin)) / 2 - clean.xMin
        CLEAN[name] = (clean, shift)
        hand = CALM_HAND if name in CALM_GLYPHS else None
        for v, s in enumerate(SUF):
            g = pen.render_glyph(strokes, seed=f"{name}/{v}", hand=hand, shift=shift,
                                 design=pen.design_for(name, v, DESIGN))
            order.append(name + s); glyphs[name + s] = g; metrics[name + s] = adv
    if name in lname2cp:
        cmap[lname2cp[name]] = name
    if name not in ("uni00A0",) and name not in COMB:
        cyc.append(name)
for cp, n in EXTRA_CMAP.items():
    if n in GLYPHS:
        cmap[cp] = n

for lig, strokes in LIGATURES.items():
    clean = pen.render_glyph(strokes); clean.recalcBounds(None)
    shift = 34 - clean.xMin
    adv = round(34 + (clean.xMax - clean.xMin) + 30)
    if OWN_SPACING:
        xmin_z, xmax_z, fL, fR = spacing.sides(clean, spacing.ZONES["lc"], spacing.DEPTH["lc"], TSL)
        l_ = max(SP_MIN["lc"], SP_K["lc"] - fL); r_ = max(SP_MIN["lc"], SP_K["lc"] - fR)
        shift = l_ - xmin_z
        adv = round((xmax_z + r_) - (xmin_z - l_))
    for v, s in enumerate(SUF):
        order.append(lig + s); glyphs[lig + s] = pen.render_glyph(strokes, seed=f"{lig}/{v}", shift=shift,
                                                                  design=pen.design_for(lig, v, DESIGN))
        metrics[lig + s] = adv

COPYRIGHT = ("Copyright 2026 The Tinta Manuscrita Project Authors (https://github.com/DavidHurtadoAI/tinta-manuscrita). "
             "Portions derived from Lora: Copyright 2011 The Lora Project Authors "
             "(https://github.com/cyrealtype/Lora-Cyrillic), with Reserved Font Name \"Lora\".")
fb = FontBuilder(1000, isTTF=True)
fb.setupGlyphOrder(order)
cmap.pop(0x00AD, None)
fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs)
gt = fb.font["glyf"]
hm = {}
for g in order:
    gl = gt[g]; gl.recalcBounds(gt)
    hm[g] = (metrics[g], getattr(gl, "xMin", 0))
fb.setupHorizontalMetrics(hm)
fb.setupHorizontalHeader(ascent=1006, descent=-274)
SUBF = {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "Bold Italic": "Bold Italic"}[STYLE]
PS = FAMILY.replace(" ", "") + "-" + SUBF.replace(" ", "")
fb.setupNameTable({"familyName": FAMILY, "styleName": SUBF, "uniqueFontIdentifier": f"{VERSION:.3f};DHAI;{PS}",
                   "fullName": f"{FAMILY} {SUBF}" if SUBF != "Regular" else f"{FAMILY} Regular", "psName": PS,
                   "version": f"Version {VERSION:.3f}",
                   "copyright": COPYRIGHT,
                   "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
                                         "This license is available with a FAQ at: https://openfontlicense.org",
                   "licenseInfoURL": "https://openfontlicense.org",
                   "designer": "David Hurtado", "manufacturer": "DavidHurtado.ai",
                   "vendorURL": "https://davidhurtado.ai"}, mac=False)
fb.setupOS2(sTypoAscender=1006, sTypoDescender=-274, sTypoLineGap=0, usWinAscent=1006, usWinDescent=274,
            sxHeight=500, sCapHeight=700, achVendID="DHAI", fsType=0, version=4,
            fsSelection=(0x01 if ITAL else 0) | (0x20 if BOLD else 0) | (0x40 if not (BOLD or ITAL) else 0) | 0x80,
            ulCodePageRange1=1, usWeightClass=700 if BOLD else 400, usWidthClass=5)
fb.font["head"].fontRevision = VERSION
fb.font["head"].macStyle = (1 if BOLD else 0) | (2 if ITAL else 0)
fb.setupPost(italicAngle=-pen.HAND["base_slant"])
if ITAL:
    fb.font["hhea"].caretSlopeRise = 1000
    fb.font["hhea"].caretSlopeRun = round(1000 * TSL)
fb.font["OS/2"].recalcUnicodeRanges(fb.font)

# kerning from Lora for glyphs we have
hbf = hb.Font(hb.Face(hb.Blob.from_file_path(SRC)))
kc = [cp for cp, n in cmap.items() if cp in lcmap and cp not in (0x20, 0xA0)]
kerns = {}
for a in kc:
    for b in kc:
        buf = hb.Buffer(); buf.add_str(chr(a) + chr(b)); buf.guess_segment_properties()
        hb.shape(hbf, buf, {"kern": True, "liga": False, "calt": False})
        if len(buf.glyph_infos) != 2:
            continue
        d = buf.glyph_positions[0].x_advance - lhm[lcmap[a]][0]
        if d:
            kerns[(cmap[a], cmap[b])] = d

# ---- own kerning: transfer Lora's kerning intent to our shapes, measured on our outlines
OWN_KERN = os.environ.get("OWN_KERN", "1") == "1"
import numpy as _np
import kerning as _K
CORE = list("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789") + \
    list(".,;:!?¡¿'\"‘’“”‚„«»‹›-–—()[]/&*")
CORE = [c for c in CORE if ord(c) in cmap and ord(c) in lcmap]
lgs = lora.getGlyphSet()


def _closeness(Ra, adv, Lb, zone, q=0.25):
    i0, i1 = (zone[0] - _K.Y0) // _K.BAND, (zone[1] - _K.Y0) // _K.BAND
    g = None
    for d in (-1, 0, 1):
        x = adv + _np.roll(Lb, d)[i0:i1] - Ra[i0:i1]
        g = x if g is None else _np.minimum(g, x)
    g = g[_np.isfinite(g)]
    if g.size == 0:
        return None
    g = _np.sort(g)
    return float(g[:max(1, int(len(g) * q))].mean())


OP, LP = {}, {}
for c in CORE:
    gname = cmap[ord(c)]
    cl, sh = CLEAN[gname]
    L_, R_ = _K.prof_glyph(lambda p, cl=cl: cl.draw(p, None))
    OP[c] = (L_ + sh, R_ + sh, metrics[gname])
    ln = lcmap[ord(c)]
    L2, R2 = _K.prof_glyph(lambda p, ln=ln: lgs[ln].draw(p), lgs)
    LP[c] = (L2, R2, lhm[ln][0])
kcore = {}
for a in CORE:
    for b2 in CORE:
        z = _K.zone_for(a, b2)
        ra, rb = _K.ref_of(a), _K.ref_of(b2)
        kl = kerns.get((cmap[ord(a)], cmap[ord(b2)]), 0)
        go = _closeness(OP[a][1], OP[a][2], OP[b2][0], z)
        gl_ = _closeness(LP[a][1], LP[a][2], LP[b2][0], z)
        gor = _closeness(OP[ra][1], OP[ra][2], OP[rb][0], z) if ra in OP and rb in OP else None
        glr = _closeness(LP[ra][1], LP[ra][2], LP[rb][0], z) if ra in LP and rb in LP else None
        if None in (go, gl_, gor, glr):
            k = 0.9 * kl
        else:
            corr = (gl_ - glr) - (go - gor)
            corr = 0 if abs(corr) < 8 else max(-45, min(45, 0.7 * corr))
            if a.isdigit() and b2.isdigit():
                corr = 0
            k = 0.9 * kl + corr
        k = max(-160, min(80, k))
        if abs(k) >= 6:
            kcore[(cmap[ord(a)], cmap[ord(b2)])] = int(round(k / 2.0) * 2)


def _base(name):
    if "." in name and name.split(".")[0] in GLYPHS:
        return _base(name.split(".")[0])
    cp = lname2cp.get(name) or next((c for c, n in EXTRA_CMAP.items() if n == name), None)
    if not cp:
        return name
    dec = unicodedata.decomposition(chr(cp)).split()
    dec = [d for d in dec if not d.startswith("<")]
    if dec:
        b0 = chr(int(dec[0], 16))
        if ord(b0) in cmap:
            return cmap[ord(b0)]
    return name


if OWN_KERN:
    BASE = {n: _base(n) for n in names}
    kerns_final = {}
    for a in names:
        for b2 in names:
            v = kcore.get((BASE[a], BASE[b2]))
            if v:
                kerns_final[(a, b2)] = v
    print("own kerning: core pairs", len(kcore), "all pairs", len(kerns_final))
else:
    kerns_final = {k: round(v * 0.9) for k, v in kerns.items()}

# ---- collision pass: make sure no pair touches in any combination of variants
from profiles import envelope, min_gap
MIN_GAP = float(os.environ.get("MIN_GAP", "14"))
gsf = fb.font.getGlyphSet()
ENV = {}
for name in names:
    if GLYPHS[name] == "space" or isinstance(GLYPHS[name], int):
        continue
    if name in COMB:
        continue
    ENV[name] = envelope(gsf, [name + s for s in SUF])
pchars = [n for cp, n in cmap.items() if n in ENV]
pchars = list(dict.fromkeys(pchars))
fixes = {}
for a in pchars:
    Ra = ENV[a][1]
    for b in pchars:
        k = kerns_final.get((a, b), 0)
        g = min_gap(Ra, metrics[a] + k, ENV[b][0])
        if g < MIN_GAP:
            fixes[(a, b)] = k + min(220, math.ceil(MIN_GAP - g))
print("pairs fixed for collisions:", len(fixes))
json.dump({f"{a} {b}": [v, kerns_final.get((a, b), 0)] for (a, b), v in fixes.items()},
          open(OUT + ".fixes.json", "w"), indent=0)

fea = []
if COMB:
    # ccmp comes first: HarfBuzz applies lookups in list order, and calt must see its result
    top_m = [n for n in COMB if COMB_ANCHOR[n][0] == "top" and not n.endswith(".case")]
    bot_m = [n for n in COMB if COMB_ANCHOR[n][0] != "top"]
    fea.append("@CM_TOP = [" + " ".join(top_m) + "];")
    fea.append("@CM_TOP_CASE = [" + " ".join(n + ".case" for n in top_m) + "];")
    fea.append("@CM_BOT = [" + " ".join(bot_m) + "];")
    ucs = [n for cp, n in sorted(cmap.items()) if unicodedata.category(chr(cp)) == "Lu"]
    fea.append("@CM_UC = [" + " ".join(dict.fromkeys(ucs)) + "];")
    fea.append("feature ccmp {")
    fea.append("  lookup ccmp_dotless { sub i' @CM_TOP by dotlessi; sub j' @CM_TOP by uni0237; "
               "sub iogonek' @CM_TOP by iogonek.dotless; sub iogonek' @CM_BOT @CM_TOP by iogonek.dotless; "
               "sub i' @CM_BOT @CM_TOP by dotlessi; sub j' @CM_BOT @CM_TOP by uni0237; "
               "sub i' @CM_BOT @CM_BOT @CM_TOP by dotlessi; sub j' @CM_BOT @CM_BOT @CM_TOP by uni0237; "
               "} ccmp_dotless;")
    fea.append("  lookup ccmp_case { sub @CM_UC @CM_TOP' by @CM_TOP_CASE; "
               "sub @CM_UC @CM_BOT @CM_TOP' by @CM_TOP_CASE; "
               "sub @CM_TOP_CASE @CM_TOP' by @CM_TOP_CASE; } ccmp_case;")
    fea.append("} ccmp;")
if LIGATURES:
    fea.append("feature liga {")
    for lig in sorted(LIGATURES, key=lambda n: -n.count("_")):
        comps = lig.split("_")
        fea.append(f"  sub {' '.join(comps)} by {lig};")
    fea.append("} liga;")
cycle_all = cyc + list(LIGATURES)
fea.append("@DEF = [" + " ".join(cycle_all) + "];")
for i in range(1, NVAR):
    fea.append(f"@ALT{i} = [" + " ".join(g + f'.alt{i}' for g in cycle_all) + "];")
# Pseudo-random choice from context: the next form depends on the form AND the identity
# group of the previous glyph, so there is no visible rhythm and a repeated letter never
# repeats its form.
import zlib as _z
grp = {g: _z.crc32(g.encode()) % 2 for g in cycle_all}
STEP = {0: 1, 1: 3}   # odd steps: a repeated letter goes through all its forms
rules = []
for st_ in range(NVAR):
    for gi in range(2):
        members = [g + SUF[st_] for g in cycle_all if grp[g] == gi]
        if not members:
            continue
        fea.append(f"@B{st_}_{gi} = [" + " ".join(members) + "];")
        k = (st_ + STEP[gi]) % NVAR
        if k:
            rules.append(f"sub @B{st_}_{gi} @DEF' by @ALT{k};")
fea.append("lookup cycle { lookupflag IgnoreMarks; " + " ".join(rules) + " } cycle;")
fea.append("feature calt { lookup cycle; } calt;")
fea.append(FEA_EXTRA)
_ligs = [l + s for l in LIGATURES for s in SUF]
_marks = [g for g in order if g in COMB]
_bases = [g for g in order if g not in _ligs and g != ".notdef" and g not in COMB]
_car = []
for l in LIGATURES:
    n_ = l.count("_") + 1
    for s in SUF:
        a_ = metrics[l + s]
        _car.append(f"  LigatureCaretByPos {l + s} " + " ".join(str(round(a_ * k / n_)) for k in range(1, n_)) + ";")
_ligcls = ("[" + " ".join(_ligs) + "]") if _ligs else ""
fea.append("table GDEF {\n  GlyphClassDef [" + " ".join(_bases) + "], " + _ligcls + ", [" + " ".join(_marks) + "], ;\n" +
           "\n".join(_car) + "\n} GDEF;")


# ---- combining marks: ccmp (dotless i/j, cap-height forms) and mark attachment
def map_pt(strokes, x, y, design=None, shift=0.0):
    """skeleton point -> final position, following pen.render_glyph without the hand jitter"""
    H = pen.HAND
    if H["skel_sx"] != 1.0 or H["skel_sy"] != 1.0 or H["skel_yoff"]:
        allp = [q for st in strokes for q in st.pts]
        cx0 = (min(q[0] for q in allp) + max(q[0] for q in allp)) / 2
        f = lambda a, b: (cx0 + (a - cx0) * H["skel_sx"], H["skel_yoff"] + b * H["skel_sy"])
        x, y = f(x, y)
        strokes = [st.mapped(f) for st in strokes]
    if design:
        allp = [q for st in strokes for q in st.pts]
        cx = (min(q[0] for q in allp) + max(q[0] for q in allp)) / 2
        x, y = (cx + (x - cx) * design["sx"] + math.tan(math.radians(design["slant"])) * y,
                y * design["sy"] + design["dy"])
    return round(x + shift + TSL * y), round(y)


if COMB:
    for n in COMB:
        kind, (ax, ay) = COMB_ANCHOR[n]
        px, py = map_pt(COMB[n], ax, ay, None, MARK_SHIFT[n])
        fea.append(f"markClass {n} <anchor {px} {py}> @MC_{kind};")
    GN = {"dotlessj": "uni0237"}
    RGN = {v: k for k, v in GN.items()}
    # every letter gets anchors: plain letters from BASE_ANCHORS, precomposed ones from their
    # base letter (one mark height higher above when they already carry a mark above)
    ANCH = {GN.get(b, b): anc for b, anc in BASE_ANCHORS.items()}
    for n in names:
        if n in ANCH or n in COMB or not isinstance(GLYPHS[n], list):
            continue
        root = _base(n)
        key = RGN.get(root, root)
        if root == n or key not in BASE_ANCHORS:
            continue
        key = {"i": "dotlessi", "j": "dotlessj"}.get(key, key)
        cp = lname2cp.get(n) or next((c for c, m in EXTRA_CMAP.items() if m == n), None)
        dec = unicodedata.normalize("NFD", chr(cp)) if cp else ""
        above = any(unicodedata.combining(c) == 230 for c in dec)
        a = dict(BASE_ANCHORS[key])
        if above:
            bump = 110 if key[0].isupper() else 130
            a["top"] = (a["top"][0], a["top"][1] + bump)
        ANCH[n] = a
    fea.append("feature mark {")
    for kind in ("top", "bottom", "ogonek"):
        fea.append(f"  lookup mark_{kind} {{")
        for gname, anc in ANCH.items():
            st = GLYPHS[gname]
            shift = CLEAN[gname][1]
            ax, ay = anc[kind]
            for v, s in enumerate(SUF):
                px, py = map_pt(st, ax, ay, pen.design_for(gname, v, DESIGN), shift)
                fea.append(f"    pos base {gname + s} <anchor {px} {py}> mark @MC_{kind};")
        fea.append(f"  }} mark_{kind};")
    fea.append("} mark;")
cls = lambda g: "@k_" + g.replace(".", "_")
for g in sorted({g for p in fixes for g in p}):
    fea.append(f"{cls(g)} = [" + " ".join(g + s for s in SUF) + "];")
if OWN_KERN:
    members = {}
    for n in names:
        members.setdefault(BASE[n], []).append(n)
    kc_ = lambda g: "@K_" + g.replace(".", "_")
    for bse in sorted({g for p in kcore for g in p}):
        fea.append(f"{kc_(bse)} = [" + " ".join(m + s for m in members.get(bse, [bse]) for s in SUF) + "];")
fea.append("feature kern {")
for (a, b), v in fixes.items():
    fea.append(f"  enum pos {cls(a)} {cls(b)} {v};")
if OWN_KERN:
    for (a, b), v in kcore.items():
        fea.append(f"  pos {kc_(a)} {kc_(b)} {v};")
else:
    for (a, b), v in kerns_final.items():
        if (a, b) not in fixes:
            fea.append(f"  pos {cls(a)} {cls(b)} {v};")
fea.append("} kern;")
addOpenTypeFeaturesFromString(fb.font, "\n".join(fea))
fb.save(OUT)
print("glyphs", len(order), "kern", len(kcore) if OWN_KERN else len(kerns), "->", OUT, os.path.getsize(OUT) // 1024, "KB")
