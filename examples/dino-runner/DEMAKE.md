# The dinosaur runner on the Mega Drive

A demake of the browser's dinosaur game for the Sega Mega Drive (Genesis), 1988. Original:
https://github.com/wayou/t-rex-runner at commit 5455bfa408ec6b707c7300ff194b7390733a766d.

    python fetch_original.py                         the original, into ref/
    python bake/art.py && python bake/sound.py       pictures and sounds (the second needs ffmpeg)
    python make.py                                   out/dino.gen
    python proof/prove.py                            plays the ROM and compares it, tick by tick. The other proofs are in proof/

**Keys.** A, B, C or up: jump, longer when held. Down: duck, or fall fast in the air. START: begin, pause, start again after a crash.
A jump key starts again too, when let go three quarters of a second after the crash, as in the original.

## The original

- One script, `index.js` (2,750 lines), drawing on a canvas of 600 x 150. Time varies with the browser's frames; everything is written for 60 a second.
- **Rules:** speed 6 at the start, +0.001 a frame until 13 is passed (lines 106-126). Jump -10 - speed/10, gravity 0.6, let go after 30
  pixels of height: cut to -5 (1564-1577, 1788-1849). Gap after an obstacle: width x speed + 72 (bird: 90), up to half as much more (1430-1435).
  Groups of large cactuses from speed 7, birds from 8.5, 0.8 quicker or slower than the ground. Never three of a kind in a row.
  (1468-1517, 2676-2717) Obstacles after 3 s. Collision (1141, 1583): a box round each, then 6 boxes of the dinosaur (1 in a duck) against 3 or 5. Score: pixels / 40, a sound and
  four blinks at each 100 (1939-2100). Night at each 700, for 12 s.
- **The load:** everything scrolls, up to 14 pixels a frame. At most 4 obstacles, 6 clouds, moon, 2 stars, 16 figures.
- **What the code really does**, and so does the ROM:
  - The first key starts a second chain of animation frames beside the one of the blinking dinosaur. In the first game after power-on
    speed therefore grows twice as fast. A pause or a crash ends it.
  - The first jump is silent: the sounds are still being decoded.
  - A fast fall that ends exactly on the ground line leaves the dinosaur ducked and "jumping" at once for up to half a second.
  - A pause puts the dinosaur back on the ground.
- **Licences.** `index.js`, `index.css`: "Copyright (c) 2014 (2013) The Chromium Authors", BSD. The repository's LICENSE: BSD 3-Clause,
  Copyright (c) 2022 牛さん. The sprite sheet and the three sounds (inside `index.html`) carry no notice of their own; they are Chromium's
  files, under the same licence. The page's font (Open Sans) is not used. See LICENSES.txt.

## The console

| | Screen | What would go |
|---|---|---|
| **Mega Drive** | 320 x 224 | half the detail of the pictures |
| Super Nintendo | 256 x 224 | the same, and 88 of the 600 pixels of view |
| Master System, NES | 256 wide | the same; and `nes` 8 sprites on a line, too few for the score |
| Game Boy, Color, Game Gear | 160 x 144 | half of the view, or detail down to a quarter |

The player lives from what is visible ahead: 600 pixels, 92 frames at the start and 42 at top speed. The original draws mostly in blocks
of 2 x 2 pixels, so at half size it is 300 wide and still itself, and the Mega Drive is the only one here with 300 pixels. The console
page of the skill also names it for fast scrollers. (The original in a window 320 wide plays another, slower game; that was not taken.)
The Game Boy Advance was ruled out from the start. The choice was left to the maker, so nobody was asked; nor about the lists below.

## The cut list

**Kept:** every rule above, 60 frames a second, all obstacles, clouds, both kinds of ground, 7 phases of the moon, stars, blinking, opening,
the three sounds as recordings, best score.

**Faked**
- Pictures at half size, made by a script from the original's sheet. Figures, GAME OVER and the restart button are drawn new: halved, they smeared.
  Figures stand 6 pixels apart, not 5.5.
- Positions are rounded to whole pixels of the small screen. Cactuses are rounded together with the ground, so that they do not tremble on it.
- The time step is fixed at 1/60 second. The console runs 59.92 frames a second, so 0.1 % slower.
- Night. At this commit the original only marks the page "inverted" and its stylesheet has no rule for that: moon and stars appear on a white page.
  Here the colours turn round, as the code's comment says they should, in 7 steps. The colours of the night were chosen by eye.
- Holding a key repeats it after 1/2 second, 30 times a second, as a PC keyboard does. So a held jump key keeps jumping.
- Pause is on START, where the original pauses when its window loses the focus.
- The opening lasts 24 frames, the 0.4 s of the page's animation.

**Dropped:** touch, mouse, vibration, narrow windows. One glitch: after a pause in a fast fall the original may show a slice of the wrong picture.
In the frame of a crash in the air, the original leaves the outline of the jump picture under the crash picture.

**Added:** the best score stays on the cartridge (the page forgets it), the words PRESS A TO START and PAUSED.

## What counts as the same

Whole numbers, so **identical**: 37 named values, lists included, after every tick - random numbers, positions, speeds, gaps, boxes, score, night, poses, sounds.
The original's `index.js` runs unchanged in Node, with a stand-in for the page (`proof/original.js`). Its random numbers come from the console's
generator. Its 1/60 second is rounded up by 2 parts in 100,000,000,000, so that its sums of fractions never fall just short of a whole number.

## The proof

On `dino.gen` as handed over, in the emulator core Genesis Plus GX. Nobody has played it by hand or listened to it, and it has not run on a real console.

| | |
|---|---|
| ROM against the original, seed 31337 (new): 24 runs with a power cycle in each, 429,936 frames, 120 minutes, 11,248 key changes | 0 frames differ |
| Late frames, wrong keys | 0, 0 |
| Busiest frame | 148 of 262 lines |
| One game past 99,999 points on the ROM: 339,957 frames, 94 minutes, 109,894 points | 0 differ, 0 late |
| Rules on the PC against the original: 1,401 runs, 11.2 million ticks, 6,282 crashes, 1,898 nights | 0 differ |
| Pictures: 4,623 screens put together from the original's own drawing calls, every pixel (words and opening left out) | 0 differ |
| of these, a star one pixel to the left for one tick, where the original's fractions stand on a half | 61 |
| Sounds: 254 measured alone. Likeness of the wave to the original's file, lowest: press 0.98, hit 0.97, 100 points 0.88 (1 is the same). The sound driver's speed wavers by about a tenth of a percent; the comparison allows for that | pitch within 1 Hz |
| Sounds are heard 36 to 41 ms after the start of their frame. Silent otherwise; no clipping | |
| Rules broken on purpose | 28 of 28 caught |

The trial's own proof of the same ROM used seed 90210: 429,936 frames, 0 different. The table is the last one, made afterwards with new seeds.

Corrected on the way: `REACH` asked for six clouds at once on the ROM. That is rare (it came up on the PC only), so it asks for five.
Two broken rules were missed at first. One needed jumps at three exact speeds, which the player in `proof/player.c` now makes. The other took away
a collision box that lies almost wholly under two others, so it changed nothing the runs could see; the dinosaur's head is taken away instead.
