#!/usr/bin/env python3
"""Checks that everything needed to build and test a GBA game is here, and says how to get what is not.  python doctor.py"""
import importlib.util, os, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import gbarun

def says(*cmd):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired): return ""

CHANNEL = next(l.split('"')[1] for l in (Path(__file__).parent / "../templates/gba/rust-toolchain.toml").read_text().splitlines() if l.startswith("channel"))
def mgba():
    try: return gbarun.find_mgba(None)
    except (SystemExit, Exception): return ""
CHECKS = [
    ("Rust", bool(shutil.which("cargo")), "install from https://rustup.rs"),
    (f"Rust {CHANNEL}", CHANNEL in says("rustup", "toolchain", "list"), f"rustup toolchain install {CHANNEL} --component rust-src"),
    ("mGBA 0.11 or newer", bool(mgba()), "download from https://mgba.io/downloads.html, then set MGBA to the full path of the program"),
    ("numpy", importlib.util.find_spec("numpy") is not None, "python -m pip install numpy"),
    ("Pillow", importlib.util.find_spec("PIL") is not None, "python -m pip install pillow"),
    ("git", bool(shutil.which("git")), "install from https://git-scm.com"),
]
if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
    CHECKS.append(("xvfb (no display here)", bool(shutil.which("xvfb-run")), "install the xvfb package"))
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chrome") or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OPTIONAL = [("Node.js, to run a web game's own code", bool(shutil.which("node")), "install from https://nodejs.org"), ("Chrome, for pictures of a web game", Path(CHROME).exists() or bool(shutil.which(CHROME)), "install it, or set CHROME to the browser")]
bad = 0
for name, ok, fix in CHECKS:
    print(("ok       " if ok else "MISSING  ") + name + ("" if ok else f"  ->  {fix}")); bad += not ok
for name, ok, fix in OPTIONAL: print(("ok       " if ok else "optional ") + name + ("" if ok else f"  ->  {fix}"))
sys.exit(bool(bad))
