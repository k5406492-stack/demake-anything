# Proving it plays the same

## What the game publishes

`templates/gba/src/telemetry.rs` keeps a block in RAM: `DEMAKE01`, a count, then up to 64 numbers. `gbarun.py` finds it and records it after every frame. Put the tick first, then the keys *used on that tick*. The proof reads back what the game really did instead of trusting that a key press arrived when you meant it to.

Input files hold one line per change: `120 A+LEFT`, `180 NONE`. Frame 1 is power-on, and the same input always gives the same run.

## The method

1. Make a set of runs: a few that play well and a few that press keys at random. Random ones find the corners you did not think of.
2. Play each in the ROM with `gbarun.run(...)`. Read the keys from the telemetry.
3. Give those keys to the original's own code, run without graphics.
4. Give them to the sim on the PC. ROM and sim must agree **exactly**. If not, the cause is in the GBA build, not in your rules.
5. Compare ROM and original by the mark you chose.

Test the test: break one rule on purpose and check that the proof fails. Then put it back.

## Whole-number games

Compare the full state after every move: board, score, whether the game is over. Random numbers are the only difficulty. Give both versions the same generator, or record the original's random choices and feed them to the sim. Replace only its source of randomness (for example `Math.random`), never its rules. Run thousands of games in the sim, and dozens in the ROM.

For the ROM runs, set the seed from telemetry or a key sequence, not from the clock.

## Real-time games

Compare speed and heading first. They should match for a full minute to about three decimal places. Then compare paths. A wall hit at a slightly different angle sends two runs apart, even two runs of the same game.

So measure that too: run the original with the same keys pressed 1, 2 and 3 ticks later and see how far it drifts from itself. If your gap is of the same size, the handling is right. Also compare results a player would notice: lap times, jump heights, time to top speed.

If the gap is much larger than that, restart the sim from the original's state every second. Where the error jumps, you will find the rule you got wrong.

## The table to report

| | Original | GBA |
|---|---|---|
| Match, by the agreed mark | | |
| Late frames out of all frames | | |
| Load, average and highest | | |
| Runs, and total minutes | | |
