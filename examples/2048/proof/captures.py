#!/usr/bin/env python3
"""Takes the pictures in media/: plays each ROM for a while with a simple pattern of keys and keeps the best board, as the console shows it.

    python proof/captures.py [consoles]        the pictures are the screen itself, twice the size"""
import shutil, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT.parents[1] / "skills/demake/tools")); import play

PATTERN = "DOWN LEFT DOWN LEFT DOWN RIGHT DOWN LEFT DOWN LEFT DOWN LEFT UP DOWN".split(); FRAMES, STEP = 9200, 56


def one(job):
    x, wait = job; rom = ROOT / f"2048.{'gen' if x == 'md' else x}"; out = ROOT / f"out/captures/{x}-{wait}"; shutil.rmtree(out, ignore_errors=True); keys = {}
    for i, f in enumerate(range(60 + wait, FRAMES - 60, STEP)): keys[f] = {PATTERN[i % len(PATTERN)]}; keys[f + 4] = set()
    shots = [f - 1 for f in sorted(keys) if keys[f]][20::3]; rows = play.run(rom, FRAMES, out, keys=keys, shots=shots, telemetry=True); at = {r[0]: r[1:] for r in rows}
    score = (lambda w: w[5]) if x == "gba" else (lambda w: w[1]); best = max(shots, key=lambda f: score(at[f]) if score(at[min(f + 40, FRAMES)]) > score(at[f]) else 0)       # not a board that is stuck
    return x, score(at[best]), out / f"f{best:05}.png"


if __name__ == "__main__":
    names = sys.argv[1:] or "gba gb gbc nes sms gg md sfc".split(); (ROOT / "media").mkdir(exist_ok=True)
    with ThreadPoolExecutor(10) as pool: got = list(pool.map(one, [(x, w) for x in names for w in range(0, 36, 12)]))
    for x in names:
        _, score, f = max((g for g in got if g[0] == x), key=lambda g: g[1]); im = Image.open(f).convert("RGB"); im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(ROOT / f"media/{x}.png", optimize=True); print(x, score, im.size, f.relative_to(ROOT))
