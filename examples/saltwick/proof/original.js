// The original, its own client and its own server, unchanged and in one process. It answers the commands of rules/trace.c:
//     B  power on, an empty browser      P  power off and on: the browser keeps what it stored      K held pressed  one tick of 1/60 second
//     D  everything there is to know about this moment, for finding a difference. Started as `original.js deep`, it answers with one number
//        made of all of that, and otherwise with what the console's state has too
// Stood in for: the page, the canvas, the network (a message arrives as soon as the code that sent it is done), the clock and its timers,
// sound (it notes what is played), and Math.random. The world is the original's own, from its two map files. The pad is at the end: it turns buttons into the clicks a mouse would make. No rule of the game is written here.
const fs = require("fs"), path = require("path"), vm = require("vm");
const ROOT = path.join(__dirname, ".."), REF = path.join(ROOT, "ref"), read = f => fs.readFileSync(f, "utf8"), T0 = 1000000, SEED = 1;
const UP = 1, RIGHT = 2, DOWN = 4, LEFT = 8, ACT = 16, START = 32;
const scripts = {}, compile = f => scripts[f] ||= new vm.Script(read(f), { filename: f }), quiet = () => {}, log = { info: quiet, debug: quiet, error: quiet };
const wrapped = {}, compileModule = f => wrapped[f] ||= vm.compileFunction ? new vm.Script(`(function (exports, require, module) {${read(f)}\n})`, { filename: f }) : 0;
const WORLD = { client: read(path.join(REF, "client/maps/world_client.json")), server: read(path.join(REF, "server/maps/world_server.json")) }, PLAYER_ID = 5420;
const SOUNDS = ["loot", "hit", "hurt", "heal", "revive", "death", "firefox", "achievement", "kill", "noloot", "teleport", "chest", "npc", "npc-end"];
const NOTES = ["Welcome to BrowserQuest!", "Welcome back to BrowserQuest!", "You killed a rat", "You killed a skeleton", "You killed a goblin", "You killed an ogre", "You killed a spectre", "You killed a crab", "You killed a bat", "You killed an evil eye", "You killed a snake",
  "You killed a greater skeleton", "You killed the skeleton king", "You killed a death knight", "You pick up a steel sword", "You pick up an axe", "You pick up a morning star", "You pick up a magic sword", "You pick up a blazing sword", "You pick up the ultimate sword",
  "You equip a leather armor", "You equip a mail armor", "You equip a plate armor", "You equip a ruby armor", "You equip a golden armor", "You drink a health potion", "You can haz rat burger", "You eat a cake", "You feel the power of Firefox!", "You already have this weapon",
  "You already have this armor", "You are wielding a better weapon", "You are wearing a better armor"];
const ANIMS = ["atk_right", "atk_up", "atk_down", "walk_right", "walk_up", "walk_down", "idle_right", "idle_up", "idle_down", "death"], ARMORS = ["clotharmor", "leatherarmor", "mailarmor", "platearmor", "redarmor", "goldenarmor"], WEAPONS = ["sword1", "sword2", "axe", "morningstar", "bluesword", "redsword", "goldensword"],
  TUNES = { village: 1, beach: 2, forest: 3, cave: 4, desert: 5, lavaland: 6, boss: 7 };

class Original {
  constructor(stored, seed) {
    this.now = T0; this.tick = 0; this.timers = []; this.ids = 0; this.net = []; this.rng = seed; this.sounds = 0; this.note = 0; this.notes = 0; this.music = 0; this.over = false; this.stored = stored; this.won = 0;
    this.startServer(); this.startClient(); this.pump();
  }
  random() { let x = this.rng; x ^= x << 13; x ^= x >>> 17; x ^= x << 5; this.rng = x >>> 0; return (this.rng >>> 16) / 65536; }
  // Timers: the one that is due first, and of two the one that was set first.
  timer(f, ms, every) { const t = { id: ++this.ids, f, due: this.now + ms, every: every ? ms : 0, seq: this.ids }; this.timers.push(t); return t.id; }
  stop(id) { const i = this.timers.findIndex(t => t.id === id); if (i >= 0) this.timers.splice(i, 1); }
  until(end) {
    for (;;) {
      let t = null; for (const u of this.timers) if (u.due <= end && (!t || u.due < t.due || u.due === t.due && u.seq < t.seq)) t = u;
      if (!t) break;
      this.now = t.due; if (!t.every) this.stop(t.id);
      try { t.f(); } catch (e) { if (this.game.player) throw e; }                          // a browser notes the error and goes on. The dead player's clothes may still be blinking
      if (t.every) { t.due += t.every; t.seq = ++this.ids; }
      this.pump();
    }
    this.now = end;
  }
  pump() { while (this.net.length) this.net.shift()(); }
  clocks() { return { setTimeout: (f, ms) => this.timer(f, ms || 0), setInterval: (f, ms) => this.timer(f, ms, true), clearTimeout: id => this.stop(id), clearInterval: id => this.stop(id) }; }

  startServer() {
    const math = Object.create(Math), self = this, modules = {}; math.random = () => this.random();
    const box = vm.createContext({ log, Math: math, console, ...this.clocks() });
    const given = { log: function () { return log; }, path: { exists: (f, done) => self.net.push(() => done(true)) }, fs: { readFile: (f, done) => self.net.push(() => done(null, WORLD.server)) }, sanitizer: { escape: s => s, sanitize: s => s } };
    const load = f => { if (modules[f]) return modules[f].exports; const m = modules[f] = { exports: {} }; compileModule(f).runInContext(box)(m.exports, name => name in given ? given[name] : name === "underscore" ? this.lodash(box) : load(path.join(path.dirname(f), name + ".js")), m); return m.exports; };
    const World = load(path.join(REF, "server/js/worldserver.js")), Player = load(path.join(REF, "server/js/player.js"));
    const c = this.connection = { id: PLAYER_ID, listen(f) { this.heard = f; }, onClose() {}, close(why) { throw Error("the server hung up: " + why); }, sendUTF8: s => self.net.push(() => self.socket.onmessage({ data: s })), send(m) { const s = JSON.stringify(m); self.net.push(() => self.socket.onmessage({ data: s })); } };
    this.world = new World("world", 1, { getConnection: () => c }); this.world.run("");
    this.join = () => { this.world.connect_callback(this.hero = new Player(c, this.world)); this.hero.resetTimeout = quiet; };           // resetTimeout hangs up after 15 minutes without a key
  }
  lodash(box) { return box.under ||= (() => { const f = path.join(REF, "client/js/lib/underscore.min.js"); box.window = box; compile(f).runInContext(box); return box._; })(); }

  startClient() {
    const self = this, math = Object.create(Math), modules = {}; math.random = () => 0;                         // on the client only which of two sounds is heard
    class Clock { getTime() { return self.now; } }
    class Picture { set onload(f) { self.net.push(f); } get width() { return 320; } get height() { return 1568; } }
    class Socket { constructor() { this.readyState = 1; self.socket = this; self.net.push(() => self.join()); } send(s) { self.net.push(() => self.connection.heard(JSON.parse(s))); } }
    const nothing = new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => 0 : nothing, apply: () => nothing, construct: () => nothing }), $ = Object.assign(() => nothing, { get: (f, done) => done(JSON.parse(WORLD.client)) });
    const box = vm.createContext({ log, Math: math, console, Date: Clock, Image: Picture, WebSocket: Socket, $, Modernizr: { localstorage: true }, localStorage: this.stored, ...this.clocks() }); box.window = box; box.requestAnimFrame = quiet; this.lodash(box);
    const lib = f => compile(path.join(REF, "client/js", f)).runInContext(box); lib("lib/class.js"); lib("../../shared/js/gametypes.js"); vm.runInContext("isInt = function(n) { return (n % 1) === 0; };", box);
    class Audio { constructor() { this.areas = []; } addArea(x, y, w, h, name) { const a = new modules.area.v(x, y, w, h); a.name = name; this.areas.push(a); } playSound(s) { self.sounds |= 1 << SOUNDS.indexOf(s.replace(/^(hit|kill)\d$/, "$1")); }
      getSurroundingMusic(e) { return this.areas.find(a => a.contains(e)) || null; } updateMusic() { const a = this.getSurroundingMusic(self.game.player); self.music = a ? TUNES[a.name] : 0; } fadeOutCurrentMusic() { self.music = 0; } }
    const given = { jquery: $, config: { dev: { dispatcher: false } }, audio: Audio, renderer: function () {}, "lib/bison": {} }; given.renderer = function () {};
    const load = name => {
      if (name in given) return given[name]; if (modules[name]) return modules[name].v;
      if (name.startsWith("text!")) return read(path.join(REF, "client/js", name.slice(5)));
      if (name.startsWith("../")) return box.Types;
      const m = modules[name] = {}; box.define = (needs, f) => { if (!f) { f = needs; needs = []; } m.v = f(...needs.map(load)); }; lib(name + ".js"); return m.v;
    };
    load("area"); const Game = load("game"), Camera = load("camera"), Storage = load("storage"), Sprite = load("sprite"); Sprite.prototype.createHurtSprite = function () { this.whiteSprite = { hurt: true }; };
    const g = this.game = new Game({ initAchievementList: quiet, initUnlockedAchievements: quiet }), r = { FPS: 50, scale: 2, tilesize: 16, mobile: false, tablet: false, upscaledRendering: false, setTileset: quiet, renderStaticCanvases: quiet, renderFrame: quiet, getPlayerImage: () => "", getEntityBoundingRect: quiet, getTileBoundingRect: quiet };
    r.camera = new Camera(r); g.renderer = r; g.setBubbleManager(new (load("bubble"))(nothing)); g.setStorage(new Storage());
    r.mobile = true; g.map = new (load("map"))(false, g); r.mobile = false; g.map.ready(quiet); g.setServerOptions("", 0, "hero");
    // Repairs, each of them made in rules.c too. (Everything else is the original's own.)
    // 1. It goes on counting somebody who is gone among those who attack, or as the one attacked: an invisible enemy, or invisible walls.
    // 2. Something picked up within 75 ms of a blow makes the white picture of that blow the player's clothes, and the game breaks.
    // 3. Clothes and weapon are written down when they stop blinking. In the middle of another change, or of dying, that writes down nothing.
    // 4. A slide of the screen that has no direction never ends.
    // 5. It leaves things in its list of what lies where after they are gone from the screen (removeEntity, restart). A click there picks up something nobody sees. Repaired here and in rules.c.
    // 6. When you have fallen and two monsters still make room for each other, it looks up whom you attack. There is no you, and the page stands still for good.
    // 7. The fire potion's clock goes on after a death. If you are up again when it ends, the new you wears the fire's clothes for good, without the fire.
    const remove = g.removeEntity; g.removeEntity = function (e) { const p = this.player; if (p && p !== e) { if (p.target === e) p.disengage(); if (e.id in p.attackers) e.disengage(); }
      if (e.itemKind && e.lootMessage && this.itemGrid[e.gridY][e.gridX][e.id]) this.removeFromItemGrid(e, e.gridX, e.gridY); return remove.call(this, e); };
    const again = g.restart; g.restart = function () { this.initItemGrid(); return again.call(this); };
    const room = g.tryMovingToADifferentTile; g.tryMovingToADifferentTile = function (e) { if (this.player) return room.call(this, e); this.player = { target: null }; try { return room.call(this, e); } finally { this.player = null; } };
    const Hero = load("player").prototype; Hero.getSprite = function () { return this.normalSprite; }; Hero.getArmorSprite = function () { return this.invincible ? this.currentArmorSprite : this.normalSprite; };
    const burnt = Hero.stopInvincibility; Hero.stopInvincibility = function () { if (this === g.player) return burnt.call(this); };
    const change = Hero.switchWeapon; Hero.switchWeapon = function (name) { if (name !== this.weaponName) this.wanted = name; return change.call(this, name); };
    const keep = g.storage.savePlayer; g.storage.savePlayer = function (image, armor, weapon) { return keep.call(this, image, ARMORS.includes(armor) ? armor : g.player.spriteName, weapon || g.player.wanted); };
    const slide = g.startZoningFrom; g.startZoningFrom = function (x, y) { if (this.getZoningOrientation(x, y)) return slide.call(this, x, y); this.zoningQueue.shift(); if (this.zoningQueue.length) this.startZoningFrom(this.zoningQueue[0].x, this.zoningQueue[0].y); };
    g.onGameStart(quiet); g.onPlayerDeath(() => this.over = true); g.onPlayerHealthChange(quiet); g.onPlayerInvincible(quiet); g.onNotification(m => { this.note = NOTES.indexOf(m) + 1; this.notes++; if (!this.note) throw Error("what is this: " + m); }); g.onAchievementUnlock(id => this.won = id);
    this.at = { x: 0, y: 0 }; g.getMouseGridPosition = () => ({ ...this.at }); this.kinds = { Mob: load("mob"), Npc: load("npc"), Item: load("item"), Chest: load("chest") }; g.run(quiet);
  }

  step(held, pressed) {
    this.tick++; this.sounds = 0; this.until(T0 + Math.floor(this.tick * 50 / 3)); this.pad(held, pressed); this.pump(); if (this.game.started && !this.game.hasNeverStarted) this.game.tick(); this.pump();
  }
  // ---- the pad
  click(x, y) { const g = this.game; this.at = { x, y }; g.previousClickPosition = {}; g.movecursor(); g.click(); }
  pad(held, pressed) {
    const g = this.game, p = g.player, { Mob, Npc, Chest } = this.kinds, step = { [UP]: [0, -1, 1], [RIGHT]: [1, 0, 4], [DOWN]: [0, 1, 2], [LEFT]: [-1, 0, 3] };
    const low = v => v & -v & 15, fresh = low(pressed); this.dir = fresh || (held & (this.dir || 0)) || low(held);              // the direction pressed last wins
    if (this.over) { if (pressed & (ACT | START)) { this.over = false; this.sounds |= 1 << SOUNDS.indexOf("revive"); g.restart(); } return; }
    if (!p || !g.started || p.isDead || !(p.id in g.entities)) return;
    if (pressed & ACT) {
      const alive = e => (e instanceof Mob && !e.isDead) || e instanceof Npc || (e instanceof Chest && e.currentAnimation.name !== "death"), o = p.orientation, ahead = [p.gridX + (o === 4) - (o === 3), p.gridY + (o === 2) - (o === 1)];
      const far = e => Math.abs(e.gridX - p.gridX) + Math.abs(e.gridY - p.gridY), all = Object.values(g.entities).filter(e => alive(e) && far(e) <= 8 && g.camera.isVisible(e));
      let it = all.find(e => e.gridX === ahead[0] && e.gridY === ahead[1]);
      if (!it) for (const e of all.filter(e => far(e)).sort((a, b) => far(a) - far(b) || a.id - b.id).slice(0, 3)) { const way = g.findPath(p, e.gridX, e.gridY, [p, e]); if (way.length > 1 && way.length <= 12) { it = e; break; } }
      if (it) { if (!(p.isAttacking() && p.target === it)) this.click(it.gridX, it.gridY); } else if (!p.isMoving() && !p.isAttacking()) p.hit();
    } else if (this.dir) {
      const [dx, dy, o] = step[this.dir], walking = p.isMoving(), x = walking ? p.nextGridX : p.gridX, y = walking ? p.nextGridY : p.gridY, tx = x + dx, ty = y + dy, stopHere = walking && (g.isItemAt(x, y) || g.map.isDoor(x, y));
      const free = !g.map.isOutOfBounds(tx, ty) && !g.map.isColliding(tx, ty) && !g.pathingGrid[ty][tx], n = p.newDestination;
      if (free) { if (!stopHere && !(n && n.x === tx && n.y === ty)) this.click(tx, ty); } else if (!walking && !p.isAttacking() && p.orientation !== o) p.turnTo(o);
    }
  }

  // ---- what to compare
  state() {
    const g = this.game, p = g.player && g.player.id in g.entities ? g.player : null, a = this.stored.data ? JSON.parse(this.stored.data).achievements : { unlocked: [] }, v = [], ref = t => t ? t.id : 0; let bits = 0; for (const i of a.unlocked) bits |= 1 << i;
    const look = e => [ANIMS.indexOf(e.currentAnimation.name), e.currentAnimation.currentFrame.index, +e.flipSpriteX, e.orientation];
    v.push(this.rng, bits, this.note, this.notes, this.music, +this.over, this.sounds, g.camera.x, g.camera.y, +!!g.currentZoning, a.ratCount || 0, a.skeletonCount || 0, a.totalKills || 0, a.totalDmg || 0, a.totalRevives || 0);
    if (p) v.push(p.x, p.y, p.gridX, p.gridY, ...look(p), p.hitPoints, p.maxHitPoints, +p.isMoving(), +p.attackingMode, +p.followingMode, ref(p.target), +!!p.invincible, +p.isDead, +p.isVisible(), +!!(p.sprite && p.sprite.hurt), 1 + WEAPONS.indexOf(p.weaponName), p.isDead ? 0 : 1 + ARMORS.indexOf((p.currentArmorSprite || p.normalSprite).id));
    const { Item, Chest, Npc } = this.kinds, items = [], bubble = g.bubbleManager.bubbles;
    for (const e of Object.values(g.entities)) {
      if (e === g.player) continue;
      if (e instanceof Item || e instanceof Chest) { items.push(e.id, e.kind, e.gridX, e.gridY, +e.isVisible(), e.currentAnimation.currentFrame.index); continue; }
      v.push(e.id, e.x, e.y, e.gridX, e.gridY, ...look(e)); if (e instanceof Npc) v.push(e.talkIndex, +(e.id in bubble)); else v.push(+e.isMoving(), +e.attackingMode, ref(e.target), +!!e.isDead);
    }
    v.push(0, ...items, 0); for (const i of Object.values(g.infoManager.infos)) v.push(+i.value, i.x, i.y);
    v.push(0); for (const m of Object.values(this.world.mobs)) v.push(m.id, m.x, m.y, m.hitPoints);
    const h = this.world.entities[PLAYER_ID]; if (h) v.push(h.x, h.y, h.hitPoints);
    return v;
  }
  // The same for one glance: what the console's own state (game_t in rules.h) has too. What is not there now is left out.
  named() {
    const [rng, won, note, notes, music, over, sound, cam_x, cam_y, sliding, rats, skulls, kills, damage, revives, x, y, , , picture, frame, flip, turn, hp, hp_most, , , , , power, dead, shown, hurting, weapon, armor] = this.state(), there = +!!(this.game.player && this.game.player.id in this.game.entities), r = { playing: 1, rng, won: won >>> 0, note, notes, music, over, sound, cam_x, cam_y, sliding, rats, skulls, kills, damage, revives, there };
    return there ? { ...r, x, y, picture, frame, flip, turn, hp, hp_most, power, dead, shown, hurting, weapon, ...(dead ? {} : { armor }) } : r;
  }
}
const mix = v => { let h = 0x811c9dc5; for (const n of v) h = Math.imul(h ^ (n >>> 0), 0x01000193) >>> 0; return h; };
module.exports = { Original, mix };

if (require.main === module) {
  let g = null, out = [], stored = {}, tick = 0, seen = 0;
  for (const l of read(0).split(/\r?\n/)) {
    if (!l) continue;
    if (l[0] === "D") { out.push("D " + (g ? g.state().join(" ") : "")); continue; }
    if (l[0] === "B") { stored = {}; g = null; tick = 0; } else if (l[0] === "P") { g = null; tick = 0; } else {
      const [, held, pressed] = l.split(" ").map(Number); tick++;
      if (g) g.step(held, pressed); else if (pressed & (ACT | START)) g = new Original(stored, (SEED ^ Math.imul(tick, 0x9e3779b1)) >>> 0 || 1);
    }
    out.push(process.argv[2] === "deep" ? `tick=${tick} deep=${g ? mix(g.state()) : 0}` : Object.entries({ tick, ...(g ? g.named() : { playing: 0 }) }).map(e => e.join("=")).join(" "));
  }
  process.stdout.write(out.join("\n") + "\n");
}
