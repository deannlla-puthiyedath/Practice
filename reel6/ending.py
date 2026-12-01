"""Reel 6, part 1, option 4 (strums and drone): two endings, audio only, 14 s to 28 s.
The strums sit on a 1.818 s grid (two beats at 66 bpm). The old ending cut the music at 21.8 s, before the sixth beat (23.09 s)
that the ear expects, so the wind led to a missing note. Now the sixth beat is the arrival (a soft open D), and the chord
before it is G, so the last two chords are no longer both D (A  D  G  D  G | D).
  ending_A: the music thins out and dies into the wind (the stop stays a stop)
  ending_B: the music keeps going, softer and sparser, under the wind, into the box wall at 28 s
  python3 ending.py <TimGM6mb.sf2>
"""
import os, subprocess, sys, wave
import numpy as np
import instr

HERE, SR = instr.HERE, instr.SR
BAR = 120 / 66
g = lambda k: 14.0 + k * BAR
W0, W1 = 14.0, 28.0
DMAJ = {2, 4, 6, 7, 9, 11, 1}
A = [45, 52, 57, 61, 64]; D = [50, 57, 62, 66]; G = [43, 50, 55, 59, 62]

def strum(t, notes, vel, step=0.11, dur=3.0):
    return [(t + i * step, m, dur, vel, "lead", "s") for i, m in enumerate(notes)]

def guitar(ending):
    e = strum(g(0), A, .30) + strum(g(1), D, .30) + strum(g(2), G, .30) + strum(g(3), D, .26) + strum(g(4), G[:4], .21, .13)
    if ending == "A":
        e += strum(g(5), [50, 57, 62, 66], .31, .15, 4.5)                  # arrival: a soft open D, strummed slowly
        e += [(g(6), 62, 4.0, .24, "lead", "s")]                        # one low D, the last heartbeat
    else:
        e += strum(g(5), [50, 57, 62, 66], .31, .13, 3.0)              # arrival
        e += strum(g(6), A[:4], .16, .14, 3.0) + strum(g(7), D, .13, .14, 3.0)   # and the pattern goes on into the boxes
    return e

def env(ending, t):
    """gain (0 to 1) of the cello drone"""
    if ending == "A": return np.interp(t, [g(4), g(5), 26.5], [1.0, .7, 0.0])
    return np.interp(t, [26.5, 28.0], [1.0, .55])

if __name__ == "__main__":
    music = instr.read(os.path.join(HERE, "music.wav")); amb = instr.read(os.path.join(HERE, "ambience.wav"))
    a, b = int(W0 * SR), int(W1 * SR); a1 = int(19.3 * SR)
    ref = np.sqrt(((music[:len(amb)] - amb)[a:a1] ** 2).mean())
    total = W1 + 3.0
    k = None
    for ending, label in (("A", "A_dies_into_the_wind"), ("B", "B_keeps_going")):
        eg = guitar(ending); assert all(e[1] % 12 in DMAJ for e in eg)
        gs = instr.reverb(instr.render_sampled(eg, {"s": 25}, total))[a:b]
        ec = [(14.0, 38, 14.5, .26, "lead", "c")]
        cs = instr.reverb(instr.render_sampled(ec, {"c": 42}, total))[a:b]
        tt = np.arange(b - a) / SR + W0
        cs = cs * env(ending, tt)[:, None]
        if ending == "A": gs = gs * np.interp(tt, [g(5), g(5) + 0.6, 26.5, 28.0], [1.0, 1.0, 0.45, 0.0])[:, None]   # after the arrival, a long fade
        wet = gs + cs
        if k is None: k = ref / (np.sqrt((wet[:a1 - a] ** 2).mean()) + 1e-9)    # same level as option 4 up to the 4th chord
        mix = wet * k + amb[a:b]
        if np.abs(mix).max() > 0.9: mix *= 0.9 / np.abs(mix).max()
        fi = int(0.1 * SR); mix[:fi] *= np.linspace(0, 1, fi)[:, None]; mix[-fi:] *= np.linspace(1, 0, fi)[:, None]
        wavp = os.path.join(HERE, "samples", f"part1_ending_{label}.wav")
        with wave.open(wavp, "w") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wavp, "-c:a", "aac", "-b:a", "160k", wavp[:-4] + ".m4a"], check=True)
        r = [20 * np.log10(np.sqrt((mix[i * SR:(i + 1) * SR].mean(1) ** 2).mean()) + 1e-9) for i in range(14)]
        print(label, "strums at", [round(e[0], 2) for e in eg if e[1] == min(x[1] for x in eg if abs(x[0] - e[0]) < 0.001 or True)][:0] or "", "RMS dB/s:", " ".join(f"{x:5.1f}" for x in r), flush=True)
