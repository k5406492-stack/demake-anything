#!/usr/bin/env python3
"""Draws the pictures for every console into gen/<console>/ and previews into out/art/.  python bake/art.py [consoles]      this project's, without a name"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(1, str(ROOT))
import gfx, make, samples, tiles

SCREEN = dict(gb=(160, 144), gbc=(160, 144), gg=(160, 144), sms=(256, 192), nes=(256, 240), md=(320, 224), snes=(256, 224))
PAPER, INK, EDGE, FIELD = (240, 240, 224), (32, 32, 64), (96, 96, 160), (112, 208, 96)
HERO = [(0, 0, 0), (32, 32, 64), (224, 80, 64), (255, 224, 176)]            # colour 0 is see-through


def text(img, words, x, y, colour):
    for i, c in enumerate(words):
        if c in gfx.GLYPHS: img[y:y + 7, x + i * 8 + 1:x + i * 8 + 6][gfx.GLYPHS[c] > 0] = colour


def hero():
    y, x = np.mgrid[:16, :16] - 7.5; r = np.hypot(x, y); a = np.zeros((16, 16, 4), np.uint8)
    a[r < 7.6] = (*HERO[1], 255); a[r < 6.4] = (*HERO[2], 255); a[(abs(x) > 1) & (abs(x) < 4) & (y > -4) & (y < 0)] = (*HERO[3], 255); return a


for con in sys.argv[1:] or [c for c in make.CONSOLES if c in SCREEN]:
    w, h = SCREEN[con]; img = np.empty((h, w, 3)); img[:] = PAPER; fx, fy = (w - 144) // 16 * 8, (h - 104) // 16 * 8 + (8 if h < 200 else 0)
    img[fy - 4:fy + 108, fx - 4:fx + 148] = EDGE; img[fy:fy + 104, fx:fx + 144] = FIELD; text(img, "SCORE", fx, 8, INK)
    bank = tiles.Bank(con); sx, sy = fx // 8 + 6, 1; page = tiles.picture(bank, img, palettes=2 if con not in ("sms", "gg") else 1, keep=[PAPER, INK, EDGE, FIELD])
    at = sy // 2 * (w // 16) + sx // 2 if con == "nes" else sy * page.w + sx                                      # whose colours the figures use
    pal = 0 if con in ("gb", "nes", "sms", "gg") else page.looks[at] & 7 if con == "gbc" else page.map[at] >> (13 if con == "md" else 10) & 3
    font = tiles.letters(bank, "0123456789", page.palettes[pal], INK, PAPER); figures = [tiles.entry(con, n, pal) for n in font.values()]; figures = [f[0] if isinstance(f, tuple) else f for f in figures]
    colours = HERO if tiles.SPECS[con]["bits"] == 2 else HERO + [HERO[0]] * 12; colours = [(255, 255, 255), (170,) * 3, (85,) * 3, (0,) * 3] if con == "gb" else colours
    sprites = tiles.Bank(con, reuse=False); tiles.sprite(sprites, hero(), colours)
    if con == "snes":                                                       # its sprites look into a sheet 16 tiles wide: a 16 x 16 one takes tiles 0, 1, 16 and 17
        d = bytes(sprites.data); sprites.data = bytearray(d[:64] + bytes(14 * 32) + d[64:])
    arrays = dict(tiles=bank, sprites=sprites, map=page.map, figures=figures, palettes=tiles.colours(page.palettes, con), hero_colours=tiles.colours([colours], con))
    if page.looks: arrays["looks"] = page.looks
    if con == "snes": t = np.arange(960) / 8000; arrays["blip"] = samples.brr(np.sin(2 * np.pi * 880 * t) * 20000 * (1 - t / t[-1]))
    tiles.write(ROOT / "gen" / con, con, arrays, dict(PAGE_W=page.w, PAGE_H=page.h, FIELD_X=fx, FIELD_Y=fy, SCORE_X=sx, SCORE_Y=sy))
    out = ROOT / "out/art"; out.mkdir(parents=True, exist_ok=True); Image.fromarray(page.preview).save(out / f"{con}.png"); print(f"{con}: {len(bank)} tiles, {len(page.palettes)} palettes")
