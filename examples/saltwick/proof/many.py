#!/usr/bin/env python3
"""The rules on this computer against the original, for a long time:  python proof/many.py [--runs 40] [--minutes 25] [--seed 1000]

After every tick it compares everything there is to know: all people and animals with their places, pictures, frames and targets, all things that lie
about, the numbers that float up, and what the original's server knows. That is 200 to 1,800 numbers; both programs mix them into one, and the mixes
must be the same. Now and then the power goes off. Results: proof/many.json. If one differs, it shows the first number that does."""
import argparse, json, os, random, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "proof"), str(ROOT / "tools"), str(ROOT)]
import prove

WON = {**prove.REACH, "the achievement hunter": prove.won(13), "the achievement shield": prove.won(15)}


def style(number): return 4 if number % 2 else number // 2 % 4


def lines_for(number, seed, ticks):
    """A long game, with the power off every ten minutes or so, in the middle of something."""
    if style(number) == 3:                                    # buttons for no reason
        out = []; rng = random.Random(seed)
        while len(out) < ticks: got = prove.by_player(1, rng.random(), 36000); out += ["P" if out else "B"] + got[1:rng.randint(9000, 36000)]
        return out
    said = subprocess.run([str(ROOT / "out/proof/player.exe"), str(seed), str(style(number)), str(ticks), "0", "36000"], capture_output=True, text=True, check=True).stdout; plan, off = {}, set()
    for l in said.splitlines():
        _, t, k = map(int, l.split())
        if k < 0: off.add(t); plan[t] = 0
        else: plan[t] = k
    out, held = ["B"], 0
    for t in range(ticks):
        if t in off: out.append("P"); held = 0
        now = plan.get(t, held); out.append(f"K {now} {now & ~held}"); held = now
    return out


def ask(program, lines): return subprocess.run([str(c) for c in program], input="\n".join(lines) + "\n", capture_output=True, text=True, cwd=ROOT)


def one(job):
    number, seed, ticks, trace = job; lines = lines_for(number, seed, ticks); a, b = ask([*prove.ORIGINAL, "deep"], lines), ask([trace, "deep"], lines); r = dict(ticks=len(lines), first="")
    x, y = a.stdout.split("\n"), b.stdout.split("\n"); bad = next((i for i in range(len(lines)) if i >= len(x) or i >= len(y) or not x[i] or x[i].split("deep=")[-1] != str(int(y[i].split("deep=")[-1] or -1))), None)
    if bad is not None or a.returncode or b.returncode:
        r["first"] = f"line {bad}: {a.stderr[-300:]} {b.stderr[-300:]}"
        if bad is not None:
            some = lines[:bad + 1] + ["D"]; p, q = (ask(c, some).stdout.split("\n") for c in ([*prove.ORIGINAL, "deep"], [trace, "deep"])); p, q = p[len(some) - 1].split()[1:], q[len(some) - 1].split()[1:]
            k = next((i for i, (u, v) in enumerate(zip(p, q)) if int(u) & 0xffffffff != int(v)), min(len(p), len(q))); r["first"] += f" number {k} of {len(p)}/{len(q)}: original {p[max(0, k - 3):k + 3]}, rules {q[max(0, k - 3):k + 3]}"
    seen = prove.ask(trace, lines); r["reached"] = [n for n, f in WON.items() if any(f(s) for s in seen)]; r["trouble"] = max(s["trouble"] for s in seen); return r


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("--runs", type=int, default=40); a.add_argument("--minutes", type=int, default=25); a.add_argument("--seed", type=int, default=1000); o = a.parse_args()
    trace = prove.rules_on_pc(); prove.build_player()
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 4)) as pool: got = list(pool.map(one, [(n, o.seed + n, o.minutes * (9000 if n in (1, 3, 5, 7, 9, 11, 13, 15) else 3600), trace) for n in range(o.runs)]))        # eight of the adventurers go on for longer: the skeleton king takes his time
    bad = [(n, r["first"]) for n, r in enumerate(got) if r["first"]]; unseen = [n for n in WON if not any(n in r["reached"] for r in got)]; trouble = max(r["trouble"] for r in got); ticks = sum(r["ticks"] for r in got)
    print(f"{o.runs} games, {ticks:,} ticks ({ticks / 216000:.1f} hours): {len(bad)} not as the original"); [print(f"     game {n}: {t}") for n, t in bad[:5]]; [print(f"     never seen: {n}") for n in unseen]
    if trouble: print(f"     a list was too short: {trouble}")
    good = not (bad or unseen or trouble); (ROOT / "proof/many.json").write_text(json.dumps(dict(seed=o.seed, games=o.runs, ticks=ticks, different=len(bad), never_seen=unseen), indent=1) + "\n", newline="\n"); print("PASSED" if good else "FAILED"); sys.exit(not good)
