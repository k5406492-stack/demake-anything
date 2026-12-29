// Writes the key presses for one ROM run after another, power off in between:  node proof/plan.js KIND SEED FRAMES RUNS OUT LAG LAG-WITH-SAVE [SHORTEST-PRESS [WAIT-OF-FIRST-KEY]]
//   LAG: keys set at frame n are used on tick n - LAG. It changes with every build, so proof/rom.py measures it.
//   mash   any buttons, any time, several at once, held for 1 to 12 frames
//   play   a player that aims for 2048, presses A to keep going and START when it is over
const fs = require("fs"); const { Console } = require("./console.js"), { choose } = require("./player.js");
const [kind, seed, frames, runs, out, ...lags] = process.argv.slice(2); let s = +seed * 104729 >>> 0;
const rnd = n => { s = s + 0x6d2b79f5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) % n; };
const NAMES = ["UP", "RIGHT", "DOWN", "LEFT", "START", "A", "B", "SELECT", "L", "R"];
const least = +lags[2] || 1;                          // a pad that is read a little earlier or later each frame can miss a press of one frame
const pc = new Console(0x2048);
for (let r = 0; r < +runs; r++) {
  if (r) pc.cycle();
  let wait = +lags[3] || 0;                             // some versions use a run's first key this many frames later
  const lines = []; let f = 20 + rnd(60), last = f - 1, done = +lags[r ? 1 : 0];
  while (f < +frames - 20) {
    let bits, hold, gap;
    if (kind === "mash") { bits = rnd(6) ? 1 << rnd(4) : rnd(5) ? rnd(16) : rnd(9) ? rnd(16) | rnd(64) << 6 | rnd(2) << 5 : 16; hold = least + rnd(12); gap = least + rnd(12); }
    else { const w = pc.state()[5] >> 3; bits = w === 2 ? 32 : w === 1 ? 16 : 1 << choose(pc.original.board(), 1); hold = 2 + rnd(4); gap = 2 + rnd(4); if (w) f += 130; }
    lines.push(`${f} ${NAMES.filter((_, i) => bits >> i & 1).join("+") || "NONE"}`, `${f + hold} NONE`);
    if (kind === "play") { pc.run(f + wait - done, bits); done = f + wait; wait = 0; }
    f += hold + gap;
  }
  fs.writeFileSync(`${out}-${r}.txt`, lines.join("\n") + "\n");
}
