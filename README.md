# Demake Anything

**Give your AI agent a game. Get back a version for a real old console, with proof that it plays like the original.**

Game Boy, Game Boy Color, Game Boy Advance, NES, Super Nintendo, Master System, Game Gear and Mega Drive (Genesis).

![A lap of the racing game, running on a Game Boy Advance emulator](examples/kenney-racing/media/racing.webp)

This is a 900 KB Game Boy Advance game. The original is in 3D and runs in a browser. Here are both at the same moments, driven with the same keys:

| Original | Game Boy Advance |
|---|---|
| ![](examples/kenney-racing/media/start-original.png) | ![](examples/kenney-racing/media/start-gba.png) |
| ![](examples/kenney-racing/media/corner-original.png) | ![](examples/kenney-racing/media/corner-gba.png) |
| ![](examples/kenney-racing/media/pits-original.png) | ![](examples/kenney-racing/media/pits-gba.png) |

And here is one web game, [2048](examples/2048), on all eight consoles. Each one matches the original exactly, on every frame of at least half an hour of play:

| Game Boy Advance | Super Nintendo | Mega Drive | NES |
|---|---|---|---|
| ![](examples/2048/media/gba.png) | ![](examples/2048/media/sfc.png) | ![](examples/2048/media/md.png) | ![](examples/2048/media/nes.png) |

| Master System | Game Gear | Game Boy Color | Game Boy |
|---|---|---|---|
| ![](examples/2048/media/sms.png) | ![](examples/2048/media/gg.png) | ![](examples/2048/media/gbc.png) | ![](examples/2048/media/gb.png) |

The browser's [dinosaur game](examples/dino-runner), on the Mega Drive, made by an agent that had only this skill to go by:

| | |
|---|---|
| ![](examples/dino-runner/media/day.png) | ![](examples/dino-runner/media/night.png) |

[BrowserQuest](examples/saltwick), an online adventure, as a game for one player on the Mega Drive. The whole world is in it, from the village to the skeleton king:

| | |
|---|---|
| ![](examples/saltwick/media/village.png) | ![](examples/saltwick/media/forest.png) |
| ![](examples/saltwick/media/graves.png) | ![](examples/saltwick/media/boss.png) |

To play, download [racing.gba](examples/kenney-racing/racing.gba), [dino.gen](examples/dino-runner/dino.gen), [saltwick.gen](examples/saltwick/saltwick.gen) or a [2048](examples/2048) and open it in an emulator.

## Install

In Claude Code:

```
/plugin marketplace add k5406492-stack/demake-anything
/plugin install demake@demake-anything
```

For any other agent that reads skills, copy [`skills/demake`](skills/demake) into its skills folder.

Then ask:

```
Demake this game: <link or folder>
```

Name a console if you have one in mind. If not, the agent looks at the game, tells you which consoles suit it and what each would have to cut, and lets you pick.

You need Python 3.12 or newer with NumPy and Pillow. Each console also needs its own building kit and emulator core, 2 to 52 MB in all. The skill checks what is missing, tells you where it comes from, and can download it once you say yes. The Game Boy Advance needs Rust too.

## How it works

1. **Survey.** Reads the game and checks the licence of every kind of file.
2. **Console.** Compares what the game needs with what each console can do. You choose.
3. **Cut list.** Shows what it will keep, fake and drop, and waits for your yes.
4. **Rules.** Rebuilds them once, for every console, and tests them against the original on your computer.
5. **Art, sound and music.** Turns them into what the hardware can show and play. 3D scenes become pre-rendered maps. A tune is written once, or taken from a MIDI file, and plays on every console.
6. **Game.** Builds it, plays it unattended, looks at its own screenshots, and measures its sound and every note of its music.
7. **Proof.** Runs the finished game against the original's own code and reports the numbers.

## Examples

| Game | What was hard | Late frames | How close |
|---|---|---|---|
| [Racing](examples/kenney-racing) | 3D and physics on a chip with neither | 0 of 36,000 | Speed within 0.0004 (top speed 1.5), heading within 0.1 degrees, path 0.98 units apart on average (the truck is 1.4 long) |
| [2048](examples/2048) | Eight consoles, some of which cannot redraw their screen in one frame | 0 of 1,199,280 | Identical: board, score, messages and every tile, on every frame |
| [Dinosaur runner](examples/dino-runner) | Made by an agent with the skill and no help along the way, console choice included | 0 of 429,936 | Identical: 37 values, on every frame |
| [Saltwick](examples/saltwick) (BrowserQuest) | A web page and its server, both inside one console | 20,745 of 833,025 | Identical: every person, animal and thing, after every step |

Paths in a racing game can't match exactly: every wall hit magnifies tiny differences, even between two runs of the original. The [Racing page](examples/kenney-racing) shows how much.

## Limits

- The skill's small starting game is built and proved on Windows, Mac and Linux after every change to the skill. The example games were made on Windows.
- Super Nintendo games cannot be made on a Mac with an Intel chip or on Linux on ARM: there is no kit for those.
- On Mac and Linux, the Mega Drive needs a compiler that you install yourself: `brew install m68k-elf-gcc` or `sudo apt install gcc-m68k-linux-gnu`. On a Mac with an Intel chip, Homebrew builds it from source, which took half an hour in our tests.
- Music has four voices: melody, second voice, bass and drums. The skill checks that the notes are right and on time. Whether it sounds good is for you to judge.
- 3D and physics need the Game Boy Advance. The older consoles suit puzzles, arcade games and platformers.
- The games have been tested in emulators, not on a real console.
- Large 3D worlds, online play and games driven by a mouse need big cuts. The cut list tells you before any work starts.
- Use it on your own games and on open ones. It stops if code or art is not free to reuse.

## Credits

- Racing: art and original game by [Kenney](https://kenney.nl) (CC0 and MIT); three.js version by [mrdoob](https://github.com/mrdoob/Starter-Kit-Racing) (MIT).
- Dinosaur runner by the Chromium authors (BSD), taken from [wayou/t-rex-runner](https://github.com/wayou/t-rex-runner).
- Saltwick: BrowserQuest by [Little Workshop](http://www.littleworkshop.fr) and [Mozilla](https://github.com/mozilla/BrowserQuest) (code MPL 2.0, pictures, sounds and texts CC BY-SA 3.0). Not made or endorsed by them.
- 2048 by [Gabriele Cirulli](https://github.com/gabrielecirulli/2048) (MIT), drawn with Intel's Clear Sans font (Apache 2.0).
- The games are built with [agb](https://agbrs.dev) (Game Boy Advance, MPL 2.0), [GBDK-2020](https://github.com/gbdk-2020/gbdk-2020) (Game Boy, NES, Master System, Game Gear; several open licences), [SGDK](https://github.com/Stephane-D/SGDK) (Mega Drive, MIT), [PVSnesLib](https://github.com/alekmaul/pvsneslib) (Super Nintendo, MIT) and [Zig](https://ziglang.org) (MIT).
- The tests run on [mGBA](https://mgba.io) (MPL 2.0), [SameBoy](https://sameboy.github.io) (MIT), [Mesen](https://github.com/libretro/Mesen) and [bsnes](https://github.com/libretro/bsnes-libretro) (GPL 3.0), and [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX) (not for commercial use), as [libretro](https://www.libretro.com) cores.

Neither the kits nor the emulators are included here. The skill downloads them from their makers.

The code here is under the [MIT licence](LICENSE), except in the examples that have a licence file of their own. Not connected with or endorsed by Nintendo or Sega. Console names are trademarks of their owners.
