"""Her paintings as repeating fabric prints.

Each print is one of her own paintings (assets/art/*.jpg): a square crop is flattened to a few colours (so it reads as cut
paper), mirrored 2 x 2 so the edges meet exactly, and repeated over the garment. No colour is invented: every colour in a
print is a colour of the painting it came from.

    python3 prints.py        -> assets/outfits/prints_sheet.png (all the prints side by side)
"""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageEnhance
from kit_paper import FW, FH, S, HERE

ART = os.path.join(HERE, "assets", "art")

# name: (painting file, crop box l,t,r,b as fractions, half-repeat size in figure pixels, number of flat colours)
RECIPES = {
    "sea":       ("sunset2",      (0.03, 0.52, 0.97, 0.98),  58, 6),    # Sunset (2): the blue boxes (the sea)
    "gold":      ("sunset2",      (0.52, 0.00, 1.00, 0.36),  54, 6, 2.6),  # Sunset (2): the yellow boxes and the sun
    "mosaic":    ("sunset1",      (0.30, 0.02, 1.00, 0.72),  74, 6),    # Sunset (1): orange glass
    "ice":       ("sunset1",      (0.00, 0.30, 0.55, 0.98),  74, 6),    # Sunset (1): the blue and white
    "leaves":    ("fraternizing", (0.02, 0.02, 0.60, 0.60),  86, 7),    # Fraternizing with the Enemy: orange sun, yellow, boxes
    "blueleaf":  ("fraternizing", (0.50, 0.30, 1.00, 0.95),  80, 8, 1.5),    # Fraternizing: blue half with leaves
    "loops":     ("himalayas",    (0.00, 0.00, 1.00, 1.00),  86, 5),    # Spring in the Himalayas: red and white loops
    "split":     ("fraternizing", (0.36, 0.10, 0.96, 0.70),  70, 7, 1.3),    # Fraternizing: where the yellow meets the blue
    "sun":       ("saint25",      (0.38, 0.30, 0.62, 0.50),  86, 4, 1.0),    # Saint No. 25: the yellow sun
    "church":    ("churchst",     (0.00, 0.12, 1.00, 0.92),  92, 6),    # Church Street: red blocks, black stripes, white
    "glyphs":    ("reverie",      (0.00, 0.00, 1.00, 0.55),  70, 5),    # Reverie: white glyphs
    "tiles":     ("sunset2",      (0.00, 0.00, 1.00, 1.00),  76, 7, 1.6),  # Sunset (2): the whole painting, gold sky over blue sea
}
# name -> function in motifs.py. These pick an element of a painting and repeat it, instead of tiling a crop of the painting.
MOTIF_PRINTS = {"sunset_glass": "sunset_glass"}
_cache = {}

def _tile(name, scale=1.0):
    if (name, scale) in _cache: return _cache[(name, scale)]
    src, (l, t, r, b), tile, k, *more = RECIPES[name]; sat = more[0] if more else 1.3
    im = Image.open(os.path.join(ART, src + ".jpg")).convert("RGB"); w, h = im.size
    im = im.crop((int(l * w), int(t * h), int(r * w), int(b * h)))
    s = min(im.size); im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
    px = int(tile * scale) * S
    work = im.resize((160, 160), Image.LANCZOS).filter(ImageFilter.MedianFilter(5))      # chunky, so the shapes stay bold
    work = ImageEnhance.Color(work).enhance(sat)
    q = work.quantize(colors=k, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    q = Image.blend(q, Image.new("RGB", q.size, (246, 238, 220)), 0.09)                    # a touch of paper, so nothing is neon
    q = q.filter(ImageFilter.ModeFilter(5)).resize((px, px), Image.BICUBIC)
    a = np.asarray(q); top = np.concatenate([a, a[:, ::-1]], 1); full = np.concatenate([top, top[::-1]], 0)
    _cache[(name, scale)] = full; return full

def get(name, scale=1.0, shift=(0, 0)):
    """-> RGB image, FW*S x FH*S, the print repeated over the whole figure canvas (scale > 1 = bigger motifs)."""
    if name in MOTIF_PRINTS:                                  # element prints (motifs.py): one cut-out element, repeated
        import motifs
        return getattr(motifs, MOTIF_PRINTS[name])(scale, shift)
    t = _tile(name, scale); th, tw = t.shape[:2]
    ny, nx = (FH * S) // th + 2, (FW * S) // tw + 2
    big = np.tile(t, (ny, nx, 1)); ox, oy = int(shift[0] * S) % tw, int(shift[1] * S) % th
    return Image.fromarray(big[oy:oy + FH * S, ox:ox + FW * S])

if __name__ == "__main__":
    names = list(RECIPES); sw = 280
    sheet = Image.new("RGB", (sw * 5 + 60, (sw + 34) * 2 + 20), (246, 240, 228)); d = ImageDraw.Draw(sheet)
    for i, n in enumerate(names):
        im = get(n).crop((0, 0, sw * 2, sw * 2)).resize((sw, sw), Image.LANCZOS)
        x, y = 10 + (i % 5) * (sw + 10), 10 + (i // 5) * (sw + 34)
        sheet.paste(im, (x, y + 22)); d.text((x, y + 4), n, fill=(36, 34, 112))
    out = os.path.join(HERE, "assets", "outfits", "prints_sheet.png"); os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out); print("wrote", out)
