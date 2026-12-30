#!/usr/bin/env python3
"""Builds the game:  python make.py [consoles]    for every console of this project, unless you name some. ROMs go to out/.

The pictures and the music must be there first: python bake/art.py, python bake/music.py"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent; sys.path.insert(0, str(ROOT / "tools"))
import build, mkgba

NAME, TITLE, SAVES = "saltwick", "SALTWICK", True
CONSOLES = ['md']
END = dict(snes="sfc", md="gen")                                          # file names that differ from the console's
MAIN = dict(md="md", snes="snes")


def rom(x): return ROOT / f"out/{NAME}.{END.get(x, x)}"


def one(x, art=None, to=None):
    """art and to: other folders than gen/ and out/, for a trial (proof/music.py builds the voices one by one)."""
    to = to or rom(x)
    try:
        if x == "gba":
            if subprocess.run(["cargo", "build", "--release"], cwd=ROOT / "gba", env=dict(os.environ, ZIG=build.zig() or "zig", GEN=str(art or ROOT / "gen/gba"))).returncode: return False, "gba: cargo failed (see above)"
            to.parent.mkdir(parents=True, exist_ok=True); mkgba.convert(ROOT / "gba/target/thumbv4t-none-eabi/release/game", to, TITLE); said = ""
        else:
            art, main = art or ROOT / "gen" / x, ROOT / MAIN.get(x, "gbdk")
            if not art.exists(): return False, f"{x}: no pictures yet. Run python bake/art.py"
            said = build.build(to, [*sorted((ROOT / "rules").glob("rules*.c")), *sorted(main.glob("*.c")), *sorted(art.glob("*.c")), *sorted(art.glob("*.it"))], [ROOT / "rules", ROOT / "common", ROOT / "gen", main, art], TITLE, SAVES)
    except (RuntimeError, OSError, ValueError) as e: return False, f"{x}: {e}"
    said = "\n".join(l for l in (said or "").splitlines() if not l.rstrip().endswith(".c:"))
    return True, f"{x}: {to.relative_to(ROOT)}, {to.stat().st_size // 1024} KB" + (f"\n{said}" if said else "")


if __name__ == "__main__":
    with ThreadPoolExecutor(8) as pool: got = list(pool.map(one, sys.argv[1:] or CONSOLES))
    print("\n".join(t for _, t in got)); sys.exit(not all(ok for ok, _ in got))
