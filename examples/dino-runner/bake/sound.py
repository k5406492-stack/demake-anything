#!/usr/bin/env python3
"""The original's own three sounds, from the page they are kept in, as samples for the Mega Drive:  gen/md/sound.c. Needs ffmpeg."""
import base64, re, subprocess
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; RATE = 13267             # the sound driver's own rate, measured (the kit says 13.3 kHz)
page = (ROOT / "ref/index.html").read_text(encoding="utf-8"); c = ["/* Made by bake/sound.py. */\n"]; h = []
sounds = {}
for name, data in re.findall(r'id="offline-sound-(\w+)" src="data:audio/mpeg;base64,([^"]+)"', page):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], input=base64.b64decode(data), capture_output=True, check=True).stdout; sounds[name] = np.frombuffer(raw, np.float32)
louder = .95 / max(np.abs(a).max() for a in sounds.values()); print(f"all three {louder:.2f} times louder, so that the loudest just fits")
for name, a in sounds.items():
    a = a * louder; a = a[:np.flatnonzero(np.abs(a) > .008)[-1] + 1]
    v = np.round(a * 127).astype(int); v = np.pad(v, (0, -len(v) % 256))              # the driver wants whole pages of 256
    c.append(f"const unsigned char sound_{name}[{len(v)}] __attribute__((aligned(256))) = {{\n" + "".join("  " + ",".join(str(x & 255) for x in v[i:i + 32]) + ",\n" for i in range(0, len(v), 32)) + "};\n")
    h.append(f"extern const unsigned char sound_{name}[{len(v)}];\n"); print(f"{name}: {len(a) / RATE:.3f} s, {len(v)} bytes, peak {np.abs(a).max():.2f}")
(ROOT / "gen/md/sound.c").write_text("".join(c), newline="\n"); (ROOT / "gen/md/sound.h").write_text("".join(h), newline="\n")
