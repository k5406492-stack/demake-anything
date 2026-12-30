# Making art and sound

Keep every step in a script in `bake/`. You will rerun them many times. `bake/art.py` in the starter draws a page, a sprite and figures for every console, and writes `gen/<console>/art.c` and `art.h`.

## Two tools

- `tools/tiles.py` for every console but the GBA. `tiles.picture()` turns a picture into tiles, a map and palettes that obey the console's rules: how many palettes, how many colours in each, how large the squares are that share one, whether tiles can be mirrored. `.preview` is what the console will show.
- `tools/gfx.py` for the GBA, and for lettering on all of them.

**Look at the preview, not at your source.** `tiles.snap(colours, console)` shows what is left of a colour. Rounding turns beige into green or pink on `sms`, `md` and `nes`. For each large flat area, choose a colour by eye and write it into the script.

**Count colours before you draw.** Decide on the palettes first, as lists: which things are seen together in one tile? Draw with only those. Pictures made this way need no guessing by `fit()`, and come out exact.

**Half size:** before you give up on a wide game, look whether its art is drawn in blocks of 2 x 2 pixels. Then half the size loses nearly nothing, and a script can do it: sample one pixel of each block. Text does not survive that; draw it again.

**Fewer tiles:** put things on the 8-pixel grid. A letter on the grid costs one tile however often it is used; the same word a pixel off costs a new tile for each piece.

## A big map from a 3D scene

1. Load the original's scene with its own loader, lights and materials, in a page run by headless Chrome (`puppeteer-core` drives the Chrome that is installed).
2. Swap its camera for a flat (orthographic) one at the same angle. Now one picture scrolls without bending.
3. Render at four times the size in pieces, then shrink. That gives clean edges.
4. Compare a few colours with the real game: ground, road, walls. If they differ, you missed something. Sky light and haze are the usual ones.
5. For the GBA, `gfx.build()` turns the picture into tiles and palettes. View the result, not only the source. Square patches in flat areas mean neighbouring tiles use slightly different colours: lower `shared`.

**Things that cover the player.** Render the distance to the camera twice: once for the scenery, once for the space the player can be in. Pixels where scenery is nearer go on a second layer above the sprites.

## Sprites from 3D models

Render the model alone on a clear background, at 32 or 64 headings, with the same flat camera and lights. Add poses such as steering left and right. Pick the size so that the biggest heading fits 32 x 32. Shadows are a second set of pictures in one colour, shown with transparency.

`gfx.sprites()` packs RGBA pictures that share one palette. Load them with `DynamicSprite16::from_bytes(size, bytes).to_vram(&palette)`, and only when the picture changes.

## 2D games

Redraw at the new size. Shrinking a finished picture of pixel art or text by an uneven factor looks broken. Drawing the original's own font fresh at the final size with Pillow looks good (it reads .ttf, .otf and .woff). Flat colours, rounded boxes and icons are quickest to draw again with Pillow.

- `gfx.sprites()` drops soft edges. Mix them into the colour they will sit on first.
- The GBA has 32 steps of each colour. Rounding can turn beige pink: check large flat areas by eye and nudge the source colour.

## Lettering

`tiles.letters()` gives 8 x 8 letters as tiles. For the GBA, `gfx.font()` gives 8 x 8 letters with a dark edge, readable on anything. `gfx.word("TITLE", 4)` gives big letters for a title.

## Pictures beside the original

Put both games in the same state and set the pictures side by side. For a web page, write the state into its storage before its scripts run, and add the style `*,*:after{animation-delay:-9s!important}`: headless Chrome often takes the picture before animated parts appear. `templates/example-2048/beside.py` does all of this. `tools/sheet.py` joins screenshots into one picture.

## Sound

Beeps and short effects: `common/beep.h` plays tones on each console's own chip; the SNES plays samples, packed by `tools/samples.py`, which also turns recordings into samples for the Mega Drive. Write each effect as a short list of (pitch, frames) and step through it once a frame. Check them with `play.listen`: see `proving.md`.

### Music

Write a tune once, in `music/NAME.txt`, and `python bake/music.py` turns it into data for every console. The game plays it with `common/music.h`:

```c
music_open();                       /* once, in place of beep_open() */
music_play(TUNE_NAME);
beep_tick(); music_tick();          /* every frame, after this frame's beep() */
```

- `python tools/tune.py --help` explains the file: a line for each voice, a word for each step. The starter's `music/example.txt` is a tune to copy from. Delete it when you have your own.
- `python tools/tune.py check music/NAME.txt` says how long it is, how many bytes it takes, and which notes a console has to move by an octave.
- `python tools/tune.py import song.mid music/NAME.txt` makes one from a MIDI file. `--parts` lists what is in it; `--lead 3 --second 1 --bass 4` picks the parts. It keeps one note at a time for each voice, so look its choice over. Many songs need a cut to the best 16 or 32 bars.
- `beep()` borrows the second voice for a moment, except on the Mega Drive and the Super Nintendo. So give `second` the part that is missed least.
- Measured on the Game Boy, the Master System and the Mega Drive, the player takes 1 to 6 % of a frame on average, and up to 12 % when all four voices change at once.
- On the GBA, call `sound::open()`, `sound::play(sound::name())`, `sound::beep(880, 12)` and `sound::tick()` from Rust. Recorded sounds can play at the same time; open agb's mixer first.
- The Rust-only GBA starter has no music.

### Recorded sounds on the GBA

- Mono WAV at the mixer's rate: 18,157 Hz suits most games.
- If the original makes its sounds in code, run that code to record them. The synth usually works in Node as it is.
- Loops: fade the end into the start. For an engine, cut at a whole number of cycles.
- Engine pitch: record two or three speeds, blend between them and change the playback speed.
- Leave room: with everything playing, the volumes should add up to about 1.
