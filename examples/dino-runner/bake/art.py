#!/usr/bin/env python3
"""Makes the pictures for the Mega Drive from the original's own sheet, at half its size, into gen/md/, and a preview into out/art/.

The original draws in blocks of 2 x 2 pixels, most of it, so half the size loses little: two by two pixels become one."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools"))
import gfx, tiles

A = np.array(Image.open(ROOT / "ref/assets/default_100_percent/100-offline-sprite.png").convert("RGBA")).astype(int)      # the one index.html loads
CLEAR, PAPER, INK, PALE, SOFT = range(5)                       # numbers in the palette. SOFT is the best score's ink, 8 parts in 10
LUMA = np.where(A[..., 3] == 0, -1, A[..., 0]); KIND = np.select([LUMA < 0, LUMA < 100, LUMA < 230], [CLEAR, INK, PALE], PAPER)
COLOURS = [(255, 0, 255), (255,) * 3, (73,) * 3, (219,) * 3, (109,) * 3]       # chosen from the 8 steps of grey there are


def half(x, y, w, h, px=0, py=0, thin=False):
    """A piece of the sheet at half size. px, py: the first column and row that count, so that the original's 2 x 2 blocks fall together.
    thin: keep lines one pixel wide, instead of asking for two pixels of the four."""
    k = np.full((h + 2, w + 2), CLEAR); k[:h, :w] = KIND[y:y + h, x:x + w]; k = k[py:, px:]; k = k[:(h - py + 1) // 2 * 2, :(w - px + 1) // 2 * 2]
    q = k.reshape(k.shape[0] // 2, 2, k.shape[1] // 2, 2).swapaxes(1, 2).reshape(k.shape[0] // 2, k.shape[1] // 2, 4); n = lambda c: (q == c).sum(-1); need = 1 if thin else 2
    out = np.full(q.shape[:2], CLEAR); out[n(PAPER) + n(INK) + n(PALE) >= 2] = PAPER; out[n(PALE) >= need] = PALE; out[n(INK) >= need] = INK; return out


DINO, DUCK = {0: 848, 44: 892, 88: 936, 132: 980, 220: 1068}, {264: 1112, 323: 1171}
pics = {}                                                      # name: picture
for p, x in DINO.items(): pics[f"DINO_{p}"] = half(x, 2, 44, 47, 0, 1)
for p, x in DUCK.items(): pics[f"DINO_{p}"] = half(x, 2, 59, 47, 1, 1)
for name, x, w, h, py in (("SMALL", 228, 17, 35, 1), ("LARGE", 332, 25, 50, 0)):
    for s in (1, 2, 3): pics[f"{name}_{s}"] = half(x + w * s * (s - 1) // 2, 2, w * s, h, 0, py)
for i in (0, 1): pics[f"BIRD_{i}"] = half(134 + 46 * i, 2, 46, 40)
pics["CLOUD"] = half(86, 2, 46, 14, thin=True)
for i, p in enumerate((140, 120, 100, 60, 40, 20, 0)): pics[f"MOON_{i}"] = half(484 + p, 2, 40 if i == 3 else 20, 40)
for i in (0, 1): pics[f"STAR_{i}"] = half(645, 2 + 9 * i, 9, 9, thin=True)
for i in (0, 1): pics[f"STAR_{i}"][pics[f"STAR_{i}"] > 0] = SOFT            # they fade with the moon, in a colour of their own
# At half size the original's lettering smears, and so does the arrow of its button. These are drawn new.
for i, c in enumerate("O123456789HI"): pics[f"FIGURE_{i}"] = np.where(gfx.GLYPHS[c] > 0, INK, CLEAR)
over = np.full((7, 93), CLEAR)
for i, c in enumerate("GAME OVER"):
    if c != " ": over[:, i * 11:i * 11 + 5][gfx.GLYPHS[c] > 0] = INK
pics["GAME_OVER"] = over
pics["RESTART"] = np.array([[{"#": INK, "o": PAPER, ".": CLEAR}[c] for c in r] for r in """
.################.
##################
########o#########
########oo########
####oooooooo######
###ooooooooo##oo##
###oo###oo####oo##
###oo###o#####oo##
###oo#########oo##
###oo#########oo##
###oo#########oo##
###oooooooooooo###
####ooooooooooo###
##################
##################
.################.""".split()])
ground = [np.vstack([half(2 + 600 * i, 54, 600, 1, thin=True), half(2 + 600 * i, 55, 600, 11, thin=True)]) for i in (0, 1)]     # 7 rows: the first is half of the original's first


def preview(names, k=6, wide=1300):
    rows, row, x = [], [], 0; show = lambda a: np.array([(150, 170, 200), *COLOURS[1:]], np.uint8)[a]
    for n in names:
        a = np.pad(show(pics[n]), ((1, 1), (1, 1), (0, 0)), constant_values=120)
        if x + a.shape[1] * k > wide: rows.append(row); row, x = [], 0
        row.append(a); x += a.shape[1] * k
    rows.append(row); out = []
    for r in rows: h = max(a.shape[0] for a in r); out.append(np.hstack([np.pad(a, ((0, h - a.shape[0]), (0, 0), (0, 0))) for a in r]))
    w = max(r.shape[1] for r in out); im = np.vstack([np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in out]); return Image.fromarray(np.kron(im, np.ones((k, k, 1), np.uint8)))


def main():
    out = ROOT / "out/art"; out.mkdir(parents=True, exist_ok=True); preview(pics).save(out / "md.png")
    Image.fromarray(np.array([(150, 170, 200), *COLOURS[1:]], np.uint8)[np.kron(np.vstack([g[:, i:i + 150] for g in ground for i in (0, 150)]), np.ones((8, 8), int))]).save(out / "ground.png")

    # Sprites: up to 4 x 4 tiles each. A wider picture is several, one after the other.
    bank = tiles.Bank("md", reuse=False); at, size, more, numbers = [], [], [], {}
    for name, p in pics.items():
        numbers["P_" + name] = len(at); h = -(-p.shape[0] // 8) * 8; w = -(-p.shape[1] // 8) * 8; full = np.zeros((h, w), int); full[:p.shape[0], :p.shape[1]] = p
        for x in range(0, w, 32):
            cut = full[:, x:x + 32]; rgba = np.array([(*c, 255) for c in COLOURS])[cut]; rgba[cut == CLEAR, 3] = 0
            at.append(tiles.sprite(bank, rgba, COLOURS)); size.append((cut.shape[1] // 8 - 1) << 2 | h // 8 - 1); more.append(int(x + 32 < w))

    # The ground: two pieces of 300 pixels are 75 tiles, so the odd piece starts in the middle of one. A tile of its own joins every pair.
    back = tiles.Bank("md"); add = lambda p: tiles.entry("md", *(lambda t: (t[0], 0, t[1], t[2]))(back.add(np.vstack([p, np.zeros((1, 8), int)]))))
    even = [[add(g[:, x:x + 8]) for x in range(0, 296, 8)] for g in ground]; odd = [[add(g[:, x:x + 8]) for x in range(4, 300, 8)] for g in ground]
    joint = [add(np.hstack([ground[a][:, 296:], ground[b][:, :4]])) for a in (0, 1) for b in (0, 1)]
    # Tiles that cover what lies outside the original's field: left part clear, n = 0 to 7 pixels; and one for the left edge.
    cover = [add_front(back, np.where(np.arange(8) >= n, PAPER, CLEAR)) for n in range(8)] + [add_front(back, np.where(np.arange(8) < 2, PAPER, CLEAR))]
    font = tiles.letters(back, "PRESATOUD ", COLOURS, INK, PAPER); words = lambda t: [font[c] | 0x8000 for c in t]

    # Colours. Night turns them round in 7 steps. The moon and the stars come and go in 7 steps, whatever the page looks like.
    grey = lambda v: tiles.number((v,) * 3, "md"); mix = lambda a, b, t: a + (b - a) * t / 7; day, night = (255, 73, 219, 109), (0, 182, 73, 146); moon, star = (219, 109), (182, 182)
    page = [grey(mix(a, b, s)) for s in range(8) for a, b in zip(day, night)]
    sky = [grey(mix(mix(255, 0, s), mix(*c, s), f)) for s in range(8) for f in range(8) for c in (moon, star)]
    ease = []                                                  # the field opens from 44 to 600 pixels in 24 ticks, "ease-out": cubic-bezier(0, 0, .58, 1)
    for n in range(26):
        t = np.linspace(0, 1, 2001); x, y = 3 * (1 - t) * t * t * .58 + t ** 3, 3 * (1 - t) * t * t + t ** 3; ease.append(5 + int(round((44 + 556 * float(np.interp(min(n / 24, 1), x, y))) / 2)) + 5)
    tiles.write(ROOT / "gen/md", "md", dict(sprites=bank, tiles=back, at=at, size=size, more=more, even=even[0] + even[1], odd=odd[0] + odd[1], joint=joint, cover=cover,
                                           press=words("PRESS A TO START"), paused=words("     PAUSED     "), page=page, sky=sky, ease=ease), dict(PAPER=PAPER, INK=INK, PALE=PALE, SOFT=SOFT, **numbers))
    print(f"md: {len(bank)} tiles for sprites, {len(back)} for the background, {len(at)} pieces")


def add_front(bank, row): t = bank.add(np.tile(row, (8, 1))); return tiles.entry("md", t[0], 0, t[1], t[2], front=1)        # in front of the sprites


if __name__ == "__main__": main()
