// The original, its own index.js unchanged, without a browser. It answers the commands of rules/trace.c (see original.py of the starter):
//     S  what the canvas shows now, as the calls that drew it (for pictures.py)
//     B  power on      P  power off and on, the best score is kept      K held pressed  one tick of 1/60 second
// Stood in for: the page's elements, the canvas (it notes what is drawn), the clock, key and window events, animation frames, the
// end of the page's CSS intro (0.4 s), sound, and Math.random. Nothing of the game's rules is written here.
const fs = require("fs"), path = require("path"), vm = require("vm");
const code = new vm.Script(fs.readFileSync(path.join(__dirname, "../ref/index.js"), "utf8"), { filename: "index.js" });
// 1/60 second, rounded up to a multiple of 2^-30 ms: sums of it are exact, and always a hair (2 parts in 100,000,000,000) over, never under.
const DT = Math.ceil(1000 / 60 * 2 ** 30) / 2 ** 30, SEED = 1, UP = 1, DOWN = 4, ACT = 16, START = 32, INTRO = 24, REPEAT_AFTER = 30, REPEAT_EVERY = 2;

class Element {
  constructor() { this.style = {}; this.on = {}; this.names = new Set(); const n = this.names; this.offsetWidth = 600;
    this.classList = { add: c => n.add(c), remove: c => n.delete(c), toggle: (c, v) => { v ? n.add(c) : n.delete(c); return !!v; } }; }
  appendChild() {}
  querySelector() { return new Element(); }
  addEventListener(e, f) { (this.on[e] ||= []).push(f); }
  removeEventListener(e, f) { this.on[e] = (this.on[e] || []).filter(g => g !== f); }
  fire(type, data = {}) { const e = { type, preventDefault() {}, target: this, currentTarget: this, ...data }; for (const f of [...this.on[type] || []]) typeof f === "function" ? f(e) : f.handleEvent(e); }
}

class Game {
  constructor(kept) {
    const self = this; this.tick = 0; this.rng = kept.rng; this.keptRng = kept.rng; this.stirred = false; this.queue = []; this.ids = 0; this.drawn = []; this.sounds = 0; this.decoded = []; this.held = 0; this.repeat = 0;
    const canvas = new Element(), at = [0, 0], stack = []; let alpha = 1;
    const ctx = { canvas, fill() {}, scale() {}, clearRect: () => this.drawn = [], save: () => stack.push([...at, alpha]), restore: () => [at[0], at[1], alpha] = stack.pop(), translate: (x, y) => { at[0] += x; at[1] += y; },
      set globalAlpha(v) { alpha = v; }, drawImage: (img, sx, sy, sw, sh, x, y, w, h) => { this.drawn.push([sx, sy, sw, sh, x + at[0], y + at[1], alpha]); if (this.drawn.length > 200) this.drawn.splice(0, 100); } };
    canvas.getContext = () => ctx; this.container = new Element(); this.document = new Element(); this.body = new Element(); this.window = new Element(); const sprite = { complete: true };
    Object.assign(this.document, { body: this.body, head: new Element(), hidden: false, visibilityState: "visible", querySelector: s => s === ".interstitial-wrapper" ? this.outer ||= new Element() : new Element(),
      createElement: t => t === "canvas" ? canvas : t === "div" ? this.container : new Element(), getElementById: id => id === "audio-resources" ? { content: { getElementById: i => ({ src: "," + i.padEnd(40) }) } } : sprite });
    // Decoding is not finished when the call returns, as in a browser; it is by the next frame.
    class AudioContext { get destination() { return 0; } decodeAudioData(b, f) { self.decoded.push(() => f(Buffer.from(b).toString("latin1"))); }
      createBufferSource() { return { connect() {}, start() { self.sounds |= { press: 1, hit: 2, reached: 4 }[/press|hit|reached/.exec(this.buffer)[0]]; } }; } }
    const math = Object.create(Math); math.random = () => this.random();
    Object.assign(this.window, { devicePixelRatio: 1, navigator: { platform: "", userAgent: "" }, innerWidth: 600, innerHeight: 150, getComputedStyle: () => ({ paddingLeft: "0px" }) });
    this.context = vm.createContext({ window: this.window, document: this.document, Math: math, AudioContext, performance: { now: () => (64 + this.tick) * DT }, setInterval, clearInterval, console, atob: s => s,
      requestAnimationFrame: f => { this.queue.push({ id: ++this.ids, f }); return this.ids; }, cancelAnimationFrame: id => { for (const q of [this.queue, this.now || []]) for (const c of q) if (c.id === id) c.f = null; } });
    code.runInContext(this.context); this.context.Runner = this.window.Runner; this.document.fire("DOMContentLoaded"); this.runner = this.window.Runner.instance_;
    if (kept.best) { this.runner.highestScore = kept.best; this.runner.distanceMeter.setHighScore(kept.best); }        // the cartridge's part: the page forgets
    this.note();
  }
  random() { let x = this.rng; x ^= x << 13; x ^= x >>> 17; x ^= x << 5; this.rng = x >>> 0; return (this.rng >>> 16) / 65536; }
  key(type, keyCode) { this.document.fire(type, { keyCode, target: this.body }); }
  step(held) {
    const r = this.runner; this.tick++; this.sounds = 0; this.decoded.splice(0).forEach(f => f()); const was = this.held; this.held = held;
    if (this.resting()) { this.repeat = 0; if (held & ~was & START) this.window.fire("focus"); }
    else {
      const waiting = r.tRex.status === "WAITING", jump = h => !!(h & (UP | ACT) || this.starts && h & START); if (held & ~was & START && waiting) this.starts = true;
      const before = this.jump || false, now = jump(held); this.jump = now; if (!(held & START)) this.starts = false; if (!waiting) this.starts = false;
      if (now && waiting && !this.stirred) { this.stirred = true; this.rng = (this.rng ^ Math.imul(this.tick, 0x9e3779b1)) >>> 0 || 1; }
      // Keys let go first, then keys pressed. The last one pressed repeats while it is held, as a PC's keyboard does.
      if (before && !now) { this.key("keyup", 32); if (this.last === 32) this.repeat = 0; }
      if (was & ~held & DOWN) { this.key("keyup", 40); if (this.last === 40) this.repeat = 0; }
      if (was & ~held & START) this.key("keyup", 13);
      if (now && !before) { this.last = 32; this.repeat = REPEAT_AFTER; this.key("keydown", 32); } else if (held & ~was & DOWN) { this.last = 40; this.repeat = REPEAT_AFTER; this.key("keydown", 40); }
      else if (this.repeat && !--this.repeat) { this.repeat = REPEAT_EVERY; this.key("keydown", this.last); }
      if (held & ~was & START && r.playing && r.activated && !r.playingIntro) { this.window.fire("blur"); this.repeat = 0; }
    }
    if (r.playingIntro) { this.introTicks = (this.introTicks || 0) + 1; if (this.introTicks > INTRO) this.container.fire("webkitAnimationEnd"); }
    this.now = this.queue; this.queue = []; for (const c of this.now) if (c.f) c.f(); this.now = null; this.note();
  }
  // Not r.paused: the original leaves that set after a restart.
  resting() { const r = this.runner; return r.activated && !r.playing && !r.crashed; }
  note() { const r = this.runner; if (r.crashed && !this.wasCrashed) this.keptRng = this.rng; this.wasCrashed = r.crashed; }
  state() {
    const r = this.runner, h = r.horizon, t = r.tRex, m = r.distanceMeter, n = h.nightMode, d = this.drawn, R = Math.round, pad = (a, k) => Array.from({ length: k }, (_, i) => a[i] ?? 0), KIND = { CACTUS_SMALL: 0, CACTUS_LARGE: 1, PTERODACTYL: 2 };
    const digits = d.filter(a => a[0] >= 655 && a[2] === 10 && a[3] === 13 && a[1] === 2), low = digits.filter(a => a[6] === 1), hi = digits.filter(a => a[6] < 1), read = a => +a.sort((p, q) => p[4] - q[4]).map(p => (p[0] - 655) / 10).filter(v => v < 10).join("");
    const body = d.filter(a => a[0] >= 848 && a[3] === 47).at(-1), run = R(r.distanceRan * 1000), o = h.obstacles, c = h.clouds, v = {
      tick: this.tick, rng: this.rng, dist: Math.floor(run / 1000), milli: run % 1000, best: r.highestScore, vel: R(t.jumpVelocity * 10000), shown: low.length ? read(low) : +m.digits.join(""), hi: hi.length ? read(hi) : 0, painted: +!!low.length,
      speed: R(r.currentSpeed * 1000) - 6000, x: t.xPos, y: t.yPos, line: h.horizonLine.xPos.map(R), bumpy: h.horizonLine.sourceXPos.map(v => +(v > 600)), moon: R(n.xPos * 4), phase: n.currentPhase, fade: R(n.opacity * 1000), star_x: n.stars.map(s => R(s.x * 10)), star_y: n.stars.map(s => s.y),
      night: +this.body.names.has("inverted"), pose: body[0] - 848, wide: body[2], jumping: +t.jumping, ducking: +t.ducking, crashed: +r.crashed, paused: +this.resting(), intro: +!!r.playingIntro, sound: this.sounds,
      many: o.length, ox: pad(o.map(a => a.xPos), 5), oy: pad(o.map(a => a.yPos), 5), ogap: pad(o.map(a => a.gap), 5), kind: pad(o.map(a => KIND[a.typeConfig.type] | a.size << 2 | a.currentFrame << 4 | (a.speedOffset > 0) << 5 | !!a.followingObstacleCreated << 6), 5),
      clouds: c.length, cx: pad(c.map(a => a.xPos), 6), cy: pad(c.map(a => a.yPos), 6), cgap: pad(c.map(a => a.cloudGap), 6) };
    return v;
  }
}
module.exports = { Game, SEED };

if (require.main === module) {
  let g, out = [];
  for (const l of fs.readFileSync(0, "utf8").split(/\r?\n/)) {
    if (!l) continue;
    if (l[0] === "S") { out.push(JSON.stringify({ drawn: g.drawn, night: g.body.names.has("inverted"), stars: g.runner.horizon.nightMode.stars.map(s => s.x) })); continue; }
    if (l[0] === "B") g = new Game({ rng: SEED, best: 0 }); else if (l[0] === "P") g = new Game({ rng: g.keptRng, best: g.runner.highestScore }); else g.step(+l.split(" ")[1]);
    out.push(Object.entries(g.state()).map(([k, v]) => `${k}=${v}`).join(" "));
  }
  process.stdout.write(out.join("\n") + "\n");
}
