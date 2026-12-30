# Game Boy, Game Boy Color, NES, Master System, Game Gear (GBDK)

One kit builds all five, so one `gbdk/main.c` can serve them, with `#if defined(CONSOLE_NES)` and so on where they differ. The defines are `CONSOLE_GB`, `CONSOLE_GBC`, `CONSOLE_NES`, `CONSOLE_SMS` and `CONSOLE_GG`. The starter shows text, a sprite, a tone and a save on each.

## The frame

`vsync()`, then **the screen first**, then keys, rules, the next bit of drawing in memory, sprites, telemetry. A processor this slow cannot redraw a full screen in one frame. Give each frame *one* drawing job and keep a small list of what is still to do.

- Make the next picture in memory over a frame or two, then send it. On `gb`, `gbc`, `sms` and `gg` there is room for two maps: send to the hidden one and switch right after `vsync()`.
- On the `nes`, tiles sent with `set_bkg_tiles` go through a small buffer that the kit sends during the pause. About 16 tiles a frame is safe. Repaint what changed, piece by piece.
- Numbers: draw them only when they change, and keep the figures as single digits instead of dividing a 32-bit number every time.

## Making C fast here

- `static` locals. Locals on the stack are slow on all of these, and slowest on the NES.
- Walk arrays with a pointer. `a[i * 4 + j]` multiplies.
- `u8` counters, counting down to 0 where you can.
- 32-bit shifts, multiplications and divisions are calls into slow library code. Shift by 8 or 16 by moving bytes. Work in `u16` whenever the number fits.
- Tables in ROM beat arithmetic: they are `const` and cost nothing but space.
- Divide work the player cannot notice: the second key of two pressed together, or the save, can wait a frame.

## Traps, all

- ROM without banks is 32 KB. More needs `#pragma bank 1` in the art file and `SWITCH_ROM(1)` before reading it. Save the current bank if an interrupt can come.
- The kit's compiler can crash on a call to an empty function. Take the call out with `#if`.
- Do not name your own macros `LEFT`, `TOP` or the like in the console code: `rules.h` uses such names for keys, and nothing warns you.
- Memory: 8 KB (`gb`, `sms`, `gg`), 2 KB on the `nes`. Big tables are `const`.
- Keys held while the console starts count as pressed on the first tick.

## Game Boy and Game Boy Color

- Tiles: 256 for the background and 256 for sprites, 128 of them shared. Colour version: twice that, in a second bank (`VBK_REG = 1`).
- Colour palettes: 8 for the background and 8 for sprites, 4 colours each, and each 8 x 8 tile uses one.
- Ten sprites on a line. 8 x 8, or 8 x 16 for all.
- `lines()` is out of 154, and drawing begins at 10. `cpu_fast()` doubles the speed of the colour one.
- The emulator copies the bounce of real buttons: a press or release can arrive one frame late. That is why the proof reads back the keys the game *used*.

## NES

- Colours are chosen for 16 x 16 pixels at a time, 4 palettes of 3, plus one colour shared by all. Put anything that must have its own colours on even rows and columns. `tiles.picture()` keeps to this.
- 256 tiles for the background, 256 for sprites. Eight sprites on a line.
- Colour 0x0D upsets televisions. Black is 0x0F.
- With a save, `build.py` makes the cartridge a mapper 2 board with a battery: the kit's own choice has no save memory. That board has two screens side by side, none below.
- It cannot tell how far down the screen the drawing is, so `lines()` is 0. Watch for late frames, and test the fullest moments.
- In a small function that picks a sound register by a number, `if (v == 0) ... else if (v == 1)` compiled to code that never took the first branch. Putting the 0 last, as the `else`, worked. When a register seems dead, read what the compiler made (`lcc -S`), and test the other order.
- Low notes on the two pulse voices stay silent until their sweep is set to 0x0F.
- The top and bottom 8 lines are hidden by many televisions. Keep words out of them.

## Master System and Game Gear

- 448 tiles of 16 colours, two palettes. Sprites use the second one, which the background may use too.
- The kit calls button 1 `J_B` *and* `J_START`, and button 2 `J_A`. The Master System has no START.
- The Game Gear shows the middle 160 x 144 of a larger picture. The kit's functions add the offset. If you write to the screen chip yourself, add `DEVICE_SCREEN_X_OFFSET` and `DEVICE_SCREEN_Y_OFFSET`.
- Turn interrupts off around your own writes to the screen chip (`__critical { }`): the kit's frame interrupt talks to it too, and ruins the address. While a picture is being drawn, leave 26 clocks between bytes.
- Load art with the screen off and interrupts off. Otherwise a few tiles come out spoiled, and only sometimes.
- With a save, the ROM must be 64 KB or more. `build.py` sees to that.
- A Master System colour has 4 steps of each part. Choose the big areas by eye.
