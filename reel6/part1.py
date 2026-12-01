"""Reel 6, part 1 ("So take a deep breath", 14 to 24 s): five different compositions, audio only.
All in D major, 66 bpm, ending on a D chord at about 21 s; the music rests from 21.8 s and the wind carries the stop.
Nothing above F#4. The notes ring and overlap (rolled chords, long notes), no staccato.
Instruments (small General MIDI soundfont, real recorded samples): g = nylon guitar, s = steel guitar, c = cello.

  python3 part1.py <TimGM6mb.sf2>   -> samples/part1_option*.m4a
"""
import os, subprocess, sys, wave
import numpy as np
import instr                                    # sampler, reverb, reel ambience (reads the .sf2 path from sys.argv[1])

HERE = instr.HERE; SR = instr.SR; B = 60 / 66
W0, W1 = 14.0, 24.0
DMAJ = {2, 4, 6, 7, 9, 11, 1}                   # D E F# G A B C#

def roll(t, notes, step=0.08, dur=2.6, vel=0.26, who="g"):
    return [(t + i * step, m, dur, vel, "lead", who) for i, m in enumerate(notes)]
def n(t, m, d, v, who): return [(t, m, d, v, "lead", who)]

def opt1():     # breath cycle: one guitar, a rising arpeggio (in), a falling one (out), a soft D chord to rest
    e = []
    for t, m, v in ((14.0, 45, .26), (14.6, 52, .28), (15.2, 57, .30), (15.8, 61, .32), (16.4, 64, .34)): e += n(t, m, 3.0, v, "g")
    for t, m, v in ((17.2, 66, .32), (17.9, 62, .30), (18.6, 57, .28), (19.3, 54, .26), (20.0, 50, .24), (20.8, 45, .22)): e += n(t, m, 3.2, v, "g")
    e += roll(21.0, [50, 57, 62, 66], 0.09, 3.5, 0.20)
    return e

def opt2():     # slow chords on the guitar under a deep cello tune (one long line going down, A to D)
    e = []
    for t, ch in ((14.0, [45, 52, 57, 61, 64]), (15.8, [50, 57, 62, 66]), (17.6, [43, 50, 55, 59, 62]), (19.4, [50, 57, 62, 66]), (21.2, [50, 57, 62, 66])):
        e += roll(t, ch, 0.08, 2.8, 0.22)
    for t, m, d in ((14.0, 61, 1.75), (15.8, 62, 1.75), (17.6, 59, 1.75), (19.4, 57, 1.0), (20.4, 54, 0.9), (21.3, 50, 1.6)): e += n(t, m, d, 0.34, "c")
    return e

def opt3():     # lullaby pulse: a soft bass pulse on the guitar gives the tempo, a gentle tune sits on top
    e = []
    bass = [(45, 52), (50, 57), (43, 50), (50, 57)]
    for bar, (lo, hi) in enumerate(bass):
        t = 14.0 + bar * 2 * B
        e += n(t, lo, 1.8, 0.22, "g") + n(t + B, hi, 1.8, 0.18, "g")
    e += n(14.0 + 4 * 2 * B, 50, 3.0, 0.20, "g")
    for t, m, d in ((14.0, 61, 1.8), (15.8, 62, 0.9), (16.7, 66, 0.9), (17.6, 64, 0.9), (18.5, 62, 0.9), (19.4, 57, 0.9), (20.3, 62, 2.4)):
        e += n(t + 0.02, m, d + 0.8, 0.30, "g")
    return e

def opt4():     # slow strums on a steel-string guitar over one low cello D held underneath
    e = []
    for t, ch in ((14.0, [45, 52, 57, 61, 64]), (15.8, [50, 57, 62, 66]), (17.6, [43, 50, 55, 59, 62]), (19.4, [50, 57, 62, 66]), (21.2, [50, 57, 62, 66])):
        e += roll(t, ch, 0.11, 2.8, 0.30, "s")
    e += n(14.0, 38, 7.6, 0.26, "c")
    return e

def opt5():     # cello alone sings one long arc (up with the breath, down to rest); the guitar only marks the beat of each bar
    e = []
    for t, m, d in ((14.0, 57, 1.75), (15.8, 61, 0.85), (16.7, 62, 1.9), (18.7, 64, 0.85), (19.6, 66, 0.85), (20.5, 62, 0.85), (21.4, 50, 1.6)): e += n(t, m, d, 0.34, "c")
    for t, m in ((14.0, 45), (15.8, 50), (17.6, 50), (19.4, 50), (21.2, 50)): e += n(t, m, 2.6, 0.20, "g")
    return e

OPTIONS = [("1_breath_cycle", opt1, {"g": 24}), ("2_chords_and_cello", opt2, {"g": 24, "c": 42}), ("3_lullaby_pulse", opt3, {"g": 24}),
           ("4_strums_and_drone", opt4, {"s": 25, "c": 42}), ("5_cello_arc", opt5, {"g": 24, "c": 42})]

if __name__ == "__main__":
    music = instr.read(os.path.join(HERE, "music.wav")); amb = instr.read(os.path.join(HERE, "ambience.wav"))
    a, b = int(W0 * SR), int(W1 * SR); a2 = int(22.0 * SR)
    ref = np.sqrt(((music[:len(amb)] - amb)[a:a2] ** 2).mean())
    gate = np.ones(b - a)
    t = np.arange(b - a) / SR + W0
    gate = np.where(t < 21.8, 1.0, np.where(t < 22.6, (22.6 - t) / 0.8, 0.0))
    for name, fn, progs in OPTIONS:
        ev = fn()
        assert all(e[1] % 12 in DMAJ for e in ev), name                  # every note is in D major
        top = max(e[1] for e in ev); low = min(e[1] for e in ev)
        dry = instr.render_sampled(ev, progs, W1 + 3.0)
        wet = instr.reverb(dry)[a:b] * gate[:, None]
        wet = wet * (ref / (np.sqrt((wet[:a2 - a] ** 2).mean()) + 1e-9))
        mix = wet + amb[a:b]
        if np.abs(mix).max() > 0.9: mix *= 0.9 / np.abs(mix).max()
        fi = int(0.1 * SR); mix[:fi] *= np.linspace(0, 1, fi)[:, None]; mix[-fi:] *= np.linspace(1, 0, fi)[:, None]
        wavp = os.path.join(HERE, "samples", f"part1_option{name}.wav")
        with wave.open(wavp, "w") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
        outp = wavp[:-4] + ".m4a"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wavp, "-c:a", "aac", "-b:a", "160k", outp], check=True)
        r = 20 * np.log10(np.sqrt((mix ** 2).mean()) + 1e-9)
        print(f"{name:22s} notes {len(ev):3d}  range {low}-{top} (max {['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][top%12]}{top//12-1})  RMS {r:.1f} dB  peak {20*np.log10(np.abs(mix).max()):.1f} dB", flush=True)
