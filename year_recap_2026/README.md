# My 2026 in 12 lines (Short, about 37 s)

One paper-cut girl, one scene (the Fort Kochi courtyard), January to December, one line a month, her flagship outfit
crossfading as the months turn. No voice, no music. Built with the reel 5 engine (cut-letter tiles, paper weave,
rose-logo end card).

    python3 build.py                  # recap_spec.json -> year_recap_2026_v2.mp4 + 4 stills + length/loudness report
    python3 build.py --sheet 3 12 25  # quick contact sheet of those times (seconds), no video
    python3 outfits.py                # redraw the twelve outfits -> assets/outfits/ (+ outfits_sheet.png)
    python3 prints.py                 # redraw the repeating prints -> assets/outfits/prints_sheet.png

## The twelve outfits (one per month)
Silhouettes come from her public Pinterest board "Dress stitch design" (the boards "Being Fashionable" and
"Della Label" are not visible from outside, so swap any look by sending screenshots or links).
Every garment is filled with a repeating print made from one of her own paintings.

| Month | Look | Print (painting) |
|---|---|---|
| Jan | mandarin-collar satin blouse, sheer sleeves, wide-leg trousers | ice (Sunset (1)) |
| Feb | sleeveless A-line mini, deep V, scalloped white trim | loops (Spring in the Himalayas) |
| Mar | utility shirt and long button skirt | church (Church Street) |
| Apr | short-sleeve shift, round neck | leaves (Fraternizing with the Enemy) |
| May | sweetheart corset, long pleated skirt | sea (Sunset (2)) |
| Jun | V-neck tunic with slit and tied sash | gold (Sunset (2)) |
| Jul | strapless bustier, gathered scalloped mini | mosaic (Sunset (1)) |
| Aug | square-neck trapeze with stitched hem | blueleaf (Fraternizing with the Enemy) |
| Sep | cream bodice, three tiers of blue tulle, full skirt | glyphs (Reverie) |
| Oct | floor-length cocoon, square neck | tiles (Sunset (2)) |
| Nov | wrap blouse with flutter sleeves, navy wide trousers | split (Fraternizing with the Enemy) |
| Dec | short-sleeve shift with jewelled collar | church (Church Street) |

## Change a line or an outfit
Edit the row in `recap_spec.json`. `"/"` is not needed: each string in `"lines"` is one line on screen.
`"girl"` on a screen is the outfit she wears from that screen on (optional; leave it out and she keeps the last one).
January reads "Think Now. / Dream after." (exact line from her pin queue); every other line is unchanged.
To change a print, edit its recipe in `prints.py` (`RECIPES`: painting, crop, repeat size, number of colours).

## The body never changes
`outfits.py` draws her body with the reel 5 code (legs, heels, arms, neck, head, bun, hoops, bracelet). Hands are drawn
as palm, four fingers and thumb. Only the clothes layer differs, and every outfit is rendered on the same 830 x 1530
canvas, so a crossfade changes the clothes and nothing else. `girl_scale` 0.8, feet at (465, 1800) in the spec.

## Your own files
- **Outfit PNGs:** put `girl_<name>.png` in `assets/outfits/` (same 830 x 1530 canvas, feet at x 415, y 1367, transparent
  background). `build.py` uses what is there and only draws an outfit that is missing.
- **Paintings:** `assets/art/*.jpg` are small copies of her paintings, used only to make the prints.
- **Sound bed:** put `bed_*.wav` in `assets/audio/`. `build.py` crossfades them if one is too short, sets about -20 LUFS,
  holds the peak under -8 dBFS, and adds nothing new. With the folder empty the file carries a silent AAC track.

## Provenance
`kit_paper.py` is copied from the reel 5 branch (`claude/fervent-carson-ftddqc`): `reel5/dress5.py`, `reel5/kochi.py`,
`reel2/lib.py`. The only change is that the logo is read from `assets/logo.png`.
