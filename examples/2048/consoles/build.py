#!/usr/bin/env python3
"""Builds 2048 for the seven consoles that are written in C:  python consoles/build.py [gb gbc nes sms gg md sfc] [--art]

--art draws the pictures again first (bake/small.py, bake/big.py). The ROMs go next to the GBA's, or into --out."""
import argparse, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(ROOT.parents[1] / "skills/demake/tools"))
import build
a = argparse.ArgumentParser(); a.add_argument("consoles", nargs="*", default="gb gbc nes sms gg md sfc".split()); a.add_argument("--art", action="store_true"); a.add_argument("--out", default=str(ROOT)); o = a.parse_args()
if o.art or not (HERE / "gen").exists():
    for s in ("small", "big"): subprocess.run([sys.executable, ROOT / f"bake/{s}.py"], check=True)
def one(x):
    art = HERE / "gen" / {"sfc": "snes"}.get(x, x); rom = Path(o.out) / f"2048.{'gen' if x == 'md' else x}"
    build.build(rom, [HERE / "rules.c", HERE / ("big.c" if x in ("md", "sfc") else "small.c"), *sorted(art.glob("*.c"))], [art], "2048", True); return f"{rom.name}: {rom.stat().st_size // 1024} KB"
with ThreadPoolExecutor(7) as pool: print("\n".join(pool.map(one, o.consoles)))
