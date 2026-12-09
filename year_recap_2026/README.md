# My 2026 in 12 lines (Short, 38 s)

One paper-cut girl, one scene (the Fort Kochi courtyard), January to December, one line a month, her outfit
crossfading as the months turn. No voice, no music. Built with the reel 5 engine (cut-letter tiles, paper weave,
rose-logo end card).

    python3 build.py                  # recap_spec.json -> year_recap_2026_v1.mp4 + 4 stills + length/loudness report
    python3 build.py --sheet 3 12 25  # quick contact sheet of those times (seconds), no video
    python3 outfits.py                # redraw the ten outfits -> assets/outfits/ (+ outfits_sheet.png)

## Change a line or an outfit
Edit the row in `recap_spec.json`. `"/"` is not needed: each string in `"lines"` is one line on screen.
`"girl"` on a screen is the outfit she wears from that screen on (optional; leave it out and she keeps the last one).
Outfits: tee, vest, patch, floral, slip, swim, jacket, trapeze_blue, organza, trapeze_black.

## The body never changes
`outfits.py` draws her body with the reel 5 code, number for number (legs, heels, arms, neck, head, bun, hoops, bracelet).
Only the clothes layer differs, and every outfit is rendered on the same 830 x 1530 canvas, so a crossfade changes
the clothes and nothing else. `girl_scale` 0.8, feet at (465, 1800) in the spec.

## Your own files
- **Outfit PNGs:** put `girl_<name>.png` in `assets/outfits/` (same 830 x 1530 canvas, feet at x 415, y 1367, transparent
  background). `build.py` uses what is there and only draws an outfit that is missing.
- **Sound bed:** put `bed_*.wav` in `assets/audio/`. `build.py` crossfades them if one is too short, sets about -20 LUFS,
  holds the peak under -8 dBFS, and adds nothing new. With the folder empty the file carries a silent AAC track.

## Provenance
`kit_paper.py` is copied from the reel 5 branch (`claude/fervent-carson-ftddqc`): `reel5/dress5.py`, `reel5/kochi.py`,
`reel2/lib.py`. The only change is that the logo is read from `assets/logo.png`.
