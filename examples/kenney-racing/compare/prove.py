"""Plays the finished ROM and the original with the same button presses and measures how far apart they are.

    python compare/prove.py            needs mGBA (see gbarun.py), Node and compare/fetch.sh run once

For every drive in runs/: the ROM is played in mGBA, the keys it really used are read back from its memory, and
those same keys are given to the original's own physics code. Writes out/proof.json.
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; OUT = HERE.parent / "out"; OUT.mkdir(exist_ok=True)
sys.path[:0] = [str(HERE), str(HERE / "../../../skills/demake/tools")]
import gbarun, inputs, score
ROM = HERE.parent / "gba/target/thumbv4t-none-eabi/release/kenney_racing"
Q = 65536; LINE = 9.99 * .75 / 2; TICKS = 3600
NAMES = "tick steer gas x z heading speed drift vx vz hit state lap now last best lines marks stages".split()

def crossings(x, z): return [i for i in range(1, len(z)) if z[i-1] < LINE <= z[i] and x[i] > 0]

def prove(name):
    drive = json.loads((HERE / f"runs/{name}.json").read_text()); script = OUT / f"{name}.txt"; script.write_text(inputs.script(drive))
    rows = np.array(gbarun.run(ROM, TICKS + 90, OUT / name, script, telemetry=True, timeout=60)); t = {n: rows[:, i + 1] for i, n in enumerate(NAMES)}
    race = (t["state"] == 1) & (t["tick"] >= 1) & (rows[:, 0] > 64); step = np.diff(t["tick"][race]); late = int((step == 0).sum() + (step > 1).sum())
    r = {n: v[race][:TICKS] for n, v in t.items()}; assert r["tick"][0] == 1, "missed the start"
    first = int(r["tick"][0]); keys = [[0, 0]] * (first - 1) + np.stack([r["steer"], r["gas"]], 1).tolist()
    used, trace = OUT / f"{name}.keys.json", OUT / f"{name}.original.json"; used.write_text(json.dumps(keys))
    subprocess.run(["node", str(HERE / "original.mjs"), str(used), str(trace)], check=True)
    o = json.loads(trace.read_text())[first - 1:]; g = lambda k: np.array([p[k] for p in o])
    # The yardstick: the original against itself, with the same keys pressed 1, 2 and 3 ticks later.
    own = []
    for late_by in (1, 2, 3):
        a, b = OUT / f"{name}.late{late_by}.json", OUT / f"{name}.late{late_by}.trace.json"; a.write_text(json.dumps([[0, 0]] * late_by + keys))
        subprocess.run(["node", str(HERE / "original.mjs"), str(a), str(b)], check=True); s = json.loads(b.read_text())[first - 1 + late_by:]
        own.append([np.hypot(p["x"] - q["x"], p["z"] - q["z"]) for p, q in zip(s, o)])
    pc = score.model(keys)[first - 1:]; same = bool((np.round(pc[:, :2] * Q).astype(int) == np.stack([r["x"], r["z"]], 1)).all())
    x, z = r["x"] / Q, r["z"] / Q; gap = np.hypot(x - g("x"), z - g("z"))
    turn = (r["heading"] / Q * 2 * np.pi - g("heading") + np.pi) % (2 * np.pi) - np.pi
    a, b = crossings(g("x"), g("z")), crossings(x, z)
    return dict(name=name, ticks=len(x), late_frames=late, lines_mean=round(float(r["lines"].mean()), 1), lines_max=int(r["lines"].max()), rom_equals_pc_model=same,
        path_gap_mean=round(float(gap.mean()), 3), path_gap_first_5s=round(float(gap[:300].mean()), 3), path_gap_max=round(float(gap.max()), 2),
        original_vs_itself_mean=round(float(np.mean(own)), 3), original_vs_itself_max=round(float(np.max(own)), 2),
        speed_gap_max=round(float(abs(r["speed"] / Q - g("speed")).max()), 5), heading_gap_max_degrees=round(float(np.degrees(abs(turn)).max()), 3),
        crossings_original=a, crossings_gba=b), (g("x").tolist(), g("z").tolist(), x.tolist(), z.tolist())

if __name__ == "__main__":
    names = sorted(p.stem for p in (HERE / "runs").glob("*.json") if ".trace" not in p.name)
    with ThreadPoolExecutor(5) as pool: res = list(pool.map(prove, names))
    for r, _ in res: print(f"{r['name']:6} late {r['late_frames']}  lines {r['lines_mean']}/{r['lines_max']} of 228  path gap mean {r['path_gap_mean']} max {r['path_gap_max']} (original vs itself {r['original_vs_itself_mean']}, {r['original_vs_itself_max']})  heading max {r['heading_gap_max_degrees']} deg  speed max {r['speed_gap_max']}  ROM=PC {r['rom_equals_pc_model']}  line crossings {r['crossings_original']} vs {r['crossings_gba']}")
    m = [r for r, _ in res]; n = sum(r["ticks"] for r in m)
    total = dict(drives=len(m), frames=n, late_frames=sum(r["late_frames"] for r in m), cpu_mean=round(np.mean([r["lines_mean"] for r in m]) / 228, 3), cpu_max=round(max(r["lines_max"] for r in m) / 228, 3),
        path_gap_mean=round(float(np.mean([r["path_gap_mean"] for r in m])), 3), path_gap_max=max(r["path_gap_max"] for r in m), original_vs_itself_mean=round(float(np.mean([r["original_vs_itself_mean"] for r in m])), 3), original_vs_itself_max=max(r["original_vs_itself_max"] for r in m), heading_gap_max_degrees=max(r["heading_gap_max_degrees"] for r in m), speed_gap_max=max(r["speed_gap_max"] for r in m), rom_equals_pc_model=all(r["rom_equals_pc_model"] for r in m))
    (OUT / "proof.json").write_text(json.dumps(dict(total=total, drives=m), indent=1)); (OUT / "paths.json").write_text(json.dumps({r["name"]: p for r, p in res})); print(json.dumps(total))
