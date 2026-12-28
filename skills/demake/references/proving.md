# Proving it plays the same

## What the game publishes

`templates/gba/src/telemetry.rs` keeps a block in RAM: `DEMAKE02`, a count, which copy is live, and two copies of the numbers. There are two because the reader can look while the game is still writing. `gbarun.py` finds it and records it after every frame. Put the tick first, then the keys *used on that tick*. The proof reads back what the game really did instead of trusting that a key press arrived when you meant it to.

Input files hold one line per change: `120 A+LEFT`, `180 NONE`. Frame 1 is power-on, and the same input always gives the same run.

Details that matter:

- The first row you get may already be tick 2. Rows with tick 0 come from before the game started.
- The first tick includes the start-up work. Leave it out of the load figures.
- A screenshot is one frame behind the telemetry of the same number.
- Start-up time changes with every build, and with a save. If you plan keys ahead, first measure which frame holds tick 1, without and with a save. Otherwise a "good player" slips a frame and plays nonsense while the comparison still passes.
- A proof should fail if it never reached the things it is meant to test: a win, a loss, a crash into a wall.

## The method

1. Make a set of runs: a few that play well and a few that press keys at random. Random ones find the corners you did not think of.
2. Play each in the ROM with `gbarun.run(...)`. Read the keys from the telemetry.
3. Give those keys to the original's own code, run without graphics.
4. Give them to the sim on the PC. ROM and sim must agree **exactly**. If not, the cause is in the GBA build, not in your rules.
5. Compare ROM and original by the mark you chose.

Test the test: break one rule on purpose and check that the proof fails. Then put it back. `templates/proof/mutants.py` does this for ten rules.

## Whole-number games

Compare the full state after every move: board, score, whether the game is over. Random numbers are the only difficulty. Give both versions the same generator, or record the original's random choices and feed them to the sim. Replace only its source of randomness (for example `Math.random`), never its rules. Run thousands of games in the sim, and dozens in the ROM.

So that players get different games, mix the tick of their first key press into the seed, and keep the generator's state in the save. Publish the seed and the number of draws in the telemetry.

`templates/proof/` holds the whole test for 2048, to copy and change:

| File | Job |
|---|---|
| `original.js` | Runs the original's own scripts in Node, with a small stand-in for the browser |
| `console.js`, `replay.js` | Adds ticks, seeds and power cycles, and answers the same commands as the sim's `trace` |
| `pc.js` | Sim against original, thousands of games |
| `plan.js`, `player.js` | Makes keys for the ROM: random ones, and a player that wins |
| `rom.py` | ROM against original and sim, with the save carried from run to run |
| `mutants.py` | Breaks rules on purpose |
| `beside.py` | Pictures beside the original |

On Windows, Python's `text=True` ends lines with CR LF. Split on both, or you will chase a mismatch that is not there.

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
