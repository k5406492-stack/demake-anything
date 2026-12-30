#!/usr/bin/env python3
"""Turns the original's map and figures into what the Mega Drive can draw, in gen/md/.   python bake/art.py      (after fetch_original.py and bake/world.py)

The map keeps its size: a cell is 16 x 16 pixels here too. What changes is the colours (512 in all, 15 in a palette: two palettes for the ground, two for the
figures) and see-through edges, which become every other pixel. Colour sets are chosen by the script: it puts every tile, or every figure, with the palette that
suits it best, picks the colours again, and so on until nothing moves."""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "bake")]
import gfx, letters, texts, world

IMG = ROOT / "ref/client/img/1"; OUT = ROOT / "gen/md"; W = world.W; client = world.client
EYE = np.array([[.3, .59, .11], [.7 * .9, -.59 * .9, -.11 * .9], [-.3 * .6, -.59 * .6, .89 * .6]]).T * 2.5                      # light, then how red and how blue: a wrong hue shows more than a wrong shade


def key(c): return c[..., 0] * 64 + c[..., 1] * 8 + c[..., 2]
def unkey(k): k = np.asarray(k); return np.stack([k // 64, k // 8 % 8, k % 8], -1)
ALL = unkey(np.arange(512)) @ EYE; APART = ((ALL[:, None] - ALL[None]) ** 2).sum(-1)              # between any two of the 512
def nine(rgb):                                            # the nearest of the 512
    c = np.asarray(rgb, float) / 255 * 7; u, back = np.unique(c.reshape(-1, 3), axis=0, return_inverse=True)
    return unkey(((u @ EYE)[:, None] - ALL[None]).__pow__(2).sum(-1).argmin(1))[back.reshape(-1)].reshape(c.shape)
def word(k): r, g, b = unkey(k); return int(b << 9 | g << 5 | r << 1)


def palettes(hist, n, keep=(), tries=6, size=15):
    """hist: things x 512, how often each has each colour. Returns n lists of colours and which one each thing uses."""
    used = np.flatnonzero(hist.sum(0)); H = hist[:, used].astype(float); D = APART[np.ix_(used, used)]; best = None; keep = [int(np.flatnonzero(used == k)[0]) for k in keep if k in used]
    mean = H @ ALL[used] / np.maximum(H.sum(1, keepdims=True), 1)
    for t in range(tries):
        rng = np.random.default_rng(t); at = mean[rng.choice(len(H), n, replace=False)]; mine = ((mean[:, None] - at[None]) ** 2).sum(-1).argmin(1); old = None
        for _ in range(30):
            pals = []
            for p in range(n):
                w = H[mine == p].sum(0); have = [int(i) for i in np.flatnonzero(w)]; have += [k for k in keep if k not in have]
                while len(have) > size:                                          # take away the colour that is missed least
                    d = D[np.ix_(have, have)].copy(); np.fill_diagonal(d, 1e9); loss = w[have] * d.min(1)
                    for i, h in enumerate(have):
                        if h in keep: loss[i] = 1e12
                    have.pop(int(loss.argmin()))
                pals.append(have)
            cost = np.stack([H @ (D[:, p].min(1) if p else np.full(len(used), 1e3)) for p in pals], 1); mine = cost.argmin(1); total = cost.min(1).sum()
            if old is not None and total >= old - 1e-6: break
            old = total
        if best is None or total < best[0]: best = (total, pals, mine)
    return [[int(used[i]) for i in p] for p in best[1]], best[2], best[0] / H.sum()


DEAR = np.ones(512); DEAR[key(nine(np.array([(172, 105, 122), (122, 70, 82)])))] = 8      # the red roofs: too few to win against the grass and the sand by their numbers

CALM = np.arange(512); CALM[int(key(nine((219, 182, 182))))], CALM[int(key(nine((255, 219, 182))))] = key(nine((219, 182, 146))), key(nine((219, 219, 182)))      # the village's sand lies between two of the 512, and its soft spots came out pink and orange


def pack(px):                                             # 8 x 8 colour numbers -> 8 longs
    return [int("".join(f"{v:x}" for v in row), 16) for row in px]


# ================ the ground ================
sheet = np.array(Image.open(IMG / "tilesheet.png").convert("RGBA")).astype(float); high = set(client["high"]); moving = {int(k): v for k, v in client["animated"].items()}
PLACES = [(0, 192, 88, 122)] + [(x, y, world.ROOM_W, world.ROOM_H) for x, y in world.ROOMS]          # x, y, width, height
BRIDGES = [5, 6, 42, 43, 44, 45, 46, 71, 72]                # shut with stacks of wood: they lead to the forest
PIPE = {83: range(197, 202), 84: range(197, 203), 85: range(197, 203), 82: range(197, 203), 86: range(197, 203)}
WOOD_TOP, WOOD = 5, 25


def layers(x, y):
    i = y * W + x; d = client["data"][i] if i < len(client["data"]) else 0; d = [t for t in (d if isinstance(d, list) else [d]) if t]
    if x in PIPE and y in PIPE[x]: d = [t for t in d if not 830 <= t < 905 and not (930 <= t < 940 and x < 86)]           # another game's green pipe
    if x in BRIDGES and y in (193, 194): d = [t for t in d if t not in (WOOD, WOOD_TOP)] + [WOOD_TOP if y == 193 else WOOD]
    return tuple(t for t in d if t not in high), tuple(t for t in d if t in high)


def cut(t, f=0):
    if t in moving: t += f % moving[t]["l"]
    t -= 1; x, y = t % 20 * 16, t // 20 * 16; return sheet[y:y + 16, x:x + 16]


def cell(ids, see_through):
    """The pictures of a cell, one after another, and how long each stays. Colour -1: nothing there."""
    m = [t for t in ids if t in moving]; n = int(np.lcm.reduce([moving[t]["l"] for t in m])) if m else 1; out = []
    for f in range(n):
        img = np.zeros((16, 16, 3)); full = np.zeros((16, 16))
        for t in ids: p = cut(t, f); a = p[..., 3:] / 255; img = img * (1 - a) + p[..., :3] * a; full = np.maximum(full, p[..., 3])
        k = CALM[key(nine(img))]; out.append(np.where(full > 127, k, -1) if see_through else k)
    return out, max([moving[t].get("d") or 100 for t in m], default=0)


LOADED = 28, 16                                            # so many cells of the map are in the layers at most (md/ground.h)
def homes(low, top, maps):
    """A place in video memory for every tile, for good: two tiles share one when the game never has both loaded. So the console needs no bookkeeping."""
    W, H = LOADED; seen = {}; at = base = 0               # tile -> the windows it can be seen in, as bits
    for X, Y, w, h in PLACES:
        nx, ny = max(1, w - W + 1), max(1, h - H + 1)
        for y in range(h):
            for x in range(w):
                a, b = max(0, x - W + 1), min(nx, x + 1); bits = sum(((1 << b - a) - 1) << base + v * nx + a for v in range(max(0, y - H + 1), min(ny, y + 1)))
                for e in (*low[maps[0][at]], *top[maps[1][at]]):
                    if e & 8191: seen[e & 8191] = seen.get(e & 8191, 0) | bits
                at += 1
        base += nx * ny
    rng = np.random.default_rng(1); order = sorted(seen, key=lambda e: -seen[e].bit_count()); best = None
    for turn in range(150):                                # whole groups again in another order: it never gets worse and often better
        full, who = [], []
        for e in order:
            for i, f in enumerate(full):
                if not f & seen[e]: full[i] |= seen[e]; who[i].append(e); break
            else: full.append(seen[e]); who.append([e])
        if best is None or len(who) < len(best): best = who
        go = rng.random(); n = list(range(len(who))); n = sorted(n, key=lambda i: full[i].bit_count() + rng.random() * 50) if go < .4 else n[::-1] if go < .7 else rng.permutation(n).tolist(); order = [e for i in n for e in who[i]]
    for g in best:
        for i, e in enumerate(g): assert not any(seen[e] & seen[o] for o in g[:i])
    return {e: i for i, g in enumerate(best) for e in g}, len(best)


def ground():
    sets = [[], []]; cells = {}                            # out of doors, and in the rooms: each has its own two palettes
    for n, (X, Y, w, h) in enumerate(PLACES):
        for y in range(Y, Y + h):
            for x in range(X, X + w):
                for level, ids in enumerate(layers(x, y)): cells.setdefault((min(n, 1), level, ids), []).append((x, y))
    quarters, count = {}, Counter()                        # (set, frames of 8 x 8, delay) -> how often
    parts = {}
    for (s, level, ids), where in cells.items():
        pics, delay = cell(ids, level); four = []
        for q in range(4):
            y, x = q // 2 * 8, q % 2 * 8; f = [p[y:y + 8, x:x + 8].tobytes() for p in pics]
            if len(set(f)) == 1: f = f[:1]
            k = (s, tuple(f), delay if len(f) > 1 else 0); four.append(k); count[k] += len(where)
        parts[s, level, ids] = four
    empty = np.full((8, 8), -1).tobytes(); colours, look = [], {}
    for s in (0, 1):
        ks = [k for k in count if k[0] == s and k[1] != (empty,)]; hist = np.zeros((len(ks), 512))
        for i, k in enumerate(ks):
            for f in k[1]: v = np.frombuffer(f, int); v = v[v >= 0]; np.add.at(hist[i], v, count[k] ** .3 / len(k[1]) * DEAR[v])
        pal, mine, err = palettes(hist, 2, tries=24); colours += pal; look.update({k: s * 2 + int(m) for k, m in zip(ks, mine)}); print(f"ground {s}: {len(ks)} tiles, {int((hist.sum(0) > 0).sum())} colours, error {err:.2f}")
    art, art_at = [[0] * 8], {}; seqs, seq_at, entry = [], {}, {}

    def tile(f, p):
        v = np.frombuffer(f, int).reshape(8, 8); near = APART[:, colours[p]].argmin(1) + 1; px = np.where(v < 0, 0, near[np.maximum(v, 0)]); k = px.tobytes()
        if k not in art_at: art_at[k] = len(art); art.append(pack(px))
        return art_at[k]
    still = {k: (tile(k[1][0], look[k]), look[k]) for k in look if len(k[1]) == 1}; live = {k: (tuple(tile(f, look[k]) for f in k[1]), k[2], look[k]) for k in look if len(k[1]) > 1}
    for k, (f, d, p) in live.items():
        if (f, d) not in seq_at: seq_at[f, d] = len(seqs); seqs.append((f, d))
    first_live = len(art)
    for k in count: entry[k] = 0 if k[1] == (empty,) else still[k][0] | (still[k][1] & 1) << 13 if k in still else first_live + seq_at[live[k][:2]] | (live[k][2] & 1) << 13
    assert first_live + len(seqs) < 8192
    low, low_at, top, top_at = [], {}, [(0, 0, 0, 0)], {(0, 0, 0, 0): 0}; maps = ([], [])
    for n, (X, Y, w, h) in enumerate(PLACES):
        for y in range(Y, Y + h):
            for x in range(X, X + w):
                a, b = (tuple(entry[k] for k in parts[min(n, 1), l, ids]) for l, ids in enumerate(layers(x, y)))
                if a not in low_at: low_at[a] = len(low); low.append(a)
                if b not in top_at: top_at[b] = len(top); top.append(b)
                maps[0].append(low_at[a]); maps[1].append(top_at[b])
    home, most = homes(low, top, maps)
    print(f"{len(art)} tiles, {len(seqs)} that move, {len(low)} + {len(top)} different cells, {most} places in video memory are enough"); assert len(top) < 256
    return dict(art=art, seqs=seqs, first_live=first_live, low=low, top=top, map=maps, colours=colours, home=home, most=most)


# ================ figures ================
SHEETS = "clotharmor leatherarmor mailarmor fire sword1 sword2 axe rat crab goblin death guard king octocat villagegirl villager priest scientist agent sorcerer beachnpc coder chest item-sword1 item-clotharmor item-sword2 item-axe item-leatherarmor item-mailarmor item-flask item-burger item-firepotion item-cake sparks shadow16".split()
PICTURES = ["atk_right", "atk_up", "atk_down", "walk_right", "walk_up", "walk_down", "idle_right", "idle_up", "idle_down", "death"]
OTHER = dict(octocat="desertnpc", fire="clotharmor")             # drawn with another figure of the original
CHECKS = np.indices((64, 64)).sum(0) % 2 == 0


def solid(a, low=45, full=150):
    """See-through pixels: there, not there, or every other one."""
    h, w = a.shape[:2]; return (a[..., 3] >= full) | (a[..., 3] >= low) & CHECKS[:h, :w]


def on_fire(px, f):
    """The figure in flames: its light and dark in the colours of fire, and tongues above it."""
    ramp = np.array([(73, 0, 0), (182, 36, 0), (255, 109, 0), (255, 182, 0), (255, 219, 73), (255, 255, 182)]); on = px[..., 3] > 127; light = px[..., :3] @ [.3, .59, .11]; out = px.copy(); out[on, :3] = ramp[np.clip(light[on] / 256 * 6, 0, 5).astype(int)]
    rng = np.random.default_rng(f)
    for x in np.flatnonzero(on.any(0)):
        y = int(on[:, x].argmax()); n = int(rng.integers(0, 4))
        for i in range(1, n + 1):
            if y - i >= 0: out[y - i, x] = (*ramp[[4, 3, 2][min(i - 1, 2)]], 255)
    return out


def figures(extra):
    """All figures cut to their boxes. extra: more pictures (writing, the bar) that share their palettes: {name: colours}"""
    boxes, first = [], {}
    for name in SHEETS:
        real = OTHER.get(name, name); j = json.loads((ROOT / f"ref/client/sprites/{real}.json").read_text()) if real != "shadow16" else dict(width=16, height=16, offset_x=0, offset_y=0, animations=dict(idle=dict(length=1, row=0)))
        a = np.array(Image.open(IMG / f"{real}.png").convert("RGBA")).astype(float); w, h = j["width"], j["height"]
        for title, an in j["animations"].items():
            p = PICTURES.index({"idle": "idle_right"}.get(title, title)); first[name, p] = (len(boxes), an["length"])
            for f in range(an["length"]):
                px = a[an["row"] * h:(an["row"] + 1) * h, f * w:(f + 1) * w].copy()
                if name == "guard": s = (px[:, w // 2:, :3].min(-1) > 105) & (px[:, w // 2:, 3] > 0); s[:h // 3] = False; px[:, w // 2:][s] = (227, 79, 38, 255)              # a plain shield
                if name == "fire": px = on_fire(px, f + an["row"] * 9)
                if name == "shadow16": on = (px[..., 3] > 20) & CHECKS[:h, :w]
                else: on = solid(px)
                boxes.append((name, np.where(on, key(nine(px[..., :3])), -1), j.get("offset_x", -16), j.get("offset_y", -16)))
    names = [n for n in SHEETS] + list(extra); hist = np.zeros((len(names), 512)); heavy = dict(clotharmor=4, leatherarmor=3, mailarmor=3, fire=2)
    for name, px, *_ in boxes: v = px[px >= 0]; np.add.at(hist[names.index(name)], v, heavy.get(name, 1) * 100 / sum(b[0] == name for b in boxes))
    for name, cs in extra.items():
        for c in cs: hist[names.index(name), key(nine(c))] += 3000
    pal, mine, err = palettes(hist, 2, tries=40); print(f"figures: {len(boxes)} pictures, error {err:.2f}; second palette: {', '.join(n for n, m in zip(names, mine) if m)}")
    art, art_at, pics, pic_at, number = [], {}, [], {}, []
    for name, px, ox, oy in boxes:
        m = int(mine[names.index(name)]); on = px >= 0
        if not on.any(): d = (0, 0, 0, 1, 1, m)
        else:
            ys, xs = np.flatnonzero(on.any(1)), np.flatnonzero(on.any(0)); y, x = int(ys[0]), int(xs[0]); h, w = (int(ys[-1]) - y) // 8 + 1, (int(xs[-1]) - x) // 8 + 1; assert w <= 3 and h <= 3, (name, w, h)
            c = np.zeros((h * 8, w * 8), int); near = APART[:, pal[m]].argmin(1) + 1; q = px[y:y + h * 8, x:x + w * 8]; c[:q.shape[0], :q.shape[1]] = np.where(q >= 0, near[np.maximum(q, 0)], 0); k = c.tobytes() + bytes([w, h])
            if k not in art_at: art_at[k] = len(art); art += [pack(c[b:b + 8, a:a + 8]) for a in range(0, w * 8, 8) for b in range(0, h * 8, 8)]
            d = (art_at[k], x + ox, y + oy, w, h, m)
        if d not in pic_at: pic_at[d] = len(pics); pics.append(d)
        number.append(pic_at[d])
    return dict(art=art, pics=pics, first=first, number=number, colours=pal, palette={n: int(m) for n, m in zip(names, mine)})


# ================ writing, and the bar at the bottom ================
INK, WHITE, PAPER, WOODEN, EDGE, RED, PINK, GREEN, GOLD = (0, 0, 0), (255, 255, 255), (255, 255, 219), (73, 36, 0), (146, 73, 36), (219, 0, 0), (255, 109, 73), (36, 182, 73), (255, 219, 73)


def cells_of(px, by_column=False):
    h, w = px.shape; return [pack(px[y:y + 8, x:x + 8]) for x, y in (((x, y) for x in range(0, w, 8) for y in range(0, h, 8)) if by_column else ((x, y) for y in range(0, h, 8) for x in range(0, w, 8)))]


def as_sprites(px):
    """Tiles in the order of sprites of up to 4 x 4 tiles, the upper row of sprites first."""
    h, w = px.shape; return [t for y in range(0, h, 32) for x in range(0, w, 32) for t in cells_of(px[y:min(h, y + 32), x:min(w, x + 32)], True)]


def bubble(lines, c):
    """Words in a white box with a tail."""
    ink, paper = c(INK), c(WHITE); rows = [letters.write(l) for l in lines]; w = max(r.shape[1] for r in rows) + 12; w += w & 1; h = 9 * len(rows) + 7; W_, H_ = (w + 31) // 32 * 4, (h + 5 + 7) // 8; px = np.zeros((H_ * 8, W_ * 8), int); x0 = (W_ * 8 - w) // 2; y0 = H_ * 8 - h - 5
    px[y0:y0 + h, x0 + 1:x0 + w - 1] = ink; px[y0 + 1:y0 + h - 1, x0:x0 + w] = ink; px[y0 + 1:y0 + h - 1, x0 + 1:x0 + w - 1] = paper
    for i, r in enumerate(rows): y = y0 + 4 + i * 9; x = W_ * 4 - r.shape[1] // 2; px[y:y + 8, x:x + r.shape[1]][r > 0] = ink
    for i in range(5): px[y0 + h - 1 + i, W_ * 4 - 5 + i:W_ * 4 + 5 - i] = ink; px[y0 + h - 1 + i, W_ * 4 - 4 + i:W_ * 4 + 4 - i] = paper
    return px


def outlined(m, ink, edge, room=1):
    m = np.pad(m, room); e = np.zeros_like(m)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): e |= np.roll(m, (a, b), (0, 1))
    return np.where(m > 0, ink, np.where(e > 0, edge, 0))


def shaded(m, ink, edge):
    e = np.zeros((8, m.shape[1] + 1), int)
    for a, b in ((0, 1), (1, 0), (1, 1)): e[a:a + 7, b:b + m.shape[1]] |= m
    e = np.where(e > 0, edge, 0); e[:7, :-1][m > 0] = ink; return e


def fit(px, w=None, h=None, middle=False):
    """Room all round, to whole tiles."""
    H_, W_ = h or -(-px.shape[0] // 8) * 8, w or -(-px.shape[1] // 8) * 8; out = np.zeros((H_, W_), int); x = (W_ - px.shape[1]) // 2 if middle else 0; out[:px.shape[0], x:x + px.shape[1]] = px; return out


def title(c):
    parts = []
    for ch in "SALTWICK": m = np.kron(gfx.GLYPHS[ch], np.ones((4, 4), int)); parts.append(np.pad(m, ((0, 0), (0, 4))))
    m = np.concatenate(parts, 1)[:, :-4]; ink = np.where(np.arange(28)[:, None] < 8, c((255, 255, 182)), np.where(np.arange(28)[:, None] < 16, c(GOLD), np.where(np.arange(28)[:, None] < 22, c((255, 182, 0)), c((255, 109, 0))))); body = np.where(m > 0, ink, 0)
    p = np.pad(body, ((2, 2), (2, 2))); e = np.zeros_like(p)
    for a in (-1, 0, 1, 2):
        for b in (-1, 0, 1): e |= np.roll(p > 0, (a, b), (0, 1))
    return fit(np.where(p > 0, p, np.where(e, c((73, 0, 0)), 0)), 192, 32, True)


def main():
    g = ground(); art = figures(dict(writing=[INK, WHITE], bar=[INK, WHITE, WOODEN, EDGE, RED, PINK, GOLD], signs=[INK, WHITE, RED, GREEN], name=[(255, 255, 182), GOLD, (255, 182, 0), (255, 109, 0), (73, 0, 0)]))
    col = lambda what: lambda rgb: int(APART[int(key(nine(rgb))), art["colours"][art["palette"][what]]].argmin()) + 1
    c = col("bar"); wood, edge = c(WOODEN), c(EDGE); longs = {}; tables = {}; says = []; at = 0; said = []
    for kind, lines in texts.SAYS.items():
        for l in lines: px = bubble(letters.wrap(l, 148), col("writing")); t = as_sprites(px); says.append((len(said), px.shape[1] // 8, px.shape[0] // 8)); said += t
    most_said = max(w * h for _, w, h in says)
    base = np.full((16, 8), wood); base[0] = c(INK); base[1] = edge                                  # a plank
    def plank(px, x=0): b = np.tile(base, (1, px.shape[1] // 8)); return np.where(px > 0, px, b)
    bar = [plank(np.zeros((16, 8), int))]
    heart = np.array([[int(v) for v in r] for r in "0110110 1111111 1111111 1111111 0111110 0011100 0001000".split()]); hp = np.zeros((16, 16), int); o = outlined(heart, c(RED), c(INK)); hp[4:13, 4:13] = o; hp[6:8, 6] = c(PINK); bar.append(plank(hp))
    for n in range(9):                                                                                # how full a piece of the bar is
        p = np.zeros((16, 8), int); p[4:12] = c(INK); p[5:11] = c((36, 0, 0)); p[5:11, :n] = c(RED); p[6, :n] = c(PINK); bar.append(plank(p))
    e = np.zeros((16, 8), int); e[4:12, 0] = c(INK); bar.append(plank(e))
    def line(words, ink=WHITE): return fit(letters.write(words) * c(ink), 160, 8)
    notes = [np.concatenate([np.where((r := line(t)) > 0, r, wood)]) for t in texts.NOTES]; names = [np.where((r := line(n)) > 0, r, wood) for n, _ in texts.WON.values()]; got = np.where((r := line(texts.ONCE["achievement"], GOLD)) > 0, r, wood)
    page = lambda t, ink: np.where((r := fit(letters.write(t) * c(ink))) > 0, r, c(INK))
    pause = [page(t, i) for t, i in [(texts.ONCE["pause"], GOLD), (texts.ONCE["achievements"], GOLD)]] + [page(n, i) for n, _ in texts.WON.values() for i in (WHITE, EDGE)] + [page(d, i) for _, d in texts.WON.values() for i in (GOLD, EDGE)]
    s = col("signs"); digits = [fit(shaded(letters.GLYPHS[d][:7], s(i), s(INK))) for i in (WHITE, RED, GREEN) for d in "0123456789+-"]
    signs = [t for d in digits for t in cells_of(d, True)]
    w = col("writing"); over = {k: fit(outlined(letters.write(texts.ONCE[k]), w(WHITE), w(INK)), middle=True, w=-(-(letters.write(texts.ONCE[k]).shape[1] + 2) // 32) * 32, h=16) for k in ("start", "credit", "dead", "again")}
    big = title(col("name")); singles, single = [], []
    for px in [big, *over.values()]: single.append((len(singles), px.shape[1] // 8, px.shape[0] // 8)); singles += as_sprites(px)

    OUT.mkdir(parents=True, exist_ok=True); flat = lambda v: [x for t in v for x in t]; row = lambda v, f="{}": ", ".join(f.format(x) for x in v); text = ['#include "art.h"']; head = []
    def array(kind, name, values, f="{}"): head.append(f"extern const {kind} {name}[{len(values)}];"); text.append(f"const {kind} {name}[{len(values)}] = {{\n" + ",\n".join(row(values[i:i + 32], f) for i in range(0, len(values), 32)) + "};")
    # a cell is four tiles, and each of them two words: what goes into the layer, and which tile has to be in that place
    pair = lambda v, front: [q for c in v for e in c for q in ((16 + g["home"][e & 8191] | e & 0x2000 | front, e & 8191) if e & 8191 else (0, 0))]
    L = "0x{:08x}"; array("u32", "ground_tiles", flat(g["art"]), L); array("u16", "ground_low", pair(g["low"], 0)); array("u16", "ground_top", pair(g["top"], 0x8000)); array("u16", "map_low", g["map"][0]); array("u8", "map_top", g["map"][1])
    frames = [f for q, _ in g["seqs"] for f in q]; starts = np.cumsum([0] + [len(q) for q, _ in g["seqs"]]).tolist(); array("u16", "live_frames", frames); array("live_t", "live", [f"{{{starts[i]}, {round(d * 60 / 1000)}, {len(q)}, {16 + g['home'].get(g['first_live'] + i, 0)}}}" for i, (q, d) in enumerate(g["seqs"])])
    array("place_on_map_t", "places_on_map", [f"{{{x}, {y}, {w_}, {h}, {sum(a[2] * a[3] for a in PLACES[:i])}, {min(i, 1)}}}" for i, (x, y, w_, h) in enumerate(PLACES)])
    pal = lambda p: [0] + [word(k) for k in p] + [0] * (15 - len(p)); array("u16", "ground_colours", flat(pal(p) for p in g["colours"]), "0x{:03x}"); array("u16", "figure_colours", flat(pal(p) for p in art["colours"]), "0x{:03x}")
    array("u32", "figure_tiles", flat(art["art"]), L); array("pic_t", "pics", [f"{{{a}, {x}, {y}, {w_}, {h}, {m}, {(w_ - 1) << 2 | h - 1}}}" for a, x, y, w_, h, m in art["pics"]]); array("u16", "pic_numbers", art["number"])
    array("sheet_t", "sheets", ["{{" + row(art["first"].get((n, p), (65535, 0))[0] for p in range(10)) + "}, {" + row(art["first"].get((n, p), (0, 0))[1] for p in range(10)) + "}}" for n in SHEETS])
    array("u32", "said_tiles", flat(said), L); array("words_t", "said", [f"{{{a}, {w_}, {h}}}" for a, w_, h in says]); array("u32", "bar_tiles", flat(t for b in bar for t in cells_of(b)), L)
    array("u32", "note_tiles", flat(t for n in notes for t in cells_of(n)), L); array("u32", "won_tiles", flat(t for n in [got, *names] for t in cells_of(n)), L); array("u32", "page_tiles", flat(t for n in pause for t in cells_of(n)), L); array("words_t", "page_lines", [f"{{{sum(q.shape[1] // 8 for q in pause[:i])}, {n.shape[1] // 8}, 1}}" for i, n in enumerate(pause)])
    array("u32", "sign_tiles", flat(signs), L); array("u32", "single_tiles", flat(singles), L); array("words_t", "singles", [f"{{{a}, {w_}, {h}}}" for a, w_, h in single]); array("u8", "won_ids", list(texts.WON))
    counts = np.cumsum([0] + [len(v) for v in texts.SAYS.values()]).tolist()
    enum = lambda prefix, names: "enum { " + ", ".join(prefix + n.replace("item-", "ITEM_").upper() for n in names) + " };"
    (OUT / "art.h").write_text("\n".join(["/* Made by bake/art.py. */", "#ifndef ART_H", "#define ART_H", "#include <genesis.h>", "typedef struct { u16 first; u8 wait, many; u16 home; } live_t;                      /* a tile that moves: its pictures in live_frames, how many ticks each stays, and its place in video memory */",
        "typedef struct { u8 x, y_low, w, h; u16 at; u8 colours; } place_on_map_t;   /* a piece of the map: where, how big, where it begins in the maps, which colours */".replace("u8 x, y_low, w, h; u16 at;", "u16 x, y, w, h, at;"),
        "typedef struct { u16 at; s8 x, y; u8 w, h, palette, size; } pic_t;", "typedef struct { u16 first[10]; u8 many[10]; } sheet_t;                 /* by picture of rules.h: its place in pic_numbers, or 65535 */", "typedef struct { u16 at; u8 w, h; } words_t;", *head,
        enum("F_", SHEETS), enum("SAYS_", texts.SAYS), f"static const u8 says_first[] = {{{row(counts)}}};", "enum { ONE_NAME, ONE_START, ONE_CREDIT, ONE_DEAD, ONE_AGAIN };",
        f"#define FIRST_LIVE {g['first_live']}", f"#define LIVES {len(g['seqs'])}", f"#define PLACES_ON_MAP {len(PLACES)}", f"#define GROUND_MOST {g['most']}", f"#define SAID_MOST {most_said}", f"#define WON_MANY {len(texts.WON)}", f"#define PAL_WRITING {art['palette']['writing']}", f"#define PAL_BAR {art['palette']['bar']}", f"#define PAL_SIGNS {art['palette']['signs']}", f"#define PAL_NAME {art['palette']['name']}",
        f"#define BAR_WOOD {wood}", f"#define INK_COLOUR {c(INK)}", "#endif", ""]), newline="\n"); (OUT / "art.c").write_text("\n".join(text) + "\n", newline="\n")
    size = 4 * (len(flat(g["art"])) + len(flat(art["art"])) + len(flat(said)) + len(flat(singles)) + len(notes) * 160 + len(names) * 160 + len(pause) * 160) + 2 * (len(g["low"]) * 4 + len(g["map"][0])); print(f"{len(art['art'])} tiles of figures, {len(said)} of speech, {most_said} at most in a bubble; about {size // 1024} KB")

    # what it looks like, for the eye: out/art/
    seen = ROOT / "out/art"; seen.mkdir(parents=True, exist_ok=True); rgb = lambda k: (unkey(k) * 255 / 7).round().astype(np.uint8); at = 0
    def draw(e, p, img, x, y, top):
        i = e & 8191; i = g["seqs"][i - g["first_live"]][0][0] if i >= g["first_live"] else i; px = np.array([[int(ch, 16) for ch in f"{l:08x}"] for l in g["art"][i]]); pal_ = np.vstack([[0, 0, 0], rgb(np.array(g["colours"][p * 2 + (e >> 13)]))]); on = px > 0 if top else np.ones((8, 8), bool); img[y:y + 8, x:x + 8][on] = pal_[px][on]
    for n, (X, Y, w_, h) in enumerate(PLACES):
        img = np.zeros((h * 16, w_ * 16, 3), np.uint8)
        for y in range(h):
            for x in range(w_):
                for q in range(4): draw(g["low"][g["map"][0][at]][q], min(n, 1), img, x * 16 + q % 2 * 8, y * 16 + q // 2 * 8, False); e = g["top"][g["map"][1][at]][q]; e and draw(e, min(n, 1), img, x * 16 + q % 2 * 8, y * 16 + q // 2 * 8, True)
                at += 1
        Image.fromarray(img).save(seen / f"map{n}.png")
    big_ = np.full((900, 1040, 3), (90, 140, 90), np.uint8); x = y = 0
    for a, _, _, w_, h, m in art["pics"]:
        if x + 26 > 1040: x = 0; y += 26
        for i in range(w_ * h): px = np.array([[int(ch, 16) for ch in f"{l:08x}"] for l in art["art"][a + i]]); on = px > 0; big_[y + i % h * 8:y + i % h * 8 + 8, x + i // h * 8:x + i // h * 8 + 8][on] = np.vstack([[0, 0, 0], rgb(np.array(art["colours"][m]))])[px][on]
        x += 26
    Image.fromarray(big_[:y + 26]).save(seen / "figures.png")


if __name__ == "__main__": main()
