#!/usr/bin/env python3
"""Turns music/*.txt into data for every console, in gen/<console>/.  python bake/music.py [consoles]      this project's, without a name

How to write a tune, or take one from a MIDI file: python tools/tune.py --help"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
import make, tune

if __name__ == "__main__":
    try:
        tunes = tune.load(ROOT / "music")
        for con in sys.argv[1:] or make.CONSOLES: print(f"{con}: {', '.join(t.label for t in tunes) or 'no tunes'}, {tune.write(ROOT / 'gen' / con, con, tunes)} bytes")
    except (ValueError, OSError) as e: sys.exit(str(e))
