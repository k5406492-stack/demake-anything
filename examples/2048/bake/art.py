#!/usr/bin/env python3
"""Draws every picture for the GBA game at its own size, from the original's colours (style/main.css) and its own font.

    python bake/art.py          writes gba/gfx/*.bin and gba/src/art.rs, and previews to out/art/
"""
import io, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx

GFX, PREVIEW = ROOT / "gba/gfx", ROOT / "out/art"
GFX.mkdir(parents=True, exist_ok=True); PREVIEW.mkdir(parents=True, exist_ok=True)

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
def mix(a, b, t): return a + (b - a) * np.asarray(t)[..., None]
PAGE, TEXT, BRIGHT, BOARD, TILE, GOLD, BUTTON = map(rgb, ("#faf8ef", "#776e65", "#f9f6f2", "#bbada0", "#eee4da", "#edc22e", "#8f7a66"))
WHITE = rgb("#ffffff")
CELL = np.array([205., 190, 173])    # really mix(BOARD, TILE, .35), 205 193 180, but that turns pink when rounded to 15 bits
TILES = {1: "#eee4da", 2: "#ede0c8", 3: "#f2b179", 4: "#f59563", 5: "#f67c5f", 6: "#f65e3b", 7: "#edcf72", 8: "#edcc61", 9: "#edc850", 10: "#edc53f", 11: "#edc22e"}
SUPER = "#3c3a32"

# Where things are, in pixels. The board is 4 tiles of 32 and 5 gaps of 5.
BX, BY, SIZE, GAP = 4, 3, 32, 5
SIDE = 4 * SIZE + 5 * GAP
PX, PW = 162, 74

FONTS = {w: (ROOT / f"ref/style/fonts/ClearSans-{w}-webfont.woff").read_bytes() for w in ("Bold", "Regular")}
def ink(text, size, weight="Bold", width=None):
    """Coverage 0-1 of a line of text, cut to its own edges. With a width, drawn large and squeezed to fit it."""
    big = 8 if width else 1
    f = ImageFont.truetype(io.BytesIO(FONTS[weight]), round(size * big))
    l, t, r, b = f.getbbox(text)
    im = Image.new("L", (r - l + 2, b - t + 2)); ImageDraw.Draw(im).text((1 - l, 1 - t), text, 255, f)
    im = im.crop(im.getbbox())
    if width: im = im.resize((width, round(im.height / big)), Image.LANCZOS)
    return np.asarray(im, float) / 255
def put(img, m, x, y, colour):
    x, y = round(x), round(y); h, w = m.shape; img[y:y + h, x:x + w] = mix(img[y:y + h, x:x + w], colour, m)
def box(img, x, y, w, h, colour, r=3):
    s = 8; im = Image.new("L", (w * s, h * s)); ImageDraw.Draw(im).rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, 255)
    put(img, np.asarray(im.resize((w, h), Image.BOX), float) / 255, x, y, colour)
def centre(img, m, x, y, w, h, colour): put(img, m, x + (w - m.shape[1]) / 2, y + (h - m.shape[0]) / 2, colour)

# ---- the still picture behind everything
page = np.empty((160, 240, 3)); page[:] = PAGE
box(page, BX, BY, SIDE, SIDE, BOARD, 2)
for i in range(16): box(page, BX + GAP + i % 4 * (SIZE + GAP), BY + GAP + i // 4 * (SIZE + GAP), SIZE, SIZE, CELL, 1.5)
m = ink("2048", 31); centre(page, m, PX, 3, PW, 26, TEXT)
SCORE_Y, BEST_Y = 36, 71
for y, name in ((SCORE_Y, "SCORE"), (BEST_Y, "BEST")):
    box(page, PX, y, PW, 31, BOARD, 2); centre(page, ink(name, 10), PX, y + 4, PW, 7, TILE)
for i, (line, weight) in enumerate((("Join the numbers", "Regular"), ("and get to the", "Regular"), ("2048 tile!", "Bold"))):
    f = ImageFont.truetype(io.BytesIO(FONTS[weight]), 9)
    im = Image.new("L", (90, 16)); ImageDraw.Draw(im).text((1, 1), line, 255, f); m = np.asarray(im, float) / 255; w = im.getbbox()
    put(page, m[:, :w[2]], PX, 104 + i * 11, TEXT)
box(page, PX, 142, PW, 14, BUTTON, 2)
def key(img, name, x, y):
    """A button's name in a light box, so it reads as a thing to press. Returns its width."""
    m = ink(name, 8); w = m.shape[1] + 6; box(img, x, y, w, 10, BRIGHT, 2); centre(img, m, x, y, w, 10, BUTTON); return w
w = key(page, "START", PX + 2, 144); centre(page, ink("New", 10), PX + 2 + w, 142, PW - w - 2, 14, BRIGHT)

pal, own, idx = gfx.build(page.round().astype(np.uint8), palettes=6)
tiles = gfx.TileSet(); numbers = [tiles.add(i) for i in idx]
(GFX / "page.bin").write_bytes(tiles.data)
(GFX / "page_map.bin").write_bytes(np.array([[n, p] for n, p in zip(numbers, own)], "<u2").tobytes())
back = pal[own[:, None], idx.astype(int) - 1].reshape(20, 30, 8, 8, 3).swapaxes(1, 2).reshape(160, 240, 3) * 255 / 31

# ---- the see-through sheet that covers the board at the end
veil = np.zeros((160, 240, 3)); box(veil, BX, BY, SIDE, SIDE, np.array([1., 1, 1]), 2); veil = (veil[..., 0] > .5).astype(np.uint8)
vt = gfx.TileSet(); vn = [vt.add(veil[y:y + 8, x:x + 8]) for y in range(0, 160, 8) for x in range(0, 240, 8)]
(GFX / "veil.bin").write_bytes(vt.data); (GFX / "veil_map.bin").write_bytes(np.array(vn, "<u2").tobytes())

# ---- tiles. Colour 1 is the tile, 2 its edge, 3-15 the steps to the ink.
FIT = {1: (19, None), 2: (18, None), 3: (15, None), 4: (11, None), 5: (10, None), 6: (10, 28)}
tile_pals, tile_bin, sheet = [], b"", []
for e in range(1, 18):
    text = str(2 ** e); size, width = FIT[len(text)]; m = np.zeros((SIZE, SIZE)); g = ink(text, size, width=width)
    y, x = (SIZE - g.shape[0]) // 2, (SIZE - g.shape[1] + 1) // 2; assert x >= 1, (text, g.shape); m[y:y + g.shape[0], x:x + g.shape[1]] = g
    step = np.where(m < 1 / 26, 1, np.clip(np.round(m * 13), 1, 13) + 2).astype(int)
    edge = np.zeros_like(step, bool); edge[[0, -1]] = edge[:, [0, -1]] = True; step[edge] = 2
    for c in ((0, 0), (0, -1), (-1, 0), (-1, -1)): step[c] = 0
    tile_bin += gfx.pack(step)
    if e <= 12:
        ground = rgb(TILES.get(e, SUPER)); letters = TEXT if e < 3 else BRIGHT
        glow = max(e - 4, 0) / 7 if 7 <= e <= 11 else 0            # the original's glow, kept as a lighter edge
        tile_pals.append([ground, ground, mix(ground, WHITE, glow / 2)] + [mix(ground, letters, k / 13) for k in range(1, 14)])
    p = np.array(tile_pals[min(e, 12) - 1]); view = p[step]; view[step == 0] = BOARD; sheet.append(np.pad(view, ((2, 2), (2, 2), (0, 0)), constant_values=0) + 0)
(GFX / "tiles.bin").write_bytes(tile_bin)

# ---- figures for the scores: 0-9 and +, 8 x 16, 15 steps of ink
fig, adv = b"", 8
for ch in "0123456789+":
    f = ImageFont.truetype(io.BytesIO(FONTS["Bold"]), 14); im = Image.new("L", (8, 16)); w = f.getlength(ch)
    ImageDraw.Draw(im).text(((8 - w) / 2, -2), ch, 255, f); fig += gfx.pack(np.round(np.asarray(im, float) / 17).astype(int))
    if ch in "0+": print("figure", ch, "ink box", im.getbbox())
(GFX / "figures.bin").write_bytes(fig)
ramp = lambda a, b: [a] + [mix(a, b, k / 15) for k in range(1, 16)]
figure_pals = [ramp(BOARD, WHITE), ramp(mix(PAGE, BOARD, .5), TEXT)]

# ---- the two messages, as 64 x 32 pieces, 3 across and 2 down
MW, MH = 192, 64
def message(title, title_colour, ground, buttons):
    img = np.empty((MH, MW, 3)); img[:] = ground
    m = ink(title, 22); centre(img, m, 0, 2, SIDE, 24, title_colour)
    for i, (k, t) in enumerate(buttons):
        w = ink(k, 8).shape[1] + 6 + ink(t, 10).shape[1] + 11; x, y = (SIDE - w) // 2, 31 + 17 * i
        box(img, x, y, w, 14, BUTTON, 2); kw = key(img, k, x + 2, y + 2); centre(img, ink(t, 10), x + 2 + kw, y, w - kw - 2, 14, BRIGHT)
    a = (np.abs(img - ground).max(-1) > 24) * 255.
    return np.dstack([img, a])
msgs = [message("Game over!", TEXT, mix(CELL, TILE, .5), [("START", "Try again")]), message("You win!", BRIGHT, mix(CELL, GOLD, .5), [("A", "Keep going"), ("START", "Try again")])]
msg_pals = []
for name, img in zip(("over", "won"), msgs):
    cut = [img[y:y + 32, x:x + 64] for y in range(0, MH, 32) for x in range(0, MW, 64)]
    p, frames = gfx.sprites(cut); (GFX / f"{name}.bin").write_bytes(b"".join(frames)); p = [np.zeros(3)] + [np.array(c, float) for c in p]; msg_pals.append(p + [np.zeros(3)] * (16 - len(p)))

# ---- numbers for the GBA side
def bezier(x1, y1, x2, y2):
    def f(t):
        lo, hi = 0., 1.
        for _ in range(40):
            u = (lo + hi) / 2; lo, hi = (u, hi) if 3 * u * (1 - u) ** 2 * x1 + 3 * u * u * (1 - u) * x2 + u ** 3 < t else (lo, u)
        return 3 * u * (1 - u) ** 2 * y1 + 3 * u * u * (1 - u) * y2 + u ** 3
    return f
ease, ease_in_out, ease_in = bezier(.25, .1, .25, 1), bezier(.42, 0, .58, 1), bezier(.42, 0, 1, 1)
slide = [round(256 * ease_in_out(t / 6)) for t in range(7)]                                  # 100 ms
grow = [ease(t / 12) for t in range(1, 13)]                                                    # 200 ms
pop = [1.2 * ease(t / 6) if t <= 6 else 1.2 - .2 * ease((t - 6) / 6) for t in range(1, 13)]
rise = [(round(3 - 29 * ease_in(t / 36)), round(16 * (1 - ease_in(t / 36)))) for t in range(36)]  # 600 ms
fade = [round(8 * ease(t / 48)) for t in range(49)]                                          # 800 ms, up to half
inverse = lambda s: [min(round(256 / max(v, .01)), 32767) for v in s]
def palette(p): p = list(p); return "Palette16::new([" + ", ".join(f"Rgb15({gfx.rgb15(c):#06x})" for c in p) + "])"
def palettes(name, ps): return f"pub static {name}: [Palette16; {len(ps)}] = [\n" + "".join(f"    {palette(p)},\n" for p in ps) + "];\n"
page_pals = [[np.zeros(3)] + [c * 255 / 31 for c in p] for p in pal]; page_pals[0][0] = PAGE
page_pals += [[np.zeros(3), TILE] + [np.zeros(3)] * 14, [np.zeros(3), GOLD] + [np.zeros(3)] * 14]
lst = lambda name, t, v: f"pub static {name}: [{t}; {len(v)}] = {[tuple(x) if isinstance(x, tuple) else x for x in v]};\n"
(ROOT / "gba/src/art.rs").write_text("//! Made by bake/art.py. Change that, not this.\n#![cfg_attr(rustfmt, rustfmt_skip)]\nuse agb::display::{Palette16, Rgb15};\n\n"
    + "".join(f"pub const {k}: i32 = {v};\n" for k, v in dict(BOARD_X=BX, BOARD_Y=BY, GAP=GAP, STEP=SIZE + GAP, BOX_X=PX, BOX_WIDTH=PW, SCORE_Y=SCORE_Y + 13, BEST_Y=BEST_Y + 13).items())
    + f"/// Background palettes: the page, then the sheet for a loss ({len(pal)}) and for a win ({len(pal) + 1}).\n" + palettes("PAGE", page_pals) + "pub const VEIL_OVER: u8 = %d;\npub const VEIL_WON: u8 = %d;\n" % (len(pal), len(pal) + 1)
    + palettes("TILES", tile_pals) + palettes("FIGURES", figure_pals) + palettes("MESSAGES", msg_pals)
    + "/// How far a tile has slid after so many ticks, out of 256.\n" + lst("SLIDE", "i32", slide)
    + "/// One over the size, times 256, on each tick a new tile grows and a merged one pops.\n" + lst("GROW", "i32", inverse(grow)) + lst("POP", "i32", inverse(pop))
    + "/// The +4 above the score: how far down, and how solid out of 16.\n" + lst("RISE", "(i32, u8)", rise)
    + "/// How solid the sheet over the board is, out of 16.\n" + lst("FADE", "u8", fade))

# ---- previews
def save(name, a, k=4): Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).resize((a.shape[1] * k, a.shape[0] * k), Image.NEAREST).save(PREVIEW / name)
save("page.png", back); save("tiles.png", np.concatenate([np.concatenate(sheet[i:i + 6] + [np.zeros_like(sheet[0])] * (6 - len(sheet[i:i + 6])), 1) for i in range(0, 17, 6)], 0))
save("messages.png", np.concatenate([np.where(m[..., 3:] > 0, m[..., :3], np.array(g)) for m, g in zip(msgs, (mix(CELL, TILE, .5), mix(CELL, GOLD, .5)))], 0))
print(f"page: {len(tiles.seen)} tiles, worst colour error {np.abs(back - page).max():.0f} of 255; sheet: {len(vt.seen)} tiles")
