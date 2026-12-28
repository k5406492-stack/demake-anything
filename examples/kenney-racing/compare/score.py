"""Scores the fixed-point driving model against the original's recorded runs. No emulator needed."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; EXE = HERE / "../sim/target/release" / ("trace.exe" if sys.platform == "win32" else "trace")
def model(keys):
    out = subprocess.run([str(EXE)], input="\n".join(f"{x} {z}" for x, z in keys), capture_output=True, text=True, check=True).stdout
    return np.array([[int(v) for v in l.split()] for l in out.splitlines()]) / 65536
if __name__ == "__main__":
    allm = []
    runs = sorted(f for f in (HERE / "runs").glob("*.json") if ".trace" not in f.name)
    for f in runs:
        f = f.with_suffix(".trace.json")
        if not f.exists(): subprocess.run(["node", str(HERE / "original.mjs"), str(f).replace(".trace", ""), str(f)], check=True)
        ref = json.loads(f.read_text()); keys = json.loads(Path(str(f).replace(".trace", "")).read_text())
        m = model(keys); r = np.array([[p["x"], p["z"], p["speed"], p["drift"]] for p in ref])
        e = np.hypot(m[:, 0] - r[:, 0], m[:, 1] - r[:, 1]); allm.append(e.mean())
        L = 0.5 * 9.99 * .75
        lap = lambda z, x: [i for i in range(1, len(z)) if z[i-1] < L <= z[i] and x[i] > 0]
        print(f"{f.name[:5]}  path gap mean {e.mean():.2f} max {e.max():.2f} at5s {e[299]:.2f}   speed gap max {abs(m[:,3]-r[:,2]).max():.4f}  drift gap mean {abs(m[:,6]-r[:,3]).mean():.4f}   line crossings original {lap(r[:,1],r[:,0])} demake {lap(m[:,1],m[:,0])}")
    print(f"average gap {np.mean(allm):.2f} world units over {len(allm)} one-minute runs (the car is about 1.2 long)")
