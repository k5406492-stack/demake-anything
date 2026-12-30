#!/usr/bin/env python3
"""Fetches the original game into ref/ at the exact commit this demake was made from."""
import subprocess
from pathlib import Path

URL = "https://github.com/mozilla/BrowserQuest"
COMMIT = "af32d247cac3495ca430d0effbb88dd5f3250b2c"
ref = Path(__file__).parent / "ref"
if not (ref / ".git").exists():
    subprocess.run(["git", "init", "--quiet", str(ref)], check=True)
    subprocess.run(["git", "-C", str(ref), "remote", "add", "origin", URL], check=True)
    subprocess.run(["git", "-C", str(ref), "fetch", "--depth", "1", "origin", COMMIT], check=True)        # 40 MB: only this one state of it
subprocess.run(["git", "-C", str(ref), "checkout", "--quiet", "--detach", COMMIT], check=True)
print("original at", COMMIT)
