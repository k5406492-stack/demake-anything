# Racing: the plan

**Original:** Kenney's [Starter Kit Racing](https://github.com/KenneyNL/Starter-Kit-Racing) as rebuilt for browsers with three.js by mrdoob ([source](https://github.com/mrdoob/Starter-Kit-Racing), commit `40942fb`). JavaScript, time step up to 1/30 second, fixed camera at 45 degrees.

**Licences:** code MIT (Kenney; mrdoob). Models, textures and sounds by Kenney, CC0. The engine and crash sounds are made by the original's own MIT code.

| Kept | Faked | Dropped |
|---|---|---|
| The whole default track and its scenery | 3D scenery: one flat picture, rendered from the original's own scene | Track editor |
| Speed, steering, grip and drift, to the original's formulas | 3D truck: 192 small pictures (64 headings, 3 poses) | Camera zoom (the browser version has none either) |
| Walls, with the same bounce | Physics engine: a ball with grip on flat ground | The bump in the road: this track has none |
| Camera that runs ahead of the truck | Smoke: 12 puffs in place of 1,280 | Echo and stereo panning |
| Skid marks | Skid marks: the last 56 pieces stay | Skid marks saved between visits |
| Lap clock and its rules, best lap saved | Engine: three recordings of the original's synth, blended | |

**"Plays the same" means:** with the same keys for one minute, the same speed and heading, and a path about as close to the original as the original is to itself when the keys come a few ticks late.
