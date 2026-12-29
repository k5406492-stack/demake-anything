# The dinosaur runner

| | |
|---|---|
| ![](media/day.png) | ![](media/night.png) |
| ![](media/bird.png) | ![](media/gameover.png) |

The browser's [dinosaur game](https://github.com/wayou/t-rex-runner), from the Chromium project, for the Mega Drive (Genesis). To play, open [dino.gen](dino.gen) in an emulator.

A or up jumps, longer when held. Down ducks. START pauses. The best score is kept.

An AI agent made it with the [demake skill](../../skills/demake) and no help along the way. It chose the console too: a runner lives from how far ahead you can see, and at half size the whole view fits on a Mega Drive screen. Afterwards the sound check was improved, and the proof was run again with new keys.

**Does it play the same?** Yes, exactly. Its rules were compared with the original's own, unchanged code on every frame: speed, jumps, obstacles, clouds, score, night, even its quirks.

| | |
|---|---|
| Frames compared on the finished ROM | 429,936, two hours of play |
| Different | 0 |
| Late frames | 0 |
| Busiest frame | 56% |
| Screens compared with what the original draws | 4,623. In 61 of them a star sits one pixel to the left; otherwise 0 different |
| Rules broken on purpose, and noticed | 28 of 28 |

What it had to give up, the full results and the build commands are in [DEMAKE.md](DEMAKE.md), the licences in [LICENSES.txt](LICENSES.txt).
