# Reel 6: voice mix plan (checked on Opus, build on Sonnet)

Recordings are in `reel6/voice/` (copied from Della's uploads). All three are clean (no hiss, noise floor below -90 dB) but QUIET: about -38 LUFS, peaks -21 to -24 dBFS. Normalise each one up; no re-recording is needed for level.
Checked with faster-whisper `small.en` (resample to 16 kHz first; at 48 kHz it outputs nonsense).

## 1. worry.m4a: use ONLY 0.0 to 12.1 s, placed at reel time 0 (she recorded it in sync)
| Reel s | Words heard |
|---|---|
| 0.0-1.5 | I don't have a job. |
| 2.1-3.0 | I live with my parents. |
| 3.8-5.2 | What am I doing with my life? |
| 6.0-7.6 | Everyone is ahead of me |
| 10.3-12.0 | Maybe I just need more discipline |
Ignore everything after 12.1 s (old calm takes at 42.6-50.0; Della re-recorded those as calm.m4a).
Sound: "inside her head", distorted but every word clear:
`highpass=f=220,lowpass=f=3600,acrusher=bits=11:mix=0.25,aecho=0.8:0.5:35|70:0.25|0.15,acompressor=threshold=-20dB:ratio=3:attack=5:release=80`

## 2. inner.m4a: placed at reel time 0, with ONE move
| Reel s (as recorded) | Words heard | Tile |
|---|---|---|
| 7.7-10.2 | All right now, for real, come back. | 8.2 |
| 10.6-13.9 | Nope. You're still not here. | 12.6 |
| 14.5-16.8 | Focus on this bell. | 14.8 |
| 17.1-18.9 | So take a deep breath. | 17.2 |
| 19.3-21.4 | Like you're not afraid to feel. | 19.6 |
PROBLEM: "Nope" starts at 10.6, on top of the worry line "Maybe I just need more discipline" (10.3-12.0).
FIX: cut the inner file at 10.45 to 14.2, close the gap between "Nope" and "you're" (keep a 0.35 s pause), and place it so "Nope" starts at 12.25. It must end before 14.5. If it doesn't fit, speed the clip up slightly with `rubberband=tempo=1.08` (no pitch change). Everything else stays where it is.
Check: Della says "you're"; the book and the tile say "You are". Ask Della which to keep (change the tile to "Nope. You’re still not here." or she re-records that one line).
Sound: lower, warm, a soft doubled shimmer, some space:
`highpass=f=80,rubberband=pitch=0.93,chorus=0.6:0.9:40|55:0.3|0.25:0.25|0.3:2|1.6,aecho=0.8:0.6:60|110:0.2|0.12,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120`
Remove the click at about 11.7 s (in the cut region anyway).

## 3. calm.m4a: whole file, shifted +34.4 s
| File s | Reel s | Words |
|---|---|---|
| 8.2-9.7 | 42.6 | I don't have the money, |
| 10.2-11.5 | 44.6 | I have what it buys, |
| 12.1-13.5 | 46.5 | I'm not behind, |
| 14.6-15.4 | 49.0 | I'm home. |
Sound: clean, close, warm. No distortion (the story: same voice, the noise is gone):
`highpass=f=80,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120`
Optional: nudge each line to its tile (42.6 / 44.8 / 47.0 / 49.2); a single +34.4 s shift is already within 0.5 s.

## 4. Levels (Della: the voice must be clearly louder than the music, never hard to hear)
- Bring each voice track to about -16 LUFS on its own (`loudnorm=I=-16:TP=-2`).
- Music and ambience: about -27 LUFS under the voice, and duck a further 6 dB while anyone speaks (`sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300`, voices as the key).
- Keep the bell at 15.1 s audible but under "Focus. on. this. bell." (it rings just after the word).
- Final: about -14 LUFS integrated, true peak under -1.5 dBTP. Check after the mix: `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -`.
- Listen-check by numbers: in each spoken line, voice RMS should be at least 10 dB above the music in that window.

## 5. Build
1. `python3 music.py` (music.wav) — already matches the current timeline.
2. Video frames: `frames.mp4` from the last render (ending "I'm home."). Re-render only if a tile changes (`python3 render.py full`, about 6 min).
3. Write `mix.py`: decode the three m4a files to 48 kHz mono, cut/shift as above, process, normalise, sum to a voice bus, duck the music, export `della_antony_reel6.mp4` (H.264 CRF 22, AAC 192k, +faststart) and a chat copy (`-b:v 1400k`, about 10 MB) to send.
4. Send Della the chat copy. Then the caption (della-antony-instagram, then della-humanizer). She posts it herself.

## Built (Sonnet): `mix.py`
- Run `python3 mix.py` (needs `frames.mp4` from `python3 render.py full` and `music.wav` from `python3 music.py`). Output `della_antony_reel6.mp4` (24 MB) and `reel6_chat.mp4` (10.5 MB).
- Final: -14.1 LUFS, true peak -1.9 dBTP. Voice is 13 to 28 dB over the music on every line.
- Placement as planned. "Nope." moved to 12.52; "So take a deep breath" 0.4 s earlier. Tile changed to "Nope. You’re still not here."
- Music is ducked in two bands under speech (body below 1 kHz down 12 dB, consonant range above 1 kHz down 28 dB) and the bell strikes are quiet and moved off the word "bell" (15.1 and 17.6).
- Clarity check: faster-whisper on the final mix hears 12 of 13 lines word for word. "Nope." comes out as "No" with the music on (it is right with the voice alone), so Della should listen to that one.
- Denoise kept light (afftdn nr=6): stronger settings turned "buys" into "advice".
