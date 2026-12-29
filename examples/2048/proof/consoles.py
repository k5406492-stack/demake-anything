#!/usr/bin/env python3
"""Plays the finished ROM of each new console with no window, gives the keys it really used to the original, and compares every frame.

    python proof/consoles.py [gb gbc nes sms gg md sfc] [--mash 8] [--play 2]

It also checks that the keys the ROM used are the keys that were pressed, that a saved game survives power off, and that no frame is late.
"""
import argparse, json, os, struct, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(1, str(ROOT.parents[1] / "skills/demake/tools"))
import play

ALL = "gb gbc nes sms gg md sfc".split()
a = argparse.ArgumentParser(); a.add_argument("consoles", nargs="*", default=ALL); a.add_argument("--roms", default=str(ROOT)); a.add_argument("--mash", type=int, default=8); a.add_argument("--play", type=int, default=2)
a.add_argument("--frames", type=int, default=3600); a.add_argument("--first", type=int, default=1); a.add_argument("--verbose", action="store_true"); a.add_argument("--out", help="also write the results to this .json"); o = a.parse_args()
work = ROOT / "out/runs"; work.mkdir(parents=True, exist_ok=True)
# The plan is written in the pad's names. New game and keep going lie elsewhere where there is no START or no A.
BUTTONS = {"sms": {"START": "1", "A": "2"}}
BITS = dict(UP=1, RIGHT=2, DOWN=4, LEFT=8, START=16, A=32)


def words(b, big):
    """The game's own block of memory as the ten numbers that proof/original.js gives."""
    tick, score, best, seed, gain, draws = struct.unpack_from((">" if big else "<") + "6I", b); actions, flags, shown, load = b[40:44]; cells, total = [0] * 3, 0
    for i, c in enumerate(b[24:40]): cells[i // 6] |= c << i % 6 * 5
    for what, move in zip(b[44:44 + shown], b[76:76 + shown]):
        v = what & 31 | move << 5 | what >> 5 << 13; k = (v + 1) * 0x9e3779b1 & 0xffffffff; r = v % 31; total += k << r | k >> 32 - r if r else k
    return tick, actions, load, " ".join(map(str, [*cells, score, best, flags, seed, draws, total & 0xffffffff, gain]))


def pad(path):
    """The keys to hold, without what no pad can do: up and down at once, or left and right."""
    return {f: k - ({"DOWN"} if "UP" in k else set()) - ({"LEFT"} if "RIGHT" in k else set()) for f, k in play.parse_input(path).items()}


def planned(keys):
    """{frame: actions that begin on it}"""
    held, out = set(), {}
    for f in sorted(keys): new = keys[f] - held; held = keys[f]; out[f] = sum(BITS.get(k, 0) for k in new)
    return {f: v for f, v in out.items() if v}


def chain(job):
    """One cartridge: two runs with the power off in between, the save carried over."""
    console, kind, seed, frames, lags = job; name = f"{console}-{kind}{seed}"; rom = Path(o.roms) / f"2048.{'gen' if console == 'md' else console}"; big = play.CONSOLES[play.console(rom)][2]
    subprocess.run(["node", ROOT / "proof/plan.js", kind, str(seed), str(frames), "2", work / name, *map(str, lags), "2", "1"], check=True)
    save = work / f"{name}.sav"; save.unlink(missing_ok=True); commands, got, late, load, unseen, pressed = [], [], 0, [], 0, 0
    for r in range(2):
        held = pad(f"{work / name}-{r}.txt"); keys = {f: {BUTTONS.get(console, {}).get(k, k) for k in ks if console != "sms" or k in BITS} for f, ks in held.items()}
        rows = [(f, *words(b, big)) for f, b in play.run(rom, frames, work / f"{name}-{r}", telemetry=True, raw=True, keys=keys, save=save, shots=(frames - 1,))]; rows = [x for x in rows if x[1]]
        start = rows[0][0]; down = [k for f, k in sorted(held.items()) if f <= start][-1:] or [set()]        # what is held while the game starts counts as pressed then
        plan = planned({start: down[0], **{f: k for f, k in held.items() if f > start}})
        commands.append("R" if r else "B 8264"); got.append(None); before = None; used = {}; where, times = [], []
        if rows[0][1] > 1: commands.append(f"K {rows[0][1] - 1} 0"); got.append(None)
        for f, tick, actions, lines, state in rows:
            if before is not None and tick == before: late += 1; where.append((f, tick, tick - max((t for t in times if t <= tick), default=0))); continue
            if before is not None and tick != before + 1: commands.append(f"K {tick - before - 1} 0"); got.append(None); late += 1       # caught up within one frame; if a key was lost with it, the states differ from here on
            commands.append(f"K 1 {actions}"); got.append(state); before = tick
            if actions: times.append(tick)
            if tick > 2: load.append(lines)
            if actions: used[f] = actions
        if where and o.verbose: print(f"{name}, run {r}: late (frame, tick, ticks since a key) {where[:12]}")
        # The same keys in the same order, each within four frames unless others are waiting. Keys that go down together are used one per frame.
        want = [(f, 1 << b) for f, v in plan.items() for b in range(6) if v >> b & 1]; have = list(used.items())
        for n in range(len(want)):                                              # two keys pressed in one frame may arrive in either order
            m = n + 1
            while m < len(want) and want[m][0] == want[n][0]: m += 1
            group = [v for _, v in want[n:m]]
            if m - n > 1 and (n == 0 or want[n - 1][0] != want[n][0]) and sorted(v for _, v in have[n:m]) == group: want[n:m] = [(want[n][0], v) for _, v in have[n:m]]
        pressed += len(want); free = 0
        for n, ((f, v), (g, u)) in enumerate(zip(want, have)):
            if not unseen and (v != u or not 0 <= g - max(f, free) <= 4): print(f"{name}, run {r}: pressed {want[max(n - 2, 0):n + 3]}, used {have[max(n - 2, 0):n + 3]}")
            unseen += v != u or not 0 <= g - max(f, free) <= 4; free = g
        unseen += abs(len(want) - len(have))
    text = "\n".join(commands) + "\n"; (work / f"{name}.keys").write_text(text)
    original = subprocess.run(["node", ROOT / "proof/replay.js"], input=text, capture_output=True, text=True, check=True).stdout.split("\n")[:-1]; assert len(original) == len(got)
    bad = [i for i, g in enumerate(got) if g is not None and g != original[i]]
    if bad: print(f"{name}: first difference at line {bad[0]}, {commands[bad[0]]}\n  original {original[bad[0]]}\n  ROM      {got[bad[0]]}")
    w = [[int(v) for v in l.split()] for l in original]; starts = lambda bit: sum(1 for p, q in zip(w, w[1:]) if q[5] & bit and not p[5] & bit)
    return dict(console=console, frames=len(load), presses=pressed, different=len(bad), wrong=unseen, late=late, load=max(load), lost=starts(1), won=starts(2), kept=starts(4), tile=2 ** max(v[j] >> 5 * k & 31 for v in w for j in range(3) for k in range(6)), best=max(v[4] for v in w))


def lag(console):
    save, got = work / f"{console}-probe.sav", []; save.unlink(missing_ok=True); rom = Path(o.roms) / f"2048.{'gen' if console == 'md' else console}"
    for _ in range(2): f, b = play.run(rom, 300, work / f"{console}-probe", telemetry=True, raw=True, save=save)[-1]; got.append(f - words(b, play.CONSOLES[play.console(rom)][2])[0])
    return got


t = time.time()
with ThreadPoolExecutor(min(18, os.cpu_count())) as pool:
    lags = dict(zip(o.consoles, pool.map(lag, o.consoles)))
    jobs = [(c, "play", o.first + i, 3 * o.frames, lags[c]) for c in o.consoles for i in range(o.play)] + [(c, "mash", o.first + i, o.frames, lags[c]) for c in o.consoles for i in range(o.mash)]
    jobs.sort(key=lambda j: (j[0] != "sfc", j[1] != "play")); results = list(pool.map(chain, jobs))
table, fine = {}, True
for c in o.consoles:
    g = [r for r in results if r["console"] == c]; s = lambda k: sum(r[k] for r in g)
    table[c] = {"minutes": round(s("frames") / play.CONSOLES["." + c][1] / 60, 1), "frames compared": s("frames"), "keys pressed": s("presses"), "games lost": s("lost"), "games won": s("won"), "kept going": s("kept"), "power cycles": len(g), "highest tile": max(r["tile"] for r in g),
                "frames different from the original": s("different"), "wrong keys": s("wrong"), "late frames": s("late"), "busiest frame, lines": max(r["load"] for r in g)}
    fine &= not (s("different") or s("late") or s("wrong")) and (not o.play or s("won") > 0); print(c, json.dumps(table[c]))
if o.out: Path(o.out).write_text(json.dumps(table, indent=1) + "\n", newline="\n")
print(f"took {time.time() - t:.0f} s", file=sys.stderr); sys.exit(not fine)
