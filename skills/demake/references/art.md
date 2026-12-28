# Making art and sound

Keep every step in a script. You will rerun them many times.

## A big map from a 3D scene

1. Load the original's scene with its own loader, lights and materials, in a page run by headless Chrome (`puppeteer-core` drives the Chrome that is installed).
2. Swap its camera for a flat (orthographic) one at the same angle. Now one picture scrolls without bending.
3. Render at four times the size in pieces, then shrink. That gives clean edges.
4. Compare a few colours with the real game: ground, road, walls. If they differ, you missed something. Sky light and haze are the usual ones.
5. `gfx.build()` turns the picture into tiles and palettes. View the result, not only the source. Square patches in flat areas mean neighbouring tiles use slightly different colours: lower `shared`.

**Things that cover the player.** Render the distance to the camera twice: once for the scenery, once for the space the player can be in. Pixels where scenery is nearer go on a second layer above the sprites.

## Sprites from 3D models

Render the model alone on a clear background, at 32 or 64 headings, with the same flat camera and lights. Add poses such as steering left and right. Pick the size so that the biggest heading fits 32 x 32. Shadows are a second set of pictures in one colour, shown with transparency.

`gfx.sprites()` packs RGBA pictures that share one palette. Load them with `DynamicSprite16::from_bytes(size, bytes).to_vram(&palette)`, and only when the picture changes.

## 2D games

Redraw at the new size. Shrinking a finished picture of pixel art or text by an uneven factor looks broken. Drawing the original's own font fresh at the final size with Pillow looks good (it reads .ttf, .otf and .woff). Flat colours, rounded boxes and icons are quickest to draw again with Pillow.

- `gfx.sprites()` drops soft edges. Mix them into the colour they will sit on first.
- The GBA has 32 steps of each colour. Rounding can turn beige pink: check large flat areas by eye and nudge the source colour.

## Lettering

`gfx.font()` gives 8 x 8 letters with a dark edge, readable on anything. `gfx.word("TITLE", 4)` gives big letters for a title.

## Pictures beside the original

Put both games in the same state and set the pictures side by side. For a web page, write the state into its storage before its scripts run, and add the style `*,*:after{animation-delay:-9s!important}`: headless Chrome often takes the picture before animated parts appear. `templates/proof/beside.py` does all of this. `tools/sheet.py` joins screenshots into one picture.

## Sound

- Mono WAV at the mixer's rate: 18,157 Hz suits most games.
- If the original makes its sounds in code, run that code to record them. The synth usually works in Node as it is.
- Loops: fade the end into the start. For an engine, cut at a whole number of cycles.
- Engine pitch: record two or three speeds, blend between them and change the playback speed.
- Leave room: with everything playing, the volumes should add up to about 1.
