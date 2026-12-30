# Proving it plays the same

`python proof/prove.py` does the work. In a new project it already runs, against a stand-in for the original. You replace the stand-in.

## How it works

The game keeps a block in RAM (`common/telemetry.h`): a marker, and two copies of `game_t`, because the reader can look while the game is still writing. `tools/play.py` records it after every frame. For each run, `prove.py`

1. presses keys in the real ROM, in an emulator with no window;
2. reads back the keys the game *used on each tick*, and its state;
3. gives those keys to the same rules on the PC: they must agree **exactly**. If not, the fault is the console's compiler or your console code;
4. gives them to the original's own code: they must agree by the mark you chose;
5. switches the console off and on, and goes on from the save.

It also counts late frames (the tick must rise by 1 every frame), checks that the keys used are the keys pressed, and names anything in `REACH` that no run ever came to.

## What you write

- **`proof/original.py`**, or a program in the original's language (`ORIGINAL` in `prove.py`). It runs the original's own code without graphics and answers the commands described in that file. Print every value that matters, named as in `game_t`.
- **`TOLERANCE`**, for real-time games: how far apart a value may be. Leave it empty for whole-number games.
- **`REACH`:** a win, a loss, the fullest board, a crash into a wall. A proof that never saw them says nothing about them.
- **`choose()` in `proof/player.c`**, a player that plays well. It sees the state and plays on the PC; the console gets the same keys on the same ticks. Random keys seldom win anything. Every other run is still random.
- **A player that watches the console**, for a game that may take two steps in one picture: planned keys then arrive a step early or late, and the player on the PC loses its way. `play.run(..., player=[program])` gives your program the console's state after every frame and presses what it answers. `examples/saltwick/proof/player.c` plays this way.
- **`proof/mutants.py`:** one broken rule for each rule that matters. All must be caught.

Start with `python proof/prove.py --pc --runs 200`: the rules on the PC against the original, with no console. Go on to the ROM when that is clean.

Two finished proofs of web games are in this skill, to copy from:

| | `templates/example-2048/` | `templates/example-dino/` |
|---|---|---|
| The original | a page built from HTML elements, moves one key at a time | a canvas, redrawn 60 times a second |
| `original.js` | runs its scripts in Node with a small stand-in for the browser | the same, with a clock, animation frames, sounds, and a canvas that notes every drawing call |
| Player | `player.js` | `player.c` |
| Pictures | `pictures.py`: every square of a grid | `pictures.py`: the whole screen put together again from the original's drawing calls, every pixel |
| Sound | none | `sounds.py`: when each is heard, and how like the original's file |

`example-dino/main.c` is that game's Mega Drive program, with an endless scrolling ground.

## Whole-number games

Compare the full state after every tick. Random numbers are the only difficulty: give both versions the same generator, or record the original's random choices and feed them to yours. Replace only its source of randomness (`Math.random`, `random.random`), never its rules. Pass thousands of games through the rules on the PC, and dozens through each ROM.

So that players get different games, mix the tick of the first key press into the seed, and keep the generator's state in the save. Keep it *as it was when `changed` was set*: the console saves then, while the proof on the PC saves at power-off, and by then a running generator has moved on.

Events in a browser arrive one at a time. When two keys go down in one frame on a console, decide the order, handle one per frame, and give the original the same order.

A browser repeats a key that is held: after about half a second, 30 times a second, for the last key pressed only. Look whether the original acts on repeats (`event.repeat`, or the lack of a check). If it does, decide whether to keep that, and give both sides the same events.

## Real-time games

**Try for identical first.** Many games look like floating point and are not: their numbers are halves, tenths and thousandths, and can be kept as whole numbers of those. The dinosaur runner in `example-dino` matches its original in 37 values on every tick that way. Use `TOLERANCE` only where the original really has physics, square roots or angles.

**The time step.** If it varies, fix it at 1/60 second in both. But 1000/60 ms has no exact value in a computer: sums of it fall just above or just below a limit by luck, and timers fire a tick early or late. Give the original a step rounded *up* to a multiple of 2^-30 ms: `Math.ceil(1000 / 60 * 2 ** 30) / 2 ** 30`. Its sums are exact, and always a hair over. In your rules count ticks. Where the original rounds, print its own numbers to see which way a half goes.

If it has to be a tolerance: compare speed and heading first; they should match for a minute to about three decimal places. Then compare paths. A wall hit at a slightly different angle sends two runs apart, even two runs of the same game. So measure that too: run the original with the same keys 1, 2 and 3 ticks later, and see how far it drifts from itself. If your gap is of the same size, the handling is right. Also compare what a player notices: lap times, jump heights, time to top speed.

If the gap is much larger, restart your rules from the original's state every second. Where the error jumps, you will find the rule you got wrong.

## Numbers do not see pictures

A game can pass every comparison and draw its board mirrored. It has happened. So check the picture as well:

- **By program**, where the screen is a grid or shows numbers: save screenshots at moments you know the state of, and compare each square with the picture that belongs there. `pictures.py` in the example does it for every tile and every figure of the score.
- **By eye:** the fullest screen, the biggest numbers, the most things moving at once, every end screen, half-way through every fade. Make a test build that starts from such states.

## Hearing without ears

`play.run(..., sound="run.wav")` records, and `play.listen("run.wav", start, end)` gives the loudness, the peak, the share of silence and of clipped samples, and the main pitch in Hz. Check that a sound starts when it should and has the right pitch, that quiet parts are quiet, that nothing clips (`clipped` near 0), and that the game is not silent. Say in your report that nobody has listened to it.

Loudness and pitch can be right while the speed is wrong. If the original has recordings, compare the waves: `play.likeness("run.wav", "original.mp3", at)` says how long after `at` seconds the sound is heard, and how alike the two are. A frame `f` begins at `(f - 1) / 60` seconds.

## Music, note by note

`python proof/music.py` builds the game once for each voice of each tune, with the other voices silent, and measures every note in the recording: is it the right one (within 45 cents), and does it begin, and end, within 25 ms of its place? Then it plays the whole tune: are all voices in it, is it cut off anywhere, is a frame late? And it presses the button that makes a sound effect, over long notes, to see that the voice takes up its note again. Say which button with `--key`, if it is not the one for `ACT`.

It was tested with planted faults: a note one step too high, a note three frames early or late, a missing drum, a tune one per cent slow, a voice that never comes back. It caught each. A note that follows the same note cannot be told apart from it, so its start is not measured.

The recordings are in `out/music/<console>/`; `all.wav` is the one to give to the user. No program can say whether a tune is any good.

## Details that cost time

- Input files hold one line per change: `120 A+LEFT`, `180 NONE`. Frame 1 is power-on. The same input always gives the same run.
- Start-up takes a different number of frames on each console and changes with each build. If you plan keys ahead, first find the frame that holds tick 1, without and with a save.
- Keys already held at power-on count as pressed on the first tick.
- Never press two opposite directions: a real pad cannot, and emulators drop them.
- Hold keys for two frames or more. Real buttons bounce, and the Game Boy core copies that.
- Leave the first two ticks out of the load figures: they hold the start-up work. A screenshot can be one frame behind the telemetry of the same number.
- The NES cannot report its load. Late frames show all the same.
- Python's `text=True` can leave line ends as CR LF on Windows. Split on both.

## The table to report

One line for each console: match by the agreed mark, late frames out of all frames, the busiest frame, runs and minutes, power cycles, mutants caught.
