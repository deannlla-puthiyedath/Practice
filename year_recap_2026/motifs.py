"""Motif prints: pick ONE element of a painting, cut it out, and repeat it (never the whole painting shrunk into a tile).

How a print is made (Sunset (1) is the first one):
  1. PICK     the elements worth repeating: the sun disc, the orange shards (shapes that are complete in the painting).
  2. CUT      each one out of the painting by colour, keep its own painted colours, flatten them to 3 tones, and straighten the
              outline into a clean paper-cut polygon.
  3. GROUND   the pale blue and the white leading lines of the same painting, laid out as a tilted square lattice (the painting's
              own glass-and-lead structure).
  4. REPEAT   one element per lattice square, 5 kinds in a fixed order, so the pattern tiles with no seam and has a rhythm.

    python3 motifs.py      -> assets/motifs/*.png (the cut-outs) and assets/motifs/sunset_swatch.png
"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from kit_paper import FW, FH, S, HERE

ART = os.path.join(HERE, "assets", "art")
MOT = os.path.join(HERE, "assets", "motifs")


# ------------------------------------------------------------------ cutting an element out of a painting
def _hull(pts):
    pts = sorted(set(pts))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

def _rdp(p, eps):
    if len(p) < 3: return list(p)
    (ax, ay), (bx, by) = p[0], p[-1]; n = math.hypot(bx - ax, by - ay) or 1.0
    d = [abs((bx - ax) * (q[1] - ay) - (by - ay) * (q[0] - ax)) / n for q in p[1:-1]]
    i = int(np.argmax(d)) + 1
    if d[i - 1] > eps: return _rdp(p[:i + 1], eps)[:-1] + _rdp(p[i:], eps)
    return [p[0], p[-1]]

def _simplify_ring(ring, eps):
    far = max(range(len(ring)), key=lambda i: math.hypot(ring[i][0] - ring[0][0], ring[i][1] - ring[0][1]))
    a = _rdp(ring[:far + 1], eps); b = _rdp(ring[far:] + [ring[0]], eps)
    return a[:-1] + b[:-1]

def _flatten(im, mask, k, sat=1.15):
    """The painted colours inside `mask`, flattened to k tones (nothing from outside the shape leaks in)."""
    arr = np.asarray(im).copy(); arr[~mask] = arr[mask].mean(0).astype(np.uint8)
    c = ImageEnhance.Color(Image.fromarray(arr).filter(ImageFilter.MedianFilter(7))).enhance(sat)
    return c.quantize(colors=k, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB").filter(ImageFilter.ModeFilter(9))

def _sticker(flat, poly=None, disc=False):
    a = Image.new("L", flat.size, 0); d = ImageDraw.Draw(a)
    if disc: d.ellipse((0, 0, flat.width - 1, flat.height - 1), fill=255)
    else: d.polygon(poly, fill=255)
    o = flat.convert("RGBA"); o.putalpha(a); return o

def sunset1_elements():
    """-> {'sun','tri','wedge'} RGBA cut-outs, and the blue / white of the painting."""
    cache = {n: os.path.join(MOT, f"sunset1_{n}.png") for n in ("sun", "tri", "wedge")}
    pal = os.path.join(MOT, "sunset1_palette.txt")
    if all(os.path.exists(p) for p in cache.values()) and os.path.exists(pal):
        cols = [tuple(int(v) for v in line.split()) for line in open(pal)]
        return {n: Image.open(p).convert("RGBA") for n, p in cache.items()}, cols
    os.makedirs(MOT, exist_ok=True)
    im = Image.open(os.path.join(ART, "sunset1.jpg")).convert("RGB"); a = np.asarray(im).astype(int)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    warm = Image.fromarray((((R > 195) & (B < 135) & (R >= G - 10)) * 255).astype(np.uint8), "L")
    warm = warm.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(7)).filter(ImageFilter.MaxFilter(3))
    def comp(seed):
        t = warm.copy(); ImageDraw.floodfill(t, seed, 128); return np.asarray(t) == 128
    out = {}
    for name, seed, k in (("tri", (300, 680), 3), ("wedge", (560, 590), 3)):
        m = comp(seed); ys, xs = np.nonzero(m); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        ring = _hull(list(zip(xs[::7].tolist(), ys[::7].tolist())))
        poly = [(x - x0, y - y0) for x, y in _simplify_ring(ring, 7)]
        out[name] = _sticker(_flatten(im.crop((x0, y0, x1, y1)), m[y0:y1, x0:x1], k), poly)
    cx, cy, r = 546, 300, 80                                                       # the sun disc, complete in the painting
    yy, xx = np.mgrid[:im.height, :im.width]; dm = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    out["sun"] = _sticker(_flatten(im.crop((cx - r, cy - r, cx + r, cy + r)), dm[cy - r:cy + r, cx - r:cx + r], 3), disc=True)
    nw = ~(((R > 195) & (B < 135) & (R >= G - 10)))                                 # everything that is not warm: the blues and the whites
    blues = Image.fromarray(np.asarray(im)[nw].reshape(-1, 1, 3)).quantize(colors=4, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    cols = sorted(set(blues.get_flattened_data() if hasattr(blues,'get_flattened_data') else blues.getdata()), key=lambda c: -sum(c))                      # white, pale blue, mid blue, deep blue
    for n, p in cache.items(): out[n].save(p)
    open(pal, "w").write("\n".join(" ".join(map(str, c)) for c in cols))
    return out, cols


# ------------------------------------------------------------------ the print
_cache = {}

def sunset_glass(scale=1.0, shift=(0, 0)):
    """Sunset (1): sun discs and orange shards in a tilted lattice of pale blue glass held by white lead. -> RGB, FW*S x FH*S."""
    key = ("sunset_glass", scale)
    if key not in _cache:
        el, cols = sunset1_elements()
        white, pale, deep = cols[0], cols[1], cols[3]
        T = int(round(130 * scale)) * S; L = T / math.sqrt(5); th = math.atan(0.5)       # 5 lattice squares per tile
        W3 = 3 * T; ct, st = math.cos(th), math.sin(th)
        yy, xx = np.mgrid[:W3, :W3].astype(np.float32)
        u = xx * ct + yy * st; v = -xx * st + yy * ct
        base = np.empty((W3, W3, 3), np.float32); base[:] = pale
        i = np.floor(u / L).astype(int); j = np.floor(v / L).astype(int); kind = (i + 2 * j) % 5
        # two of the five kinds of square are the painting's strong blue, with a pale brush stroke and white cloud on it
        fu = (u / L) % 1.0; fv = (v / L) % 1.0
        stroke = (np.abs((fu - 0.5) * 0.55 + (fv - 0.5) * 0.9) < 0.12) & (np.abs(fu - 0.5) < 0.36) & (np.abs(fv - 0.5) < 0.40)
        def blob(cx, cy, rx, ry): return ((fu - cx) / rx) ** 2 + ((fv - cy) / ry) ** 2 < 1
        cloud = blob(0.36, 0.62, 0.22, 0.10) | blob(0.64, 0.40, 0.15, 0.08) | blob(0.50, 0.50, 0.12, 0.07)
        base[kind == 2] = deep; base[kind == 4] = deep
        base[(kind == 2) & stroke] = pale; base[(kind == 4) & cloud] = white
        hw = 1.25 * S
        dl = np.minimum(np.minimum(fu, 1 - fu) * L, np.minimum(fv, 1 - fv) * L)          # distance to the nearest lead line, px
        lead = np.clip(hw - dl + 0.5, 0, 1)[..., None]
        base = base * (1 - lead) + np.array(white, np.float32) * lead
        big = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
        def put(sticker, cx, cy, fit, rot):
            s = sticker.copy(); sc = fit * L / max(s.size); s = s.resize((max(2, int(s.width * sc)), max(2, int(s.height * sc))), Image.LANCZOS)
            s = s.rotate(rot, expand=True, resample=Image.BICUBIC)
            big.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2)))
        deg = -math.degrees(th)
        for ii in range(-4, int(W3 / L) + 5):
            for jj in range(-4, int(W3 / L) + 5):
                k = (ii + 2 * jj) % 5; cu, cv = (ii + 0.5) * L, (jj + 0.5) * L
                cx, cy = cu * ct - cv * st, cu * st + cv * ct
                if not (-L < cx < W3 + L and -L < cy < W3 + L): continue
                if k == 0: put(el["sun"], cx, cy, 0.74, 0)
                elif k == 1: put(el["tri"], cx, cy, 0.80, deg + 10)
                elif k == 3: put(el["wedge"], cx, cy, 0.84, deg - 14)
        tile = np.asarray(big.convert("RGB"))[T:2 * T, T:2 * T]
        _cache[key] = tile
    t = _cache[key]; th_, tw = t.shape[:2]
    ny, nx = (FH * S) // th_ + 2, (FW * S) // tw + 2
    bigarr = np.tile(t, (ny, nx, 1)); ox, oy = int(shift[0] * S) % tw, int(shift[1] * S) % th_
    return Image.fromarray(bigarr[oy:oy + FH * S, ox:ox + FW * S])


if __name__ == "__main__":
    el, cols = sunset1_elements()
    sw = sunset_glass().crop((0, 0, 560, 560)).resize((420, 420), Image.LANCZOS)
    sw.save(os.path.join(MOT, "sunset_swatch.png")); print("palette", cols, "swatch ok")
