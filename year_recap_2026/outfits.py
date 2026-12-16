"""The paper-cut girl in twelve flagship looks, one per month.

THE BODY NEVER CHANGES. `body_base`, `arms` and `head_front` are her reel 5 body (reel5/dress5.py `figure`, front view): same
legs, heels, arms, neck, shoulders, head, bun, hoops, necklace, bracelet. The only change from the first version is the hands,
now drawn with a palm, four fingers and a thumb. Every look is drawn on the SAME 830 x 1530 canvas (no cropping), so the body
lines up pixel for pixel between looks and a crossfade only ever changes the clothes.

The twelve silhouettes are picked from her Pinterest board "Dress stitch design" (the shapes only: neckline, sleeve, length,
hem). The fabrics are her own paintings as repeating prints (prints.py).

    python3 outfits.py            -> assets/outfits/girl_<name>.png + outfits_sheet.png
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
import prints
from kit_paper import (Canvas, _poly, _ell, _limb, _union, _m, dilate, S, FW, FH, SKIN, SKIN_SH, HAIR, GOLD,
                       LIP, OUT, SAFF, PURP, GRN, LGRN, RED, YEL, SKYB, WHITE, CREAM, WOOD, SEA, MAG, KRAFT, HERE)

PAPER = (252, 250, 244)
FEET_X, FEET_Y = 400 + 15, 1352 + 15        # between the heels / bottom of the heels, in canvas pixels
CANVAS = (FW + 30, FH + 30)
NAVY = (36, 62, 128); LEAF = (92, 150, 76); LEAF_D = (66, 118, 58); SATIN = (250, 246, 238); SATIN_SH = (222, 214, 200)

def P(name, scale=1.0, shift=(0, 0)): return prints.get(name, scale, shift)

# ------------------------------------------------------------------ small mask tools
def _sub(a, b): return Image.fromarray(np.minimum(np.asarray(a), 255 - np.asarray(b)))
def _inter(a, b): return Image.fromarray(np.minimum(np.asarray(a), np.asarray(b)))

def limbw(pts, widths):
    """Limb with its own width at every point."""
    pts = np.array(pts, float); n = len(pts); left, right = [], []
    for i in range(n):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        d = b - a; d /= np.linalg.norm(d) + 1e-6; nrm = np.array([-d[1], d[0]])
        left.append(pts[i] + nrm * widths[i] / 2); right.append(pts[i] - nrm * widths[i] / 2)
    return _poly([tuple(p) for p in left + right[::-1]])

def arm_pts(side, y_end):
    """Centre line of her arm (side -1 = left of picture) cut at y_end, so a sleeve follows the arm exactly."""
    full = [(338, 312), (322, 470), (300, 640)] if side < 0 else [(462, 312), (478, 470), (500, 640)]
    out = [full[0]]
    for a, b in zip(full, full[1:]):
        if y_end <= b[1]:
            k = (y_end - a[1]) / (b[1] - a[1]); out.append((a[0] + (b[0] - a[0]) * k, y_end)); return out
        out.append(b)
    return out

def sleeve(side, y_end, w0, w1): return _limb(arm_pts(side, y_end), w0, w1)

def sheer(c, mask, col, a=0.55, ow=2):
    """Organza / tulle: a tinted layer you can see the body through, with a thin ink edge."""
    ring = _sub(dilate(mask, ow * S), mask)
    c.rgb.paste(Image.new("RGB", c.rgb.size, OUT), (0, 0), ring)
    tinted = Image.blend(c.rgb, Image.new("RGB", c.rgb.size, col), a)
    c.rgb.paste(tinted, (0, 0), mask)
    c.alpha = _union(c.alpha, dilate(mask, ow * S))

def sym(R, hem=(), cx=400):
    """Polygon from the right-hand edge (top to bottom), an optional hem (right to left) and its mirror image."""
    L = [(2 * cx - x, y) for x, y in R]
    return _poly(list(R) + list(hem) + L[::-1])

def hem_pts(hw, y, n, amp, kind="scallop", cx=400):
    """Hem from the right edge to the left edge: scallops (bumps down), waves, or pleat zig-zag."""
    out = []
    for i in range(n * (6 if kind != "zig" else 1) + 1):
        u = i / (n * (6 if kind != "zig" else 1)); x = cx + hw - 2 * hw * u
        if kind == "scallop": dy = amp * abs(np.sin(np.pi * u * n))
        elif kind == "wave": dy = amp * np.sin(np.pi * 2 * u * n)
        else: dy = amp * (i % 2)
        out.append((x, y + dy))
    return out

def flare(top, hem, hw_top, hw_hem, curve=1.15, steps=10):
    """Right-hand edge of an A-line, top to bottom."""
    return [(400 + hw_top + (hw_hem - hw_top) * (k / steps) ** curve, top + (hem - top) * k / steps) for k in range(steps + 1)]

def fan(c, top, hem, hw_top, hw_hem, curve, n, col, col2=None, w=1.1, inset=0.93):
    """Pleats or gathers: lines from the waist to the hem that follow the skirt's own flare (never outside it)."""
    for k in range(-n, n + 1):
        pts = [(400 + (k / n) * (hw_top + (hw_hem - hw_top) * f ** curve) * inset, top + (hem - top) * f) for f in np.linspace(0.03, 0.97, 8)]
        c.line(pts, col if (k % 2 or col2 is None) else col2, w)

def line_out(c, pts, col, w, edge=1.2):
    c.line(pts, OUT, w + 2 * edge); c.line(pts, col, w)

def dot(c, x, y, r, col, ow=1):
    c.fill(_ell(x, y, r, r), col, ow=ow)

# ------------------------------------------------------------------ the body (reel5/dress5.py figure(front)); hands are new
def _rot(p, a, o):
    ca, sa = np.cos(a), np.sin(a); return (o[0] + p[0] * ca - p[1] * sa, o[1] + p[0] * sa + p[1] * ca)

def hand(c, side):
    """A relaxed hanging hand: palm, four fingers a little apart, a thumb on the inside. side +1 = right of picture."""
    wrist = (500.0, 640.0); ang = np.radians(-7.5)
    def T(p):
        x, y = _rot(p, ang, wrist); return (x if side > 0 else 800 - x, y)
    def pm(pts): return _poly([T(p) for p in pts])
    def lb(pts, w): return limbw([T(p) for p in pts], w)
    palm = pm([(-12, -8), (12, -8), (16, 8), (17, 30), (11, 42), (-11, 42), (-17, 30), (-16, 8)])
    fingers = [(-10.5, 33, -0.07), (-3.5, 41, -0.02), (3.6, 38, 0.03), (10.6, 30, 0.09)]       # index, middle, ring, little
    fm = []
    for fx, ln, sp in fingers:
        path = [(fx, 36), (fx + sp * ln * 0.55 * 10 / 10, 36 + ln * 0.55), (fx + sp * ln * 1.4, 36 + ln)]
        fm.append(lb(path, [8.6, 7.8, 6.2]))
    thumb = lb([(-13, 6), (-19.5, 22), (-20, 40), (-17, 50)], [12, 10.5, 9, 7.2])
    c.fill(_union(palm, thumb, *fm), SKIN, ow=2)
    for gx in (-7, 0, 7.2):                                                                      # the gaps between the fingers
        c.line([T((gx, 41)), T((gx + gx * 0.05, 56 + (0 if gx else 6)))], SKIN_SH, 1.6)
    c.line([T((-12, 16)), T((-9, 28)), T((-4, 38))], SKIN_SH, 1.6)                               # thumb crease
    c.line([T((-6, 12)), T((6, 14))], SKIN_SH, 1.2)                                              # palm line

def legs_neck(c):
    for side, x_hip, x_ank in [(-1, 380, 372), (1, 420, 440)]:                      # legs and heels
        c.fill(_limb([(x_hip, 760), (x_hip + side * 6, 960), (x_ank, 1300)], 62, 22), SKIN)
        c.fill(_poly([(x_ank - 11, 1290), (x_ank + 11, 1290), (x_ank + 20, 1330), (x_ank + 4, 1340), (x_ank - 9, 1318)]), SKIN, ow=2)
        c.line([(x_ank - 6, 1322), (x_ank + 18, 1334)], OUT, 4)
        c.line([(x_ank + 18, 1316), (x_ank + 18, 1352)], OUT, 5)
        c.line([(x_ank - 14, 1292), (x_ank + 14, 1292)], GOLD, 4)

def shoulders(c):
    c.fill(_poly([(384, 225), (416, 225), (420, 290), (380, 290)]), SKIN, outline=False)    # neck
    c.fill(_union(_poly([(344, 300), (456, 300), (462, 330), (452, 380), (348, 380), (338, 330)]),
                  _ell(344, 318, 20, 22), _ell(456, 318, 20, 22)), SKIN)

def body_base(c):
    legs_neck(c); shoulders(c)

def arms(c):
    """Her arms and hands. Called by each look at the right moment: after the skirt or trousers (the arms hang in front of
    them) and before the top (sleeves go over the arms)."""
    c.fill(_limb([(338, 312), (322, 470), (300, 640)], 34, 22), SKIN)
    c.fill(_limb([(462, 312), (478, 470), (500, 640)], 34, 22), SKIN)
    hand(c, -1); hand(c, 1)
    c.line([(290, 628), (310, 628)], GOLD, 5)                                                # bracelet
    shoulders(c)

def head_front(c, necklace=True):
    c.fill(_ell(400, 170, 52, 66), SKIN)
    c.fill(_poly([(344, 160), (352, 118), (400, 96), (448, 118), (456, 160), (430, 128), (370, 128)]), HAIR)
    c.fill(_ell(400, 96, 40, 34), HAIR)                                              # high bun
    for ex in (380, 420):                                                             # closed eyes, lashes
        c.line([(ex - 12, 172), (ex, 178), (ex + 12, 172)], OUT, 2.4)
        c.line([(ex - 13, 156), (ex + 12, 154)], HAIR, 3)
    c.line([(400, 182), (396, 200), (402, 202)], SKIN_SH, 2)
    c.fill(_ell(400, 214, 12, 6), LIP, outline=False)
    c.line([(388, 214), (412, 214)], (120, 30, 30), 1.5)
    for ex in (346, 454):                                                             # gold hoops
        m = _m(); ImageDraw.Draw(m).ellipse(((ex - 13) * S, 196 * S, (ex + 13) * S, 226 * S), outline=255, width=4 * S)
        c.rgb.paste(Image.new("RGB", c.rgb.size, GOLD), (0, 0), m); c.alpha = _union(c.alpha, m)
    if necklace: c.line([(372, 292), (400, 318), (428, 292)], GOLD, 2.5)             # fine necklace

NECKLACE = {}

# ------------------------------------------------------------------ the twelve looks (clothes only)
def rows(mask, y0, y1):
    """The part of a mask between two heights (so a dress can be drawn in two layers, with her arms in front of the skirt)."""
    return _inter(mask, _poly([(0, y0), (FW, y0), (FW, y1), (0, y1)]))

def fill_lower(c, body, pr, split):
    c.fill(rows(body, split - 2, FH), pr)

def fill_upper(c, body, pr, split):
    """Top half of a dress, drawn after her arms; the seam between the two layers is painted over, so it is one piece of cloth."""
    c.fill(rows(body, 0, split + 4), pr)
    c.fill(rows(body, split - 6, split + 10), pr, outline=False)

def jan(c):
    """JANUARY. Mandarin-collar satin blouse with sheer short sleeves, tucked into wide-leg trousers (print: Sunset (1), the ice)."""
    pr = P("ice", 0.9)
    legR = _poly([(398, 760), (458, 760), (490, 1286), (396, 1286)]); legL = _poly([(342, 760), (402, 760), (416, 1286), (324, 1286)])
    hips = _poly([(350, 466), (450, 466), (459, 700), (458, 790), (342, 790), (341, 700)])
    c.fill(_union(legR, legL, hips), pr)
    c.line([(402, 792), (416, 1284)], OUT, 2.4)                                           # the front leg's inner edge
    c.line([(372, 800), (370, 1276)], (40, 60, 110), 1.4); c.line([(440, 800), (446, 1276)], (40, 60, 110), 1.4)    # creases
    c.line([(350, 488), (450, 488)], OUT, 2.2)
    arms(c)
    blouse = _union(_poly([(348, 306), (452, 306), (458, 340), (452, 490), (348, 490), (342, 340)]), _ell(344, 320, 23, 26), _ell(456, 320, 23, 26))
    c.fill(blouse, SATIN)
    for pts in ([(372, 330), (368, 480)], [(428, 330), (432, 480)]): c.line(pts, SATIN_SH, 2)
    c.line([(400, 308), (400, 488)], OUT, 1.6)
    for y in (340, 384, 428, 470): dot(c, 400, y, 2.6, WHITE, ow=1)
    c.fill(_poly([(385, 280), (415, 280), (419, 306), (381, 306)]), SATIN)                # the mandarin collar
    c.line([(400, 282), (400, 306)], OUT, 1.6)
    for side in (-1, 1): sheer(c, sleeve(side, 436, 52, 44), (250, 246, 238), 0.6)
    for side in (-1, 1):
        pts = arm_pts(side, 436); x = pts[-1][0]
        c.line([(x - 22, 436), (x + 22, 436)], SATIN, 5); c.line([(x - 22, 433), (x + 22, 433)], OUT, 1.4); c.line([(x - 22, 439), (x + 22, 439)], OUT, 1.4)

def feb(c):
    """FEBRUARY. Sleeveless A-line mini with a deep V and scalloped white trim at the neck and hem (print: Spring in the Himalayas)."""
    pr = P("loops", 0.8)
    body = sym([(446, 304), (450, 338), (448, 392), (452, 470), (472, 640), (502, 846)], [(502, 846), (298, 846)])
    fill_lower(c, body, pr, 470)
    top = [(292 + 216 * u, 818 + 4 * np.sin(u * np.pi * 14)) for u in np.linspace(0, 1, 70)]
    c.fill(_poly(top + hem_pts(108, 846, 11, 13)), WHITE)                                   # scalloped hem trim
    for i in range(11): dot(c, 292 + 216 * (i + 0.5) / 11, 836, 2, (190, 60, 70), ow=0.6)
    arms(c)
    fill_upper(c, body, pr, 470)
    c.line([(348, 470), (452, 470)], OUT, 1.6)
    v = [(372, 304), (400, 440), (428, 304)]
    c.fill(_poly(v + [(400, 300)]), SKIN, outline=False)                                    # her skin inside the V
    c.line(v, WHITE, 7); c.line(v, OUT, 1.2)
    for k in range(9):                                                                      # scallops along the V
        t = k / 8; dot(c, 372 + 28 * t, 304 + 136 * t + 2, 4.2, WHITE); dot(c, 428 - 28 * t, 304 + 136 * t + 2, 4.2, WHITE)
    for sx in (-1, 1): c.line([(400 + sx * 50, 340), (400 + sx * 46, 304)], WHITE, 5)

def mar(c):
    """MARCH. Sleeveless utility shirt in leaf green, belted, over a long button-front skirt (print: Church Street)."""
    c.fill(sym(flare(494, 1178, 56, 150, 1.05, 12), [(550, 1178), (250, 1178)]), P("church", 1.0))
    c.line([(400, 500), (400, 1176)], OUT, 1.8)
    for y in range(540, 1160, 78): dot(c, 400, y, 3, WHITE)
    arms(c)
    shirt = _poly([(350, 308), (382, 300), (400, 324), (418, 300), (450, 308), (452, 360), (448, 384), (452, 470), (450, 490), (350, 490), (348, 470), (352, 384), (348, 360)])
    c.fill(shirt, LEAF)
    c.fill(_poly([(384, 296), (400, 330), (366, 326)]), LEAF_D); c.fill(_poly([(416, 296), (400, 330), (434, 326)]), LEAF_D)       # collar
    c.line([(400, 330), (400, 490)], OUT, 1.6)
    for y in (350, 392, 434): dot(c, 400, y, 2.8, GOLD)
    for sx in (-1, 1):
        c.fill(_poly([(400 + sx * 18, 372), (400 + sx * 46, 372), (400 + sx * 46, 404), (400 + sx * 32, 412), (400 + sx * 18, 404)]), LEAF_D, ow=2)   # pockets
    c.fill(_poly([(346, 470), (454, 470), (454, 496), (346, 496)]), WOOD, ow=2)         # belt
    c.fill(_ell(400, 483, 11, 9), GOLD, ow=2)

def apr(c):
    """APRIL. Short-sleeved shift with a round neck, knee-skimming (print: Fraternizing with the Enemy, orange suns on yellow)."""
    pr = P("leaves", 0.8)
    arms(c)
    body = _poly([(350, 306), (450, 306), (458, 380), (456, 470), (466, 720), (476, 880), (324, 880), (334, 720), (344, 470), (342, 380)])
    c.fill(_union(body, _ell(344, 320, 23, 26), _ell(456, 320, 23, 26), sleeve(-1, 430, 54, 48), sleeve(1, 430, 54, 48)), pr)
    c.fill(_ell(400, 298, 27, 16), SKIN, outline=False)
    ring = [(372, 298), (386, 313), (400, 318), (414, 313), (428, 298)]; c.line(ring, CREAM, 6); c.line(ring, OUT, 1.2)
    for side in (-1, 1):
        pts = arm_pts(side, 430); line_out(c, [(pts[-1][0] - 24, 430), (pts[-1][0] + 24, 430)], CREAM, 5)
    line_out(c, [(326, 870), (474, 870)], CREAM, 6)

def may(c):
    """MAY. Corset bodice and a long pleated skirt with spaghetti straps (print: Sunset (2), the sea)."""
    hem = 1236
    zig = [(550 - 300 * i / 28, hem + 7 * (i % 2)) for i in range(29)]
    c.fill(sym(flare(480, hem, 54, 150, 1.1, 14), zig), P("sea", 1.1))
    fan(c, 488, hem, 54, 150, 1.1, 10, (40, 74, 140), (190, 214, 238))
    arms(c)
    cups = _poly([(352, 380), (360, 358), (376, 350), (390, 358), (400, 374), (410, 358), (424, 350), (440, 358), (448, 380), (452, 470), (448, 494), (352, 494), (348, 470)])
    c.fill(cups, P("sea", 0.8, (30, 40)))
    c.line([(352, 380), (360, 358), (376, 350), (390, 358), (400, 374), (410, 358), (424, 350), (440, 358), (448, 380)], WHITE, 3)
    for x in (372, 400, 428): c.line([(x, 392), (x, 488)], OUT, 1.2)
    c.line([(348, 490), (452, 490)], OUT, 2)
    for sx in (-1, 1): line_out(c, [(400 + sx * 24, 352), (400 + sx * 32, 306)], SKYB, 3.5)

def jun(c):
    """JUNE. Sleeveless V-neck tunic dress with a side slit and a tied sash (print: Sunset (2), the gold boxes)."""
    pr = P("gold", 1.0)
    arms(c)
    body = _poly([(352, 306), (382, 306), (400, 446), (418, 306), (448, 306), (452, 380), (450, 470), (462, 720), (470, 940), (330, 940), (338, 720), (350, 470), (348, 380)])
    c.fill(_sub(body, _poly([(430, 944), (448, 944), (440, 850)])), pr)
    c.line([(382, 308), (400, 446), (418, 308)], WHITE, 5); c.line([(382, 308), (400, 446), (418, 308)], OUT, 1.2)
    c.fill(_poly([(404, 494), (432, 520), (436, 566), (420, 540)]), SEA, ow=2); c.fill(_poly([(398, 494), (386, 530), (378, 574), (394, 546)]), SEA, ow=2)
    c.fill(_poly([(346, 482), (454, 482), (455, 504), (345, 504)]), SEA, ow=2)                # sash
    c.fill(_ell(401, 494, 9, 8), SEA, ow=2)

def jul(c):
    """JULY. Strapless bustier with a gathered mini skirt (print: Sunset (1), the orange glass)."""
    hem = 880
    c.fill(sym(flare(488, hem, 54, 142, 1.0, 12), hem_pts(142, hem, 7, 13, "scallop")), P("sunset_glass", 1.0))
    fan(c, 500, hem - 4, 54, 142, 1.0, 6, (96, 140, 192), None, 0.8)
    arms(c)
    bust = _poly([(350, 376), (360, 346), (380, 350), (400, 380), (420, 350), (440, 346), (450, 376), (452, 470), (448, 500), (352, 500), (348, 470)])
    c.fill(bust, P("sunset_glass", 0.7))
    c.line([(350, 376), (360, 346), (380, 350), (400, 380), (420, 350), (440, 346), (450, 376)], CREAM, 3.5)
    for x in (366, 384, 416, 434): c.line([(x, 372), (x + (400 - x) * 0.08, 494)], (70, 110, 170), 0.9)
    c.line([(400, 382), (400, 498)], OUT, 1.4)
    c.line([(348, 496), (452, 496)], OUT, 2.2)

def aug(c):
    """AUGUST. Square-necked trapeze dress, wide straps, a stitched hem (print: Fraternizing with the Enemy, the blue half)."""
    pr = P("blueleaf", 1.3)
    body = _sub(sym([(444, 300), (446, 346), (448, 392), (452, 430), (470, 640), (528, 922)], [(528, 922), (272, 922)]), _poly([(372, 290), (428, 290), (428, 350), (372, 350)]))
    fill_lower(c, body, pr, 440)
    line_out(c, [(274, 906), (526, 906)], CREAM, 2.4)
    for i in range(25): c.line([(278 + i * 10.4, 900), (278 + i * 10.4 + 5, 900)], OUT, 1)
    arms(c)
    fill_upper(c, body, pr, 440)
    nk = [(372, 300), (372, 350), (428, 350), (428, 300)]; c.line(nk, CREAM, 4); c.line(nk, OUT, 1.1)

def sep(c):
    """SEPTEMBER. A cream bodice under a cascade of blue tulle ruffles, a patterned waistband and a full skirt (print: Reverie)."""
    hem = 1012
    c.fill(sym(flare(498, hem, 56, 152, 1.0, 12), hem_pts(152, hem, 8, 9, "wave")), P("glyphs", 1.0))
    fan(c, 508, hem - 16, 56, 152, 1.0, 9, (150, 150, 150), None, 1.0)
    arms(c)
    c.fill(_poly([(352, 306), (380, 306), (400, 340), (420, 306), (448, 306), (452, 380), (450, 470), (448, 500), (352, 500), (350, 470), (348, 380)]), SATIN)
    c.fill(_poly([(346, 474), (454, 474), (455, 500), (345, 500)]), P("glyphs", 0.6), ow=2)
    for y0 in (298, 330, 362):                                                              # three tiers of tulle ruffles
        top = [(344, y0), (456, y0)]
        bot = [(456 - 112 * u, y0 + 56 + 15 * abs(np.sin(np.pi * u * 5))) for u in np.linspace(0, 1, 60)]
        sheer(c, _poly(top + bot), SKYB, 0.5)

def octo(c):
    """OCTOBER. A floor-length cocoon dress with a square neck and wide straps (print: Sunset (2), gold sky over blue sea)."""
    pr = P("tiles", 0.6)
    R = [(444, 300), (446, 346), (448, 392), (452, 470), (482, 580), (522, 720), (532, 860), (506, 1040), (468, 1200), (458, 1296)]
    body = _sub(sym(R, [(458, 1296), (342, 1296)]), _poly([(372, 290), (428, 290), (428, 350), (372, 350)]))
    fill_lower(c, body, pr, 460)
    arms(c)
    fill_upper(c, body, pr, 460)
    nk = [(372, 300), (372, 350), (428, 350), (428, 300)]; c.line(nk, CREAM, 4); c.line(nk, OUT, 1.1)

def nov(c):
    """NOVEMBER. A wrap blouse with flutter sleeves tucked into navy wide trousers (print: Fraternizing with the Enemy, yellow meets blue)."""
    legR = _poly([(398, 760), (458, 760), (486, 1286), (396, 1286)]); legL = _poly([(342, 760), (402, 760), (414, 1286), (326, 1286)])
    hips = _poly([(350, 466), (450, 466), (459, 700), (458, 790), (342, 790), (341, 700)])
    c.fill(_union(legR, legL, hips), NAVY)
    c.line([(402, 792), (414, 1284)], OUT, 2.4)
    for x0, x1 in ((372, 370), (440, 446)): c.line([(x0, 800), (x1, 1276)], (22, 40, 92), 1.4)
    for sx in (-1, 1): c.line([(400 + sx * 8, 492), (400 + sx * 6, 600)], (22, 40, 92), 1.4)
    c.fill(_poly([(346, 470), (454, 470), (454, 492), (346, 492)]), (28, 50, 108), ow=2)    # waistband
    arms(c)
    pr = P("split", 0.9)
    c.fill(_union(_poly([(348, 306), (452, 306), (458, 340), (452, 490), (348, 490), (342, 340)]), _ell(344, 320, 23, 26), _ell(456, 320, 23, 26)), pr)
    c.fill(_poly([(374, 300), (426, 300), (400, 424)]), SKIN, outline=False)                 # the V opening
    wrap = [(374, 304), (400, 424), (440, 486)]; c.line(wrap, WHITE, 5); c.line(wrap, OUT, 1.2)       # the wrap edge
    c.line([(426, 304), (400, 424)], OUT, 1.6)
    for sx in (-1, 1):                                                                         # flutter sleeves
        c.fill(_poly([(400 + sx * 50, 302), (400 + sx * 84, 336), (400 + sx * 96, 400), (400 + sx * 62, 392)]), pr, ow=2)

def dec(c):
    """DECEMBER. A short-sleeved shift dress with a jewelled collar (print: Church Street, red blocks on white)."""
    pr = P("church", 0.7)
    arms(c)
    body = _poly([(350, 306), (450, 306), (458, 380), (456, 470), (468, 720), (484, 900), (316, 900), (332, 720), (344, 470), (342, 380)])
    c.fill(_union(body, _ell(344, 320, 23, 26), _ell(456, 320, 23, 26), sleeve(-1, 410, 52, 46), sleeve(1, 410, 52, 46)), pr)
    c.fill(_ell(400, 298, 27, 16), SKIN, outline=False)
    ring = [(372 + 56 * u, 296 + 24 * np.sin(u * np.pi)) for u in np.linspace(0, 1, 15)]
    c.line(ring, CREAM, 7); c.line(ring, OUT, 1.2)
    for i, (x, y) in enumerate(ring): dot(c, x, y, 2.6, GOLD if i % 2 else WHITE, ow=0.8)
    for side in (-1, 1):
        pts = arm_pts(side, 410); line_out(c, [(pts[-1][0] - 24, 410), (pts[-1][0] + 24, 410)], CREAM, 5)
    line_out(c, [(318, 890), (482, 890)], CREAM, 6)

OUTFITS = {"jan": jan, "feb": feb, "mar": mar, "apr": apr, "may": may, "jun": jun, "jul": jul, "aug": aug, "sep": sep, "oct": octo, "nov": nov, "dec": dec}
NECKLACE = {"jan": False, "apr": False, "dec": False}                                          # high collars hide the fine necklace

# ------------------------------------------------------------------ render
def render(name):
    """-> RGBA, 830 x 1530, same canvas for every look (paper border included, not cropped)."""
    c = Canvas()
    body_base(c); OUTFITS[name](c); head_front(c, NECKLACE.get(name, True))
    rgb = c.rgb.resize((FW, FH), Image.LANCZOS); a = c.alpha.resize((FW, FH), Image.LANCZOS)
    fig = rgb.convert("RGBA"); fig.putalpha(a)
    pad = Image.new("RGBA", CANVAS, PAPER + (0,))                                   # transparent, but paper-coloured (clean edges when scaled)
    pad.paste(Image.new("RGBA", (FW, FH), PAPER + (255,)), (15, 15), dilate(a, 8))
    pad.alpha_composite(fig, (15, 15))
    return pad

def outfit_png(name):
    return os.path.join(HERE, "assets", "outfits", f"girl_{name}.png")

def load(name, rebuild=False):
    p = outfit_png(name)
    if rebuild or not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True); render(name).save(p)
    return Image.open(p).convert("RGBA")

def sheet(names, ims, path, sc=0.42, per_row=6):
    from PIL import ImageDraw as D
    cw, ch = int(CANVAS[0] * sc), int(CANVAS[1] * sc)
    rows = (len(ims) + per_row - 1) // per_row
    out = Image.new("RGB", (per_row * (cw + 10) + 10, rows * (ch + 34) + 6), (246, 240, 228))
    for i, (n, im) in enumerate(zip(names, ims)):
        x, y = 10 + (i % per_row) * (cw + 10), 6 + (i // per_row) * (ch + 34)
        r = im.resize((cw, ch), Image.LANCZOS); out.paste(r, (x, y + 28), r); D.Draw(out).text((x + 4, y + 8), n, fill=(36, 34, 112))
    out.save(path)

if __name__ == "__main__":
    names = sys.argv[1:] or list(OUTFITS)
    ims = [load(n, rebuild=True) for n in names]
    sheet(names, ims, os.path.join(HERE, "assets", "outfits", "outfits_sheet.png"))
    print("wrote", len(ims), "outfits")
