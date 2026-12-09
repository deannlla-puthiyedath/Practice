#!/usr/bin/env python3
"""My 2026 in 12 lines: one JSON spec in, one mp4 out.

    python3 build.py                      # build recap_spec.json -> year_recap_2026_v1.mp4 (+ 4 stills, + report)
    python3 build.py --sheet 1 5 9 ...    # quick contact sheet of those times (seconds), no video
    python3 build.py --stills-only        # re-cut the 4 stills from the existing mp4

Spec: title card, then one screen per month (small month name, then the line(s)), then the end card.
Each screen may carry its own "girl": the outfit she wears from that screen on. The outfit changes as a soft
crossfade (never a jump cut). Old single-girl specs still work: leave "girl" out and `default_girl` is used.

Look and feel are the reel 5 engine's: cut-letter tiles with the reel 5 pop-in, the same paper weave over every frame,
the Fort Kochi courtyard plate with its little live details, rose-logo sticker end card. No music, no voice.
"""
import os, sys, json, math, subprocess, glob, re
import numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import kit_paper as K
from kit_paper import W, H, ease, ramp, lerp, paste, INK
import outfits as O

SPEC_PATH = next((a for a in sys.argv[1:] if a.endswith(".json")), "recap_spec.json")
SPEC = json.load(open(SPEC_PATH))
FPS = SPEC.get("fps", 30)

# ---------------------------------------------------------------- timeline
T_TITLE, T_END = SPEC["title_dur"], SPEC["end_dur"]
XF = SPEC.get("outfit_fade", 0.6)
SCREENS = SPEC["screens"]
_t = T_TITLE
for sc in SCREENS:
    words = sum(len(l.split()) for l in sc["lines"])
    sc["dur"] = sc.get("dur") or max(2.4, round(1.0 + 0.2 * words, 2))      # a little longer for long lines
    sc["start"], sc["end"] = _t, _t + sc["dur"]; _t += sc["dur"]
END_START = _t; TOTAL = END_START + T_END
NFRAMES = int(round(TOTAL * FPS))
KEYS = [(0.0, SPEC["default_girl"])]                                          # (time the outfit starts, outfit)
for sc in SCREENS: KEYS.append((sc["start"], sc.get("girl") or KEYS[-1][1]))

# ---------------------------------------------------------------- girl
SC = SPEC["girl_scale"]; FEET = SPEC["girl_feet"]
def _scaled(name):
    im = O.load(name); return im.resize((int(im.width * SC), int(im.height * SC)), Image.LANCZOS)
GIRLS = {n: _scaled(n) for n in {k[1] for k in KEYS}}
_any = next(iter(GIRLS.values()))
PIVOT = (O.FEET_X * SC, O.FEET_Y * SC)                                        # her feet: she sways about them
TOPLEFT = (int(round(FEET[0] - PIVOT[0])), int(round(FEET[1] - PIVOT[1])))
_ARR = {n: np.asarray(im).astype(np.float32) for n, im in GIRLS.items()}

def mix(a, b, k):
    """Soft crossfade between two outfits (alpha-weighted, so the body underneath never changes)."""
    A, B = _ARR[a], _ARR[b]
    aa, ba = A[..., 3:4] / 255 * (1 - k), B[..., 3:4] / 255 * k
    al = aa + ba
    rgb = (A[..., :3] * aa + B[..., :3] * ba) / np.maximum(al, 1e-4)
    out = np.concatenate([rgb, al * 255], 2)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")

def outfit_at(t):
    """-> (image, name) for time t, crossfading in the window around each outfit change."""
    j = max(i for i, (s, _) in enumerate(KEYS) if t >= s - XF / 3)
    s, cur = KEYS[j]
    if j > 0 and KEYS[j - 1][1] != cur:
        k = ramp(t, s - XF / 3, s + 2 * XF / 3)
        if k < 1: return mix(KEYS[j - 1][1], cur, k)
    return GIRLS[cur]

def girl_layer(img, t):
    fig = outfit_at(t)
    ang = 0.7 * math.sin(2 * math.pi * t / 4.2)                               # a slow, small sway
    fig = fig.rotate(ang, center=PIVOT, resample=Image.BICUBIC)
    img.alpha_composite(fig, TOPLEFT)
    return img

# ---------------------------------------------------------------- text: cut-letter tiles (reel 5 engine)
CX = 465                                                                       # reel 5 text column, over the girl
LINE_MAX_W = 860
CARD_TOP = 240                                                                 # month name always sits here; lines hang below it

def _rows(im, size): return (im.height - 32) // int(size * 1.35)

def make_card(month, lines, seed):
    """Small month name over the line(s), stacked and centred. Biggest letters (72 down to 56) that keep every line to two
    rows, so the block clears her head and the lamp."""
    label = K.ransom(month, INK, size=54, seed=seed * 3 + 1, max_w=LINE_MAX_W)
    def one(l, size, sd):
        """One of my lines as cut letters. If it needs two rows, use the narrowest column that still gives two rows, so the
        two halves are even (no lonely last word). Tiles are seeded per character, so only the wrapping changes."""
        r = K.ransom(l, INK, size=size, seed=sd, max_w=LINE_MAX_W)
        if _rows(r, size) == 2:
            for mw in range(LINE_MAX_W - 6, 300, -6):
                r2 = K.ransom(l, INK, size=size, seed=sd, max_w=mw)
                if _rows(r2, size) != 2: break
                r = r2
        return r
    def tryall(size):
        rows = [one(l, size, seed * 7 + j * 5 + 3) for j, l in enumerate(lines)]
        return rows, [_rows(r, size) for r in rows]
    pick = None
    for sizes, ok in (((72, 68, 64, 60, 56), lambda n: max(n) <= 1),    # best: each of my lines on one row
                      ((72, 68, 64, 60, 56), lambda n: max(n) <= 2),      # else: at most two rows per line
                      ((72, 68, 64, 60, 56), lambda n: sum(n) <= 4)):     # else: four rows in all
        for size in sizes:
            rows, n = tryall(size)
            if ok(n): pick = rows; break
        if pick: break
    rows = pick or rows
    h = label.height - 14 + sum(r.height - 24 for r in rows) + 24
    w = max([label.width] + [r.width for r in rows])
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y = 0; card.alpha_composite(label, ((w - label.width) // 2, y)); y += label.height - 14
    for r in rows:
        card.alpha_composite(r, ((w - r.width) // 2, y)); y += r.height - 24
    return card

CARDS = [make_card(sc["month"], sc["lines"], i + 1) for i, sc in enumerate(SCREENS)]
TITLE = None
def _title():
    rows = [K.ransom(l, INK, size=96, seed=40 + j * 5, max_w=900) for j, l in enumerate(SPEC["title_lines"])]
    h = sum(r.height - 28 for r in rows) + 28; w = max(r.width for r in rows)
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for r in rows: c.alpha_composite(r, ((w - r.width) // 2, y)); y += r.height - 28
    return c
TITLE = _title()
NAME = K.ransom(SPEC["end_text"], INK, size=84, seed=21, max_w=1000)
LOGO = K.logo_sticker(230)
PLATE = K.plate_courtyard()

def pop(t, t0):
    u = (t - t0) / 0.22
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    return 0.8 + 0.28 * math.sin(u * math.pi * 0.7) if u < 0.7 else lerp(1.06, 1.0, (u - 0.7) / 0.3)

def cards_layer(img, t):
    if t < T_TITLE:                                                            # title: on screen from the very first frame
        al = min(1.0, (T_TITLE - t) / 0.12)
        paste(img, TITLE, CX, 470, alpha=al)
        return img
    for sc, card in zip(SCREENS, CARDS):
        a, b = sc["start"], sc["end"]
        if a <= t < b:
            al = min(1.0, (t - a) / 0.12, (b - t) / 0.12)
            paste(img, card, CX, CARD_TOP + card.height / 2, scale=pop(t, a), alpha=al)
    return img

# ---------------------------------------------------------------- shots
def shot_scene(t):
    img = K.courtyard_live(PLATE.copy(), t).convert("RGBA")
    girl_layer(img, t)
    return cards_layer(img, t)

def shot_end(t):
    u = t - END_START
    img = Image.fromarray((np.clip(K.paper_bg(), 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    p = pop(u, 0.5)
    if p: paste(img, LOGO, W / 2, 800, scale=p * 1.25)
    p = pop(u, 1.0)
    if p: paste(img, NAME, W / 2, 1070, scale=p)
    return img

END_FADE = 0.5
def frame(t):
    if t >= END_START:
        img = shot_end(t)
        if t - END_START < END_FADE:                                          # soft hand-off from December to the end card
            img = Image.blend(shot_scene(END_START - 0.001), img, ease((t - END_START) / END_FADE))
    else:
        img = shot_scene(t)
    arr = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    arr = arr * K.WEAVE_R5[..., None]                                         # the same paper weave over every frame
    return (np.clip(arr, 0, 1) * 255).astype(np.uint8)

def job(i): return frame(i / FPS).tobytes()

# ---------------------------------------------------------------- sound: no music, no voice
def _dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode().strip())

def _lufs(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]
    m = re.search(r"I:\s+(-?[\d.]+) LUFS", r); return float(m.group(1)) if m else None

def audio_args():
    """The soft natural sound bed only (assets/audio/bed_*.wav), crossfaded if one is too short, set to -20 LUFS with the peak
    held under -8 dBFS. Nothing new is made. With no beds in the folder the film carries a silent AAC track (reel 5 was silent
    too). Returns (ffmpeg input args, None, note); the video is input 0 (stdin), so the audio is input 1."""
    beds = sorted(glob.glob(os.path.join(HERE, "assets", "audio", "bed_*.wav")))
    if not beds:
        return ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"], None, "silent (no sound bed found in assets/audio)"
    XFD = 2.0; chain, got = [], 0.0
    while got < TOTAL + 1.0:                                                   # reuse the beds in order until there is enough
        b = beds[len(chain) % len(beds)]; chain.append(b); got += _dur(b) - (XFD if len(chain) > 1 else 0)
    ins = [x for b in chain for x in ("-i", b)]
    f = ""; last = "[0:a]"
    for i in range(1, len(chain)):
        f += f"{last}[{i}:a]acrossfade=d={XFD}:c1=tri:c2=tri[x{i}];"; last = f"[x{i}]"
    f += f"{last}atrim=0:{TOTAL:.3f},asetpts=N/SR/TB,afade=t=in:d=0.6,afade=t=out:st={TOTAL - 1.0:.3f}:d=1.0,aresample=44100,aformat=channel_layouts=stereo[a]"
    raw, final = os.path.join(HERE, ".bed_raw.wav"), os.path.join(HERE, ".bed_final.wav")
    subprocess.check_call(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", f, "-map", "[a]", raw])
    gain = -20.0 - _lufs(raw)                                                  # measure, then set the level
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.355:level=disabled", final])
    return ["-i", final], None, "bed: " + ", ".join(os.path.basename(x) for x in chain) + f" (gain {gain:+.1f} dB)"

def build():
    out = os.path.join(HERE, SPEC["out"])
    a_in, filt, a_note = audio_args()
    a_map = ["-filter_complex", filt, "-map", "0:v", "-map", "[aout]"] if filt else ["-map", "0:v", "-map", "1:a"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + a_in + \
          a_map + ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
                   "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, b in enumerate(pool.imap(job, range(NFRAMES), chunksize=6)):
            p.stdin.write(b)
            if k % 150 == 0: print(f"{k}/{NFRAMES}", flush=True)
    p.stdin.close(); assert p.wait() == 0, "ffmpeg failed"
    print("built", out, "|", a_note)
    return out

# ---------------------------------------------------------------- stills from the FINISHED file + report
def stills(video):
    base = os.path.splitext(video)[0]
    pick = {"title": T_TITLE * 0.55}
    for sc in SCREENS:
        if sc["month"] in ("April", "September"): pick[sc["month"].lower()] = (sc["start"] + sc["end"]) / 2 + 0.25
    pick["end_card"] = END_START + 2.4
    names = {}
    for name, t in pick.items():
        png = f"{base}_still_{name}.png"
        subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", png])
        names[name] = png
    return names

def report(video):
    d = _dur(video)
    r = subprocess.run(["ffmpeg", "-nostats", "-i", video, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    summ = r.split("Summary:")[-1]
    i = re.search(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", summ); pk = re.search(r"Peak:\s+(-?[\d.]+|-inf)\s+dBFS", summ)
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,channels",
                                     "-of", "csv=p=0", video]).decode().split()
    print("--- report")
    print(f"length   : {d:.2f} s ({NFRAMES} frames @ {FPS} fps)   size: {os.path.getsize(video) / 1e6:.1f} MB")
    print(f"streams  : {probe}")
    print(f"loudness : {i.group(1) if i else '?'} LUFS integrated, peak {pk.group(1) if pk else '?'} dBFS")
    print("timeline : title 0-%.1f | " % T_TITLE + " | ".join(f"{s['month'][:3]} {s['start']:.1f}-{s['end']:.1f}" for s in SCREENS) + f" | end card {END_START:.1f}-{TOTAL:.1f}")

if __name__ == "__main__":
    if "--sheet" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--sheet") + 1:] if re.fullmatch(r"[\d.]+", x)]
        with Pool(4) as p: fr = p.map(frame, ts)
        for t_, f in zip(ts, fr): Image.fromarray(f).save(f"/tmp/claude-0/s/787432103027/scratchpad/chk_{t_:05.1f}.png")
        cols = min(6, len(fr)); rows = (len(fr) + cols - 1) // cols
        sh = Image.new("RGB", (cols * 370 + 10, rows * 650 + 10), (240, 236, 228))
        for k, f in enumerate(fr): sh.paste(Image.fromarray(f).resize((360, 640), Image.LANCZOS), (10 + k % cols * 370, 10 + k // cols * 650))
        sh.save("/tmp/claude-0/s/787432103027/scratchpad/sheet.png")
        print("times", ts, "total", TOTAL)
    elif "--stills-only" in sys.argv:
        print(stills(os.path.join(HERE, SPEC["out"])))
    else:
        v = build(); print(stills(v)); report(v)
