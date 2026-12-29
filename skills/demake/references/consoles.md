# Choosing the console

Look at the original first, then use this page to say which consoles suit it, what each would have to cut, and which one you would pick. The user chooses.

## At a glance

| Console | Screen | Colours on screen | Sprites (on one line) | Speed, compared | Buttons besides the pad | Rules in | Kit |
|---|---|---|---|---|---|---|---|
| Game Boy Advance `gba` | 240 x 160 | 512 of 32,768 | 128, up to 64 x 64 | 100 | A B L R START SELECT | C or Rust | agb |
| Super Nintendo `snes` | 256 x 224 | 256 of 32,768 | 128 (32) | 5 | A B X Y L R START SELECT | C | PVSnesLib |
| Mega Drive `md` | 320 x 224 | 64 of 512 | 80 (20), up to 32 x 32 | 15 | A B C START | C | SGDK |
| Game Boy Color `gbc` | 160 x 144 | 56 of 32,768 | 40 (10) | 1 (2 if you switch it) | A B START SELECT | C | GBDK |
| Game Boy `gb` | 160 x 144 | 4 greys | 40 (10) | 1 | A B START SELECT | C | GBDK |
| NES `nes` | 256 x 240, edges may be hidden | 25 of 54 | 64 (8) | 1 | A B START SELECT | C | GBDK |
| Master System `sms` | 256 x 192 | 32 of 64 | 64 (8) | 1 | 1 2, no START | C | GBDK |
| Game Gear `gg` | 160 x 144 | 32 of 4,096 | 64 (8) | 1 | 1 2 START | C | GBDK |

Speed is a rough feel for compiled C, not a benchmark. The SNES's C compiler is weak: work of any size has to be planned.

## What decides it

- **How much has to change in one frame?** This is the first thing to ask, and it rules out more than anything else.
  - `gba`, `md`: most of the screen, if you must.
  - `snes`: about 5 KB between two pictures. A row or column of a scrolling map plus some sprites.
  - `gb`, `gbc`, `sms`, `gg`: about 60 to 250 tiles, or a prepared screen flipped in whole.
  - `nes`: about 16 to 32 tiles. Few, small changes; everything that moves is a sprite.
- **How many things move, and how big?** Count the worst line of the screen, not the whole. Past the limit, things vanish or flicker.
- **How much arithmetic?** Physics, 3D, long lists and path finding want the `gba`. The `md` manages moderate amounts. The 8-bit consoles want whole numbers, small tables and a few objects.
- **How far ahead must the player see?** In a runner, a racer or a shooter the width of the view *is* the difficulty. Work out how many frames pass between something coming into view and reaching the player, in the original and on the console. If the art is made of 2 x 2 blocks, half the scale shows twice as much for free. 320 pixels (`md`) against 160 decides many games.
- **How much detail?** Count the letters in the longest line of text and the squares across the board. 160 pixels are 20 letters.
- **Does colour carry meaning?** Four kinds of thing that differ only by colour need other shapes on `gb`.
- **How many buttons?** `sms` has two, and no START.

## What suits what

| The original is | Good first choices | Think twice about |
|---|---|---|
| A puzzle, card or board game | any of them; `gbc` or `gb` for the charm | `nes`, if the whole board moves at once |
| A one-screen arcade game | `nes`, `sms`, `gg`, `gbc` | |
| A platformer or a top-down adventure | `nes`, `sms`, `md`, `snes`, `gba` | `gb` if it is fast: the screen is small |
| Many bullets or enemies | `md`, `gba` | `nes`, `sms`, `gg`: 8 sprites on a line |
| A fast scroller | `md` | |
| Painted, soft or colourful pictures | `gba`, `snes` | `gb`, `nes`, `md` (512 colours, 8 steps of each) |
| 3D, or a physics engine | `gba` | all the rest |
| A lot of text | `md` (40 letters across), `snes`, `sms` | `gb`, `gbc`, `gg` |

## The usual cuts

Write these into the cut list for every console you propose.

- **8-bit:** movement of whole boards in steps, or not at all (`nes`); no see-through layers, so messages sit in a solid box; fades only as palette steps, and none on `gb` and `nes` worth having; numbers capped where 32-bit sums would be too slow; one or two sounds at a time.
- **`gb`:** colour. Give each kind its own shape or grey pattern.
- **`md`:** soft colours. Pick each large flat colour by eye; no see-through apart from shadow.
- **`snes`:** jobs spread over frames; sounds are samples, packed with `tools/samples.py`.
- **`gba`:** a small screen for a desktop game; no maths chip.

## Several at once

The rules are shared, so a second console costs only its screen and sound code: `gb`, `gbc`, `nes`, `sms` and `gg` can share most of one file (`gbdk/main.c`), with `#if` where they differ. Do the hardest one first. What fits there fits the others.

If the user names no console and leaves it to you, take the one where the cut list is shortest.
