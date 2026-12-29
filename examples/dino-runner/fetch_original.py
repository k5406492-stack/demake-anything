#!/usr/bin/env python3
"""Fetches the original game into ref/ at the exact commit this demake was made from."""
import subprocess
from pathlib import Path

URL = "https://github.com/wayou/t-rex-runner"
COMMIT = "5455bfa408ec6b707c7300ff194b7390733a766d"
ref = Path(__file__).parent / "ref"
if not ref.exists():
    subprocess.run(["git", "clone", "--no-checkout", URL, str(ref)], check=True)
subprocess.run(["git", "-C", str(ref), "checkout", "--quiet", "--detach", COMMIT], check=True)
print("original at", COMMIT)
