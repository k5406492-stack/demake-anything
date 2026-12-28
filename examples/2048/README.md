# 2048

![The original and the demake in the same state](beside.png)

A Game Boy Advance version of [2048](https://github.com/gabrielecirulli/2048) by Gabriele Cirulli. An AI agent made it with the [demake skill](../../skills/demake) and no help along the way. Afterwards the test tools were improved and the proof was run again. [Play it in your browser.](https://k5406492-stack.github.io/demake-anything/play.html?game=2048)

D-pad moves the tiles, START begins a new game, A keeps going after a win. The game is saved after every move.

**The proof:** 64 runs of key presses, 96 minutes in all, in the finished ROM, compared with the original's own scripts after every tick: board, score, best score, messages, and every tile drawn. 345,216 ticks, 0 different, 0 late frames.

The plan, cut list, full results and build commands are in [DEMAKE.md](DEMAKE.md).
