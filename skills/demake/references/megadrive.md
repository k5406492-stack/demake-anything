# Mega Drive (SGDK)

The most comfortable of the consoles here after the GBA: a quick 16/32-bit processor, a big screen, and a kit that queues what you send.

- **The frame:** `SYS_doVBlankProcess()` waits and sends everything you marked `DMA_QUEUE`. About 7 KB fit in one pause. Then keys, rules, drawing, telemetry.
- **One picture, one moment.** Sprites and everything marked `DMA_QUEUE` appear with the next picture, but `VDP_setTileMapXY`, `VDP_fillTileMapRect` and `VDP_setHorizontalScroll` act at once. Mixed together, half of the screen is a frame ahead of the other half. Queue all of it: `DMA_QUEUE`, `VDP_setHorizontalScrollVSync`. Or do the immediate ones right after `SYS_doVBlankProcess()`, for the state of the tick before.
- **Endless scrolling:** a plane is 64 tiles round, 24 more than the screen. Scroll it by hardware, and each frame write only the column that comes in on the right (`column & 63`), while it is still off the screen. At a restart, write the row in one queued piece together with the scroll. `ground()` in `templates/example-dino/main.c` does this.
- **A field smaller than the screen:** cover what lies outside it with background A, tiles with the high bit, over low sprites. Things then slide out behind an edge.
- **Art is `unsigned long`.** Tiles handed over as bytes end up at odd addresses, and the processor stops. `tiles.write()` does it right.
- **`TILE_USER_INDEX`** is where your tiles start: 16 are the kit's. Around 1,400 fit.
- **Colours:** 4 palettes of 15, of 512 colours in all: 8 steps for each part. Rounding turns warm greys green or pink. Print the choices next to the original and pick by eye.
- **Layers:** two backgrounds and the sprites, each low or high. To put words before sprites, give the words' tiles the high bit (`TILE_ATTR_FULL(pal, TRUE, ...)`) and the sprites the low one.
- **Sprites:** 80, up to 4 x 4 tiles. Tiles inside one go **down the columns**, then right. Each entry names the next one; 0 ends the list. 20 on a line, or 320 pixels.
- **Numbers are stored high byte first.** `play.py` and `prove.py` know. Bytes in a struct are where you put them, but a 32-bit word read as a whole has them the other way round from every other console here.
- **The line counter jumps back once** (229 to 234 come twice). `lines()` in `telemetry.h` allows for it.
- **Sound:** `beep.h` uses the simple tone chip. For recordings: `python tools/samples.py md jump.mp3 gen/md/jump.h jump`, then `Z80_loadDriver(Z80_DRIVER_XGM2, TRUE)` once and `XGM2_playPCM(jump, sizeof jump, SOUND_PCM_CH1)`. Three can sound at once. They are heard about two frames later. `music.h` plays tunes on three voices of the FM chip, and drums on the tone chip, without the kit's sound drivers. It cannot run together with XGM2: both would write to the same chip. A game with recorded sounds and music needs the kit's own music tool, which needs Java; `build.py` does not run it.
- **Saving:** `SRAM_writeByte(i, v)` between `SRAM_enable()` and `SRAM_disable()`. `save.h` does it.
- `u32` division is slow; `u16` is fine. Avoid floating point.
- On a Mac or Linux the kit has no compiler with it. Install one: `brew install m68k-elf-gcc`, or `sudo apt install gcc-m68k-linux-gnu`. `build.py` finds either. The ROM differs a little from one built on Windows, as the compiler is another version, so prove it again.
