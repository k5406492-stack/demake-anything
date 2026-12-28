# Demake Anything

**Give your AI agent a game. Get back a Game Boy Advance version, with proof that it plays like the original.**

![A lap of the racing game, running on a Game Boy Advance emulator](examples/kenney-racing/media/racing.webp)

This is a 900 KB Game Boy Advance game. The original is in 3D and runs in a browser. Here are both at the same moments, driven with the same keys:

| Original | Game Boy Advance |
|---|---|
| ![](examples/kenney-racing/media/start-original.png) | ![](examples/kenney-racing/media/start-gba.png) |
| ![](examples/kenney-racing/media/corner-original.png) | ![](examples/kenney-racing/media/corner-gba.png) |
| ![](examples/kenney-racing/media/pits-original.png) | ![](examples/kenney-racing/media/pits-gba.png) |

To play, download [racing.gba](examples/kenney-racing/racing.gba) or [2048.gba](examples/2048/2048.gba) and open it in a Game Boy Advance emulator such as [mGBA](https://mgba.io).

## Install

In Claude Code:

```
/plugin marketplace add k5406492-stack/demake-anything
/plugin install demake@demake-anything
```

For any other agent that reads skills, copy [`skills/demake`](skills/demake) into its skills folder.

Then ask:

```
Demake this game for the Game Boy Advance: <link or folder>
```

You need Python with NumPy and Pillow, Rust, and [mGBA](https://mgba.io) 0.11. The skill checks for them first and tells you what is missing. Automatic play-testing works on Windows; see [Limits](#limits).

## How it works

1. **Survey.** Reads the game and checks the licence of every kind of file.
2. **Cut list.** Shows what it will keep, fake and drop, and waits for your yes.
3. **Rules.** Rebuilds them in whole numbers and tests them against the original on your computer.
4. **Art and sound.** Turns them into what the hardware can show. 3D scenes become pre-rendered maps.
5. **Game.** Builds it, plays it unattended, and looks at its own screenshots.
6. **Proof.** Runs the finished game against the original's own code and reports the numbers.

## Examples

| Game | What was hard | Late frames | How close |
|---|---|---|---|
| [Racing](examples/kenney-racing) | 3D and physics on a chip with neither | 0 of 36,000 | Speed within 0.0004 (top speed 1.5), heading within 0.1 degrees, path 0.98 units apart on average (the truck is 1.4 long) |
| [2048](examples/2048) | Made by an agent with the skill and no help along the way | 0 of 345,216 | Identical: board, score, messages and every tile, on every tick |

Paths in a racing game can't match exactly: every wall hit magnifies tiny differences, even between two runs of the original. The [Racing page](examples/kenney-racing) shows how much.

## Limits

- One console so far: the Game Boy Advance.
- Automatic play-testing has only been run on Windows.
- The games have been tested in emulators, not on a real console.
- Large 3D worlds, online play and games driven by a mouse need big cuts. The cut list tells you before any work starts.
- Use it on your own games and on open ones. It stops if code or art is not free to reuse.

## Credits

- Racing: art and original game by [Kenney](https://kenney.nl) (CC0 and MIT); three.js version by [mrdoob](https://github.com/mrdoob/Starter-Kit-Racing) (MIT).
- 2048 by [Gabriele Cirulli](https://github.com/gabrielecirulli/2048) (MIT), drawn with Intel's Clear Sans font (Apache 2.0).
- [agb](https://agbrs.dev), the Rust library the games are built with (MPL 2.0).
- [mGBA](https://mgba.io) (MPL 2.0), which runs the tests.

The code here is under the [MIT licence](LICENSE). Not connected with or endorsed by Nintendo. Game Boy Advance is a trademark of Nintendo.
