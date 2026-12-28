# 2048 for the Game Boy Advance

A demake of [2048 by Gabriele Cirulli](https://github.com/gabrielecirulli/2048), from commit `478b6ec346e3787f589e4af751378d06ded4cbbc`.

**Controls:** D-pad moves the tiles. START is New Game and Try again. A is Keep going. The game is saved after every move.

## The original

- **What it is:** a web page. Plain JavaScript, no libraries. Nothing happens between key presses, so time only matters to the animations, which are CSS. A square board of 500 pixels under a title and two score boxes. Arrow keys, WASD, vim keys or swipes; R restarts.
- **Rules, all whole numbers** (`js/`):

| Rule | Where |
|---|---|
| 4 x 4 board, 2 tiles at the start | application.js:3, game_manager.js:7 |
| A new tile is 2 when a random number is under 0.9, else 4. That number is drawn first, then the square | game_manager.js:69-76 |
| The square is evenly picked from the empty ones, counted column by column | grid.js:37-55 |
| Tiles are handled from the side they move towards. A tile made by a merge does not merge again in that move | game_manager.js:130-190 |
| A merge adds the new tile's value to the score. Making 2048 wins | game_manager.js:130-190 |
| A new tile comes only if something moved. The game is over when no square is empty and no neighbours match | game_manager.js:130-190, 238-268 |
| After a win, moves wait until Keep going is chosen. A win that also fills the board counts as lost | game_manager.js:30-32, html_actuator.js:27-33 |
| Game and best score are stored at every redraw. A lost game is not stored, only the best score | game_manager.js:79-99 |
| Choosing Keep going is not stored until the next move | game_manager.js:24-27 |

- **Animations** (`style/main.scss`): slide 100 ms; then new tiles grow and merged ones pop to 1.2 times their size, 200 ms; "+4" floats up for 600 ms; the end message waits 1200 ms and fades in over 800 ms.

## Licences

| What | Licence |
|---|---|
| The original's code, styles and layout | MIT, © 2014 Gabriele Cirulli (`LICENSE-original.txt`, keep it with the game) |
| Clear Sans, the font drawn into the pictures | Apache 2.0, © 2012 Intel. The font files say so themselves; the repository's README does not mention it |
| Sound | the original has none |
| The name 2048 | used by many games of this kind; the original says it is itself based on 1024 and another 2048 |
| agb, the GBA library | MPL 2.0 |

## The cut list

The user said to go ahead without being asked, so this list was not discussed.

**Kept:** every rule above; the score, best score and saved game; Keep going; the colours, the font and the page's words; slide, grow, pop, the floating "+4" and the fading sheet, at the original's speed and curves.

**Faked**
- Random numbers come from a small generator (sfc32). It is seeded from how long the player waits before the first key, and its state is saved. A brand-new cartridge always shows the same first two tiles.
- The glow around 128 and above is a lighter edge.
- New tiles grow but do not fade in.
- The end message appears when its sheet is half way in; it does not fade.
- When seven or eight pairs merge in one move, they grow to full size without the overshoot. The GBA cannot draw that many enlarged sprites on one line.
- Tiles sit in the panel layout of a wide screen, not under the title. The two end buttons are one above the other.
- 60 steps a second at 59.73 frames, so animations run 0.5% slower.

**Dropped:** repeated moves while a key is held (the browser's key repeat, not a rule); swipes, WASD and vim keys; the "how to play" text and links under the board.

## What counts as the same

Whole-number rules, so: **identical after every key**, over thousands of games on the PC and dozens in the ROM. Compared each time: board, score, best score, lost, won, keep going, the message shown, how many random numbers were used, the "+N", and for every tile drawn its value, where it slides from and to, and whether it is new or merged.

The original side is its own ten script files, unchanged, in Node. `proof/original.js` stands in for the browser: page elements, key events, storage, animation frames and `Math.random`.

## Results

| | |
|---|---|
| **On the PC** (`node proof/pc.js 500 SEED`, seeds 1 to 4) | 4,200 runs, 1,280,500 states compared, **0 different**. 5,714 losses, 1,554 wins, 200 of them both at once, 6,973 power cycles, tiles up to 131,072 |
| **The ROM in mGBA** (`python proof/rom.py --first 2000 --mash 24 --play 8`) | 64 runs, 96.3 minutes, 345,216 ticks compared, 37,167 with keys. **0 different** from the original, 0 from the PC build. 58 losses, 6 wins, 32 power cycles, tiles up to 4,096 |
| **Late frames** | 0 |
| **Load, of 228 lines** | average 27.6, highest 99 (saving is up to 56 of that). The first tick of each run is left out: it holds the start-up work |
| **Broken on purpose** (`python proof/mutants.py`) | 10 of 10 broken rules noticed, and a ROM with one broken rule too |

[beside.png](beside.png) shows both games in the same state.

**Not checked:** a real console or flash cart, and how it feels in the hand. Tiles above 4,096 and a win that is also a loss were compared on the PC only.

## Making it again

```
python fetch_original.py
python bake/art.py
cd sim && cargo build --release --features host && cd ..
cd gba && cargo build --release && cd ..
python tools/mkgba.py gba/target/thumbv4t-none-eabi/release/game2048 out/2048.gba --title 2048
node proof/pc.js 500 1
python proof/rom.py --first 2000 --mash 24 --play 8   # set MGBA to the emulator first
python proof/beside.py out/runs/play2002-0.txt beside.png 1650 6960
```
