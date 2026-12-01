"""Reel 6 instrument samples: the same notes and rhythm as music.py, in different instruments and registers.
  A  violin (synth)            lead / second / pad one octave lower
  B  cello (synth)             lead / second / pad two octaves lower
  C  cello (sampled)           same notes as B, real recorded samples (a small General MIDI soundfont)
  D  acoustic guitar (sampled) plucked, one octave lower
  E  cello + guitar (sampled)  cello leads, guitar doubles the second voice and the worry staccato
The WORRY staccato stays HIGH (as in the reel); the CALM voices go deep. Wind, bell and street are the real ones from the reel.

  python3 instr.py <path to TimGM6mb.sf2>       -> samples/*.mp4
"""
import math, os, subprocess, sys, wave
import numpy as np
from numpy.fft import rfft, irfft

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
BEAT = 60 / 66
rng = np.random.default_rng(5)
SF2 = sys.argv[1] if len(sys.argv) > 1 else None

def hz(m): return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)
def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def band_noise(n, lo=1500, hi=7000):
    x = rng.standard_normal(n); X = rfft(x); fr = np.fft.rfftfreq(n, 1 / SR)
    X *= ((fr > lo) & (fr < hi)) * 1.0
    y = irfft(X, n); return y / (np.abs(y).max() + 1e-9)

# ---------------------------------------------------------------- body resonances (fixed in Hz: they do not move with the note)
def body_violin(f):
    f = np.asarray(f, float)
    r = 1 + 1.5 * np.exp(-((f - 290) / 110) ** 2) + 0.9 * np.exp(-((f - 450) / 140) ** 2) \
        + 1.1 * np.exp(-((f - 2800) / 750) ** 2) + 0.5 * np.exp(-((f - 1300) / 450) ** 2)
    return r / (1 + (f / 7000) ** 4)
def body_cello(f):
    f = np.asarray(f, float)
    r = 1 + 1.4 * np.exp(-((f - 110) / 50) ** 2) + 1.2 * np.exp(-((f - 190) / 60) ** 2) \
        + 1.0 * np.exp(-((f - 1100) / 450) ** 2) + 0.5 * np.exp(-((f - 2400) / 800) ** 2)
    return r / (1 + (f / 6500) ** 4)
INST = {"violin": dict(body=body_violin, slope=1.05, vib_rate=5.3, vib_depth=11, atk=1.0),
        "cello": dict(body=body_cello, slope=1.10, vib_rate=5.0, vib_depth=9, atk=1.4)}

def arco(m, dur, vel, vib, inst, flute=0.0, rel=0.22):
    """One bowed note = a stack of harmonics (a sawtooth-like bow motion) shaped by the instrument body."""
    P = INST[inst]
    n = int(SR * (dur + rel)); t = np.arange(n) / SR; f0 = float(hz(m)); sig = np.zeros(n)
    for det in (-2.5, 2.5):                                          # two voices a hair apart = bow shimmer
        vr = P["vib_rate"] + 0.25 * np.sin(0.7 * t + det)
        vd = vib * P["vib_depth"] * sstep((t - 0.28) / 0.55)         # vibrato (cents) grows in after the note speaks
        f_t = f0 * 2 ** ((vd * np.sin(2 * np.pi * vr * t) + det) / 1200)
        ph = 2 * np.pi * np.cumsum(f_t) / SR; phases = rng.uniform(0, 6.28, 40)
        for k in range(1, 29):                                       # harmonic k:  amplitude k^-slope  x  body(k f0)
            fk = f0 * k
            if fk > 11000: break
            a = (k ** -P["slope"]) * float(P["body"](fk)) * (1 if k < 6 else (1 - 0.8 * flute))
            sig += a * np.sin(k * ph + phases[k])
    a = (0.055 + 0.07 * (1 - vel)) * P["atk"]
    env = sstep(t / a) * np.where(t < dur, 1.0, np.exp(-(t - dur) / (rel / 3.2))) * (1 + 0.06 * np.sin(2 * np.pi * 0.35 * t))
    sig = sig * env
    sig += (band_noise(n) * 0.045 * np.exp(-t / 0.12) + band_noise(n, 800, 3500) * 0.012 * env) * (np.abs(sig).max() + 1e-9)
    return sig / (np.abs(sig).max() + 1e-9) * vel * 0.5

# ---------------------------------------------------------------- the notes (from music.py), as events
def events():
    ev = []                                                         # (t, midi, dur, vel, role)
    pat = [71, 73, 74, 78, 76, 74, 73, 74]; tt, i = 0.25, 0
    while tt < 7.9:
        ev.append((tt, pat[i % 8], 0.16, 0.32 + 0.1 * tt / 9, "worry"))
        if i % 8 == 0: ev.append((tt, [59, 55, 57, 54][(i // 8) % 4], 2.0, 0.30, "wbass"))
        i += 1; tt += 0.27
    for t0, m1, m2, d in ((8.2, 78, 74, 2.3), (10.5, 76, 73, 2.1), (12.6, 74, 71, 2.2), (14.8, 73, 69, 2.4)):
        ev += [(t0, m1, d, 0.42, "lead"), (t0 + 0.05, m2, d, 0.26, "second")]
    ev += [(17.2, 81, 4.6, 0.45, "lead"), (17.3, 74, 4.6, 0.22, "second")]
    mel = [(74, 2), (76, 1), (78, 2), (81, 1), (79, 2), (78, 1), (76, 3), (78, 2), (81, 1), (83, 2), (85, 1), (86, 3), (85, 2), (83, 1), (81, 3)]
    t0 = 28.3
    for m, nb in mel:
        if t0 > 42.0: break
        d = nb * BEAT * 0.5 - 0.04
        ev += [(t0, m, d, 0.48, "lead"), (t0 + 0.03, m - 4 if m - 4 not in (70, 75) else m - 3, d, 0.27, "second")]
        t0 += nb * BEAT * 0.5
    for ts in (28.0, 29.8, 31.9, 34.2, 36.7, 39.2):
        ev += [(ts, 62, 2.2, 0.30, "pad"), (ts + 0.05, 69, 2.2, 0.20, "pad")]
    return ev

# role -> (instrument, shift in semitones, lowest allowed note)
CFG = {
    "A_violin_synth":  dict(lead=("v", -12, 55), second=("v", -12, 55), pad=("v", -12, 55), worry=("v", 0, 0), wbass=("v", 0, 0)),
    "B_cello_synth":   dict(lead=("c", -24, 36), second=("c", -24, 36), pad=("c", -24, 36), worry=("c", 0, 0), wbass=("c", 0, 0)),
    "C_cello_sampled": dict(lead=("c", -24, 36), second=("c", -24, 36), pad=("c", -24, 36), worry=("c", 0, 0), wbass=("c", 0, 0)),
    "D_guitar_sampled": dict(lead=("g", -12, 40), second=("g", -12, 40), pad=("g", -12, 40), worry=("g", 0, 0), wbass=("g", 0, 0)),
    "E_cello_guitar_sampled": dict(lead=("c", -24, 36), second=("g", -12, 40), pad=("c", -24, 36), worry=("g", 0, 0), wbass=("c", 0, 0)),
}

def mapped(ev, cfg):
    out = []
    for t, m, d, v, role in ev:
        who, sh, lo = cfg[role]
        m2 = m + sh
        while lo and m2 < lo: m2 += 12
        out.append((t, m2, d, v, role, who))
    return out

# ---------------------------------------------------------------- renderers
def reverb(x):                                                      # the same room as the reel (2 s decaying noise)
    ir_len = int(SR * 2.0); r = np.random.default_rng(5)
    ir = r.standard_normal((2, ir_len)) * np.exp(-np.arange(ir_len) / SR * 2.6) * 0.022; ir[:, 0] = 1.0
    nfft = 1 << int(np.ceil(np.log2(len(x) + ir_len)))
    return np.stack([irfft(rfft(x[:, c], nfft) * rfft(ir[c], nfft), nfft)[:len(x)] for c in range(2)], 1)

def render_synth(evs, inst_of, total):
    out = np.zeros((int(SR * total), 2))
    for t, m, d, v, role, who in evs:
        if who not in inst_of: continue
        inst = inst_of[who]
        if role == "worry": sig = arco(m, d, v, 0.3, inst, rel=0.1)
        elif role == "wbass": sig = arco(m, d, v, 0.6, inst, rel=0.5)
        elif role == "pad": sig = arco(m, d, v, 0.6, inst, rel=0.8)
        elif role == "second": sig = arco(m, d, v, 0.8, inst, rel=0.6)
        else: sig = arco(m, d, v, 1.0, inst, rel=0.6)
        pan = {"lead": 0.15, "second": -0.25, "pad": -0.4, "wbass": -0.35, "worry": 0.2}[role]
        i = int(t * SR); j = min(i + len(sig), len(out))
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        out[i:j, 0] += sig[:j - i] * l; out[i:j, 1] += sig[:j - i] * r
    return out

def render_sampled(evs, prog_of, total):
    import tinysoundfont
    syn = tinysoundfont.Synth(gain=0, samplerate=SR); sf = syn.sfload(SF2)
    chans = {}
    for k, (who, prog) in enumerate(prog_of.items()):
        syn.program_select(k, sf, 0, prog); chans[who] = k
    acts = []
    for t, m, d, v, role, who in evs:
        if who not in chans: continue
        dur = d if role != "worry" else 0.14                         # plucked or short bows: staccato
        acts.append((t, 1, chans[who], m, min(127, int(30 + v * 150))))
        acts.append((t + dur, 0, chans[who], m, 0))
    acts.sort(key=lambda a: (a[0], a[1]))
    n_total = int(SR * total); parts = []; pos = 0
    for t, on, ch, m, vel in acts:
        n = min(int(t * SR), n_total) - pos
        if n > 0:
            parts.append(np.frombuffer(syn.generate(n), np.float32).reshape(-1, 2).copy()); pos += n
        syn.noteon(ch, m, vel) if on else syn.noteoff(ch, m)
    if pos < n_total: parts.append(np.frombuffer(syn.generate(n_total - pos), np.float32).reshape(-1, 2).copy())
    return np.concatenate(parts)[:n_total].astype(np.float64)

def read(path):
    w = wave.open(path); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    return a.reshape(-1, w.getnchannels())

PARTS = {"1_breath": (14.0, 24.0), "2_boxes": (28.0, 38.0), "3_worry_to_inner": (4.0, 14.0)}

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "samples"), exist_ok=True)
    music = read(os.path.join(HERE, "music.wav")); amb = read(os.path.join(HERE, "ambience.wav"))
    ref_music = music[:len(amb)] - amb
    ev_all = events()
    for pname, (w0, w1) in PARTS.items():
        ev = [e for e in ev_all if w0 - 3.0 <= e[0] <= w1]
        a, b = int(w0 * SR), int(w1 * SR)
        ref_rms = np.sqrt((ref_music[a:b] ** 2).mean())
        for cname, cfg in CFG.items():
            evs = mapped(ev, cfg); total = w1 + 3.0
            if cname.startswith("A"): dry = render_synth(evs, {"v": "violin"}, total)
            elif cname.startswith("B"): dry = render_synth(evs, {"c": "cello"}, total)
            elif cname.startswith("C"): dry = render_sampled(evs, {"c": 42}, total)
            elif cname.startswith("D"): dry = render_sampled(evs, {"g": 24}, total)
            else: dry = render_sampled(evs, {"c": 42, "g": 24}, total)
            wet = reverb(dry)[a:b]
            wet = wet * (ref_rms / (np.sqrt((wet ** 2).mean()) + 1e-9))           # same loudness as the reel's violin
            mix = wet + amb[a:b]
            if np.abs(mix).max() > 0.9: mix *= 0.9 / np.abs(mix).max()
            fi = int(0.1 * SR); mix[:fi] *= np.linspace(0, 1, fi)[:, None]; mix[-fi:] *= np.linspace(1, 0, fi)[:, None]
            wavp = os.path.join(HERE, "samples", f"{pname}_{cname}.wav")
            with wave.open(wavp, "w") as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
            outp = os.path.join(HERE, "samples", f"{pname}_{cname}.mp4")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(w0), "-t", "10", "-i", os.path.join(HERE, "frames.mp4"), "-i", wavp,
                            "-map", "0:v", "-map", "1:a", "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "29", "-preset", "veryfast",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", outp], check=True)
            print("made", os.path.basename(outp), flush=True)
