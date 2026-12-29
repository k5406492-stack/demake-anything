# Game Boy Advance (agb, in Rust)

| Thing | Limit | In practice |
|---|---|---|
| Processor | 16.78 MHz, no floating point, slow division | 280,896 cycles, or 228 lines, a frame; aim to use under two thirds |
| Fast memory, slow memory | 32 KB, 256 KB | Hot code and small state; everything else |
| Cartridge | 32 MB | Big. Trade it for speed: bake tables and pre-draw everything |
| Backgrounds | 4 layers of 8 x 8 tiles; two of them can rotate and scale in place of the others | agb gives them 32 KB: 1,022 tiles of 16 colours, or half that at 256 colours |
| Colours | 16 palettes of 15 for backgrounds, 16 of 15 for sprites | One tile uses one palette |
| Sprites | 128, from 8 x 8 to 64 x 64 | 32 KB of pictures loaded at once; swap frames in as they are needed |
| Sprites on one line | About 1,210 cycles | A plain sprite costs its width. A scaled or turned one costs 10 + 2 x its box width, and a double-size box is twice as wide. Past the limit, sprites are cut off |
| See-through | One blend level for everything | Shadows, smoke and glass share it |
| Sound | Two 8-bit channels, mixed in software | About 4 of the 228 lines for each playing sound at 18 kHz |

## Two ways to write the rules

- **C, shared with the other consoles** (what `start.py` sets up). `gba/build.rs` compiles `rules/*.c` with Zig and reads `rules.h`, so that Rust sees the same structs and constants. For that it understands only what the starter uses: `#define NAME number`, `enum { NAME = number }`, and `typedef struct { ... } name;` with the types `u8` to `s32` and arrays of a plain number.
- **Rust** (`start.py --rust`), for a game that is only for the GBA. The rules live in `sim/`, `no_std`, and are built for the PC and the GBA from the same source. Take this for heavy work: the hottest functions can go to fast memory (see Speed).

## Fakes that work

- **Fixed 3D camera:** render the whole scene flat once, scroll it as a map, draw moving things as sprites. Put scenery that can cover a sprite on a second layer.
- **3D objects:** render at 32 or 64 headings. 192 pictures of 32 x 32 take only 96 KB.
- **Physics engine:** find which few behaviours the game uses. A ball on flat ground needs velocity, grip and round-against-box hits.
- **Big worlds:** nothing but a bigger map. Stream tiles in as the view moves.

## Before you start

The template pins agb 0.25.0 and the matching nightly compiler. Leave both alone: newer nightlies fail to build it.

## Traps

- **"Ran out of video RAM for tiles".** `InfiniteScrolledMap` keeps old tiles loaded off screen: up to 32 x 32 squares, not just the 31 x 21 you see. If most of your tiles differ, write your own scroller that sets squares to `TileSetting::BLANK` as they leave. `gba/extras/scroll.rs` is one to copy. It also loads spare rows early, so a row and a column never load in the same frame.
- **256-colour tiles** use twice the memory. Prefer 16-colour tiles with 15 shared palettes: `gfx.build()` splits any picture that way.
- **Sound at exactly 1.5 speed crashes** in agb 0.25.0 (fixed later). Nudge the speed to 1.51.
- **A see-through sprite over a see-through background** shows solid at first and hides what is behind both. Fade the sheet in, and show its words solid once it is half way.
- **Sprites with transparency** blend with the backgrounds behind them, never with other sprites. The first sprite shown is on top, so show solid ones first.
- **`Object::new` wants an owned sprite:** pass `sprite.clone()`. It is a counted handle, so this is cheap.
- **`include_bytes!` is not aligned.** Use the template's `tiles!` macro (`files.rs`) for anything copied to video memory.
- **Folder names in the ROM.** Crash messages hold the full path of your source files, with your user name. The template's `trim-paths` lines remove them, and `mkgba.py` refuses a ROM that still has them.
- **A jump to another part of the map** takes several frames to load. Hold the game's clock until it is done, or the player loses time.

## Loading tiles you made yourself

```rust
// SAFETY: the file is aligned by tiles! and holds whole 32-byte tiles.
static LAND: TileSet = unsafe { TileSet::new(tiles!("../gfx/tiles.bin"), TileFormat::FourBpp) };
background.set_tile(vec2(x, y), &LAND, TileSetting::new(number, TileEffect::new(flip_x, flip_y, palette)));
```

`gfx.TileSet.add()` returns the number with the flips in bits 14 and 15. `gfx.py` is the art tool for the GBA; `tiles.py` is for the other consoles. Set the palettes once with `gfx.set_background_palettes(&PALETTES)`.

## Scaling, fading and layers

```rust
use agb::display::{AffineMatrix, Priority, object::{AffineMatrixObject, AffineMode, GraphicsMode, ObjectAffine}};

// Draw at 1.2 times the size: the matrix takes 1 / scale. AffineDouble gives a box twice as wide, so that nothing is
// cut off; it starts half a sprite further up and left (16 pixels for a 32-pixel sprite).
let shrink: Num<i32, 8> = Num::new(10) / 12;
let m = AffineMatrixObject::new(AffineMatrix::from_scale(vec2(shrink, shrink)));
ObjectAffine::new(picture.clone(), m, AffineMode::AffineDouble).set_pos(vec2(x - 16, y - 16)).set_priority(Priority::P2).show(&mut frame);

// A see-through sprite. `solid` runs from 0 to 1, and is shared by everything that blends.
Object::new(shadow.clone()).set_pos(at).set_graphics_mode(GraphicsMode::AlphaBlending).show(&mut frame);
frame.blend().object_transparency(solid, Num::new(1) - solid).enable_background(page_id);
```

`page_id` is what `background.show(&mut frame)` returns. P0 is in front, P3 at the back; at equal priority a sprite is in front of a background.

## Speed

Measure before changing anything: note `lines()` after each stage of the frame.

- Move the hottest functions to fast memory. In the racing example this cut the driving code's time by almost half:
  ```rust
  #[cfg_attr(target_arch = "arm", unsafe(link_section = ".iwram.sim"), instruction_set(arm::a32))]
  #[inline(never)]
  fn hot() {}
  ```
  The `cfg_attr` lets the same file still build on the PC.
- Reject early. Compare distances along x and z before you rotate or divide.
- Split the world into cells and bake the short list of walls near each one.
- Bake sine tables in `build.rs`.
- Spread big jobs over several frames.

## Fixed point

Use whole numbers scaled by 65,536 (called Q16). Multiply through `i64` and shift back by 16. Keep angles so that a full turn is 65,536: they then wrap by themselves. For factors close to 1, such as damping, use 30 bits of fraction. With 16, a value multiplied by 0.9983 sixty times a second drifts.

## Saving

```rust
let mut card = gba.save.init_sram::<()>(1, *b"32-byte name for this game......").ok();
let saved = card.as_mut().and_then(|c| c.read::<[u32; 8]>(0).ok());
let _ = card.as_mut().map(|c| c.write(0, &words, &()));
```

Plain arrays need no other crate. A small save takes about 55 of the frame's 228 lines, so save when something changed, not every frame. Test it with `play.py --save file.sav`, run twice. Without `--save`, each run starts with an empty cartridge.
