# 2048, on eight consoles

[2048](https://github.com/gabrielecirulli/2048) by Gabriele Cirulli, for the Game Boy Advance, Game Boy, Game Boy Color, NES, Master System, Game Gear, Mega Drive and Super Nintendo. To play, download a file and open it in an emulator.

| Game Boy Advance | Super Nintendo | Mega Drive | NES |
|---|---|---|---|
| ![](media/gba.png) | ![](media/sfc.png) | ![](media/md.png) | ![](media/nes.png) |
| [2048.gba](2048.gba) | [2048.sfc](2048.sfc) | [2048.gen](2048.gen) | [2048.nes](2048.nes) |

| Master System | Game Gear | Game Boy Color | Game Boy |
|---|---|---|---|
| ![](media/sms.png) | ![](media/gg.png) | ![](media/gbc.png) | ![](media/gb.png) |
| [2048.sms](2048.sms) | [2048.gg](2048.gg) | [2048.gbc](2048.gbc) | [2048.gb](2048.gb) |

The D-pad moves the tiles. START begins a new game, A keeps going after a win. On the Master System these are button 1 and button 2. The game is saved after every move.

## Does it play the same?

Yes, exactly. The finished ROMs were played with no window by a program that presses keys, some at random and some to win. The keys each game really used were given to the original's own scripts, and board, score, best score, messages and every tile drawn were compared on every frame.

| | Time played | Frames compared | Different | Late frames | Busiest frame |
|---|---|---|---|---|---|
| Game Boy Advance | 96 min | 345,216 | 0 | 0 | 43% |
| Super Nintendo | 34 min | 122,224 | 0 | 0 | 76% |
| Mega Drive | 34 min | 121,592 | 0 | 0 | 31% |
| NES | 34 min | 122,048 | 0 | 0 | cannot be measured |
| Master System | 34 min | 121,938 | 0 | 0 | 90% |
| Game Gear | 34 min | 122,004 | 0 | 0 | 88% |
| Game Boy Color | 34 min | 122,144 | 0 | 0 | 92% |
| Game Boy | 34 min | 122,114 | 0 | 0 | 91% |

An AI agent made the Game Boy Advance version with the first [demake skill](../../skills/demake) and no help along the way. The other seven were made while the skill was being taught about those consoles, so they are where its advice comes from, not a test of it.

What each console had to give up, the full results and the build commands are in [DEMAKE.md](DEMAKE.md).
