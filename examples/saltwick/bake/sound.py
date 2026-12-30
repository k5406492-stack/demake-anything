#!/usr/bin/env python3
"""Takes the original's sounds to gen/md/sounds.c and .h:  python bake/sound.py     needs ref/ (python fetch_original.py) and ffmpeg

They are kept as recordings: signed bytes at 13,400 a second for the kit's plain sample player. The original's loudest sound is six times as loud as its
softest one; with eight bits the soft ones would drown in hiss, so that is evened out to about twice."""
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools"))
import samples

RATE, FROM, TO = 13400, ROOT / "ref/client/audio/sounds", ROOT / "gen/md"
NAMES = "loot hit1 hit2 hurt heal revive death firefox achievement kill1 kill2 noloot teleport chest npc npc-end".split()

if __name__ == "__main__":
    TO.mkdir(parents=True, exist_ok=True); text, head, at = [], [], 0
    for n in NAMES:
        a = samples.load(FROM / f"{n}.mp3", RATE); loud = np.abs(a); top = loud.max(); a = a[:np.nonzero(loud > top * .012)[0][-1] + 1]; a = a / top * top ** .4
        a[-60:] *= np.linspace(1, 0, 60); data = samples.pcm(a); label = "sound_" + {"firefox": "power"}.get(n, n).replace("-", "_"); at += len(data)
        text.append(samples.array(label, data, "md")); head.append(f"extern const unsigned char {label}[{len(data)}];")
    (TO / "sounds.c").write_text("/* Made by bake/sound.py. */\n" + "".join(text), newline="\n"); (TO / "sounds.h").write_text("/* Made by bake/sound.py. */\n" + "\n".join(head) + "\n", newline="\n"); print(f"{len(NAMES)} sounds, {at // 1024} KB")
