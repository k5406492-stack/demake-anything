# What the Game Boy Advance can do

| Thing | Limit | In practice |
|---|---|---|
| Screen | 240 x 160, 32,768 colours, 59.73 frames a second | Text needs 6 pixels a letter: 40 letters across |
| Processor | 16.78 MHz, no floating point, slow division | 280,896 cycles a frame; aim to use under two thirds |
| Fast memory | 32 KB | Hot code and small state |
| Slow memory | 256 KB | Everything else |
| Cartridge | 32 MB | Big. Trade it for speed: bake tables and pre-draw everything |
| Buttons | D-pad, A, B, L, R, START, SELECT | A mouse or stick needs a new control plan |
| Backgrounds | 4 layers of 8 x 8 tiles; two of them can rotate and scale in place of the others | agb gives them 32 KB: 1,022 tiles of 16 colours, or half that at 256 colours |
| Background colours | 16 palettes of 15 colours | One tile uses one palette |
| Sprites | 128, from 8 x 8 to 64 x 64 | 32 KB of pictures loaded at once; swap frames in as they are needed |
| Sprites on one line | About 1,210 cycles | A plain sprite costs its width. A scaled or turned one costs 10 + 2 x its box width, and a double-size box is twice as wide. Past the limit, sprites are cut off |
| Sprite colours | 16 palettes of 15 colours | |
| See-through | One blend level for everything | Shadows, smoke and glass share it |
| Sound | Two 8-bit channels, mixed in software | About 4 of the 228 lines for each playing sound at 18 kHz |

The screen draws 160 lines, then rests for 68. Those 228 lines are the clock for a frame: `lines()` in the template says how many your work used.

## Common translations

- **Fixed 3D camera:** render the whole scene flat once, scroll it as a map, draw moving things as sprites. Put scenery that can cover a sprite on a second layer.
- **3D objects:** render at 32 or 64 headings. 192 pictures of 32 x 32 take only 96 KB.
- **Physics engine:** find which few behaviours the game uses. A ball on flat ground needs velocity, grip and round-against-box hits.
- **Big worlds:** nothing but a bigger map. Stream tiles in as the view moves.
- **Smooth interface:** redraw it with sprites or tiles. Do not scale text down; draw it again.
- **Varying time step:** fix it at 1/60 second in both versions, then compare.
