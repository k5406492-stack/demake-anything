#!/usr/bin/env python3
"""Tests the test: breaks one rule at a time in a copy of the sim and checks that proof/pc.js notices."""
import shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BREAKS = {
    "a 4 one time in eight, not ten": ("3_865_470_566", "3_758_096_384"),
    "a merged tile may merge again": ("&& !merged[n]", ""),
    "tiles taken from the wrong side": ("if dx == 1 { 3 - a } else { a }", "a"),
    "winning at 1024": ("e + 1 == 11", "e + 1 == 10"),
    "score counts the old tile": ("self.score += 1 << (e + 1)", "self.score += 1 << e"),
    "a tile appears after a move that moved nothing": ("if !moved {", "if false {"),
    "the last rows are not checked for a match": ("i < 12 &&", "i < 8 &&"),
    "play goes on after a win": ("self.over || (self.won && !self.keep_playing)", "self.over"),
    "a lost game is kept through power off": ("if !self.over {", "if true {"),
    "merges are drawn as slides": ("i, i, Kind::Merged", "i, i, Kind::Slide"),
}

def one(job):
    n, (name, (old, new)) = job
    work = ROOT / "sim" / "target" / f"mutant{n}"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(ROOT / "sim", work, ignore=shutil.ignore_patterns("target"))
    lib = work / "src" / "lib.rs"
    text = lib.read_text()
    assert text.count(old) == 1, f"{name}: the text to break is there {text.count(old)} times"
    lib.write_text(text.replace(old, new))
    subprocess.run(["cargo", "build", "-q", "--release", "--features", "host"], cwd=work, check=True)
    r = subprocess.run(["node", ROOT / "proof" / "pc.js", "40", "77", work / "target" / "release" / "trace"], capture_output=True, text=True)
    return name, r.returncode != 0 and '"different"' in r.stdout or "sim failed" in r.stderr

with ThreadPoolExecutor(4) as pool:
    results = list(pool.map(one, enumerate(BREAKS.items())))
for name, caught in results:
    print(("caught  " if caught else "MISSED  ") + name)
sys.exit(not all(c for _, c in results))
