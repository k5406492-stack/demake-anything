# Super Nintendo (PVSnesLib)

The kit runs on Windows, on Macs with an Apple chip and on Intel Linux. There is none for Intel Macs or Linux on ARM; `doctor.py` says so.

Lovely pictures, a weak C compiler. Keep the code plain and plan what goes to the screen.

## The frame

The screen's memory takes data only between two pictures, about 5 KB, and **ignores it silently** at any other time. So:

1. `WaitForVBlank()`
2. Send the job that the last frame prepared, first thing: `dmaCopyVram(from, to, bytes)`. Addresses in `to` count words.
3. Keys, rules, prepare the next job, sprites, telemetry.

If something on screen never updates, this is why.

## What the compiler gets wrong

- **Variables start as junk.** The start-up code does not clear memory. `build.py` clears all of yours at the start of `main()`, and for that it needs exactly one file with a `main`.
- `for (;;)` with an empty condition becomes an endless jump somewhere else. Write `while (1)`.
- More than about 255 bytes of locals in one function fail. Use `static`.
- `?:` inside pointer arithmetic stops it with "ICE 2". Work out an index first, with `if`.
- Some 32-bit shifts call helpers under names the kit does not have. `build.py` renames them.
- 32-bit sums are slow, and so are multiplications. `u16` is the natural size.
- Array sizes and constants in `const` data are fine. Large `const` tables must stay under 32 KB each.

## Pictures

- Mode 1: two backgrounds of 16 colours (8 palettes) and one of 4 colours. `tiles.py` makes tiles for the first two.
- Sprites: 128, in two sizes at a time, such as 16 and 32. A 16 x 16 one takes tiles 0, 1, 16 and 17 of a sheet 16 tiles wide. 32 on a line.
- `oamSet(id, ...)`: the id goes up by **4** for each sprite, then `oamSetEx(id, size, OBJ_SHOW)`.
- Sprites sit one line lower than backgrounds. `bgSetScroll(0, 0, 0xffff)` lines them up.
- Words in front of sprites: give the words' tiles the front bit (0x2000 in the map) and the sprites priority 2.

## Sound

`spcBoot()` first of all. Sounds are samples: `tools/samples.py snes jump.mp3 jump.h jump` packs them; `samples.brr()` does it from numbers. Load with `spcAllocateSoundRegion` and `spcSetSoundEntry`, play with `spcPlaySound(0)` (0 is the one loaded **last**), and call `spcProcess()` every frame.

Music: `bake/music.py` writes each tune as an Impulse Tracker file with small instruments of its own, and `build.py` packs them with the kit's `smconv`. With `music.h`, call `music_open(bytes your sounds need)` in place of `spcBoot()`: the space for sounds must be set aside before a tune is loaded. The sound chip keeps its own time, 0.13 % ahead of the picture in our measurements, so do not count on a note for the timing of the game.

## Tests

The emulator hides the console's memory, so `play.py` finds the telemetry in a saved state. It keeps saves in a file of its own, which `play.py` also looks after. Both are slower to run than on the other consoles.
