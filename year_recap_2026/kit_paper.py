"""Paper-cut kit for the 2026 recap. Everything here is copied from the reel 5 engine (branch claude/fervent-carson-ftddqc):
  - body helpers / Canvas ........ reel5/dress5.py (same outline weight, same 2x supersample, same paper border)
  - cut-letter tiles, paper weave, rose-logo sticker ... reel2/lib.py
  - palette, pasting, courtyard scene ... reel5/kochi.py
Only change: the logo is read from ./assets/logo.png instead of the current directory."""
import os, math, glob as _glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30

# ---------------------------------------------------------------- reel5/dress5.py : body helpers
S = 2
FW, FH = 800, 1500
SKIN = (176, 120, 88); SKIN_SH = (150, 98, 70)
HAIR = (34, 24, 22); GOLD = (214, 172, 60); LIP = (170, 50, 50); OUT = (28, 22, 20)
def dilate(m, r):
    """Fast dilation: blur then threshold (MaxFilter is far too slow at this size)."""
    return m.filter(ImageFilter.BoxBlur(r)).point(lambda v: 255 if v > 8 else 0)

def _m():
    return Image.new("L", (FW * S, FH * S), 0)

def _poly(pts):
    m = _m(); ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in pts], fill=255); return m

def _ell(cx, cy, rx, ry):
    m = _m(); ImageDraw.Draw(m).ellipse(((cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S), fill=255); return m

def _limb(pts, w0, w1):
    """Tapered limb along a polyline."""
    pts = np.array(pts, float); n = len(pts)
    left, right = [], []
    for i in range(n):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        d = b - a; d /= np.linalg.norm(d) + 1e-6; nrm = np.array([-d[1], d[0]])
        w = w0 + (w1 - w0) * i / (n - 1)
        left.append(pts[i] + nrm * w / 2); right.append(pts[i] - nrm * w / 2)
    return _poly([tuple(p) for p in left + right[::-1]])

def _union(*ms):
    a = np.maximum.reduce([np.asarray(m) for m in ms]); return Image.fromarray(a)

class Canvas:
    def __init__(self):
        self.rgb = Image.new("RGB", (FW * S, FH * S), (255, 255, 255))
        self.alpha = _m()
    def fill(self, mask, col, outline=True, ow=3):
        src = col if isinstance(col, Image.Image) else Image.new("RGB", self.rgb.size, col)
        if outline:
            big = dilate(mask, ow * S)
            self.rgb.paste(Image.new("RGB", self.rgb.size, OUT), (0, 0), big)
            self.alpha = _union(self.alpha, big)
        self.rgb.paste(src, (0, 0), mask)
        self.alpha = _union(self.alpha, mask)
    def line(self, pts, col, w):
        d = ImageDraw.Draw(self.rgb); d.line([(x * S, y * S) for x, y in pts], fill=col, width=int(w * S), joint="curve")
        ImageDraw.Draw(self.alpha).line([(x * S, y * S) for x, y in pts], fill=255, width=int(w * S))

def _skirt(flare, spin, cx=400, top=470, hem=840):
    """Flowy A-line skirt; flare widens and the hem ripples as it twirls."""
    hw_top = 52; hw_hem = 165 * flare
    pts = [(cx - hw_top, top), (cx + hw_top, top)]
    # right side curve
    for k in np.linspace(0, 1, 12)[1:]:
        y = top + (hem - top) * k; w = hw_top + (hw_hem - hw_top) * k ** 1.25
        pts.append((cx + w, y))
    n = 60; lift = 30 * (flare - 1)
    for i in range(n + 1):                                  # rippling hem
        u = 1 - i / n; x = cx - hw_hem + 2 * hw_hem * u
        y = hem + 22 * np.sin(u * np.pi * (5 + 2 * flare) + spin * 6.28) - lift * np.cos((u - 0.5) * np.pi)
        pts.append((x, y))
    for k in np.linspace(1, 0, 12)[1:]:
        y = top + (hem - top) * k; w = hw_top + (hw_hem - hw_top) * k ** 1.25
        pts.append((cx - w, y))
    return _poly(pts)

def _folds(c, flare, spin, cx=400, top=470, hem=840):
    for j in range(-3, 4):
        x0 = cx + j * 14; x1 = cx + j * 46 * flare + 10 * np.sin(spin * 6.28 + j)
        c.line([(x0, top + 40), ((x0 + x1) / 2, (top + hem) / 2 + 30), (x1, hem - 10)], (70, 60, 50), 1.0)


# ---------------------------------------------------------------- reel5/kochi.py : palette, pasting, scene
SAFF = (232, 110, 40); PURP = (84, 52, 150); GRN = (62, 128, 60); LGRN = (120, 170, 70)
RED = (178, 54, 46); YEL = (226, 214, 80); SKYB = (96, 160, 214); WHITE = (246, 242, 232)
CREAM = (238, 226, 196); TILE = (176, 74, 46); WOOD = (92, 52, 32); SEA = (70, 140, 190)
LATERITE = (170, 92, 62); MAG = (190, 60, 120); KRAFT = (196, 158, 108); BREAD = (214, 160, 84)
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ramp(t, a, b): return ease((t - a) / (b - a))
def lerp(a, b, k): return a + (b - a) * k

def shp(d, pts, fill, w=3):
    d.polygon(pts, fill=fill, outline=OUT, width=w)

def rect(d, x0, y0, x1, y1, fill, w=3):
    d.rectangle((x0, y0, x1, y1), fill=fill, outline=OUT, width=w)

def paste(base, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1:
        a = im.split()[3].point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    return base

def plate_courtyard():
    """Nalukettu courtyard: tiled roofs slope inward on four sides, open sky in the middle, wooden pillars,
    a small lotus pond and a tulsi stand. Traditional, but clean and new."""
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, H), fill=WHITE)
    d.rectangle((300, 0, 780, 300), fill=(200, 222, 236))                                 # open sky square
    shp(d, [(-20, 0), (300, 0), (300, 300), (-20, 460)], TILE)
    shp(d, [(780, 0), (1100, 0), (1100, 460), (780, 300)], TILE)
    shp(d, [(-20, 460), (300, 300), (780, 300), (1100, 460)], TILE)
    for k in range(1, 6):
        d.line((300 - 60 * k, 300 + 32 * k, 780 + 60 * k, 300 + 32 * k), fill=(140, 52, 34), width=3)
    d.rectangle((0, 460, W, 1250), fill=WHITE, outline=OUT)                               # back wall
    rect(d, 440, 640, 640, 1180, (60, 40, 34))                                            # kitchen door, bright view beyond
    d.rectangle((456, 656, 624, 1180), fill=(232, 216, 170))
    d.rectangle((456, 900, 624, 1180), fill=PURP); d.rectangle((456, 820, 624, 900), fill=GRN)
    for x in (110, 970):                                                                  # wooden pillars
        rect(d, x - 22, 440, x + 22, 1300, WOOD)
        rect(d, x - 40, 1270, x + 40, 1310, (200, 196, 186))
    d.rectangle((0, 1300, W, H), fill=(184, 98, 64))                                     # oxide red floor
    for y in range(1340, H, 80): d.line((0, y, W, y), fill=(160, 84, 54), width=2)
    rect(d, 330, 1420, 750, 1600, (90, 150, 180))                                         # lotus pond
    rect(d, 120, 1150, 210, 1300, CREAM)                                                  # tulsi stand
    d.ellipse((120, 1060, 210, 1160), fill=GRN, outline=OUT, width=3)
    for x in (690, 760): d.line((x, 560, x, 640), fill=OUT, width=2)                     # brass lamp
    d.polygon([(650, 640), (800, 640), (760, 690), (690, 690)], fill=GOLD, outline=OUT)
    return im

def courtyard_live(img, t):
    d = ImageDraw.Draw(img)
    for i in range(4):                                                                    # ripples, lotus
        r = (t * 30 + i * 30) % 120
        d.ellipse((540 - r, 1510 - r * 0.3, 540 + r, 1510 + r * 0.3), outline=(200, 230, 240), width=2)
    for lx, ly in [(420, 1480), (650, 1540)]:
        d.ellipse((lx - 34, ly - 14, lx + 34, ly + 14), fill=GRN, outline=OUT, width=2)
        d.polygon([(lx - 14, ly - 6), (lx, ly - 34), (lx + 14, ly - 6)], fill=MAG, outline=OUT)
    fl = 8 + 4 * math.sin(t * 13)                                                          # lamp flame
    d.ellipse((718, 600 - fl, 732, 620), fill=SAFF)
    for i in range(2):                                                                    # butterflies
        x = 380 + 200 * math.sin(t * 0.7 + i * 2); y = 200 + 60 * math.cos(t * 1.1 + i)
        f = 14 * abs(math.sin(t * 12 + i))
        d.polygon([(x, y), (x - f, y - 12), (x - f, y + 10)], fill=YEL, outline=OUT)
        d.polygon([(x, y), (x + f, y - 12), (x + f, y + 10)], fill=YEL, outline=OUT)
    return img

# ---------------------------------------------------------------- reel2/lib.py : paper weave, cut-letter tiles, logo sticker
rng = np.random.default_rng(7)
def canvas_weave(h=H, w=W, k=0.06):
    y, x = np.mgrid[:h, :w]
    weave = 0.5 + 0.25 * np.sin(x * 1.9) * np.sin(y * 1.9) + 0.25 * np.sin((x + y) * 0.45)
    grain = rng.random((h, w))
    return 1 - k * (0.6 * weave + 0.4 * grain)


WEAVE = canvas_weave()


def paper_bg():
    base = np.ones((H, W, 3), np.float32) * np.array([0.985, 0.975, 0.955])
    return base * WEAVE[..., None] ** 0.6

# ---------- ransom-note cut-out letters ----------
from PIL import ImageFont
_FD = "/usr/share/fonts/truetype/"
import glob as _glob
def _font_path(name):
    hits = _glob.glob(f"/usr/share/fonts/**/{name}", recursive=True)
    return hits[0] if hits else None
FONTS = [p for p in map(_font_path, ["DejaVuSerif-Bold.ttf", "FreeSansBold.ttf", "Caladea-Bold.ttf", "FreeMonoBold.ttf",
                                     "Inter-Black.otf", "Carlito-BoldItalic.ttf", "FreeSerifBoldItalic.ttf", "DejaVuSans-Bold.ttf"]) if p]
TILE_BG = [(255, 255, 255), (250, 244, 228), (246, 230, 120), (255, 255, 255), (240, 236, 230)]


def ransom(text, ink, size=64, seed=0, max_w=760):
    """Returns RGBA PIL image of the cut-out line(s), word-wrapped to max_w."""
    r = np.random.default_rng(seed)
    tiles = []
    for ch in text:
        if ch == " ":
            tiles.append(None); continue
        f = ImageFont.truetype(FONTS[r.integers(len(FONTS))], int(size * r.uniform(0.92, 1.12)))
        bb = f.getbbox(ch)
        tw, th = bb[2] - bb[0] + int(size * 0.22), int(size * 1.18)
        t = Image.new("RGBA", (tw, th), TILE_BG[r.integers(len(TILE_BG))] + (255,))
        ImageDraw.Draw(t).text(((tw - (bb[2] - bb[0])) / 2 - bb[0], (th - size) / 2 - size * 0.05), ch, font=f, fill=tuple(ink))
        t = t.rotate(r.uniform(-7, 7), expand=True, resample=Image.BICUBIC)
        tiles.append(t)
    # wrap into lines
    words, cur = [], []
    for t in tiles:
        if t is None:
            words.append(cur); cur = []
        else:
            cur.append(t)
    words.append(cur)
    gap = int(size * 0.32)
    lines, line, lw = [], [], 0
    for wd in words:
        ww = sum(t.width - 3 for t in wd)
        if line and lw + gap + ww > max_w:
            lines.append(line); line, lw = [], 0
        line.append(wd); lw += (gap if lw else 0) + ww
    lines.append(line)
    lh = int(size * 1.35)
    widths = [sum(sum(t.width - 3 for t in wd) for wd in ln) + gap * (len(ln) - 1) for ln in lines]
    out = Image.new("RGBA", (max(widths) + 24, lh * len(lines) + 24), (0, 0, 0, 0))
    for li, ln in enumerate(lines):
        x = 12 + (max(widths) - widths[li]) // 2
        for wd in ln:
            for t in wd:
                y = 12 + li * lh + (lh - t.height) // 2 + int(r.integers(-4, 5))
                out.alpha_composite(t, (x, max(y, 0)))
                x += t.width - 3
            x += gap
    # drop shadow
    a = out.split()[3]
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(4)).point(lambda v: v * 0.45))
    fin = Image.new("RGBA", (out.width + 8, out.height + 8), (0, 0, 0, 0))
    fin.alpha_composite(sh, (7, 7)); fin.alpha_composite(out, (0, 0))
    return fin

def logo_sticker(px=250):
    """Della's rose logo on a torn-edge paper sticker (keeps its white ground honest)."""
    lg = Image.open(os.path.join(HERE, "assets", "logo.png")).convert("RGB").resize((px, int(px * 126 / 130)), Image.LANCZOS)
    pad = 18
    st = Image.new("RGBA", (lg.width + pad * 2, lg.height + pad * 2), (255, 255, 255, 255))
    st.paste(lg, (pad, pad))
    m = Image.new("L", st.size, 0); r = np.random.default_rng(4)
    pts = []
    for u in np.linspace(0, 1, 60, endpoint=False):  # wobbly torn edge
        a = u * 2 * np.pi
        rr = 0.5 + 0.02 * r.standard_normal()
        pts.append((st.width / 2 + rr * st.width * np.cos(a) * 1.0, st.height / 2 + rr * st.height * np.sin(a) * 1.0))
    ImageDraw.Draw(m).polygon(pts, fill=255)
    st.putalpha(m)
    st = st.rotate(-4, expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", st.size, (0, 0, 0, 0)); sh.putalpha(st.split()[3].filter(ImageFilter.GaussianBlur(5)).point(lambda v: v * 0.4))
    fin = Image.new("RGBA", (st.width + 10, st.height + 10), (0, 0, 0, 0))
    fin.alpha_composite(sh, (8, 8)); fin.alpha_composite(st, (0, 0))
    return fin

WEAVE_R5 = (WEAVE ** 0.5).astype(np.float32)          # as used by reel5/kochi.py
TILE_BG[:] = [(252, 251, 247), (244, 239, 230), (196, 198, 202), (252, 251, 247)]   # reel5 tile papers (no yellow)
INK = (36, 34, 112)                                     # reel5 tile ink
