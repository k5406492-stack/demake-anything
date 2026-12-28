"""Draws the game's lettering and title into sprite tiles."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; OUT = HERE / "../gba/gfx"; sys.path.insert(0, str(HERE / "../../../skills/demake/tools"))
import gfx
tall = lambda c: np.kron(gfx.GLYPHS[c], np.ones((2, 1), int))
logo = gfx.outlined(gfx.word("RACING", 4), 192, 32, 24, 2, (4, 5))
(OUT / "small.bin").write_bytes(gfx.font())
(OUT / "big.bin").write_bytes(b"".join(gfx.pack(gfx.outlined(tall(c), 8, 16, 1, 1, (1, 3))) for c in "0123456789:."))
(OUT / "logo.bin").write_bytes(b"".join(gfx.pack(logo[:, x:x+64]) for x in (0, 64, 128)))
