---
name: demake
description: Turn an existing game into a game for a real old console - Game Boy, Game Boy Color, Game Boy Advance, NES, Super Nintendo, Master System, Game Gear or Mega Drive (Genesis) - with measured proof that it plays like the original. Use when someone asks to demake a game, port a game to a retro console, make a GBA, Game Boy, NES, SNES, Genesis or Sega version of their game, or run a web, Godot, Unity or Python game on old hardware.
---

# Demake a game

You are given a game's source. You hand back a ROM for one or more old consoles, and numbers that show it plays like the original.

The order matters: **survey, console, cut list, rules, art, game, proof.** Rules come before art because they can be tested on a PC in seconds.

Paths below are relative to this skill's folder. Work in a new project, and never edit the skill itself.

| Read | When |
|---|---|
| `references/consoles.md` | choosing the console |
| `references/gba.md`, `gbdk.md`, `megadrive.md`, `snes.md` | before writing code for that console: they list the traps that cost time |
| `references/art.md` | before drawing |
| `references/proving.md` | before writing the proof |

## 1. Survey the original

Fetch the original at one exact commit with `templates/fetch_original.py`, so that others can repeat your proof. Read the game's code yourself before you plan. Note, for `DEMAKE.md` in the new project:

- **What it is:** engine, language, how time moves (fixed tick or varying), screen shape, controls.
- **The rules, as numbers:** every constant and formula that decides how it plays, with file and line.
- **The load:** how much of the screen changes in one frame, the most things moving at once, the most on one line, the longest text.
- **Licences:** one line for each kind of file (code, art, sound, fonts, names). Look in the files themselves, not only the README; a repository can say MIT while single files say otherwise. Fonts carry their licence inside: read name records 0 and 13 with fontTools.

Stop and tell the user if the code or art is not free to reuse and is not theirs. Never use a commercial game's art, music or names. A demake with new art and a new name is usually the way out.

## 2. Choose the console with the user

Read `references/consoles.md`. If the user has not named a console, show a short table: the two to four that suit this game best, what each would have to cut, and your pick. If they named one that fits badly, say what it would cost, then do as they wish.

## 3. Agree the cut list

Make three lists for each chosen console: **kept**, **faked** (looks the same, works differently) and **dropped**. Check each kept item against the console's page.

Show the user the lists and wait for a yes. If they already said to go ahead without asking, note that and carry on.

Then choose what will count as "plays the same", and write it down before you build:

- Rules made of whole numbers (puzzles, cards, grids): **identical** states after every tick, over thousands of random games.
- Real-time games: identical too, if their numbers can be kept as whole ones. Many can: look before you settle for less.
- Real physics: the same key presses give the same speed and heading, and nearly the same path, for a minute.

## 4. Set up

```
python tools/doctor.py nes gba                                 what is missing for these consoles, and where to get it
python tools/start.py ../my-game --consoles nes,gba            a new project with a small working game for each
```

Ask before you install or download anything; `doctor.py --fetch` then gets the kits and emulator cores. In the new project:

```
python bake/art.py          pictures (not needed for the GBA)
python bake/music.py        music, from music/*.txt
python make.py              ROMs, in out/
python proof/prove.py       plays them all and checks them
```

Run all three before you change anything: they should pass. Then put your notes into `DEMAKE.md` there.

## 5. Rules first, on the PC

All rules go into `rules/rules.c`, once for every console: `game_t` holds the state, `step(held, pressed)` is one tick of 1/60 second. No floating point, no 64-bit numbers. Random numbers start from the seed. Nothing in it knows about a screen; give the drawing code what it needs through `game_t`.

Get the original's rules running without its graphics, next to it: import its own modules in Node or Python, or call its scripts headless. Do not retype them for this. A copy would share your misreadings. Put that into `proof/original.py`, or a program of its own.

Write `choose()` in `proof/player.c`, a player that plays well. Then compare, thousands of games or many hours of play, before any console is involved:

```
python proof/prove.py --pc --runs 200 --seconds 120
```

This loop takes seconds, so be thorough now.

## 6. Art and sound

Read `references/art.md`. Look at every result as an image before going on.

Music is one text file for all consoles, `music/*.txt`; `python tools/tune.py --help` explains it, and `tune.py import` makes one from a MIDI file. A MIDI file of somebody's song is still their song: check its licence like any other file.

## 7. The game

Read the console's page first. Then grow the starter bit by bit: build, run, look.

```
python tools/play.py out/game.nes --frames 600 --input keys.txt --shots 60,300 --sound out/run.wav --telemetry out/run.csv --out out/
```

`play.py` plays any of these ROMs unattended with no window, presses the keys you list, saves screenshots, and records the sound and the game's numbers. **Open the screenshots.** A build that compiles is not a build that works.

With several consoles, take the hardest first. What fits there fits the others.

## 8. Prove it

Read `references/proving.md`. On the ROMs you hand over, not on test builds:

- **The match**, by the mark set in step 3, for each console, with wins, losses and power cycles among the runs.
- **Late frames:** the tick must rise by exactly 1 every frame. The count should be 0.
- **Load:** the busiest frame.
- **The pictures**, by program where you can and by eye.
- **The sound**, by `play.listen` and, where the original has recordings, `play.likeness`.
- **The music**, note by note, by `proof/music.py`. Give the user the recordings from `out/music/`.
- **Mutants:** break the rules on purpose. Each break must be caught.

Then run it once more with a `--seed` you have not used before. New seeds find what the first ones missed.

Give the numbers as they came out. If something fails its mark, say so and say why. Do not move the mark.

## 9. Hand over

Give the user the ROMs, plain screenshots of them, the proof table, the cut list, and `LICENSES.txt` filled in. Name anything you could not check: how it sounds and how it feels are for a person to judge, and so is a real console, if you only had emulators.
