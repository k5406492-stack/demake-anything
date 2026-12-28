#!/usr/bin/env python3
"""Fetches the original game into ref/ at the exact commit this demake was made from."""
import subprocess
from pathlib import Path

URL = "https://github.com/gabrielecirulli/2048"
COMMIT = "478b6ec346e3787f589e4af751378d06ded4cbbc"
ref = Path(__file__).parent / "ref"
if not ref.exists():
    subprocess.run(["git", "clone", "--no-checkout", URL, str(ref)], check=True)
subprocess.run(["git", "-C", str(ref), "checkout", "--quiet", "--detach", COMMIT], check=True)
print("original at", COMMIT)
