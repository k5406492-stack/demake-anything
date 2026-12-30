# Saltwick: BrowserQuest on the Mega Drive

A demake of BrowserQuest for the Sega Mega Drive (Genesis), 1988, for one player: the whole world, from the village
to the skeleton king. Original: https://github.com/mozilla/BrowserQuest at commit af32d247cac3495ca430d0effbb88dd5f3250b2c.

    python fetch_original.py                                               the original, into ref/
    python bake/world.py && python bake/art.py && python bake/sound.py     map, pictures and sounds (the last needs ffmpeg)
    python bake/music.py md                                                the seven tunes in music/
    python make.py                                                         out/saltwick.gen
    python proof/prove.py                                                  plays the ROM and compares it, tick by tick. The other proofs are in proof/

**Keys.** The pad walks. A, B or C: attack, talk or open, whatever is in front of you or else nearest. START: pause and the list of achievements.
After a death A or START gets you up again. What you hold and wear, and your achievements, stay on the cartridge.

## The original

- A page that draws the world, and a server in Node that owns it. 172 x 314 cells of 16 x 16 pixels, up to 200 players at once.
- **Rules:** the server moves 50 times a second, the page 60. A blow is weapon x 5 to 10 less armour x 1 to 3, or 0 to 3 if that leaves nothing
  (`server/js/formulas.js`). Health comes back by 1/25 every two seconds. The dead return after 30 seconds, and leave things by chance (`properties.js`).
  Most monsters attack when you come next to them, the skeleton king from three cells away, and rats and bats only hit back. Whoever is led more than 50 cells from home gives up. A chest appears where
  a whole camp has been beaten. The fire potion protects for 15 seconds.
- **The view** is 30 x 14 cells, and slides on by a whole screen when you reach its edge.
- **Licences.** Code MPL 2.0, content CC BY-SA 3.0. There is no music in the repository. See LICENSES.txt.

## The console

A colourful world, many figures in view, and long lists on the server's side. The Mega Drive has the widest picture of the eight consoles (320 of the
original's 480 pixels), 64 KB of memory for the server and the page together, and a chip for recorded sounds beside
the music. The user chose it.

## The cut list

**Kept:** every rule above, the whole map cell by cell, walking, the search for a way, every house and cave, all 84 doors, all 239 monsters and animals,
all 23 people, all weapons and armour, everything that lies about, 19 achievements, 16 sounds as recordings.

**Faked**
- The screen shows 20 x 13 of the 30 x 14 cells and follows you inside them. When the original's view slides, this one slides along.
- Fewer colours: 60 at a time, 15 for each cell of 8 x 8 pixels; figures and signs have 2 x 15 of them.
- Somebody who arrives fades in in the original, and flickers for a moment here.
- The mouse. A direction is a click on the next cell, A is a click on somebody near.
- Two sounds for a blow and two for a kill take turns; the original draws lots. One sound plays at a time, the most important one. The quiet ones are louder.
- Behind a door the screen is dark for up to a sixth of a second while the new place is loaded. The game waits meanwhile.
- The world has six sets of colours: village and beach, forest, desert, lava, houses, caves. Where one meets the next, the view does not slide. It goes dark
  for a moment and shows the new place. The brown of the lava country and some of the sand are two colours in a chequered pattern.

**Dropped:** other players, chat, names, the number of players, and being thrown out for standing still.

**Changed:** the name. The fire potion turned you into Firefox's fox; here you are in flames, and the achievement "Foxy" is called "On Fire". The person who
looked like GitHub's cat is an ordinary one. The guards' shields are plain. A pipe out of another game is gone. Lines about the web are rewritten.
Two people were jokes about others: a cat from a video and a singer. They are a sorcerer and a bard now, with lines of their own.

**Added:** seven tunes, a title, saving on the cartridge.

**Repaired**, in the original's code for the proof too (`proof/original.js` changes it while it runs):
- Somebody who has gone still counted among your attackers, or stayed your target. In the end the page tried to walk to somebody who was not there.
- Picking up clothes within 75 ms of a blow broke the picture of the clothes for good.
- What you wear could be written down in the half second in which it blinks, and then nothing was written.
- A slide that led nowhere was waited for for ever, and the view stayed where it was.
- A thing that was gone could still be clicked.
- When you had fallen and two monsters made room for each other, the page looked up whom you were attacking, found no you, and stood still for good.
- If you died with the fire potion and were up again before its 15 seconds were over, you wore the fox for the rest of the game, without its protection.

## What counts as the same

Whole numbers, so **identical**. The original's own page and server run unchanged (but for the repairs) in Node, in one program, with a stand-in for the browser
and the connection. Both sides have the same clock and the same random numbers. After every tick these are compared: everybody's place, picture, target and
health, everything that lies about, the numbers that float up, and what the server knows of it. That is 200 to 1,800 numbers.

## The proof

On `saltwick.gen` as handed over, in the emulator core Genesis Plus GX. Nobody has played it by hand or listened to it, and it has not run on a real console.

| | |
|---|---|
| ROM against the original: 24 games of ten minutes, with the power off once in each. 833,025 states, 20,511 key changes | 0 differ |
| Wrong keys | 0 |
| Pictures that came too late: the one before stayed for another sixtieth of a second | 20,745 (2.5 %) |
| of these, longer than that | 384 |
| Steps never made up for, so that the game's clock lost a sixtieth of a second | 2 |
| Rules on the PC against the original: 24 games, 2,654,730 ticks, 12 hours | 0 differ |
| Pictures: 3,054 from 12 games, in all six kinds of country. The ground must be the original's map to the pixel, except close to somebody. 79 % of all pixels could be compared | 0 differ |
| Notes of the seven tunes, each voice played alone: right, and on time to 21 ms | 2,775 of 2,775 |
| Recorded sounds: each compared with all sixteen files of the original, and most like the right one | 569 of 573 |
| Rules broken on purpose | 59 of 59 caught |

A late picture does not slow the game down: the next one takes two steps. Most of them come when the view slides and somebody searches for a way at the same
time. In a slide one picture in ten is late, in the desert one in twenty, elsewhere fewer.

The recorded sounds run half a percent slow, because the processor that plays them is stopped for a moment in every picture.

Five of the 24 games on the ROM go on from the cartridge of a longer game that was played on the PC, because the test player does not get from the first rat to the skeleton king
in ten minutes. The original played those longer games too, up to the same state. What was reached in them does not count as seen on the ROM.

Found by the proofs on the way: a search all over the island, half a second long, when somebody's goal was surrounded; a picture torn in the middle at every
door; a sound driver loaded twice. One planted fault changed one rat in a hundred, too rare for the games on the ROM, and was made plainer.
