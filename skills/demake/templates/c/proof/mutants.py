#!/usr/bin/env python3
"""Does the proof notice a broken rule?  python proof/mutants.py    (after proof/prove.py, whose keys it uses)

Each line below breaks one rule in a copy of rules/rules.c. If the original still agrees with it, the runs never tested that rule:
play more, or add a player that goes there. Write one for every rule that matters."""
import shutil, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import prove
from prove import ROOT

BREAK = [("the right wall is one step early", "FIELD_W - 16", "FIELD_W - 17"),
         ("two points for one", "game.score++", "game.score += 2"),
         ("the best score is not kept", "game.best = saved ? saved->best : 0", "game.best = 0")]


def one(n):
    name, a, b = BREAK[n]; work = ROOT / f"out/proof/mutant{n}"; shutil.rmtree(work, ignore_errors=True); shutil.copytree(ROOT / "rules", work); f = work / "rules.c"; s = f.read_text(encoding="utf-8")
    if s.count(a) != 1: return name, f"cannot be made: {a!r} is there {s.count(a)} times"
    f.write_text(s.replace(a, b), encoding="utf-8"); trace = prove.rules_on_pc(work, work / "trace.exe"); r = dict(different=0, first="", gaps={})
    for keys in runs: lines = keys.read_text().splitlines(); prove.differ(prove.ask(trace, lines), right[keys], r)
    return name, r["different"]


runs = sorted((ROOT / "out/proof").glob("*/keys.txt")) or sys.exit("run proof/prove.py first")
with ThreadPoolExecutor(8) as pool: right = dict(zip(runs, pool.map(lambda f: prove.ask(prove.ORIGINAL, f.read_text().splitlines()), runs))); got = list(pool.map(one, range(len(BREAK))))
for name, n in got: print(f"{'caught' if n and isinstance(n, int) else 'MISSED'}   {name}" + (f"   ({n} states)" if isinstance(n, int) else f"   {n}"))
sys.exit(not all(n and isinstance(n, int) for _, n in got))
