"""The paper-cut girl in twelve months of clothes.

THE BODY NEVER CHANGES. `body_base` and `head_front` are her reel 5 body (reel5/dress5.py `figure`, front view) copied
number for number: same legs, heels, arms, neck, shoulders, head, bun, hoops, necklace, bracelet. Arms hang at her sides
in every outfit. Only the clothes layer between the two calls differs.

Every outfit is rendered on the SAME 830 x 1530 canvas (no cropping), so the body lines up pixel for pixel between
outfits and a crossfade between two of them only ever changes the clothes.

    python3 outfits.py            -> assets/outfits/girl_<name>.png + outfits_sheet.png
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_paper import (Canvas, _poly, _ell, _limb, _union, _skirt, _folds, _m, dilate, S, FW, FH, SKIN, SKIN_SH, HAIR, GOLD,
                       LIP, OUT, SAFF, PURP, GRN, LGRN, RED, YEL, SKYB, WHITE, CREAM, TILE, WOOD, SEA, MAG, KRAFT, HERE)

PAPER = (252, 250, 244)
SLATE = (96, 100, 116); DENIM = (58, 70, 132); NIGHT_BLACK = (36, 34, 48); BLACK_HI = (78, 76, 90)
FEET_X, FEET_Y = 400 + 15, 1352 + 15        # between the heels / bottom of the heels, in canvas pixels
CANVAS = (FW + 30, FH + 30)

# ------------------------------------------------------------------ small mask tools
def _sub(a, b): return Image.fromarray(np.minimum(np.asarray(a), 255 - np.asarray(b)))
def _inter(a, b): return Image.fromarray(np.minimum(np.asarray(a), np.asarray(b)))

def limbw(pts, widths):
    """Limb with its own width at every point (the original `_limb` only tapers linearly)."""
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

def hands(c):
    c.fill(_ell(298, 660, 16, 24), SKIN); c.fill(_ell(502, 660, 16, 24), SKIN)

def sheer(c, mask, col, a=0.55, ow=2):
    """Organza: a tinted layer you can see the body through, with a thin ink edge."""
    ring = _sub(dilate(mask, ow * S), mask)
    c.rgb.paste(Image.new("RGB", c.rgb.size, OUT), (0, 0), ring)
    tinted = Image.blend(c.rgb, Image.new("RGB", c.rgb.size, col), a)
    c.rgb.paste(tinted, (0, 0), mask)
    c.alpha = _union(c.alpha, dilate(mask, ow * S))

def a_line(top, hem, hw_top, hw_hem, cx=400, curve=1.2, wave=0.0, n=40):
    """Plain flared skirt/dress polygon (the original `_skirt` always has a scalloped hem)."""
    r, l = [], []
    for k in np.linspace(0, 1, 14):
        y = top + (hem - top) * k; w = hw_top + (hw_hem - hw_top) * k ** curve
        r.append((cx + w, y)); l.append((cx - w, y))
    hemline = [(cx + hw_hem - 2 * hw_hem * u, hem + wave * np.sin(u * np.pi * 4)) for u in np.linspace(0, 1, n)]
    return _poly(r[:-1] + hemline + l[::-1][1:])

def line_out(c, pts, col, w, edge=1.2):
    """A coloured line with a thin ink edge (straps, trims, piping)."""
    c.line(pts, OUT, w + 2 * edge); c.line(pts, col, w)

# ------------------------------------------------------------------ the body (verbatim from reel5/dress5.py figure(front))
def body_base(c):
    for side, x_hip, x_ank in [(-1, 380, 372), (1, 420, 440)]:                      # legs and heels
        c.fill(_limb([(x_hip, 760), (x_hip + side * 6, 960), (x_ank, 1300)], 62, 22), SKIN)
        c.fill(_poly([(x_ank - 11, 1290), (x_ank + 11, 1290), (x_ank + 20, 1330), (x_ank + 4, 1340), (x_ank - 9, 1318)]), SKIN, ow=2)
        c.line([(x_ank - 6, 1322), (x_ank + 18, 1334)], OUT, 4)
        c.line([(x_ank + 18, 1316), (x_ank + 18, 1352)], OUT, 5)
        c.line([(x_ank - 14, 1292), (x_ank + 14, 1292)], GOLD, 4)
    c.fill(_limb([(338, 312), (322, 470), (300, 640)], 34, 22), SKIN)               # arms, hanging
    c.fill(_ell(298, 660, 16, 24), SKIN)
    c.fill(_limb([(462, 312), (478, 470), (500, 640)], 34, 22), SKIN)
    c.fill(_ell(502, 660, 16, 24), SKIN)
    c.fill(_poly([(384, 225), (416, 225), (420, 290), (380, 290)]), SKIN, outline=False)    # neck, shoulders
    c.fill(_union(_poly([(344, 300), (456, 300), (462, 330), (452, 380), (348, 380), (338, 330)]),
                  _ell(344, 318, 20, 22), _ell(456, 318, 20, 22)), SKIN)

def head_front(c):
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
    c.line([(372, 292), (400, 318), (428, 292)], GOLD, 2.5)                          # fine necklace
    c.line([(290, 628), (310, 628)], GOLD, 5)                                         # bracelet

# ------------------------------------------------------------------ prints
def _flower(d, x, y, r, petal, centre, rot):
    for k in range(5):
        a = rot + k * 2 * np.pi / 5
        px, py = x + np.cos(a) * r * 0.62, y + np.sin(a) * r * 0.62
        d.ellipse((px - r * 0.5, py - r * 0.5, px + r * 0.5, py + r * 0.5), fill=petal, outline=OUT, width=1)
    d.ellipse((x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3), fill=centre, outline=OUT, width=1)

def floral_print():
    im = Image.new("RGB", (FW * S, FH * S), (252, 247, 230)); d = ImageDraw.Draw(im); r = np.random.default_rng(11)
    step = 74 * S
    for row, y in enumerate(range(0, FH * S + step, step)):
        for x in range(-step, FW * S + step, step):
            cx = x + (step // 2 if row % 2 else 0) + r.integers(-10, 10) * S; cy = y + r.integers(-8, 8) * S
            for k in (-1, 1):                                                          # two leaves
                lx, ly = cx + k * 30 * S, cy + 22 * S
                d.ellipse((lx - 13 * S, ly - 6 * S, lx + 13 * S, ly + 6 * S), fill=LGRN, outline=OUT, width=1)
            _flower(d, cx, cy, 17 * S, (MAG, SAFF, (226, 150, 60), MAG)[r.integers(4)], YEL, r.uniform(0, 6.28))
    return im

def patch_print():
    im = Image.new("RGB", (FW * S, FH * S), CREAM); d = ImageDraw.Draw(im); r = np.random.default_rng(5)
    pal = [SAFF, PURP, GRN, YEL, SKYB, TILE, CREAM, (232, 214, 170), LGRN, SEA, WHITE, SAFF, GRN, SKYB]
    cw, ch = 62 * S, 68 * S
    for j, y in enumerate(range(-ch, FH * S + ch, ch)):
        for i, x in enumerate(range(-cw, FW * S + cw, cw)):
            col = pal[(i * 5 + j * 3 + int(r.integers(0, len(pal)))) % len(pal)]
            jit = lambda: r.integers(-5, 6) * S
            q = [(x + jit(), y + jit()), (x + cw + jit(), y + jit()), (x + cw + jit(), y + ch + jit()), (x + jit(), y + ch + jit())]
            d.polygon(q, fill=col, outline=OUT, width=2)
            for k in range(4):                                                         # running stitch inside each patch
                a, b = q[k], q[(k + 1) % 4]
                for u in np.linspace(0.12, 0.88, 7)[::2]:
                    p0 = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u); p1 = (a[0] + (b[0] - a[0]) * (u + 0.07), a[1] + (b[1] - a[1]) * (u + 0.07))
                    inset = 0.14
                    cx_, cy_ = (q[0][0] + q[2][0]) / 2, (q[0][1] + q[2][1]) / 2
                    p0 = (p0[0] + (cx_ - p0[0]) * inset, p0[1] + (cy_ - p0[1]) * inset); p1 = (p1[0] + (cx_ - p1[0]) * inset, p1[1] + (cy_ - p1[1]) * inset)
                    d.line((p0, p1), fill=(246, 242, 232) if sum(col) < 560 else (120, 96, 70), width=2)
    return im

# ------------------------------------------------------------------ outfits (clothes only)
def tee(c):
    """January. A white tee tucked into slim denim trousers with a brown belt; a little green leaf stitched on the chest."""
    L = [(380, 470), (380, 760), (374, 960), (372, 1292)]; R = [(420, 470), (420, 760), (426, 960), (440, 1292)]
    wd = [60, 78, 48, 44]
    c.fill(_union(limbw(L, wd), limbw(R, wd), _poly([(348, 466), (452, 466), (460, 760), (340, 760)])), DENIM)
    c.line([(400, 486), (400, 790)], (36, 44, 96), 2)                                   # fly / front seam
    for x in (366, 434): c.line([(x, 482), (x - 2, 560)], (36, 44, 96), 2)              # pocket slants
    c.fill(_poly([(347, 466), (453, 466), (453, 488), (347, 488)]), WOOD, ow=2)         # belt
    c.fill(_ell(400, 477, 11, 9), GOLD, ow=2)
    c.fill(_union(_poly([(350, 306), (450, 306), (456, 336), (452, 476), (348, 476), (344, 336)]), _ell(344, 320, 23, 26), _ell(456, 320, 23, 26),
                  limbw([(338, 312), (328, 384)], [50, 46]), limbw([(462, 312), (472, 384)], [50, 46])), WHITE)
    c.fill(_ell(400, 298, 26, 15), SKIN, outline=False)                                  # crew neck opening
    c.line([(374, 298), (386, 312), (400, 316), (414, 312), (426, 298)], OUT, 3)
    c.fill(_poly([(360, 408), (364, 384), (380, 376), (378, 398)]), LGRN, ow=2)          # stitched leaf
    c.line([(362, 410), (372, 394)], GRN, 2)

def vest(c):
    """February and December. Cream shirt, plum waistcoat with gold buttons, slim slate skirt."""
    c.fill(_poly([(348, 466), (452, 466), (458, 700), (454, 1010), (346, 1010), (342, 700)]), SLATE)
    c.line([(400, 880), (400, 1010)], OUT, 2)
    c.fill(_union(_poly([(346, 306), (454, 306), (460, 340), (452, 490), (348, 490), (340, 340)]), _ell(344, 320, 23, 26), _ell(456, 320, 23, 26), sleeve(-1, 612, 46, 32), sleeve(1, 612, 46, 32)), WHITE)
    for side in (-1, 1):                                                                 # cuffs
        y0 = 612; pts = arm_pts(side, y0)
        c.line([(pts[-1][0] - 17, y0), (pts[-1][0] + 17, y0)], OUT, 3)
    c.fill(_poly([(384, 292), (400, 334), (366, 330)]), WHITE); c.fill(_poly([(416, 292), (400, 334), (434, 330)]), WHITE)   # collar
    body = _poly([(352, 326), (448, 326), (452, 470), (448, 566), (400, 596), (352, 566), (348, 470)])
    vneck = _poly([(366, 320), (434, 320), (400, 462)])
    c.fill(_sub(body, vneck), PURP)
    c.line([(400, 462), (400, 592)], OUT, 2)
    for y in (490, 524, 558): c.fill(_ell(409, y, 5, 5), GOLD, ow=1)
    for sx in (-1, 1): c.line([(400 + sx * 34, 540), (400 + sx * 58, 536)], (60, 36, 110), 3)     # welt pockets
    hands(c)

def patch(c):
    """March. A patchwork tank dress: small squares from the painting's colours, stitched."""
    pr = patch_print()
    dress = _union(_poly([(360, 300), (384, 300), (392, 346), (408, 346), (416, 300), (440, 300), (452, 360), (450, 470), (350, 470), (348, 360)]),
                   a_line(466, 890, 54, 132, curve=1.15))
    c.fill(dress, pr)
    c.line([(350, 470), (450, 470)], OUT, 3)

def floral(c):
    """April. The original flared, scalloped silhouette in a floral print, with soft puff sleeves."""
    pr = floral_print()
    c.fill(_skirt(1.0, 0.0, hem=900), pr)
    c.fill(_poly([(350, 358), (372, 350), (400, 364), (428, 350), (450, 358), (446, 470), (354, 470)]), pr)
    c.fill(_union(_ell(337, 332, 30, 36), _ell(463, 332, 30, 36)), pr)                      # puff sleeves
    c.line([(310, 356), (364, 366)], OUT, 2); c.line([(490, 356), (436, 366)], OUT, 2)
    c.line([(354, 470), (446, 470)], OUT, 3)
    for sx in (-1, 1): c.line([(400 + sx * 44, 356), (400 + sx * 50, 298)], OUT, 3)
    _folds(c, 1.0, 0.0, hem=900)

def slip(c):
    """May and November. A long bias-cut satin slip in sea blue, spaghetti straps, lace edge."""
    mask = _poly([(352, 372), (378, 372), (400, 428), (422, 372), (448, 372), (452, 470), (462, 760), (476, 1150), (452, 1178), (426, 1190),
                  (400, 1180), (372, 1186), (346, 1196), (324, 1156), (338, 760), (348, 470)])
    c.fill(mask, SEA)
    for pts in ([(336, 1130), (372, 790), (392, 470)], [(430, 1160), (420, 800), (424, 470)], [(470, 1090), (452, 800), (446, 470)]):
        sheen = limbw(pts, [30, 26, 10]); c.fill(_inter(sheen, mask), (122, 180, 218), outline=False)
    c.line([(352, 372), (378, 372), (400, 428), (422, 372), (448, 372)], (240, 232, 214), 4)           # lace edge
    for sx in (-1, 1): line_out(c, [(400 + sx * 44, 374), (400 + sx * 50, 300)], SEA, 4)
    c.line([(324, 1156), (346, 1196), (372, 1186), (400, 1180), (426, 1190), (452, 1178), (476, 1150)], (240, 232, 214), 3)

def swim(c):
    """June. A saffron one-piece with high-cut legs and thin cream trim."""
    c.fill(_poly([(349, 640), (451, 640), (451, 766), (349, 766)]), SKIN)                          # her hips under the suit
    c.fill(_poly([(352, 750), (448, 750), (448, 776), (352, 776)]), SKIN, outline=False)           # hides the seam where the legs begin
    suit = _poly([(352, 302), (376, 302), (388, 350), (400, 394), (412, 350), (424, 302), (448, 302), (452, 372), (450, 470),
                  (458, 650), (432, 740), (400, 792), (368, 740), (342, 650), (350, 470), (348, 372)])
    c.fill(suit, SAFF)
    c.line([(376, 304), (388, 350), (400, 394), (412, 350), (424, 304)], WHITE, 3)
    c.line([(342, 652), (368, 740), (400, 792), (432, 740), (458, 652)], WHITE, 3)
    c.line([(352, 470), (448, 470)], (190, 80, 28), 2)                                              # waist seam

def jacket(c):
    """July. A red tailored jacket over a white tee, cream tailored shorts."""
    c.fill(_poly([(346, 676), (454, 676), (472, 884), (330, 884)]), CREAM)
    c.line([(400, 700), (400, 880)], OUT, 2)
    c.fill(_poly([(352, 300), (448, 300), (452, 490), (348, 490)]), WHITE)
    c.fill(_ell(400, 298, 26, 15), SKIN, outline=False)
    c.line([(374, 298), (386, 312), (400, 316), (414, 312), (426, 298)], OUT, 3)
    body = _union(_poly([(340, 308), (460, 308), (467, 360), (458, 470), (464, 704), (336, 704), (342, 470), (333, 360)]), _ell(341, 322, 25, 28), _ell(459, 322, 25, 28),
                  sleeve(-1, 622, 48, 36), sleeve(1, 622, 48, 36))
    vopen = _poly([(374, 300), (426, 300), (400, 472)])
    c.fill(_sub(body, vopen), RED)
    for sx in (-1, 1):                                                                      # lapels
        c.fill(_poly([(400 + sx * 26, 308), (400 + sx * 62, 322), (400 + sx * 50, 374), (400 + sx * 6, 420)]), (150, 38, 34), ow=2)
    c.line([(400, 472), (400, 704)], OUT, 2)
    for y in (506, 568): c.fill(_ell(389, y, 6, 6), GOLD, ow=1)
    for sx in (-1, 1): c.fill(_poly([(400 + sx * 18, 628), (400 + sx * 66, 624), (400 + sx * 66, 642), (400 + sx * 18, 646)]), (150, 38, 34), ow=2)
    for side in (-1, 1):
        pts = arm_pts(side, 622); c.line([(pts[-1][0] - 18, 622), (pts[-1][0] + 18, 622)], (150, 38, 34), 6)
    hands(c)

def trapeze(color, hi):
    def draw(c):
        """August (blue) and October (black): the same sleeveless trapeze dress, only the colour is different."""
        mask = _poly([(352, 306), (380, 306), (400, 326), (420, 306), (448, 306), (452, 372), (462, 470), (492, 700), (534, 940), (268, 940),
                      (308, 700), (338, 470), (348, 372)])
        c.fill(mask, color)
        for pts in ([(392, 330), (390, 470), (366, 940)], [(408, 330), (410, 470), (434, 940)]):
            c.line(pts, hi, 2)
        for sx in (-1, 1): c.line([(400 + sx * 52, 372), (400 + sx * 62, 470)], hi, 2)
        c.line([(352, 306), (380, 306), (400, 326), (420, 306), (448, 306)], hi, 3)
        c.line([(268, 936), (534, 936)], hi, 3)
    return draw

def organza(c):
    """September. Sheer yellow organza: tiered skirt, puffed sleeves, gold sequins, over a cream slip."""
    c.fill(_poly([(352, 330), (378, 336), (400, 366), (422, 336), (448, 330), (450, 470), (456, 720), (344, 720), (350, 470)]), WHITE)     # slip
    tiers = [a_line(466, 790, 54, 104, curve=1.0, wave=3), a_line(700, 1000, 100, 150, curve=1.0, wave=4), a_line(900, 1196, 142, 196, curve=1.0, wave=5)]
    for t in tiers[::-1]: sheer(c, t, YEL, 0.5)
    c.fill(_poly([(346, 306), (454, 306), (458, 340), (452, 474), (348, 474), (342, 340)]) , (255, 255, 255), outline=False)
    sheer(c, _poly([(346, 306), (454, 306), (458, 340), (452, 474), (348, 474), (342, 340)]), YEL, 0.5)
    sheer(c, _union(_ell(332, 346, 40, 52), _ell(468, 346, 40, 52)), YEL, 0.5)
    c.line([(298, 394), (368, 402)], OUT, 3); c.line([(502, 394), (432, 402)], OUT, 3)
    c.line([(348, 474), (452, 474)], OUT, 3)
    g = np.random.default_rng(2)
    for _ in range(46):
        y = g.uniform(500, 1170); hw = 54 + 140 * (y - 466) / 730 if y < 790 else 110 + 80 * (y - 700) / 500
        x = 400 + g.uniform(-0.8, 0.8) * min(hw, 190)
        c.fill(_ell(x, y, 4, 4), GOLD, outline=False)
    c.line([(384, 308), (400, 322), (416, 308)], OUT, 3)

OUTFITS = {"tee": tee, "vest": vest, "patch": patch, "floral": floral, "slip": slip, "swim": swim, "jacket": jacket,
           "trapeze_blue": trapeze(SKYB, (60, 120, 170)), "organza": organza, "trapeze_black": trapeze(NIGHT_BLACK, BLACK_HI)}

# ------------------------------------------------------------------ render
def render(name):
    """-> RGBA, 830 x 1530, same canvas for every outfit (paper border included, not cropped)."""
    c = Canvas()
    body_base(c); OUTFITS[name](c); head_front(c)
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

if __name__ == "__main__":
    names = sys.argv[1:] or list(OUTFITS)
    ims = [load(n, rebuild=True) for n in names]
    sc = 0.5
    sheet = Image.new("RGB", (int((CANVAS[0] * sc + 12) * len(ims)) + 12, int(CANVAS[1] * sc) + 50), (246, 240, 228))
    from PIL import ImageDraw as D
    x = 12
    for n, im in zip(names, ims):
        r = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS); sheet.paste(r, (x, 36), r)
        D.Draw(sheet).text((x + 6, 8), n, fill=(36, 34, 112)); x += r.width + 12
    sheet.save(os.path.join(HERE, "assets", "outfits", "outfits_sheet.png"))
    print("wrote", len(ims), "outfits")
