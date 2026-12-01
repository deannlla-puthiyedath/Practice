"""Reel 6 final mix: Della's two voices + calm ending, over the violin score.  See VOICE_MIX_PLAN.md.

  python3 mix.py            -> voice_bus.wav, mix.wav, della_antony_reel6.mp4 (needs frames.mp4 and music.wav)
  python3 mix.py audio      -> only voice_bus.wav and mix.wav (+ the level report)

Placement (reel seconds). Source times are where each line sits in Della's recording.
  worry.m4a   0.45-12.45   at 0.45     five worry lines, recorded in sync, distorted "inside her head"
  inner.m4a   six clips (below)        the inner voice: lower, doubled, spacious
  calm.m4a    8.30-16.00   at 42.70    the ending, clean (same voice, the noise is gone)
The inner voice's "Nope." (11.6 s in the file) is moved to 12.52, because in the recording it overlaps the end of the
worry line "...discipline" (which finishes at 12.18). "You're still not here" follows it, and "So take a deep breath"
moves 0.4 s earlier to sit nearer its tile.
"""
import os, subprocess, sys, tempfile, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
SR = 48000
TMP = tempfile.mkdtemp(prefix="reel6mix_")

def run(*a): subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def decode(path):
    out = os.path.join(TMP, os.path.basename(path) + ".wav")
    run("ffmpeg", "-y", "-i", path, "-ac", "1", "-ar", str(SR), out)
    return read(out)

def read(path):
    w = wave.open(path); ch = w.getnchannels()
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return a.reshape(-1, ch).T if ch > 1 else a

def write(path, a):
    a = np.asarray(a, np.float32)
    ch = 1 if a.ndim == 1 else a.shape[0]
    d = a if ch == 1 else a.T
    with wave.open(path, "w") as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(d, -1, 1) * 32767).astype(np.int16).tobytes())

def ffa(a, chain, tail=0.9):
    """run a mono signal through an ffmpeg audio filter chain; a tail of silence keeps echoes and reverb"""
    x = np.concatenate([a, np.zeros(int(tail * SR), np.float32)])
    i, o = os.path.join(TMP, "i.wav"), os.path.join(TMP, "o.wav")
    write(i, x)
    run("ffmpeg", "-y", "-i", i, "-af", chain, "-ar", str(SR), o)
    return read(o)

def lufs(path_or_arr):
    p = path_or_arr
    if not isinstance(p, str):
        p = os.path.join(TMP, "m.wav"); write(p, path_or_arr)
    r = subprocess.run(["ffmpeg", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    seg = r[r.rfind("Summary:"):]
    I = float([l for l in seg.splitlines() if l.strip().startswith("I:")][0].split()[1])
    tp = [l for l in seg.splitlines() if "Peak:" in l]
    return I, (float(tp[0].split()[1]) if tp else None)

def fade(x, n=int(0.012 * SR)):
    x = x.copy(); n = min(n, len(x) // 2)
    x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); return x

def cut(a, s, e): return fade(a[int(s * SR):int(e * SR)])

def put(bus, x, t):
    i = int(round(t * SR)); j = min(i + len(x), len(bus))
    if j > i: bus[i:j] += x[:j - i]

def denoise(x): return ffa(x, "highpass=f=70,afftdn=nr=6:nf=-52:tn=0", tail=0.0)[:len(x)]

def normalise(x, target):
    """gain a track so its integrated loudness is `target` LUFS"""
    I, _ = lufs(x)
    return x * 10 ** ((target - I) / 20)

# --------------------------------------------------------------------------------------- sounds
WORRY = ("highpass=f=220,lowpass=f=3600,acrusher=bits=11:mode=lin:aa=1:mix=0.25,"
         "aecho=0.8:0.5:35|70:0.25|0.15,acompressor=threshold=-22dB:ratio=3:attack=5:release=80:makeup=2")
INNER = ("highpass=f=80,rubberband=pitch=0.94:transients=crisp:formant=preserved,chorus=0.7:0.9:35|50:0.2|0.2:0.25|0.3:1.5|1.2,"
         "aecho=0.8:0.5:60|110:0.12|0.07,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=2")
CALM = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=2"

N = int(58.5 * SR)
def track(clips, chain, target):
    bus = np.zeros(N, np.float32)
    for src, (s, e), at, *gain in clips:
        x = denoise(cut(src, s, e))
        x = normalise(x, -20) * 10 ** ((gain[0] if gain else 0) / 20)
        x = ffa(x, chain)
        put(bus, x, at - 0.0)
    return normalise(bus, target)

def build_voice():
    worry, inner, calm = (decode(os.path.join(V, f)) for f in ("worry.m4a", "inner.m4a", "calm.m4a"))
    w = track([(worry, (0.45, 12.45), 0.45)], WORRY, -16)
    n = track([(inner, (8.30, 10.85), 8.30),      # Alright now, for real, come back.
               (inner, (11.45, 12.12), 12.35, 4),  # Nope. (+4 dB: it is the shortest, softest word)   (voiced 11.62 in the file, now at 12.52)
               (inner, (12.70, 14.35), 13.06),    # You're still not here.  (+0.36 s)
               (inner, (15.05, 17.35), 15.05),    # Focus on this bell.
               (inner, (17.95, 19.65), 17.55),    # So take a deep breath.  (-0.40 s)
               (inner, (19.90, 21.90), 19.90)],   # Like you're not afraid to feel.
              INNER, -14)
    c = track([(calm, (8.30, 16.00), 42.70)], CALM, -15)
    bus = w + n + c
    bus = ffa(bus, "equalizer=f=3000:t=q:w=1:g=3.5,equalizer=f=250:t=q:w=1:g=-1.5", tail=0.0)[:N]   # presence lift
    return bus, w, n, c

# --------------------------------------------------------------------------------------- music ducked under the voice
def duck_gain(voice, depth_db=9.0, attack=0.025, release=0.40):
    hop = int(0.01 * SR)
    env = np.array([np.sqrt((voice[i:i + 2 * hop] ** 2).mean()) for i in range(0, len(voice) - 2 * hop, hop)])
    db = 20 * np.log10(env + 1e-9)
    active = (db > -42).astype(np.float32)
    la, ho = int(0.09 / 0.01), int(0.15 / 0.01)                   # dip 90 ms before speech starts, stay down 150 ms after it ends (plucks have sharp attacks)
    ext = active.copy()
    for k in range(1, la + 1): ext[:-k] = np.maximum(ext[:-k], active[k:])
    for k in range(1, ho + 1): ext[k:] = np.maximum(ext[k:], active[:-k])
    active = ext
    g = np.ones(len(active), np.float32); cur = 1.0
    lo = 10 ** (-depth_db / 20)
    for i, a in enumerate(active):
        tgt = lo if a else 1.0
        k = 1 - np.exp(-0.01 / (attack if tgt < cur else release))
        cur += (tgt - cur) * k; g[i] = cur
    t = np.arange(len(g)) * 0.01 + 0.01
    return np.interp(np.arange(len(voice)) / SR, t, g).astype(np.float32)

def mix_audio():
    bus, w, n, c = build_voice()
    write(os.path.join(HERE, "voice_bus.wav"), bus)
    mus = read(os.path.join(HERE, "music_final.wav" if os.path.exists(os.path.join(HERE, "music_final.wav")) else "music.wav"))   # stereo, 57.5 s: guitar and cello score, with the bell, wind and street
    mus = np.pad(mus, ((0, 0), (0, max(0, N - mus.shape[1]))))[:, :N]
    I_m, _ = lufs(mus)
    mus = np.stack([ffa(mus[0], "equalizer=f=2800:t=q:w=0.7:g=-8,equalizer=f=1400:t=q:w=0.8:g=-4,equalizer=f=900:t=q:w=1:g=-3", tail=0.0)[:N], ffa(mus[1], "equalizer=f=2800:t=q:w=0.7:g=-8,equalizer=f=1400:t=q:w=0.8:g=-4,equalizer=f=900:t=q:w=1:g=-3", tail=0.0)[:N]])
    I_m, _ = lufs(mus)
    mus = mus * 10 ** ((-18 - I_m) / 20)                      # the score alone: -18 LUFS, two-band ducked under speech
    # two-band ducking: the body of the violin (below 1 kHz) drops 12 dB under speech, the consonant range (above 1 kHz) drops 28 dB
    lo = np.stack([ffa(m_, "lowpass=f=1000:poles=2", tail=0.0)[:N] for m_ in mus])
    hi = np.stack([ffa(m_, "highpass=f=1000:poles=2", tail=0.0)[:N] for m_ in mus])
    mus = lo * duck_gain(bus, depth_db=14.0)[None, :] + hi * duck_gain(bus, depth_db=28.0)[None, :]
    out = np.stack([bus + mus[0], bus + mus[1]])
    g = 1.0
    for _ in range(4):                                         # reach about -14 LUFS through a real limiter, true peak under -1.5 dBTP
        I0, _ = lufs(out); g *= 10 ** ((-14 - I0) / 20) if _ == 0 else 1.0
        x = out * g
        lim = os.path.join(TMP, "lim_in.wav"); limo = os.path.join(TMP, "lim_out.wav"); write(lim, x)
        run("ffmpeg", "-y", "-i", lim, "-af", "alimiter=limit=0.80:attack=5:release=60:level=false", limo)
        y = read(limo); I1, tp1 = lufs(y)
        if abs(I1 + 14) < 0.25: break
        g *= 10 ** ((-14 - I1) / 20)
    out = y
    print("final loudness / true peak:", lufs(out))
    g = 1.0
    # report: in each voiced window the voice must be at least 10 dB over the music
    wins = [("worry 1-2", 0.6, 3.4), ("worry 3", 3.8, 5.2), ("worry 4", 6.0, 7.4), ("worry 5", 10.6, 12.2),
            ("inner 1", 8.5, 10.7), ("inner nope", 12.5, 12.9), ("inner 2", 13.2, 14.5), ("inner 3", 15.2, 17.2),
            ("inner 4", 17.7, 19.1), ("inner 5", 20.0, 21.6),
            ("calm 1", 43.0, 44.3), ("calm 2", 44.6, 46.0), ("calm 3", 47.0, 48.0), ("calm 4", 49.2, 50.3)]
    rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
    print("voice over music (dB), each spoken line:")
    worst = 99
    for name, s, e in wins:
        a, b = int(s * SR), int(e * SR)
        d = rms(bus[a:b] * g) - rms(mus[:, a:b].mean(0) * g)
        worst = min(worst, d); print(f"  {name:11s} {d:5.1f}")
    print("weakest line:", round(worst, 1), "dB over the music")
    write(os.path.join(HERE, "mix.wav"), out)
    return out

def make_video():
    frames = os.path.join(HERE, "frames.mp4")
    out = os.path.join(HERE, "della_antony_reel6.mp4"); chat = os.path.join(HERE, "reel6_chat.mp4")
    run("ffmpeg", "-y", "-i", frames, "-i", os.path.join(HERE, "mix.wav"), "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
        "-movflags", "+faststart", out)
    run("ffmpeg", "-y", "-i", out, "-c:v", "libx264", "-preset", "slow", "-b:v", "1400k", "-maxrate", "2000k", "-bufsize", "4000k",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", chat)
    print("wrote", out, "and", chat)

if __name__ == "__main__":
    mix_audio()
    if len(sys.argv) < 2 or sys.argv[1] != "audio": make_video()
