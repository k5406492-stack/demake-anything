# Racing

![The original on the left and the demake on the right, driven with the same keys](media/side-by-side.webp)

A Game Boy Advance version of Kenney's Starter Kit Racing, measured against the three.js version. To play it, open [racing.gba](racing.gba) in an emulator. The plan and cut list are in [DEMAKE.md](DEMAKE.md).

## Proof

Ten drives of one minute each: six by a bot that laps the track, four that press keys at random. The finished ROM plays them in mGBA, the keys it used are read back from its memory, and those keys go to the original's own physics code.

| | Result |
|---|---|
| Late frames | 0 of 36,000 |
| Time used per frame | 31% on average, 77% at most |
| Speed, largest difference | 0.0004 (full speed is 1.5) |
| Heading, largest difference | 0.1 degrees |
| Path, average distance from the original | 0.98 units (the truck is 1.4 long) |
| Original against itself, keys 1 to 3 ticks late | 0.56 units |
| Largest distance: demake, and original against itself | 40 units, 41 units |

The last line comes from one drive where the truck clips a corner late in the run and goes a different way. The original does the same to itself when its keys come two ticks late. So the paths are close, not identical: every wall hit magnifies tiny differences. Speed and heading are not affected.

## Run it yourself

```
sh compare/fetch.sh                      # the original, at the measured commit
(cd sim && cargo build --release --features host)
(cd gba && cargo build --release)
python compare/prove.py                  # needs mGBA 0.11; set MGBA to its full path
```

To remake the art and sound (needs Chrome): `node bake/render.mjs`, `python bake/art.py`, `python bake/text.py`, `node bake/sound.mjs`, `node bake/walls.mjs`. The pictures come from `compare/filmstrip.py`, which lists the commands to run first.

Controls: left and right to steer, A or up for gas, B or down to brake and reverse, START to pause.
