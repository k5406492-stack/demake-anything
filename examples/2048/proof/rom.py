#!/usr/bin/env python3
"""Plays the finished ROM in the emulator, then gives the keys it really used to the original and to the sim, and compares.

    python proof/rom.py [--rom out/2048.gba] [--mash 24] [--play 6]
"""
import argparse, json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gbarun

a = argparse.ArgumentParser(); a.add_argument("--rom", default=str(ROOT / "out/2048.gba")); a.add_argument("--mash", type=int, default=24); a.add_argument("--play", type=int, default=6)
a.add_argument("--frames", type=int, default=3600); a.add_argument("--first", type=int, default=1); o = a.parse_args()
work = ROOT / "out/runs"; work.mkdir(parents=True, exist_ok=True)
signed = lambda v: v & 0xffffffff

def lag():
    """How many frames pass before the first tick: with an empty cartridge, then with a saved game."""
    save, got = work / "probe.sav", []; save.unlink(missing_ok=True)
    for _ in range(2): r = gbarun.run(o.rom, 30, work / "probe", telemetry=True, save=save)[-1]; got.append(r[0] - 1 - r[1])
    return got

def chain(job):
    """One cartridge: a few runs with the power off in between, the save carried over."""
    kind, seed, runs, frames = job; name = f"{kind}{seed}"
    subprocess.run(["node", ROOT / "proof/plan.js", kind, str(seed), str(frames), str(runs), work / name, *map(str, LAGS)], check=True)
    save = work / f"{name}.sav"; save.unlink(missing_ok=True); commands, rom, late, load, first, saving = [], [], [], [], [], []
    for r in range(runs):
        rows = gbarun.run(o.rom, frames, work / f"{name}-{r}", work / f"{name}-{r}.txt", telemetry=True, save=save, shots=(frames - 1,))
        rows = [x for x in rows if x[1]]                                      # before the first tick there is nothing
        assert rows[0][1] <= 2, "the first ticks are missing"
        commands.append("R" if r else "B 8264"); rom.append(None)               # 0x2048
        if rows[0][1] == 2: commands.append("K 1 0"); rom.append(None)
        for before, x in zip([None] + rows, rows):
            commands.append(f"K 1 {x[2]}"); rom.append(" ".join(str(signed(v)) for v in x[3:13]))
            late.append(before is not None and x[1] != before[1] + 1); (load if before else first).append(x[-1])
            if before: saving.append(x[14] - x[13])
    text = "\n".join(commands) + "\n"; (work / f"{name}.keys").write_text(text)
    ask = lambda *cmd: subprocess.run(cmd, input=text, capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
    original, sim = ask("node", ROOT / "proof/replay.js"), ask(str(ROOT / "sim/target/release/trace"))
    assert len(original) == len(sim) == len(rom), "different lengths"
    bad = [i for i, r in enumerate(rom) if r is not None and r != original[i]]
    if bad: print(f"{name}: first difference at line {bad[0]}, {commands[bad[0]]}\n  original {original[bad[0]]}\n  ROM      {rom[bad[0]]}")
    words = [[int(v) for v in l.split()] for l in original]; over = [w[5] & 1 for w in words]; won = [w[5] >> 1 & 1 for w in words]
    ends = lambda v: sum(1 for p, q in zip(v, v[1:]) if q and not p)
    tile = max(max(w[j] >> 5 * k & 31 for j in range(3) for k in range(6)) for w in words)
    return dict(runs=runs, ticks=len(load) + len(first), saving=max(saving), presses=sum(1 for c in commands if c[0] == "K" and c != "K 1 0"), different=len(bad), sim_different=sum(1 for i, r in enumerate(rom) if r is not None and r != sim[i]),
                late=sum(late), load=load, lost=ends(over), won=ends(won), kept=ends([w[5] >> 2 & 1 for w in words]), tile=2 ** tile, best=max(w[4] for w in words))

LAGS = lag(); t = time.time(); jobs = [("mash", o.first + i, 2, o.frames) for i in range(o.mash)] + [("play", o.first + i, 2, 3 * o.frames) for i in range(o.play)]
with ThreadPoolExecutor(6) as pool: got = list(pool.map(chain, jobs))
total = lambda k: sum(g[k] for g in got); load = [v for g in got for v in g["load"]]
result = {"ROM runs": total("runs"), "minutes": round(total("ticks") / 59.7275 / 60, 1), "ticks compared": total("ticks"), "ticks with keys used": total("presses"), "games lost": total("lost"), "games won": total("won"),
          "kept going": total("kept"), "power cycles": sum(g["runs"] - 1 for g in got), "highest tile": max(g["tile"] for g in got), "highest best": max(g["best"] for g in got),
          "ticks different from the original": total("different"), "ticks different from the sim": total("sim_different"), "late frames": total("late"),
          "lines average": round(sum(load) / len(load), 1), "lines highest": max(load), "of which saving, highest": max(g["saving"] for g in got)}   # each run's first tick is left out: it holds the start-up work
print(json.dumps(result, indent=1)); print(f"took {time.time() - t:.0f} s", file=sys.stderr); sys.exit(bool(result["ticks different from the original"] or result["ticks different from the sim"] or result["late frames"] or (o.play and not result["games won"])))   # no win means the good player was out of step
