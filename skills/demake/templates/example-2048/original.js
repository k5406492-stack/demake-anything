// Runs the original 2048, every one of its own script files unchanged, without a browser.
// Only what a browser would supply is stood in for: the page's elements, key presses, storage, animation frames
// and Math.random. The state comes from the original's own objects and from the page it draws.
const fs = require("fs"), path = require("path"), vm = require("vm");
const REF = path.join(__dirname, "..", "ref");
const page = fs.readFileSync(path.join(REF, "index.html"), "utf8");
const scripts = [...page.matchAll(/<script src="([^"]+)"/g)].map(m => m[1]);
const code = scripts.map(f => new vm.Script(fs.readFileSync(path.join(REF, f), "utf8"), { filename: f }));

// The same generator as sim/src/lib.rs, written again here.
class Random {
  constructor(seed) { this.a = 0x9e3779b9 | 0; this.b = 0x243f6a88 | 0; this.c = seed | 0; this.n = 1; for (let i = 0; i < 12; i++) this.next(); this.draws = 0; }
  next() {
    const t = (this.a + this.b | 0) + this.n | 0; this.n = this.n + 1 | 0;
    this.a = this.b ^ (this.b >>> 9); this.b = this.c + (this.c << 3) | 0;
    this.c = (this.c << 21 | this.c >>> 11) + t | 0; this.draws++; return (t >>> 0) / 4294967296;
  }
}

class Element {
  constructor() { this.children = []; this.listeners = {}; this.text = ""; this.names = new Set(); const names = this.names; this.classList = { add: n => names.add(n), remove: n => names.delete(n), contains: n => names.has(n) }; }
  get firstChild() { return this.children[0]; }
  get className() { return [...this.names].join(" "); }
  set textContent(t) { this.text = String(t); this.children = []; }
  removeChild(c) { this.children.splice(this.children.indexOf(c), 1); }
  appendChild(c) { this.children.push(c); }
  setAttribute(k, v) { this.names.clear(); v.split(" ").forEach(n => this.names.add(n)); }
  addEventListener(e, f) { (this.listeners[e] ||= []).push(f); }
  fire(e, data) { for (const f of this.listeners[e] || []) f({ preventDefault() {}, ...data }); }
  getElementsByTagName() { return [this.p ||= new Element()]; }
}

const KEY = [38, 39, 40, 37];
class Original {
  // storage: a plain object that outlives a "power off", as localStorage does.
  constructor(seed, storage = {}) {
    const self = this; this.random = new Random(seed); this.storage = storage; this.frames = []; this.document = new Element(); this.found = {};
    const localStorage = { setItem: (k, v) => storage[k] = String(v), getItem: k => k in storage ? storage[k] : null, removeItem: k => delete storage[k] };
    const find = s => this.found[s] ||= new Element();
    Object.assign(this.document, { documentElement: { classList: {} }, querySelector: find, getElementsByClassName: n => [find("." + n)], createElement: () => new Element() });
    const math = Object.create(Math); math.random = () => self.random.next();
    const window = { navigator: {}, localStorage, Element, document: this.document, requestAnimationFrame: f => this.frames.push(f), cancelAnimationFrame() {} };
    const context = vm.createContext({ window, document: this.document, Math: math, HTMLElement: Element });
    code.forEach(s => s.runInContext(context));
    // application.js makes the game inside an animation frame and keeps no name for it, so note it as it is made.
    vm.runInContext("var made; (function (G) { GameManager = function (a, b, c, d) { made = this; G.call(this, a, b, c, d); }; GameManager.prototype = G.prototype; })(GameManager);", context);
    this.draw(); this.game = context.made;
  }
  // Runs animation frames until none are waiting. Notes where each tile is drawn first and last.
  draw() {
    let first = null;
    while (this.frames.length) {
      const now = this.frames; this.frames = []; now.forEach(f => f());
      const tiles = this.found[".tile-container"]?.children || []; if (this.frames.length && tiles.length) first = tiles.map(t => [t, this.place(t)]);
      if (first && !this.frames.length) this.from = new Map(first);
    }
  }
  place(t) { const m = /tile-position-(\d)-(\d)/.exec(t.className); return (m[1] - 1) * 4 + (m[2] - 1); }
  get won() { return this.found[".game-message"].names.has("game-won"); }
  get lost() { return this.found[".game-message"].names.has("game-over"); }
  // Real events, in the order the GBA handles its buttons.
  press(actions) {
    if (actions & 16) this.document.fire("keydown", { which: 82 });
    if (actions & 32 && this.won) this.found[".keep-playing-button"].fire("click");
    for (let d = 0; d < 4; d++) if (actions & 1 << d) this.document.fire("keydown", { which: KEY[d] });
    this.draw();
  }
  board() { return this.game.grid.cells.flat().map(t => t ? Math.log2(t.value) : 0); }
  // The same ten numbers as Game::state() in the sim.
  state(seed) {
    const g = this.game, b = [0, 0, 0]; this.board().forEach((e, i) => b[i / 6 | 0] += e * 2 ** (i % 6 * 5));
    const message = this.lost ? 1 : this.won ? 2 : 0, u = v => v >>> 0;
    let drawn = 0;
    for (const t of this.found[".tile-container"].children) {
      const to = this.place(t), from = this.from?.get(t) ?? to, kind = t.names.has("tile-new") ? 1 : t.names.has("tile-merged") ? 2 : 0;
      const value = +t.children[0].text; if (!t.names.has("tile-" + value)) throw Error("odd tile " + t.className);
      const v = Math.log2(value) | from << 5 | to << 9 | kind << 13, h = Math.imul(v + 1, 0x9e3779b1), r = v % 31;
      drawn = drawn + (r ? h << r | h >>> 32 - r : h) | 0;
    }
    const score = this.found[".score-container"], gain = score.children[0] ? +score.children[0].text.slice(1) : 0;
    if (+score.text !== g.score) throw Error("score drawn is not the score");
    return [b[0], b[1], b[2], +score.text, +this.found[".best-container"].text, g.over | g.won << 1 | (g.keepPlaying === true) << 2 | message << 3, u(seed), this.random.draws, u(drawn), gain];
  }
}
module.exports = { Original, Random };
