---
name: demake
description: Turn an existing game into a Game Boy Advance game, with measured proof that it plays like the original. Use when someone asks to demake a game, port a game to the GBA or Game Boy Advance, make a retro version of their game, or run a web, Godot, Unity or Python game on old hardware.
---

# Demake a game for the Game Boy Advance

You are given a game's source. You hand back a `.gba` file, and numbers that show it plays like the original.

The order matters: **survey, cut list, rules, art, game, proof.** Rules come before art because they can be tested on a PC in seconds.

Paths below are relative to this skill's folder. Copy `templates/` and `tools/` into the new project, and never edit the skill itself.

## 0. Check the tools

Run `python tools/doctor.py`. It lists what is missing and how to get it. Ask before you install anything.

## 1. Survey the original

Fetch the original at one exact commit with `templates/fetch_original.py`, so that others can repeat your proof. Read the game's code yourself before you plan. Write `DEMAKE.md` in the new project **now**, not at the end, with:

- **What it is:** engine, language, how time moves (fixed tick or varying), screen shape, controls.
- **The rules, as numbers:** every constant and formula that decides how it plays, with file and line.
- **Licences:** one line for each kind of file (code, art, sound, fonts, names). Look in the files themselves, not only the README; a repository can say MIT while single files say otherwise. Fonts carry their licence inside: read name records 0 and 13 with fontTools.

Stop and tell the user if the code or art is not free to reuse and is not theirs. Never use a commercial game's art, music or names. A demake with new art and a new name is usually the way out.

## 2. Agree the cut list

Add three lists to `DEMAKE.md`: **kept**, **faked** (looks the same, works differently) and **dropped**. Check each kept item against `references/hardware.md`. The usual fakes: 3D scenery becomes a pre-rendered map, 3D objects become sprites drawn at many angles, a physics engine becomes a few lines for this one case.

Show the user the lists and wait for a yes. If they already said to go ahead without asking, note that and carry on.

Then choose what will count as "plays the same", and write it down before you build:

- Rules made of whole numbers (puzzles, cards, grids): **identical** states after every move, over thousands of random games.
- Real-time movement: the same key presses give the same speed and heading, and nearly the same path, for a minute.

## 3. Rules first, on the PC

Keep `gba/` and `sim/` side by side. Put every rule in `sim/`: `no_std`, no floating point, one `step(keys)` per 1/60 second. Random numbers come from a seed you pass in.

Get the original's rules running without its graphics, next to it: import its own modules in Node or Python, or call its scripts headless. Do not retype the original's rules for this. A copy would share your misreadings.

Feed both the same keys and compare. `references/proving.md` has the method, and `templates/proof/` is a complete worked example for a web game. Fix the sim until it passes. This loop takes seconds, so do it thoroughly now.

## 4. Art and sound

Make pictures and sounds with scripts kept in `bake/`, so they can be remade. `references/art.md` covers maps, sprites, pre-rendered 3D and sound. `tools/gfx.py` does the palettes, tiles and lettering.

Look at every result as an image before going on.

## 5. The GBA game

Read `references/agb.md` first: it lists the traps that cost time. Then grow `templates/gba/src/main.rs` bit by bit: build, run, look.

```
cargo build --release
python tools/gbarun.py target/thumbv4t-none-eabi/release/game --frames 600 --input keys.txt --shots 60,300 --telemetry run.csv --out out/
```

`gbarun.py` plays the game unattended with no window, presses the keys you list, saves screenshots and reads the game's numbers. If the game crashes, it prints the crash message. Open the screenshots. A build that compiles is not a build that works. Keep the project out of the system's temp folder: mGBA can hang there.

**Numbers do not see pictures.** A game can pass every comparison and still draw half a tile. So make a test build that starts from forced rare states: the fullest screen, the biggest numbers, the most things moving at once, every end screen, and halfway through each fade. Look at each one and read its `lines()`.

Put in the telemetry: the tick, the keys used, the state you will compare, and the time used per frame.

## 6. Prove it

Make the ROM first, and prove that exact file: `python tools/mkgba.py <elf> <name>.gba --title NAME`. Play it in the emulator, not only the sim, with the same keys as the original. Report:

- **The match**, by the mark set in step 2.
- **Frame rate:** the tick must rise by exactly 1 every frame. Count the frames where it does not.
- **Load:** the average and highest `lines()` out of 228.

For movement, also run the original against *itself* with keys pressed one to three ticks later. Real-time games magnify tiny differences, and this shows how much of the gap means nothing.

Then run it once more with random seeds you have not used before. New seeds find what the first ones missed.

Give the numbers as they came out. If something fails its mark, say so and say why. Do not move the mark.

## 7. Hand over

Give the user the `.gba`, screenshots beside the original, the proof table, the cut list and the credits with licences. Name anything you could not check: how it sounds and how it feels are for a person to judge.
