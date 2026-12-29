#!/usr/bin/env python3
"""The rules against the original on the PC, many games side by side:  python proof/many.py [--games 200] [--ticks 12000] [--seed 1] [--long]

Half of the runs come from the player that plays well (player.c), half are random keys. Every value the two have in common must be
equal after every tick. --long adds one run that goes past 99999 points, about an hour and a half of play."""
import argparse, itertools, json, os, random, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import prove
from prove import ROOT


def build_player():
    zig = os.environ.get("ZIG", "zig"); out = ROOT / "out/proof/player.exe"; out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([zig, "cc", "-O2", "-I", str(ROOT / "rules"), str(ROOT / "proof/player.c"), "-o", str(out)], check=True); return out


def mash(seed, ticks):
    r = random.Random(seed); out = ["B"]; held = 0; t = r.randint(1, 600 if seed % 5 == 0 else 200)
    if seed % 7 == 0: t += 1500                                       # long enough for the waiting dinosaur to stop blinking
    while len(out) < ticks:
        out += [f"K {held} 0"] * t; k = r.random(); t = r.randint(1, 60)
        held = 16 if k < .35 else 1 if k < .4 else 4 if k < .6 else 32 if k < .64 else 20 if k < .69 else 0
        if held: t = r.randint(1, 45)
        elif k < .72: out += ["K 0 0"] * 3 + ["P"]
    return out


def good(player, seed, ticks, sloppy):
    said = subprocess.run([str(player), str(seed), str(sloppy), str(ticks), "0", "0"], capture_output=True, text=True, check=True).stdout.split("\n")
    change = {int(f): int(k) for _, f, k in (l.split() for l in said if l.strip())}; held = 0; out = ["B"]
    for f in range(ticks): held = change.get(f, held); out.append(f"K {held} 0")
    return out


def compare(name, lines, trace, answer=None):
    """Streams both answers, so that long runs fit in memory."""
    f = ROOT / f"out/proof/{name}.txt"; f.write_text("\n".join(lines) + "\n", newline="\n"); bad, first, seen, before = 0, "", dict(ticks=0, crashes=0, nights=0, birds=0, best=0, fastest=0, clouds=0), None
    with open(f) as i, open(f) as j:
        a = subprocess.Popen([str(trace)], stdin=i, stdout=subprocess.PIPE, text=True); b = subprocess.Popen(prove.ORIGINAL, stdin=j, stdout=subprocess.PIPE, text=True)
        for n, (x, y) in enumerate(itertools.zip_longest(a.stdout, b.stdout)):
            if x is None or y is None: bad += 1; first = first or f"one stopped at line {n}"; break
            s = prove.state([int(w, 16) for w in x.split()[1:]]); o = {k: ([int(q) for q in v.split(",")] if "," in v else int(v)) for k, v in (p.split("=") for p in y.split())}
            wrong = [k for k in o if s[k] != o[k]]; bad += bool(wrong)
            if wrong and not first: first = f"line {n} ({lines[n]}): " + ", ".join(f"{k} {s[k]} / {o[k]}" for k in wrong[:5])
            seen["ticks"] += 1; seen["best"] = max(seen["best"], o["shown"]); seen["fastest"] = max(seen["fastest"], o["speed"]); seen["clouds"] = max(seen["clouds"], o["clouds"]); seen["birds"] += any(k & 3 == 2 for k in o["kind"])
            if before: seen["crashes"] += o["crashed"] > before["crashed"]; seen["nights"] += o["night"] > before["night"]
            before = o
        a.wait(); b.wait()
    f.unlink(); return name, bad, first, seen


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("--games", type=int, default=200); a.add_argument("--ticks", type=int, default=12000); a.add_argument("--seed", type=int, default=1); a.add_argument("--long", action="store_true"); o = a.parse_args()
    t = time.time(); trace, player = prove.rules_on_pc(), build_player()
    def one(n):
        if n < 0: return compare("long", good(player, 6, 340000, 0), trace)
        return compare(f"many{n}", mash(n, o.ticks) if n % 2 else good(player, n, o.ticks, (0, 10, 30, 60)[n // 2 % 4]), trace)
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 2)) as pool: got = list(pool.map(one, ([-1] if o.long else []) + list(range(o.seed, o.seed + o.games))))
    total = {k: (max if k in ("best", "fastest", "clouds") else sum)(g[3][k] for g in got) for k in got[0][3]}; bad = sum(g[1] for g in got)
    for name, n, first, _ in got:
        if n: print(f"{name}: {n} ticks differ, first at {first}")
    print(json.dumps(dict(runs=len(got), different=bad, **total)), f"{time.time() - t:.0f} s"); sys.exit(bool(bad))


if __name__ == "__main__": main()
