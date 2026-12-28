# Working with agb (Rust for the GBA)

The template pins agb 0.25.0 and the matching nightly compiler. Leave both alone: newer nightlies fail to build it.

## Traps

- **"Ran out of video RAM for tiles".** `InfiniteScrolledMap` keeps old tiles loaded off screen: up to 32 x 32 squares, not just the 31 x 21 you see. If most of your tiles differ, write your own scroller that sets squares to `TileSetting::BLANK` as they leave. `templates/extras/scroll.rs` is one to copy. It also loads spare rows early, so a row and a column never load in the same frame.
- **256-colour tiles** use twice the memory. Prefer 16-colour tiles with 15 shared palettes: `gfx.build()` splits any picture that way.
- **Sound at exactly 1.5 speed crashes** in agb 0.25.0 (fixed later). Nudge the speed to 1.51.
- **Sprites with transparency** blend with the backgrounds behind them, never with other sprites. The first sprite shown is on top, so show solid ones first.
- **`Object::new` wants an owned sprite:** pass `sprite.clone()`. It is a counted handle, so this is cheap.
- **`include_bytes!` is not aligned.** Use the template's `tiles!` macro for anything copied to video memory.
- **A jump to another part of the map** takes several frames to load. Hold the game's clock until it is done, or the player loses time.

## Loading tiles you made yourself

```rust
// SAFETY: the file is aligned by tiles! and holds whole 32-byte tiles.
static LAND: TileSet = unsafe { TileSet::new(tiles!("../gfx/tiles.bin"), TileFormat::FourBpp) };
background.set_tile(vec2(x, y), &LAND, TileSetting::new(number, TileEffect::new(flip_x, flip_y, palette)));
```

`gfx.TileSet.add()` returns the number with the flips in bits 14 and 15. Set the palettes once with `gfx.set_background_palettes(&PALETTES)`.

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

`gba.save.init_sram(1, *b"32-byte name for this game......")`, then `read(0)` and `write(0, &value, &())`. Test it with `gbarun.py --save file.sav`, run twice.
