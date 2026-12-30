#!/usr/bin/env python3
"""Is the world on the screen where it should be?  python proof/pictures.py [--runs 12] [--seconds 240] [--every 53] [--seed 900]

Games are played on the ROM with a picture every 53 frames. The same keys go to the original's own code, which says where everybody and everything is at
that moment. The ground is put together a second time from the tables of bake/art.py. Then every pixel of the picture must be that ground in exactly
that colour, except close to somebody or something the original says is there. (Water, fires and flowers move: any of their pictures will do.) While the
screen slides, its place is looked for along the way. Left out: the bar, the title, the list of achievements and the words after a death."""
import argparse, functools, json, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
import prove
from prove import ROOT
import make, play

W, H = 320, 208


def table(name, file="md/art.c"): m = re.search(rf"\b{name}\[[^=]*= *\{{(.*?)\n?\}};", (ROOT / "gen" / file).read_text(encoding="utf-8"), re.S); return [int(x, 0) for x in re.findall(r"0x[0-9a-f]+|-?\d+", m[1])]
@functools.cache
def tables():
    art = np.array(table("ground_tiles"), np.uint32).reshape(-1, 8); art = (art[:, :, None] >> np.arange(28, -1, -4).astype(np.uint32) & 15).astype(int)
    return dict(art=art, low=np.array(table("ground_low")).reshape(-1, 4, 2), top=np.array(table("ground_top")).reshape(-1, 4, 2), map_low=table("map_low"), map_top=table("map_top"), colour=np.array(table("ground_colours")), frames=table("live_frames"), live=np.array(table("live")).reshape(-1, 4),
                places=np.array(table("places_on_map")).reshape(-1, 8).tolist(), region=table("region_of"))
def region_at(cx, cy): a = cx // 448 * DOWN + cy // 192; r = tables()["region"]; return r[a] if a < len(r) else 0
@functools.cache
def cell(low, top, c):
    """16 x 16 pixels in the console's 512 colours, once for each step of what moves in it."""
    T = tables(); steps = []; here = [(*e, 1) for e in T["low"][low]] + [(*e, 0) for e in T["top"][top] if top]; here = [(n % 4, *e) for n, e in enumerate(here)]; most = max([T["live"][i - len(T["art"])][2] for _, _, i, _ in here if i >= len(T["art"])], default=1)
    for k in range(STEPS if most > 1 else 1):
        px = np.zeros((16, 16), int)
        for q, e, i, below in here:
            if not e and not below: continue
            if i >= len(T["art"]): l = T["live"][i - len(T["art"])]; i = T["frames"][l[0] + k % l[2]]
            b = px[q // 2 * 8:q // 2 * 8 + 8, q % 2 * 8:q % 2 * 8 + 8]; s = T["art"][i] > 0; b[s] = (T["art"][i] + 16 * int(e >> 13 & 1))[s]
        steps.append(T["colour"][px + 32 * c])
    return np.array(steps, np.int16)
@functools.lru_cache(6)
def ground(region, X, Y):
    """The ground of a region from this cell on, as much as fits into one of the original's screens and a bit: (steps, height, width)."""
    T = tables(); at, x0, y0, w, h, _, _, c = T["places"][region]; out = np.full((STEPS, 16 * 16, 32 * 16), T["colour"][32 * c], np.int16)
    for r in range(16):
        for a in range(32):
            x, y = X + a - x0, Y + r - y0
            if 0 <= x < w and 0 <= y < h: out[:, r * 16:r * 16 + 16, a * 16:a * 16 + 16] = cell(T["map_low"][at + y * w + x], T["map_top"][at + y * w + x], c)
    return out


def things(v, ids):
    """Where something may cover the ground, from everything the original knows: boxes, in pixels of the world."""
    if not v: return []
    x, y = v[15:17]; out = [(x - 24, y - 40, x + 40, y + 32)]; i = 35; still = {k for k, kind in ids.items() if kind >= 40}
    while v[i]:
        a, x, y = v[i:i + 3]; out.append((x - 24, y - 40, x + 40, y + 32))
        if a in still:
            if v[i + 10]: out.append((x - 110, y - 80, x + 126, y + 8))               # says something
            i += 11
        else: i += 13
    i += 1
    while v[i]: x, y = v[i + 2] * 16, v[i + 3] * 16; out.append((x - 10, y - 12, x + 26, y + 24)); i += 6
    i += 1
    while i < len(v) and not (v[i] == 0 and (i + 1 == len(v) or v[i + 1] in ids or len(v) - i - 1 == 3)): x, y = v[i + 1:i + 3]; out.append((x - 16, y - 16, x + 40, y + 24)); i += 3
    return out


def game(job):
    number, seed, frames, every = job; out = ROOT / f"out/pictures/{number}"; out.mkdir(parents=True, exist_ok=True); [f.unlink() for f in out.glob("*.png")]; [(out / f).unlink(missing_ok=True) for f in ("card.sav", "player.sav")]
    people = np.array(table("people", "world.h")).reshape(-1, PERSON); ids = {int(p[ID]): int(p[KIND]) for p in people}; shots = list(range(200, frames - 60, every))
    before_it = prove.heir(seed, "king", out) if number % 3 == 2 else []             # every third goes on from the cartridge of a long game, and gets to the lava
    rows = [(r[0], prove.state(r[1:], True)) for r in play.run(make.rom("md"), frames, out, telemetry=True, save=out / "card.sav", shots=shots, player=prove.player(number * 2, seed, frames, out / "player.sav"))]; at = dict(rows)
    wanted = {at[f - d]["tick"] for f in shots for d in (0, 1, 2, 3) if f - d in at}; lines, places, last, before = before_it + ["P" if before_it else "B"], {}, 0, 0
    for _, s in rows:
        t = s["tick"]
        if t <= last: continue
        paused = last and s["held"] & prove.START and not s["pressed"] and s["steps"] == 1
        for u in range(last + 1, t + 1): k = s["held"] if u > t - s["steps"] else s["held_before"]; lines.append(f"K {k} {0 if paused and u == t and s['pressed'] == 0 else k & ~before}"); before = k
        last = t
        if t in wanted: places[t] = len(lines); lines.append("D")
    said = subprocess.run([str(c) for c in prove.ORIGINAL], input="\n".join(lines) + "\n", capture_output=True, text=True, cwd=ROOT).stdout.split("\n"); everything = {t: [int(x) for x in said[i].split()[1:]] for t, i in places.items()}
    good = checked = left_out = 0; share, bad, seen = [], [], {}
    for f in shots:
        ss = [at[f - d] for d in (0, 1, 2, 3) if f - d in at]; im = np.asarray(Image.open(out / f"f{f:05d}.png").convert("RGB")).astype(int)
        if len(ss) < 4 or any(not s["there"] or s["over"] or not s["playing"] for s in ss) or not im[:H].any() or ss[0]["dark"] != ss[-1]["dark"] or (f - 3 in at and len({s["tick"] for s in ss}) == 1): left_out += 1; continue
        im = im[:H] if im.shape[1] == W else im[:2 * H:2, ::2]; g = np.round(im / 255 * 7).astype(int); g = g[..., 0] << 1 | g[..., 1] << 5 | g[..., 2] << 9; best = None
        for s in ss[1:]:
            lim = lambda v, a: max(a[0], min(a[1], v)); cx, cy = s["cam_x"], s["cam_y"]; look = lambda cx, cy: (lim(s["x"] + 8 - W // 2, (cx, cx + 480 - W)), lim(s["y"] + 8 - H // 2, (cy, cy + 224 - H))); first = look(cx, cy); boxes = things(everything.get(s["tick"]), ids)
            if s["sliding"]:                                      # somewhere on the way. Between two regions it does not slide, but shows the new one at once
                corners = sorted({(a, b) for a in (cx // 448 * 448, -(-cx // 448) * 448) for b in (cy // 192 * 192, -(-cy // 192) * 192)}); spots = [(region_at(*c), *look(*c)) for c in corners]; around = sorted(((a, b) for a in range(cx, cx + 480 - W + 1) for b in range(cy, cy + 224 - H + 1)), key=lambda p: abs(p[0] - first[0]) + abs(p[1] - first[1]))
                for r in sorted({s[0] for s in spots}): spots += [(r, a, b) for a, b in around]
            else: spots = [(region_at(cx, cy), *first)]
            for r, vx, vy in dict.fromkeys(spots):
                if best and not best[0]: break
                X, Y = (cx // 16, cy // 16) if cx <= vx <= cx + 160 and cy <= vy <= cy + 16 else (vx // 16, vy // 16); steps = ground(r, X, Y); a, b = vx - X * 16, vy - Y * 16
                if s["sliding"] and best and (steps[0, b:b + H:9, a:a + W:9] != g[::9, ::9]).mean() > .4: continue
                off = (steps[:, b:b + H, a:a + W] != g).all(0); free = np.ones((H, W), bool)
                for q in boxes: free[max(0, q[1] - vy):max(0, q[3] - vy), max(0, q[0] - vx):max(0, q[2] - vx)] = False
                n = int((off & free).sum())
                if best is None or n < best[0]: best = (n, float(free.mean()), s["tick"], bool(s["sliding"]), r)
            if best and not best[0]: break
        if best is None: left_out += 1; continue
        checked += 1; share.append(best[1]); seen[best[4]] = seen.get(best[4], 0) + 1; good += not best[0]
        if best[0]: bad.append((f, *best))
    return dict(checked=checked, good=good, left_out=left_out, slides=sum(1 for f in shots if at.get(f, {}).get("sliding")), share=float(np.mean(share)), bad=bad, seen=seen)


m = re.search(r"typedef struct \{([^}]*)\} person_t;", (ROOT / "gen/world.h").read_text(encoding="utf-8")); FIELDS = [n.strip() for part in m[1].split(";") if part.strip() for n in part.strip().split(" ", 1)[1].split(",")]; PERSON, ID, KIND = len(FIELDS), FIELDS.index("id"), FIELDS.index("kind")
DOWN = int(re.search(r"SCREENS_DOWN (\d+)", (ROOT / "gen/md/art.h").read_text())[1]); STEPS = 24; REGIONS = "village forest desert lava houses caves".split()      # STEPS: enough for every picture of everything that moves

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("--runs", type=int, default=12); a.add_argument("--seconds", type=int, default=240); a.add_argument("--every", type=int, default=53); a.add_argument("--seed", type=int, default=900); o = a.parse_args(); prove.build_player()
    with ProcessPoolExecutor(8) as pool: got = list(pool.map(game, [(n, o.seed + n, o.seconds * 60, o.every) for n in range(o.runs)]))
    n, ok = sum(g["checked"] for g in got), sum(g["good"] for g in got); share = sum(g["share"] * g["checked"] for g in got) / max(n, 1); print(f"{n} pictures, {sum(g['slides'] for g in got)} of them in a slide, {sum(g['left_out'] for g in got)} left out. {ok} exactly right. {share:.0%} of the pixels could be compared")
    print("     " + ", ".join(f"{n} {sum(g['seen'].get(k, 0) for g in got)}" for k, n in enumerate(REGIONS)))
    for k, g in enumerate(got):
        if g["bad"]: print(f"     game {k}: " + ", ".join(f"picture {b[0]} ({b[1]} pixels, tick {b[3]}{', slides' if b[4] else ''})" for b in g["bad"][:6]) + (f" and {len(g['bad']) - 6} more" if len(g["bad"]) > 6 else ""))
    (ROOT / "proof/pictures.json").write_text(json.dumps(dict(pictures=n, exact=ok, compared=round(share, 3)), indent=1) + "\n", newline="\n"); print("PASSED" if n and ok == n else "FAILED"); sys.exit(not (n and ok == n))
