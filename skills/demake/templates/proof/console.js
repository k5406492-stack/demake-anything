// The original with the GBA's surroundings: ticks, a seed that depends on when the first key is pressed, and power off.
// The seeds are this demake's own (the original has Math.random), so they are worked out here a second time.
const { Original, Random } = require("./original.js");
const rotl = (v, n) => v << n | v >>> 32 - n;
class Console {
  constructor(seed) { this.storage = {}; this.on(seed); }
  on(seed) { this.seed = seed >>> 0; this.tick = 0; this.stirred = false; this.original = new Original(this.seed, this.storage); this.note(); }
  note() { const r = this.original.random; this.next = (r.a ^ rotl(r.b, 11) ^ rotl(r.c, 22)) >>> 0; }
  // Start from saved words, as the cartridge holds them.
  load(w) {
    this.storage = {}; if (w[0]) this.storage.bestScore = String(w[0]);
    if (w[1] & 1) {
      const cells = [0, 1, 2, 3].map(x => [0, 1, 2, 3].map(y => { const e = w[3 + x] >>> y * 8 & 255; return e ? { position: { x, y }, value: 2 ** e } : null; }));
      this.storage.gameState = JSON.stringify({ grid: { size: 4, cells }, score: w[2], over: false, won: !!(w[1] & 2), keepPlaying: !!(w[1] & 4) });
    }
    this.on(w[7]);
  }
  cycle() { this.on(this.next); }
  run(ticks, actions) {
    this.tick += ticks;
    if (actions && !this.stirred) { this.stirred = true; this.seed = (this.seed ^ Math.imul(this.tick, 0x9e3779b9)) >>> 0; this.original.random = new Random(this.seed); }
    const draws = this.original.random.draws;
    this.original.press(actions);
    // It stored something: every store follows at least one new tile.
    if (this.original.random.draws !== draws) this.note();
  }
  state() { return this.original.state(this.seed); }
}
module.exports = { Console };
