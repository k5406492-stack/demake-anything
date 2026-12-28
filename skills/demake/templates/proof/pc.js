// Plays thousands of games in the original and in the sim with the same presses, and compares everything after each.
//   node proof/pc.js [games per kind] [first seed] [sim program]
const { spawnSync } = require("child_process"), path = require("path"); const { Console } = require("./console.js"), { slide, choose } = require("./player.js");
const games = +process.argv[2] || 100, first = +process.argv[3] || 1;
const sim = process.argv[4] || path.join(__dirname, "../sim/target/release/trace");
let s = first * 7919 >>> 0; const rnd = n => { s = s + 0x6d2b79f5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) % n; };

const tally = { runs: 0, presses: 0, ended: 0, won: 0, "both at once": 0, "kept going": 0, "power cycles": 0, "highest tile": 0, "highest score": 0 }, commands = [], wanted = [];
const pc = new Console(1);
const say = c => { commands.push(c); const w = pc.state(); wanted.push(w.join(" ")); return w; };
const press = a => { const t = 1 + rnd(40), was = pc.original; const won = was.won; pc.run(t, a); tally.presses++; if (won && a & 32) tally["kept going"]++; const w = say(`K ${t} ${a}`); return w; };
const note = w => { const over = w[5] & 1; if (over) tally.ended++; if (w[5] & 2) { tally.won++; if (over && !(w[5] & 4)) tally["both at once"]++; } tally["highest tile"] = Math.max(tally["highest tile"], 2 ** Math.max(...pc.original.board())); tally["highest score"] = Math.max(tally["highest score"], w[3]); };
const cycle = () => { pc.cycle(); tally["power cycles"]++; say("R"); };
function power(seed) { tally.runs++; pc.storage = {}; pc.on(seed); say(`B ${seed}`); }

for (let g = 0; g < games; g++) {
  // 1. Any key at any time, several at once, new games and power cuts included.
  power(first * 1e5 + g); for (let i = 0, w; i < 400; i++) { w = press(rnd(8) ? 1 << rnd(4) : rnd(12) ? rnd(16) | rnd(20) / 19 << 5 : 1 + rnd(63)); if (w[5] & 1) { note(w); if (rnd(2)) cycle(); else if (rnd(3) === 0) break; else press(16); } else if (!rnd(150)) cycle(); }
  // 2. Boards made near the end or near a win: big tiles, few gaps, 1024s waiting to meet.
  const big = rnd(3) ? 10 : 9 + rnd(8), c = Array.from({ length: 16 }, () => rnd(9) ? 1 + rnd(rnd(3) ? 5 : big) : 0); c[rnd(16)] = big; const at = rnd(12); if (rnd(3)) c[at] = c[at + 4] = big;
  // One in five: two 1024s that meet on a full board, so that the win is also the end.
  const stuck = b => [0, 1, 2, 3].every(d => !slide(b, d)), last = rnd(5) === 0;
  if (last) for (let n; !(n && n.indexOf(0) >= 0 && stuck(n.map(e => e || 1)) && stuck(n.map(e => e || 2)));) { for (let i = 0; i < 16; i++) c[i] = 3 + rnd(7); c[0] = c[1] = 10; n = slide(c, 0); }
  const words = [rnd(2) * rnd(1e6), last ? 1 : 1 | (rnd(4) ? 0 : 2) | (rnd(4) ? 0 : 4), rnd(4e5) * 4, 0, 0, 0, 0, first * 3e6 + g]; c.forEach((e, i) => words[3 + (i >> 2)] = (words[3 + (i >> 2)] | e << i % 4 * 8) >>> 0);
  pc.load(words); tally.runs++; let w = say("L " + words.join(" "));
  for (let i = 0; i < 200 && !(w[5] & 1); i++) { w = press(last && !i ? 1 : w[5] >> 3 === 2 && rnd(2) ? 32 : 1 << rnd(4)); if (!rnd(60)) cycle(); } note(w);
  // 3. A good player, one game in ten: long games that reach 2048 and go on.
  if (g % 10 === 0) { power(first * 2e6 + g); w = pc.state(); for (let i = 0; i < 6000 && !(w[5] & 1); i++) { if (w[5] >> 3 === 2) { if (rnd(4) === 0) cycle(); w = press(32); } w = press(1 << choose(pc.original.board(), 1)); } note(w); }
}
const r = spawnSync(sim, [], { input: commands.join("\n") + "\n", maxBuffer: 1 << 30 }); if (r.status !== 0) throw Error(`sim failed: ${r.error || r.stderr}`);
const got = r.stdout.toString().trim().split(/\r?\n/); let bad = got.length === wanted.length ? 0 : 1, shown = 0;
wanted.forEach((w, i) => { if (w !== got[i]) { bad++; if (shown++ < 3) console.log(`differs at line ${i + 1}, after "${commands[i]}"\n  original ${w}\n  sim      ${got[i]}`); } });
console.log(JSON.stringify({ ...tally, compared: wanted.length, different: bad })); process.exit(bad ? 1 : 0);
