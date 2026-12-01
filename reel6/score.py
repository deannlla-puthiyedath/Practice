"""Reel 6 final score (guitar and cello, sampled), same notes and rhythm as the violin score, lower. -> music_final.wav (57.5 s)
  0 - 14      worry staccato (high) and the inner voice (deep), plucked nylon guitar   (sample D, parts 2 and 3)
  14 - 28     option 4, ending A: slow strums on a steel-string guitar over one low cello D; the sixth beat (23.09 s)
              is the arrival, then the music dies into the wind                         (Della's pick)
  28 - 42.2   the box wall, plucked nylon guitar                                        (sample D)
  42.4 - 51.4 home: rolled nylon-guitar chords, one every 2.25 s
  51.4 - 54.4 the reveal: a cello swell under a rolled D chord
  54.5 - 57.5 coda: a long cello D and a soft D chord
The bell, wind and street are the reel's own (ambience.wav). Each section is set to the loudness of the old violin score in the same
place, so the arc of the reel (quiet worry, full box wall, gentle ending) stays the same.
  python3 score.py <TimGM6mb.sf2>
"""
import os, sys, wave
import numpy as np
import instr, ending

HERE, SR = instr.HERE, instr.SR
TOTAL = 57.5

def rms(x): return np.sqrt((x ** 2).mean()) + 1e-12

def stem(evs, progs, w0, w1, ref_music):
    """render events through the sampler and the reel's room, scale to the old violin score's loudness in [w0, w1]"""
    wet = instr.reverb(instr.render_sampled(evs, progs, TOTAL + 3.0))[:int(TOTAL * SR)]
    a, b = int(w0 * SR), int(w1 * SR)
    return wet * (rms(ref_music[a:b]) / rms(wet[a:b])), wet

def roll(t, notes, vel, step=0.07, dur=2.3, who="g"):
    return [(t + i * step, m, dur, vel, "lead", who) for i, m in enumerate(notes)]

if __name__ == "__main__":
    music = instr.read(os.path.join(HERE, "music.wav")); amb = instr.read(os.path.join(HERE, "ambience.wav"))
    n = int(TOTAL * SR); violin = (music[:n] - amb[:n])
    ev = instr.events(); D = instr.mapped(ev, instr.CFG["D_guitar_sampled"])
    parts = []

    # 0 - 14: worry (high, staccato) and the inner voice (deep); the last inner notes stop at 14.0, where the strums begin
    s1 = [(t, m, min(d, 14.0 - t), v, role, who) for (t, m, d, v, role, who) in D if t < 14.0]
    parts.append(stem(s1, {"g": 24}, 0.3, 14.0, violin)[0])

    # 14 - 28: option 4, ending A (steel strums over a cello D, the arrival on the sixth beat, then the wind alone)
    k_ref = rms(violin[int(14.0 * SR):int(19.3 * SR)])
    tt = np.arange(n) / SR
    gs = instr.reverb(instr.render_sampled(ending.guitar("A"), {"s": 25}, TOTAL + 3.0))[:n]
    cs = instr.reverb(instr.render_sampled([(14.0, 38, 14.5, .26, "lead", "c")], {"c": 42}, TOTAL + 3.0))[:n]
    cs = cs * ending.env("A", tt)[:, None]
    gs = gs * np.interp(tt, [ending.g(5), ending.g(5) + 0.6, 26.5, 28.0], [1.0, 1.0, 0.45, 0.0])[:, None]
    sec = (gs + cs) * np.where((tt >= 13.9) & (tt < 28.2), 1.0, 0.0)[:, None]
    a, b = int(14.0 * SR), int(19.3 * SR)
    parts.append(sec * (k_ref / rms(sec[a:b])))

    # 28 - 42.2: the box wall
    s3 = [e for e in D if 28.0 <= e[0] <= 42.0]
    parts.append(stem(s3, {"g": 24}, 28.0, 42.0, violin)[0])

    # 42.4 - 51.4: home
    s4 = []
    for i, (m1, m2, m3) in enumerate(((78, 74, 69), (76, 73, 69), (74, 71, 67), (73, 69, 64))):
        s4 += roll(42.15 + i * 2.25, [m3 - 12, m2 - 12, m1 - 12], 0.28)   # each chord just before Della's line, as a cue
    parts.append(stem(s4, {"g": 24}, 42.4, 51.4, violin)[0])

    # 51.4 - 54.4: the reveal (cello swell + a rolled D chord); 54.5 - 57.5: coda
    s5 = roll(51.4, [50, 57, 62, 66], 0.30, 0.10, 3.5) + [(51.4, 50, 3.3, .40, "lead", "c"), (51.5, 57, 3.3, .30, "lead", "c"), (52.1, 62, 2.6, .28, "lead", "c")]
    parts.append(stem(s5, {"g": 24, "c": 42}, 51.4, 54.4, violin)[0])
    s6 = [(54.5, 50, 2.9, .30, "lead", "c")] + roll(54.55, [50, 57, 62], 0.20, 0.12, 3.5)
    parts.append(stem(s6, {"g": 24, "c": 42}, 54.5, 57.5, violin)[0])

    # the stems only sound inside their own sections: ring-outs are allowed to overlap into the next one
    mix = sum(parts) + amb[:n]
    fi = int(0.15 * SR); mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    fo = int(1.1 * SR); mix[-fo:] *= (np.linspace(1, 0, fo) ** 1.5)[:, None]
    mix = mix * (0.8 / np.abs(mix).max())
    with wave.open(os.path.join(HERE, "music_final.wav"), "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    print("music_final.wav", len(mix) / SR, "s  peak", round(20 * np.log10(np.abs(mix).max()), 1), "dB")
