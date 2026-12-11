"""All glyph skeletons in build order (names follow Lora's glyph names)."""
from glyphs_lc import LC
from glyphs_uc import UC, NUM
from glyphs_sym import COMP, EX, P, LIG
from glyphs_ext import G, SPACES, EXTRA_CMAP, COMB, COMB_ANCHOR, BASE_ANCHORS

GLYPHS = {"space": "space"}
for ch in "abcdefghijklmnopqrstuvwxyz":
    GLYPHS[ch] = LC[ch]
GLYPHS["dotlessi"] = LC["dotlessi"]
for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    GLYPHS[ch] = UC[ch]
GLYPHS.update(NUM)
GLYPHS.update(EX)
GLYPHS.update(COMP)
GLYPHS.update(P)
GLYPHS.update(G)
GLYPHS.update(SPACES)
GLYPHS.update(COMB)          # zero-width combining marks (no alternates)

LIGATURES = LIG
FEA_EXTRA = ""
