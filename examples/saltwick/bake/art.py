#!/usr/bin/env python3
"""Turns the original's map and figures into what the Mega Drive can draw, in gen/md/.   python bake/art.py      (after fetch_original.py and bake/world.py)

The map keeps its size: a cell is 16 x 16 pixels here too. What changes is the colours (512 in all, 15 in a palette: two palettes for the ground, two for the
figures) and see-through edges, which become every other pixel. The world has six regions, and each of them its own colours for the ground. Colour sets are chosen by the script: it puts every tile, or every figure, with the palette that
suits it best, picks the colours again, and so on until nothing moves."""
import json, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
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
# The original shows the map in screens of 30 x 14 cells, every 28 and every 12 cells. Each screen belongs to a region with its own colours: the village with the
# beach, the forest, the desert, the lava, the houses, the caves.
REGIONS = 6; HOUSES = {(5, 1), (4, 11), (5, 11), (5, 23), (4, 24), (5, 24)}
def region(across, down): return (3 if down < 5 else 2 if down < 11 else 1 if down < 16 else 0) if across < 4 else 4 if (across, down) in HOUSES else 5
SCREENS = [(a, d) for a in range(world.ACROSS) for d in range(world.DOWN)]
def place(n):
    """The part of the map a region is cut from: x, y, width, height, and which cells of it can come into view, with those that are loaded ahead."""
    mine = [(a, d) for a, d in SCREENS if region(a, d) == n]; x0, x1 = (0, world.INDOORS) if n < 4 else (world.INDOORS - 8, W); y0, y1 = max(0, min(d for _, d in mine) * 12 - 3), min(world.H, max(d for _, d in mine) * 12 + 17); seen = np.zeros((y1 - y0, x1 - x0), bool)
    for a, d in mine: seen[max(0, d * 12 - 3 - y0):d * 12 + 17 - y0, max(0, a * 28 - 8 - x0):a * 28 + 38 - x0] = True
    return x0, y0, x1 - x0, y1 - y0, seen
PIPE = {83: range(197, 202), 84: range(197, 203), 85: range(197, 203), 82: range(197, 203), 86: range(197, 203)}


def layers(x, y):
    i = y * W + x; d = client["data"][i] if i < len(client["data"]) else 0; d = [t for t in (d if isinstance(d, list) else [d]) if t]
    if x in PIPE and y in PIPE[x]: d = [t for t in d if not 830 <= t < 905 and not (930 <= t < 940 and x < 86)]           # another game's green pipe
    return tuple(t for t in d if t not in high), tuple(t for t in d if t in high)


def cut(t, f=0):
    if t in moving: t += f % moving[t]["l"]
    t -= 1; x, y = t % 20 * 16, t // 20 * 16; return sheet[y:y + 16, x:x + 16]


MIXED = np.indices((16, 16)).sum(0) % 2; k_ = lambda *c: c[0] * 64 + c[1] * 8 + c[2]
def warmer(k, img):
    """Two browns of the original lie between colours that are too green and too red. Every other pixel of either looks right: the dark earth of the lava land, and the desert's sand."""
    r, g, b = img[..., 0], img[..., 1], img[..., 2]; earth = (k == k_(3, 3, 2)) & (r - g > 18); sand = (k == k_(6, 6, 5)) & (r - g > 14)
    return np.where(earth, np.where(MIXED, k_(4, 3, 2), k_(3, 2, 1)), np.where(sand & (MIXED > 0), k_(7, 6, 5), k))
def cell(ids, see_through, warm=False):
    """The pictures of a cell, one after another, and how long each stays. Colour -1: nothing there."""
    m = [t for t in ids if t in moving]; n = int(np.lcm.reduce([moving[t]["l"] for t in m])) if m else 1; out = []
    for f in range(n):
        img = np.zeros((16, 16, 3)); full = np.zeros((16, 16))
        for t in ids: p = cut(t, f); a = p[..., 3:] / 255; img = img * (1 - a) + p[..., :3] * a; full = np.maximum(full, p[..., 3])
        k = CALM[key(nine(img))]; k = warmer(k, img) if warm else k; out.append(np.where(full > 127, k, -1) if see_through else k)
    return out, max([moving[t].get("d") or 100 for t in m], default=0)


LOADED = 28, 16                                            # so many cells of the map are in the layers at most (md/ground.h)
SLOTS = 936                                                # and so many tiles in video memory
def homes(cells_, w, h):
    """A place in video memory for every tile of a region, for good: two tiles share one when the game never has both loaded. So the console needs no
    bookkeeping. cells_: for every cell the tiles it needs."""
    W, H = LOADED; seen = {}; at = 0; nx, ny = max(1, w - W + 1), max(1, h - H + 1)      # tile -> the windows it can be seen in, as bits
    for y in range(h):
        for x in range(w):
            if cells_[at]:
                a, b = max(0, x - W + 1), min(nx, x + 1); bits = sum(((1 << b - a) - 1) << v * nx + a for v in range(max(0, y - H + 1), min(ny, y + 1)))
                for e in cells_[at]: seen[e] = seen.get(e, 0) | bits
            at += 1
    rng = np.random.default_rng(1); order = sorted(seen, key=lambda e: -seen[e].bit_count()); best = None
    for turn in range(150):                                # whole groups again in another order: it never gets worse and often better
        full, who = [], []
        for e in order:
            for i, f in enumerate(full):
                if not f & seen[e]: full[i] |= seen[e]; who[i].append(e); break
            else: full.append(seen[e]); who.append([e])
        if best is None or len(who) < len(best): best = who
        if len(best) <= SLOTS: break
        go = rng.random(); n = list(range(len(who))); n = sorted(n, key=lambda i: full[i].bit_count() + rng.random() * 50) if go < .4 else n[::-1] if go < .7 else rng.permutation(n).tolist(); order = [e for i in n for e in who[i]]
    for g in best:
        for i, e in enumerate(g): assert not any(seen[e] & seen[o] for o in g[:i])
    return {e: i for i, g in enumerate(best) for e in g}, len(best)


def one_region(n):
    """What one region is made of. Tiles are pictures here, and only ground() gives them numbers."""
    X, Y, w, h, seen = place(n); cells = {}
    for y, x in np.argwhere(seen).tolist():
        for level, ids in enumerate(layers(X + x, Y + y)): cells[level, ids] = cells.get((level, ids), 0) + 1
    count, parts = Counter(), {}                           # (frames of 8 x 8, delay) -> how often
    for (level, ids), often in cells.items():
        pics, delay = cell(ids, level, n in (2, 3, 5)); four = []
        for q in range(4):
            y, x = q // 2 * 8, q % 2 * 8; f = [p[y:y + 8, x:x + 8].tobytes() for p in pics]
            if len(set(f)) == 1: f = f[:1]
            k = (tuple(f), delay if len(f) > 1 else 0); four.append(k); count[k] += often
        parts[level, ids] = four
    empty = (np.full((8, 8), -1).tobytes(),); ks = [k for k in count if k[0] != empty]; hist = np.zeros((len(ks), 512))
    for i, k in enumerate(ks):
        for f in k[0]: v = np.frombuffer(f, int); v = v[v >= 0]; np.add.at(hist[i], v, count[k] ** .3 / len(k[0]) * DEAR[v])
    pal, mine, err = palettes(hist, 2, tries=24); look = {k: int(m) for k, m in zip(ks, mine)}

    def tile(f, p):
        v = np.frombuffer(f, int).reshape(8, 8); near = APART[:, pal[p]].argmin(1) + 1; return np.where(v < 0, 0, near[np.maximum(v, 0)]).astype(np.uint8).tobytes()
    entry = {k: None if k[0] == empty else (tuple(tile(f, look[k]) for f in k[0]), k[1], look[k]) for k in count}
    entry = {k: e and ((e[0][:1], 0, e[2]) if len(set(e[0])) == 1 else e) for k, e in entry.items()}
    lows, tops, needs = [], [], []; nothing = (None,) * 4
    for y in range(h):
        for x in range(w):
            a, b = (tuple(entry[k] for k in parts[l, ids]) for l, ids in enumerate(layers(X + x, Y + y))) if seen[y, x] else (nothing, nothing)
            lows.append(a); tops.append(b); needs.append({e[:2] for e in a + b if e})
    home, most = homes(needs, w, h); return dict(x=X, y=Y, w=w, h=h, low=lows, top=tops, home=home, most=most, colours=pal, said=f"region {n}: {len(ks)} tiles, {int((hist.sum(0) > 0).sum())} colours, error {err:.2f}, {most} places in video memory")


def ground():
    with ProcessPoolExecutor(REGIONS) as pool: got = list(pool.map(one_region, range(REGIONS)))
    print("\n".join(g["said"] for g in got)); assert max(g["most"] for g in got) <= SLOTS
    art, art_at, seqs, seq_at = [[0] * 8], {}, [], {}; low, low_at, top, top_at = [], {}, [(0, 0, 0, 0)], {(0, 0, 0, 0): 0}; places = []
    def number(f):
        if f not in art_at: art_at[f] = len(art); art.append(pack(np.frombuffer(f, np.uint8).reshape(8, 8)))
        return art_at[f]
    for n, g in enumerate(got):                            # tiles that move are listed for each region: they lie in different places
        for e in g["home"]:
            if len(e[0]) == 1: number(e[0][0])
            else: seq_at[n, e] = len(seqs); seqs.append(([number(f) for f in e[0]], e[1], g["home"][e]))
        g["lives"] = sum(k[0] == n for k in seq_at)
    first_live = len(art); assert first_live + len(seqs) < 65535
    for n, g in enumerate(got):
        # one of the four: what goes into the layer, and which tile has to be in that place
        word_ = lambda e, front: (0, 0) if not e else (16 + g["home"][e[:2]] | e[2] << 13 | front, first_live + seq_at[n, e[:2]] if len(e[0]) > 1 else art_at[e[0][0]]); maps = ([], []); known = ({}, {})
        for l, (cells_, table, at) in enumerate(((g["low"], low, low_at), (g["top"], top, top_at))):
            for c in cells_:
                if c not in known[l]:
                    v = tuple(word_(e, l * 0x8000) for e in c)
                    if not any(q[0] for q in v): v = (0, 0, 0, 0)
                    if v not in at: at[v] = len(table); table.append(v)
                    known[l][c] = at[v]
                maps[l].append(known[l][c])
        places.append(dict(g, map=maps))
    print(f"{len(art)} tiles, {len(seqs)} that move, {len(low)} + {len(top)} different cells"); assert len(low) < 65536 and len(top) < 65536
    return dict(art=art, seqs=seqs, first_live=first_live, low=low, top=top, places=places)


# ================ figures ================
SHEETS = ("clotharmor leatherarmor mailarmor platearmor redarmor goldenarmor fire sword1 sword2 axe morningstar bluesword redsword goldensword rat crab goblin skeleton skeleton2 ogre spectre eye snake bat boss deathknight death "
          "guard king octocat villagegirl villager priest scientist agent sorcerer beachnpc coder desertnpc singer flyer chest item-sword1 item-sword2 item-axe item-morningstar item-bluesword item-redsword item-goldensword "
          "item-clotharmor item-leatherarmor item-mailarmor item-platearmor item-redarmor item-goldenarmor item-flask item-burger item-firepotion item-cake sparks shadow16").split()
PICTURES = ["atk_right", "atk_up", "atk_down", "walk_right", "walk_up", "walk_down", "idle_right", "idle_up", "idle_down", "death"]
OTHER = dict(octocat="desertnpc", fire="clotharmor", singer="villager", flyer="sorcerer")             # drawn with another figure of the original
CHECKS = np.indices((80, 80)).sum(0) % 2 == 0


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
            if title not in (*PICTURES, "idle"): continue                       # one that no code of the original asks for
            p = PICTURES.index({"idle": "idle_right"}.get(title, title)); first[name, p] = (len(boxes), an["length"])
            for f in range(an["length"]):
                px = a[an["row"] * h:(an["row"] + 1) * h, f * w:(f + 1) * w].copy()
                if name == "guard": s = (px[:, w // 2:, :3].min(-1) > 105) & (px[:, w // 2:, 3] > 0); s[:h // 3] = False; px[:, w // 2:][s] = (227, 79, 38, 255)              # a plain shield
                if name == "fire": px = on_fire(px, f + an["row"] * 9)
                if name == "shadow16": on = (px[..., 3] > 20) & CHECKS[:h, :w]
                else: on = solid(px)
                boxes.append((name, np.where(on, key(nine(px[..., :3])), -1), j.get("offset_x", -16), j.get("offset_y", -16)))
    names = [n for n in SHEETS] + list(extra); hist = np.zeros((len(names), 512)); heavy = dict(clotharmor=4, leatherarmor=3, mailarmor=3, platearmor=3, redarmor=3, goldenarmor=3, fire=2, snake=2.5, villager=1.5)
    for name, px, *_ in boxes: v = px[px >= 0]; np.add.at(hist[names.index(name)], v, heavy.get(name, 1) * 100 / sum(b[0] == name for b in boxes))
    for name, cs in extra.items():
        for c in cs: hist[names.index(name), key(nine(c))] += 3000
    pal, mine, err = palettes(hist, 2, tries=40); print(f"figures: {len(boxes)} pictures, error {err:.2f}; second palette: {', '.join(n for n, m in zip(names, mine) if m)}")
    art, art_at, pics, pic_at, number = [], {}, [], {}, []
    for name, px, ox, oy in boxes:                         # big ones are laid out of pieces of at most six tiles, which is what a place in video memory has room for
        m = int(mine[names.index(name)]); near = APART[:, pal[m]].argmin(1) + 1; on = px >= 0; best = None
        ys, xs = np.flatnonzero(on.any(1)), np.flatnonzero(on.any(0)); x0, x1, y0, y1 = (0, 1, 0, 1) if not on.any() else (int(xs[0]), int(xs[-1]) + 1, int(ys[0]), int(ys[-1]) + 1)
        for W_, H_ in ((16, 24), (24, 16)):
            some = []
            for y in range(y0, y1, H_):
                for x in range(x0, x1, W_):
                    q = px[y:min(y + H_, y1), x:min(x + W_, x1)]; there = q >= 0
                    if not there.any(): continue
                    b, a = int(np.flatnonzero(there.any(1))[0]), int(np.flatnonzero(there.any(0))[0]); q = q[b:, a:]; there = q >= 0; h, w = np.flatnonzero(there.any(1))[-1] // 8 + 1, np.flatnonzero(there.any(0))[-1] // 8 + 1
                    c = np.zeros((h * 8, w * 8), int); q = q[:h * 8, :w * 8]; c[:q.shape[0], :q.shape[1]] = np.where(q >= 0, near[np.maximum(q, 0)], 0); some.append((c, x + a + ox, y + b + oy, int(w), int(h)))
            if best is None or (len(some), sum(s[3] * s[4] for s in some)) < (len(best), sum(s[3] * s[4] for s in best)): best = some
        d = []
        for i, (c, x, y, w, h) in enumerate(best or [(np.zeros((8, 8), int), 0, 0, 1, 1)]):
            k = c.tobytes() + bytes([w, h])
            if k not in art_at: art_at[k] = len(art); art += [pack(c[b:b + 8, a:a + 8]) for a in range(0, w * 8, 8) for b in range(0, h * 8, 8)]
            d.append((art_at[k], x, y, w, h, m, max(len(best) - 1, 0) - i))
        d = tuple(d)
        if d not in pic_at: pic_at[d] = len(pics); pics += d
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
    pause = [page(t, i) for t, i in [(texts.ONCE["pause"], GOLD), (texts.ONCE["achievements"], GOLD), (texts.ONCE["more"], EDGE)]] + [page(n, i) for n, _ in texts.WON.values() for i in (WHITE, EDGE)] + [page(d, i) for _, d in texts.WON.values() for i in (GOLD, EDGE)]
    s = col("signs"); digits = [fit(shaded(letters.GLYPHS[d][:7], s(i), s(INK))) for i in (WHITE, RED, GREEN) for d in "0123456789+-"]
    signs = [t for d in digits for t in cells_of(d, True)]
    w = col("writing"); over = {k: fit(outlined(letters.write(texts.ONCE[k]), w(WHITE), w(INK)), middle=True, w=-(-(letters.write(texts.ONCE[k]).shape[1] + 2) // 32) * 32, h=16) for k in ("start", "credit", "dead", "again")}
    big = title(col("name")); singles, single = [], []
    for px in [big, *over.values()]: single.append((len(singles), px.shape[1] // 8, px.shape[0] // 8)); singles += as_sprites(px)

    OUT.mkdir(parents=True, exist_ok=True); flat = lambda v: [x for t in v for x in t]; row = lambda v, f="{}": ", ".join(f.format(x) for x in v); text = ['#include "art.h"']; head = []
    def array(kind, name, values, f="{}"): head.append(f"extern const {kind} {name}[{len(values)}];"); text.append(f"const {kind} {name}[{len(values)}] = {{\n" + ",\n".join(row(values[i:i + 32], f) for i in range(0, len(values), 32)) + "};")
    # a cell is four tiles, and each of them two words: what goes into the layer, and which tile has to be in that place
    pair = lambda v: [q for c in v for e in c for q in (e or (0, 0))]
    L = "0x{:08x}"; array("u32", "ground_tiles", flat(g["art"]), L); array("u16", "ground_low", pair(g["low"])); array("u16", "ground_top", pair(g["top"])); array("u16", "map_low", [v for p in g["places"] for v in p["map"][0]]); array("u16", "map_top", [v for p in g["places"] for v in p["map"][1]])
    frames = [f for q, *_ in g["seqs"] for f in q]; starts = np.cumsum([0] + [len(q) for q, *_ in g["seqs"]]).tolist(); array("u16", "live_frames", frames); array("live_t", "live", [f"{{{starts[i]}, {round(d * 60 / 1000)}, {len(q)}, {16 + at}}}" for i, (q, d, at) in enumerate(g["seqs"])])
    rows = []; at = lives = 0
    for n, p in enumerate(g["places"]): rows.append(f"{{{at}, {p['x']}, {p['y']}, {p['w']}, {p['h']}, {lives}, {p['lives']}, {n}}}"); at += p["w"] * p["h"]; lives += p["lives"]
    array("place_on_map_t", "places_on_map", rows); array("u8", "region_of", [region(a, d) for a, d in SCREENS])
    pal = lambda p: [0] + [word(k) for k in p] + [0] * (15 - len(p)); array("u16", "ground_colours", flat(pal(c) for p in g["places"] for c in p["colours"]), "0x{:03x}"); array("u16", "figure_colours", flat(pal(p) for p in art["colours"]), "0x{:03x}")
    array("u32", "figure_tiles", flat(art["art"]), L); array("pic_t", "pics", [f"{{{a}, {x}, {16 - x - w_ * 8}, {y}, {(w_ - 1) << 2 | h - 1}, {64 | m << 5}, {more}}}" for a, x, y, w_, h, m, more in art["pics"]]); array("u16", "pic_numbers", art["number"])
    array("sheet_t", "sheets", ["{{" + row(art["first"].get((n, p), (65535, 0))[0] for p in range(10)) + "}, {" + row(art["first"].get((n, p), (0, 0))[1] for p in range(10)) + "}}" for n in SHEETS])
    array("u32", "said_tiles", flat(said), L); array("words_t", "said", [f"{{{a}, {w_}, {h}}}" for a, w_, h in says]); array("u32", "bar_tiles", flat(t for b in bar for t in cells_of(b)), L)
    array("u32", "note_tiles", flat(t for n in notes for t in cells_of(n)), L); array("u32", "won_tiles", flat(t for n in [got, *names] for t in cells_of(n)), L); array("u32", "page_tiles", flat(t for n in pause for t in cells_of(n)), L); array("words_t", "page_lines", [f"{{{sum(q.shape[1] // 8 for q in pause[:i])}, {n.shape[1] // 8}, 1}}" for i, n in enumerate(pause)])
    array("u32", "sign_tiles", flat(signs), L); array("u32", "single_tiles", flat(singles), L); array("words_t", "singles", [f"{{{a}, {w_}, {h}}}" for a, w_, h in single]); array("u8", "won_ids", list(texts.WON))
    counts = np.cumsum([0] + [len(v) for v in texts.SAYS.values()]).tolist()
    enum = lambda prefix, names: "enum { " + ", ".join(prefix + n.replace("item-", "ITEM_").upper() for n in names) + " };"
    (OUT / "art.h").write_text("\n".join(["/* Made by bake/art.py. */", "#ifndef ART_H", "#define ART_H", "#include <genesis.h>", "typedef struct { u16 first; u8 wait, many; u16 home; } live_t;                      /* a tile that moves: its pictures in live_frames, how many ticks each stays, and its place in video memory */",
        "typedef struct { u32 at; u16 x, y, w, h, first_live; u8 lives, colours; } place_on_map_t;            /* a region: where its cells begin in the maps, its place in the world, its tiles that move, its colours */",
        "typedef struct { u16 at; s8 x, x_flipped, y; u8 size, look, more; } pic_t;         /* look: its palette, as the console wants it. more: so many more pieces follow */", "typedef struct { u16 first[10]; u8 many[10]; } sheet_t;                 /* by picture of rules.h: its place in pic_numbers, or 65535 */", "typedef struct { u16 at; u8 w, h; } words_t;", *head,
        enum("F_", SHEETS), enum("SAYS_", texts.SAYS), f"static const u8 says_first[] = {{{row(counts)}}};", "enum { ONE_NAME, ONE_START, ONE_CREDIT, ONE_DEAD, ONE_AGAIN };",
        f"#define FIRST_LIVE {g['first_live']}", f"#define LIVES {len(g['seqs'])}", f"#define SCREENS_DOWN {world.DOWN}", f"#define GROUND_MOST {max(p['most'] for p in g['places'])}", f"#define SAID_MOST {most_said}", f"#define WON_MANY {len(texts.WON)}", f"#define PAL_WRITING {art['palette']['writing']}", f"#define PAL_BAR {art['palette']['bar']}", f"#define PAL_SIGNS {art['palette']['signs']}", f"#define PAL_NAME {art['palette']['name']}",
        f"#define BAR_WOOD {wood}", f"#define INK_COLOUR {c(INK)}", "#endif", ""]), newline="\n"); (OUT / "art.c").write_text("\n".join(text) + "\n", newline="\n")
    size = 4 * (len(flat(g["art"])) + len(flat(art["art"])) + len(flat(said)) + len(flat(singles)) + len(notes) * 160 + len(names) * 160 + len(pause) * 160) + 2 * (len(g["low"]) * 4 + 2 * sum(len(p["low"]) for p in g["places"])); print(f"{len(art['art'])} tiles of figures, {len(said)} of speech, {most_said} at most in a bubble; about {size // 1024} KB")

    # what it looks like, for the eye: out/art/
    seen = ROOT / "out/art"; seen.mkdir(parents=True, exist_ok=True); rgb = lambda k: (unkey(k) * 255 / 7).round().astype(np.uint8); at = 0
    still = np.array([[[int(ch, 16) for ch in f"{l:08x}"] for l in tile] for tile in g["art"]], np.uint8)
    for n, p in enumerate(g["places"]):
        img = np.zeros((p["h"] * 16, p["w"] * 16, 3), np.uint8); both = [np.vstack([[0, 0, 0], rgb(np.array(c))]) for c in p["colours"]]
        for at in range(p["w"] * p["h"]):
            for level, table in enumerate((g["low"], g["top"])):
                for q, e in enumerate(table[p["map"][level][at]]):
                    if e and e[0]: i = e[1]; i = g["seqs"][i - g["first_live"]][0][0] if i >= g["first_live"] else i; px = still[i]; on = px > 0 if level else np.ones((8, 8), bool); y, x = at // p["w"] * 16 + q // 2 * 8, at % p["w"] * 16 + q % 2 * 8; img[y:y + 8, x:x + 8][on] = both[e[0] >> 13 & 1][px][on]
        Image.fromarray(img).save(seen / f"region{n}.png")
    big_ = np.full((2400, 1040, 3), (90, 140, 90), np.uint8); x = y = 0
    for a, _, _, w_, h, m, _ in art["pics"]:
        if x + 26 > 1040: x = 0; y += 26
        for i in range(w_ * h): px = np.array([[int(ch, 16) for ch in f"{l:08x}"] for l in art["art"][a + i]]); on = px > 0; big_[y + i % h * 8:y + i % h * 8 + 8, x + i // h * 8:x + i // h * 8 + 8][on] = np.vstack([[0, 0, 0], rgb(np.array(art["colours"][m]))])[px][on]
        x += 26
    Image.fromarray(big_[:y + 26]).save(seen / "figures.png")


if __name__ == "__main__": main()
