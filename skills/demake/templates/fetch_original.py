#!/usr/bin/env python3
"""Fetches the original game into ref/ at the exact commit this demake was made from."""
import subprocess
from pathlib import Path

URL = "https://github.com/OWNER/GAME"
COMMIT = "FULL_COMMIT_ID"
ref = Path(__file__).parent / "ref"
if not ref.exists():
    subprocess.run(["git", "clone", "--no-checkout", URL, str(ref)], check=True)
subprocess.run(["git", "-C", str(ref), "checkout", "--quiet", "--detach", COMMIT], check=True)
print("original at", COMMIT)
