"""Reel 6 final score (guitar and cello, sampled), same notes and rhythm as the violin score, lower. -> music_final.wav (57.5 s)
  0 - 14      worry staccato (high) and the inner voice (deep), plucked nylon guitar   (sample D, parts 2 and 3)
  14 - 28     option 4, ending A: slow strums on a steel-string guitar over one low cello D; the sixth beat (23.09 s)
              is the arrival, then the music dies into the wind                         (Della's pick)
  28 - 42.2   the box wall, plucked nylon guitar                                        (sample D)
  42.4 - 57.5 home, reveal, coda: the original chords and timing, played with option 4's instruments (steel-string strums
              over one low cello D); the drone and the last strum die away at the very end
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

    # 42.4 - 57.5: home, the reveal and the coda: the ORIGINAL chords and timing, played with option 4's instruments
    # (slow steel-string strums over one low cello D), and at the very end the music dies away, like ending A
    end_g = []
    for i, (m1, m2, m3) in enumerate(((78, 74, 69), (76, 73, 69), (74, 71, 67), (73, 69, 64))):
        end_g += ending.strum(42.4 + i * 2.25, [m3 - 12, m2 - 12, m1 - 12], .30, .11, 3.0)      # original home chords, original times
    end_g += ending.strum(51.4, [50, 57, 62, 69], .30, .13, 3.5) + [(52.1, 74, 2.6, .26, "lead", "s")]   # the reveal (original 74, 81, 86, an octave down)
    end_g += ending.strum(54.5, [50, 57, 62, 66, 74], .24, .16, 3.5)                                 # the coda (original 86 and 78, an octave down)
    eg = instr.reverb(instr.render_sampled(end_g, {"s": 25}, TOTAL + 3.0))[:n]
    ec = instr.reverb(instr.render_sampled([(42.4, 38, 15.0, .24, "lead", "c")], {"c": 42}, TOTAL + 3.0))[:n]
    ec = ec * np.interp(tt, [42.0, 42.4, 55.0, 57.5], [0.0, 1.0, 1.0, 0.0])[:, None]                # the drone fades out at the end
    eg = eg * np.interp(tt, [54.5, 56.0, 57.5], [1.0, 0.8, 0.0])[:, None]                            # and the last strum dies away
    sec = (eg + ec) * np.where(tt >= 42.0, 1.0, 0.0)[:, None]
    a, b = int(42.4 * SR), int(51.4 * SR)
    parts.append(sec * (rms(violin[a:b]) / rms(sec[a:b])))

    # the stems only sound inside their own sections: ring-outs are allowed to overlap into the next one
    mix = sum(parts) + amb[:n]
    fi = int(0.15 * SR); mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    fo = int(1.1 * SR); mix[-fo:] *= (np.linspace(1, 0, fo) ** 1.5)[:, None]
    mix = mix * (0.8 / np.abs(mix).max())
    with wave.open(os.path.join(HERE, "music_final.wav"), "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    print("music_final.wav", len(mix) / SR, "s  peak", round(20 * np.log10(np.abs(mix).max()), 1), "dB")
