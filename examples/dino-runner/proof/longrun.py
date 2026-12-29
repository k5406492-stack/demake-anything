#!/usr/bin/env python3
"""One game on the ROM that goes past 99999 points, about 94 minutes of play:  python proof/longrun.py    (some minutes)"""
import sys
import many, prove
from prove import ROOT
import make, play
many.build_player(); trace = prove.rules_on_pc(); out = ROOT / "out/long"; out.mkdir(exist_ok=True, parents=True); frames = 340000; plan = prove.careful(6, frames, prove.first_frames("md", out), 0)[0]; names = {**prove.BUTTONS, prove.ACT: "A"}
rows = play.run(make.rom("md"), frames, out, keys={f: {names[k] for k in names if v & k} for f, v in plan.items()}, telemetry=True, shots=[frames - 30], timeout=3000)
states = [prove.state(r[1:], True) for r in rows]; states = [s for s in states if s["tick"]]; late = sum(b["tick"] != a["tick"] + 1 for a, b in zip(states, states[1:])); print("frames", len(states), "late", late, "busiest", max(s["load"] for s in states[2:]), "score", max(s["shown"] for s in states))
lines = ["B"] + [f"K {s['held']} {s['pressed']}" for s in states]; assert states[0]["tick"] == 1
import subprocess; bad = 0; p = subprocess.Popen(prove.ORIGINAL, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); import threading; threading.Thread(target=lambda: (p.stdin.write("\n".join(lines) + "\n"), p.stdin.close())).start(); next(p.stdout)
for s, l in zip(states, p.stdout):
    o = {k: ([int(q) for q in v.split(",")] if "," in v else int(v)) for k, v in (x.split("=") for x in l.split())}; bad += any(s[k] != o[k] for k in o)
print("ticks not as the original:", bad); sys.exit(bool(bad or late))
