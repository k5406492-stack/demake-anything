#!/usr/bin/env python3
"""Checks what is on the screen, not only what is in memory:  python proof/pictures.py [gb gbc nes sms gg md sfc]

A player presses a key every 64 frames. Before each press a picture is taken, when everything has come to rest. In all of them, the
same tile must look exactly the same in every square, no two different tiles may look alike, and the score's figures must do the same."""
import re, sys, json, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT.parents[1] / "skills/demake/tools")); sys.path.insert(1, str(ROOT / "proof"))
import play
sys.argv, names = [sys.argv[0]], sys.argv[1:] or "gb gbc nes sms gg md sfc".split()
import struct

# Where the board's first square is, the step between squares, their size; then the right-hand figures of the score. In pixels.
def layout(x):
    h = (ROOT / "consoles/gen" / {"sfc": "snes"}.get(x, x) / "art.h").read_text(); v = {k: int(n) for k, n in re.findall(r"#define (\w+) (\d+)", h)}
    figures = [(v.get("SCORE_X", v.get("BOX_X")), v["SCORE_Y"], v["BOX"]), (v.get("BEST_X", v.get("BOX_X")), v["BEST_Y"], v["BOX"])]
    return ((v["BOARD_X"], v["BOARD_Y"], 37, 32) if "STEP" in v else (v["BOARD_X"] * 8, v["BOARD_Y"] * 8, 32, 32)), figures

def one(x):
    rom = ROOT / f"2048.{'gen' if x == 'md' else x}"; (bx, by, step, size), figures = layout(x); n = 400; sheets = 0; big = play.CONSOLES[play.console(rom)][2]; seen, looks, wrong = {}, {}, 0; order = "LEFT DOWN LEFT DOWN RIGHT DOWN LEFT UP".split()
    if x == "sms": new = "1"
    else: new = "START"
    keys = {}
    for i in range(n): keys[60 + 64 * i] = {order[(i * 5 + i // 7) % 8]} if i % 200 != 199 else {new}; keys[64 + 64 * i] = set()
    shots = [59 + 64 * i for i in range(n)]
    with tempfile.TemporaryDirectory() as d:
        rows = dict(play.run(rom, shots[-1] + 1, d, telemetry=True, raw=True, keys=keys, shots=shots)); count = figs = 0
        for f in shots:
            b = rows[f]; flags = b[41]; a = np.asarray(Image.open(f"{d}/f{f:05d}.png"))
            if flags & 24 and x in ("sms", "gg"): sheets += 1; continue         # there the score's box fades with the board
            for value, (fx, fy, box) in zip(struct.unpack_from((">" if big else "<") + "2I", b, 4), figures):
                t = str(value); left = fx + (box - len(t) + 1 >> 1)
                for i, c in enumerate(t):
                    p = a[fy * 8:, (left + i) * 8:][:8, :8].tobytes(); figs += 1
                    if seen.setdefault("figure " + c, p) != p or looks.setdefault(p, "figure " + c) != "figure " + c: wrong += 1; first = (f, i, c)
            if flags & 24: sheets += 1; continue                                # the sheet of the ending lies over the board
            for i, e in enumerate(b[24:40]):
                p = a[by + i % 4 * step:, bx + i // 4 * step:][:size, :size].tobytes(); count += 1
                if seen.setdefault(e, p) != p: wrong += 1; first = (f, i, e)
                if looks.setdefault(p, e) != e: wrong += 1; first = (f, i, e)
    return x, count, figs, sheets, len(seen), wrong, first if wrong else None

with ThreadPoolExecutor(8) as pool: got = list(pool.map(one, names))
for x, count, figs, sheets, kinds, wrong, first in got: print(f"{x}: {count} squares and {figs} figures looked at, {kinds} different pictures, {sheets} times with an ending on show, {wrong} wrong" + (f", first at frame, square, tile {first}" if wrong else ""))
sys.exit(any(g[5] for g in got))
