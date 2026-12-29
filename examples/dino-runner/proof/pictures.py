#!/usr/bin/env python3
"""Is what is on the screen what the original draws?  python proof/pictures.py [--runs 8] [--seconds 100] [--seed 500]

A run is played on the ROM with a picture every 41 frames. The same keys go to the original, and every call it makes to draw on its canvas
is noted. From those calls, with the halved pictures of bake/art.py, the whole screen is put together a second time, and every pixel compared:
all pixels that should have one colour must have one colour, and no other. Left out: the row of words (PRESS A, PAUSED), and the opening,
whose width the browser's CSS decides. A star that stands on a half may be one pixel to the left for one tick; those are counted."""
import argparse, json, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
import prove
from prove import ROOT
sys.path.insert(0, str(ROOT / "bake")); import art, make, many, play

X, Y = 10, 73; MOON, STAR, BEST = 5, 6, 7                                      # colours of their own, besides those of art.py
SHEET = {(848 + p, 44): (f"DINO_{p}", 0, 1) for p in art.DINO} | {(848 + p, 59): (f"DINO_{p}", 1, 1) for p in art.DUCK}
SHEET |= {(228 + 17 * s * (s - 1) // 2, 17 * s): (f"SMALL_{s}", 0, 1) for s in (1, 2, 3)} | {(332 + 25 * s * (s - 1) // 2, 25 * s): (f"LARGE_{s}", 0, 0) for s in (1, 2, 3)}
SHEET |= {(134 + 46 * i, 46): (f"BIRD_{i}", 0, 0) for i in (0, 1)} | {(86, 46): ("CLOUD", 0, 0)} | {(484 + p, 40 if i == 3 else 20): (f"MOON_{i}", 0, 0) for i, p in enumerate((140, 120, 100, 60, 40, 20, 0))}


def expected(seen):
    """The screen as numbers of colours, from the original's own calls."""
    f = np.full((75 + 10, 300), art.PAPER); calls = [c for c in seen["drawn"] if c[0] is not None]; dino = [i for i, c in enumerate(calls) if c[0] >= 848 and c[3] == 47]; odd = 0
    def paste(p, x, y, change=None):
        if change: p = np.where(p > 0, change, 0)
        x, y = int(x), int(y); h, w = p.shape; a, b = max(x, 0), min(x + w, 300)
        if a < b: t = f[y:y + h, a:b]; q = p[:t.shape[0], a - x:b - x]; t[q > 0] = q[q > 0]
    for i, (sx, sy, sw, sh, x, y, alpha) in enumerate(calls):
        if sw == 600: odd = int(x) & 1 if x <= 0 else odd; paste(art.ground[sx > 600], (int(x) + 1) >> 1, 63)
        elif i in dino[:-1]: continue                                          # drawn twice in a jump. In the tick of a crash the first is the old pose, under the new one: left out on the console
        elif sw == 191: paste(art.pics["GAME_OVER"], 104, 21)
        elif sx == 2 and sw == 36: paste(art.pics["RESTART"], int(x) >> 1, int(y) >> 1)
        elif sx == 645:
            v = seen["stars"][int(sy > 2)]                                     # a half, give or take the noise of the original's sums: the console always goes down
            if abs(v % 1 - .5) < 1e-6 and x != v // 1: x -= 1; seen["nudged"] = 1
            paste(art.pics[f"STAR_{int(sy > 2)}"], int(x) >> 1, int(y) >> 1, STAR)
        elif sw == 10: k = round((x - (534 if alpha == 1 else 434)) / 11); paste(art.pics[f"FIGURE_{(sx - 655) // 10}"], (265 if alpha == 1 else 205) + 6 * k, 5, None if alpha == 1 else BEST)
        else:
            # After a pause in a fast fall the original can run while it thinks it ducks, and cuts 59 pixels where the picture has 44: a slice
            # of the next picture shows. The console draws the dinosaur without the slice.
            if sw == 59 and sx in (936, 980): sw = 44; seen["sliced"] = 1
            name, px, py = SHEET[sx, sw]; cactus = name[:5] in ("SMALL", "LARGE"); paste(art.pics[name], (int(x) + px + odd * cactus) >> 1, (int(y) + py) >> 1, MOON if name[:4] == "MOON" else None)
    out = np.full((224, 320), art.PAPER); out[Y:Y + 75, X:X + 300] = f[:75]; return out


def one(job):
    number, seed, frames, first = job; out = ROOT / f"out/pictures/{number}"; out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.png"): f.unlink()
    plan = prove.plans(number, seed, frames, first)[0]; names = {**prove.BUTTONS, prove.ACT: "A"}
    rows = [(r[0], prove.state(r[1:], True)) for r in play.run(make.rom("md"), frames, out, keys={f: {names[k] for k in names if v & k} for f, v in plan.items()}, telemetry=True, every=41)]
    at = {f + 1: s for f, s in rows}                                            # a state is on the screen one frame after it was worked out
    pictures = {at[f]["tick"]: f for f in range(41, frames, 41) if f in at and at[f]["tick"] > 1 and not at[f]["intro"]}; ticks = {s["tick"]: s for _, s in rows}; lines, where = ["B"], []
    for t in range(1, max(pictures) + 1):
        lines.append(f"K {ticks[t]['held'] if t in ticks else 0} 0")
        if t in pictures: where.append((len(lines), t)); lines.append("S")
    said = subprocess.run(prove.ORIGINAL, input="\n".join(lines) + "\n", capture_output=True, text=True, check=True).stdout.splitlines(); bad, kinds, first_bad, wrong_pixels = 0, Counter(), "", 0
    for line, t in where:
        s = ticks[t]; seen = json.loads(said[line]); want = expected(seen); nudged = "nudged" in seen; have = np.asarray(Image.open(out / f"f{pictures[t]:05d}.png").convert("RGB")).astype(int); have = have[..., 0] << 16 | have[..., 1] << 8 | have[..., 2]
        if s["x"] == 0: want[:, X + 22:] = art.PAPER                            # the page shows 44 pixels of the canvas until the opening
        if s["waiting"] or s["paused"]: want[48:56] = have[48:56] = -1
        colours = {}; off = 0
        for k in np.unique(want): v, n = np.unique(have[want == k], return_counts=True); colours[int(k)] = int(v[n.argmax()]); off += int(n.sum() - n.max())
        off += 1000 * (colours[art.PAPER] == colours[art.INK])
        if off and not bad:                                                     # keep the first one, to look at: expected, on the screen, and where they differ
            show = np.array([(255, 0, 255), (255,) * 3, (70,) * 3, (210,) * 3, (110,) * 3, (190, 190, 90), (90, 90, 220), (150,) * 3, (128,) * 3], np.uint8)[want]; diff = np.zeros((224, 320, 3), np.uint8)
            for k, v in colours.items(): diff[(want == k) & (have != v)] = 255
            Image.fromarray(np.hstack([show, np.asarray(Image.open(out / f"f{pictures[t]:05d}.png").convert("RGB")), diff])).save(ROOT / f"out/pictures/first_{number}.png")
        bad += off > 0; wrong_pixels += off; first_bad = first_bad or (f"frame {pictures[t]}, tick {t}: {off} pixels" if off else "")
        for name, yes in dict(a_slice_not_copied="sliced" in seen, a_star_a_pixel_off=s["fade"] > 0 and nudged, night=s["night"], crash=s["crashed"], birds=any(k & 3 == 2 for k in s["kind"][:s["many"]]), ducks=s["wide"] == 59, moons=s["fade"] > 0, waiting=s["waiting"], blinking=not s["painted"], best=s["hi"] > 0).items(): kinds[name] += bool(yes)
    return number, len(where), bad, wrong_pixels, first_bad, kinds


def main():
    a = argparse.ArgumentParser(); a.add_argument("--runs", type=int, default=8); a.add_argument("--seconds", type=int, default=100); a.add_argument("--seed", type=int, default=500); o = a.parse_args()
    many.build_player(); (ROOT / "out/pictures").mkdir(exist_ok=True); first = prove.first_frames("md", ROOT / "out/pictures")
    with ThreadPoolExecutor(8) as pool: got = list(pool.map(one, [(n, o.seed + n, o.seconds * 60, first) for n in range(o.runs)]))
    kinds = sum((g[5] for g in got), Counter())
    for n, _, bad, px, where, _ in got:
        if bad: print(f"run {n}: {bad} pictures differ, {px} pixels in all, first {where}")
    r = dict(pictures=sum(g[1] for g in got), different=sum(g[2] for g in got), pixels_different=sum(g[3] for g in got), **kinds); print(json.dumps(r)); (ROOT / "proof/pictures.json").write_text(json.dumps(r, indent=1) + "\n"); sys.exit(bool(r["different"]))


if __name__ == "__main__": main()
