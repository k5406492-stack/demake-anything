#!/usr/bin/env python3
"""Draws every picture for the 16-bit consoles (Mega Drive, Super Nintendo) from the original's colours and font.

    python bake/big.py            writes consoles/gen/<md|snes>/art.h, art.c and art_big.c, and previews to out/art/
"""
import io, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx

PREVIEW = ROOT / "out/art"; PREVIEW.mkdir(parents=True, exist_ok=True)
FONTS = {w: (ROOT / f"ref/style/fonts/ClearSans-{w}-webfont.woff").read_bytes() for w in ("Bold", "Regular")}
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
mix = lambda a, b, t: a + (b - a) * np.asarray(t)[..., None]
def colours(names, tiles, dark):
    global PAGE, TEXT, BRIGHT, BOARD, TILE, GOLD, BUTTON, CELL, TILES, SUPER
    PAGE, TEXT, BRIGHT, BOARD, TILE, GOLD, BUTTON, CELL = map(rgb, names.split()); TILES = dict(enumerate(tiles.split(), 1)); SUPER = dark
TRUE = ("#faf8ef #776e65 #f9f6f2 #bbada0 #eee4da #edc22e #8f7a66 #cdc1b4", "#eee4da #ede0c8 #f2b179 #f59563 #f67c5f #f65e3b #edcf72 #edcc61 #edc850 #edc53f #edc22e", "#3c3a32")
# The Mega Drive has 8 steps of each colour. Rounding turns the board green and its squares pink, so these are picked by eye.
WARM = ("#ffffdb #6d6d49 #ffffff #b6926d #ffffdb #ffb624 #926d49 #dbb692", "#ffffdb #ffdbb6 #ffb66d #ff926d #ff6d49 #ff4924 #ffdb6d #ffdb49 #ffb649 #ffb624 #db9200", "#494924")
SIZE, GAP = 32, 5; SIDE = 4 * SIZE + 5 * GAP - 1          # one line less, so that it ends where an 8 x 8 tile ends


def ink(text, size, weight="Bold", width=None):
    big = 8 if width else 1; f = ImageFont.truetype(io.BytesIO(FONTS[weight]), round(size * big)); l, t, r, b = f.getbbox(text)
    im = Image.new("L", (r - l + 2, b - t + 2)); ImageDraw.Draw(im).text((1 - l, 1 - t), text, 255, f); im = im.crop(im.getbbox())
    if width: im = im.resize((width, round(im.height / big)), Image.LANCZOS)
    return np.asarray(im, float) / 255
def put(img, m, x, y, colour): x, y = round(x), round(y); h, w = m.shape; img[y:y + h, x:x + w] = mix(img[y:y + h, x:x + w], colour, m)
def centre(img, m, x, y, w, h, colour): put(img, m, x + (w - m.shape[1]) / 2, y + (h - m.shape[0]) / 2, colour)
def round_box(w, h, r):
    s = 8; im = Image.new("L", (w * s, h * s)); ImageDraw.Draw(im).rounded_rectangle((0, 0, w * s - 1, h * s - 1), r * s, 255); return np.asarray(im.resize((w, h), Image.BOX), float) / 255
def box(img, x, y, w, h, colour, r=2): put(img, round_box(w, h, r), x, y, colour)
def key(img, name, x, y): m = ink(name, 8); w = m.shape[1] + 6; box(img, x, y, w, 10, BRIGHT); centre(img, m, x, y, w, 10, BUTTON); return w


FIT = {1: (19, None), 2: (18, None), 3: (15, None), 4: (11, None), 5: (10, None), 6: (10, 28)}
def tile(e, size=SIZE, room=SIZE):
    """A tile as RGBA in a square of `room` pixels. Other sizes are the same picture, resized: the pop and the growth."""
    k = 8; big = np.zeros((SIZE, SIZE, 4)); c = rgb(TILES.get(e, SUPER)); big[..., :3] = c; big[..., 3] = round_box(SIZE, SIZE, 1.5) * 255
    if e > 6: big[[0, -1], :, :3] = big[:, [0, -1], :3] = mix(c, rgb("#ffffff"), .35)             # the original's glow
    text = str(2 ** e); s, w = FIT[len(text)]; centre(big[..., :3], ink(text, s, width=w), 0, 0, SIZE, SIZE, TEXT if e < 3 else BRIGHT)
    if size != SIZE: big = np.asarray(Image.fromarray(big.round().astype(np.uint8), "RGBA").resize((size, size), Image.LANCZOS), float)
    out = np.zeros((room, room, 4)); o = (room - size) // 2; out[o:o + size, o:o + size] = big; return out


class Console:
    def __init__(s, name, w, bx, by, px, pw, levels, groups):
        s.name, s.w, s.bx, s.by, s.px, s.pw, s.levels, s.groups = name, w, bx, by, px, pw, levels, groups
    def snap(s, c): return np.round(np.clip(np.asarray(c, float), 0, 255) / 255 * s.levels) * 255 / s.levels
    def number(s, c):
        r, g, b = (int(round(v / 255 * s.levels)) for v in c); return b << 9 | g << 5 | r << 1 if s.name == "md" else b << 10 | g << 5 | r
    def palette(s, pictures, keep):
        """15 colours for some pictures, the ones in `keep` exactly."""
        px = np.concatenate([p[p[..., 3] > 127][:, :3] if p.shape[-1] == 4 else p.reshape(-1, 3) for p in pictures]); must = np.unique(s.snap(np.array(keep)), axis=0)
        every, n = np.unique(s.snap(px), axis=0, return_counts=True); pal = list(must)
        while len(pal) < 15:                                # then whatever is missed most, by how often and how far
            miss = (((every[:, None] - np.array(pal)[None]) * gfx.WEIGHT) ** 2).sum(-1).min(1) * n ** .5
            if miss.max() < 1: break
            pal.append(every[miss.argmax()])
        return np.array(pal + [pal[0]] * (15 - len(pal)))
    def index(s, img, pal):
        i = (((img[..., None, :3] - pal) * gfx.WEIGHT) ** 2).sum(-1).argmin(-1) + 1
        return np.where(img[..., 3] > 127, i, 0) if img.shape[-1] == 4 else i
    def pack(s, i):
        """8 x 8 colour numbers into the console's own order."""
        if s.name == "md": return bytes(int(a) << 4 | int(b) for a, b in i.reshape(-1, 2))
        p = [np.packbits(i >> b & 1, axis=1)[:, 0] for b in range(4)]; return np.stack(p[:2], 1).astype(np.uint8).tobytes() + np.stack(p[2:], 1).astype(np.uint8).tobytes()


class Bank:
    def __init__(s, c): s.c, s.seen, s.data = c, {}, bytearray()
    def add(s, i, pal):
        for f, v in enumerate((i, i[:, ::-1], i[::-1], i[::-1, ::-1])):
            if v.tobytes() in s.seen: n = s.seen[v.tobytes()]; break
        else: f = 0; n = s.seen[i.tobytes()] = len(s.seen); s.data += s.c.pack(i)
        return n | pal << 13 | f << 11 if s.c.name == "md" else n | pal << 10 | f << 14


def array(t, name, v): v = list(v); return f"const {t} {name}[{len(v)}] = {{\n" + "".join("  " + ",".join(map(str, v[i:i + 24])) + ",\n" for i in range(0, len(v), 24)) + "};\n"


def bake(c):
    colours(*(WARM if c.name == "md" else TRUE)); W, H = c.w, 224; page = np.empty((H, W, 3)); page[:] = PAGE; ground = page.copy()
    box(page, c.bx, c.by, SIDE, SIDE, BOARD)
    for i in range(16): box(page, c.bx + GAP + i % 4 * (SIZE + GAP), c.by + GAP + i // 4 * (SIZE + GAP), SIZE, SIZE, CELL, 1.5)
    centre(page, ink("2048", 34), c.px, c.by, c.pw, 26, TEXT); sy, ty = c.by + 32, c.by + 64
    for y, name in ((sy, "SCORE"), (ty, "BEST")): box(page, c.px, y, c.pw, 28, BOARD); centre(page, ink(name, 10), c.px, y + 4, c.pw, 7, TILE)
    for i, (line, weight) in enumerate((("Join the numbers", "Regular"), ("and get to the", "Regular"), ("2048 tile!", "Bold"))):
        f = ImageFont.truetype(io.BytesIO(FONTS[weight]), 10); im = Image.new("L", (100, 16)); ImageDraw.Draw(im).text((1, 1), line, 255, f); m = np.asarray(im, float) / 255; put(page, m[:, :im.getbbox()[2]], c.px, ty + 33 + i * 12, TEXT)
    y = c.by + SIDE - 15; box(page, c.px, y, c.pw, 15, BUTTON); w = key(page, "START", c.px + 2, y + 2.5); centre(page, ink("New", 10), c.px + 2 + w, y, c.pw - w - 2, 15, BRIGHT)
    # The page's own colours, then the board's together with the first tiles. A fade must not touch the page.
    inside = np.zeros((H, W), bool); inside[c.by:c.by + SIDE, c.bx:c.bx + SIDE] = True
    def message(title, colour, on, buttons):
        img = np.empty((64, 160, 3)); img[:] = on; centre(img, ink(title, 23), 0, 2, SIDE, 24, colour)
        for i, (k, t) in enumerate(buttons):
            w = ink(k, 8).shape[1] + 6 + ink(t, 10).shape[1] + 11; x, y = (SIDE - w) // 2, 31 + 17 * i; box(img, x, y, w, 14, BUTTON); kw = key(img, k, x + 2, y + 2); centre(img, ink(t, 10), x + 2 + kw, y, w - kw - 2, 14, BRIGHT)
        return np.dstack([img, (np.abs(img - on).max(-1) > 24) * 255.])
    msgs = [message("Game over!", TEXT, mix(CELL, TILE, .5), [("START", "Try  again")]), message("You win!", BRIGHT, mix(CELL, GOLD, .5), [("A", "Keep  going"), ("START", "Try  again")])]
    figure = []
    for ch in "0123456789":
        f = ImageFont.truetype(io.BytesIO(FONTS["Bold"]), 10); m = ink(ch, 11, width=4 if ch == "1" else 7); a = np.empty((8, 8, 3)); a[:] = BOARD; centre(a, m[:8], 0, 0, 8, 8, BRIGHT); figure.append(a)
    outside = page[~inside].reshape(1, -1, 3); pals = [c.palette([outside, *msgs, *figure], [PAGE, BOARD, TEXT, BRIGHT, BUTTON])]
    tiles = {e: tile(e) for e in range(1, 18)}; board = page[c.by:c.by + SIDE, c.bx:c.bx + SIDE]
    for i, g in enumerate(c.groups): pals.append(c.palette([tiles[e] for e in g] + ([board] if i == 0 else []), [rgb(TILES.get(e, SUPER)) for e in g] + ([BOARD, CELL, PAGE] if i == 0 else [])))
    B = Bank(c); bg = []; own = lambda x, y: 1 if c.bx < x + 8 and x < c.bx + SIDE and c.by < y + 8 and y < c.by + SIDE else 0
    for y in range(0, H, 8):
        for x in range(0, W, 8): p = own(x, y); bg.append(B.add(c.index(page[y:y + 8, x:x + 8], pals[p]), p))
    figs = [B.add(c.index(a, pals[0]), 0) for a in figure]; plain = np.empty((8, 8, 3)); plain[:] = BOARD; plain = B.add(c.index(plain, pals[0]), 0); clear = B.add(np.zeros((8, 8), int), 0)
    front = 0x8000 if c.name == "md" else 0x2000              # the words lie in front of the tiles
    words = [front | B.add(c.index(m[y:y + 8, x:x + 8], pals[0]), 0) for m in msgs for y in range(0, 64, 8) for x in range(0, 160, 8)]
    owner = {e: 1 + i for i, g in enumerate(c.groups) for e in g}
    def cut(img, e, blocks):
        """A sprite's tiles. blocks: (x, y, size in tiles). The Mega Drive counts down the columns, the Super Nintendo along the rows."""
        i = c.index(img, pals[owner[e]]); return [i[y + 8 * (k % n if c.name == "md" else k // n):, x + 8 * (k // n if c.name == "md" else k % n):][:8, :8] for x, y, n in blocks for k in range(n * n)]
    pk = lambda ts: b"".join(c.pack(t) for t in ts)
    plus = np.zeros((7, 5), int); plus[3] = 1; plus[1:6, 2] = 1; glyph = [gfx.GLYPHS[str(d)] for d in range(10)] + [plus]
    dark = int(((pals[0] - c.snap(TEXT)) ** 2).sum(-1).argmin()) + 1 if c.name == "md" else 1; floats = []
    for g in glyph: a = np.zeros((8, 8), int); a[:7, 1:6] = np.asarray(g) * dark; floats.append(a)
    if c.name == "md":
        normal = pk([t for e in range(1, 18) for t in cut(tiles[e], e, [(0, 0, 4)])]); small = pk([t for e in (1, 2) for t in cut(tile(e, 21), e, [(0, 0, 4)])])
        def strips(e):                                    # 40 x 40 out of four sprites: 32x32, 8x32, 32x8, 8x8, each down its columns
            i = c.index(tile(e, 38, 40), pals[owner[e]]); return [i[y:y + 8, x:x + 8] for X, Y, w, h in ((0, 0, 4, 4), (32, 0, 1, 4), (0, 32, 4, 1), (32, 32, 1, 1)) for x in range(X, X + 8 * w, 8) for y in range(Y, Y + 8 * h, 8)]
        large = b"".join(pk(strips(e)) for e in range(1, 18)); fl = pk(floats)
    else:
        # Sprites look into a sheet 16 tiles wide. 8 slots of 4 x 4 per 64 tiles: tiles 1-17, two small ones, the figures, then room for the large ones.
        place = lambda slot, img, e: sheet.__setitem__((slice(slot // 4 * 32, slot // 4 * 32 + 32), slice(slot % 4 * 32, slot % 4 * 32 + 32)), c.index(img, pals[owner[e]]))
        sheet = np.zeros((256, 128), int)
        for e in range(1, 18): place(e - 1, tiles[e], e)
        for e in (1, 2): place(16 + e, tile(e, 21), e)
        for k, a in enumerate(floats): s = 19 * 4 + k; x, y = (s // 4 % 4) * 32 + (s % 2) * 16, (s // 16) * 32 + (s % 4 // 2) * 16; sheet[y:y + 8, x:x + 8] = a
        normal = pk([sheet[y:y + 8, x:x + 8] for y in range(0, 256, 8) for x in range(0, 128, 8)][:384]); small = fl = b""
        # A large one goes into two slots side by side, 8 tiles by 4: the 32 x 32 part, then the rest as 16 x 16 pieces.
        def pair(e):
            i = c.index(tile(e, 38, 40), pals[owner[e]]); o = np.zeros((32, 64), int); o[:, :32] = i[:32, :32]
            for k, (x, y) in enumerate(((24, 0), (24, 16), (0, 24), (16, 24))): o[k // 2 * 16:, 32 + k % 2 * 16:][:16, :16] = i[y:y + 16, x:x + 16]
            return [o[y:y + 8, x:x + 8] for y in range(0, 32, 8) for x in range(0, 64, 8)], i[24:40, 24:40]
        large = b"".join(pk(pair(e)[0]) for e in range(1, 18)); corner = b"".join(pk([pair(e)[1][y:y + 8, x:x + 8] for y in (0, 8) for x in (0, 8)]) for e in range(1, 18))
    zero = np.zeros(3); row = lambda ps: [c.number(v) for p in ps for v in [zero, *p]]
    veils = []
    for sheet_colour in (TILE, GOLD):
        for step in range(1, 9): veils += row([mix(p, sheet_colour, np.full(15, step / 16)) for p in pals[1:]])
    def bezier(x1, y1, x2, y2):
        def f(t):
            lo, hi = 0., 1.
            for _ in range(40): u = (lo + hi) / 2; lo, hi = (u, hi) if 3 * u * (1 - u) ** 2 * x1 + 3 * u * u * (1 - u) * x2 + u ** 3 < t else (lo, u)
            return 3 * u * (1 - u) ** 2 * y1 + 3 * u * u * (1 - u) * y2 + u ** 3
        return f
    slide = [round((SIZE + GAP) * n * bezier(.42, 0, .58, 1)(t / 6)) for n in range(1, 4) for t in range(7)]; rise = [round(29 * bezier(.42, 0, 1, 1)(t / 36)) for t in range(36)]
    t8, t16 = ("unsigned long", "unsigned short") if c.name == "md" else ("unsigned char", "unsigned short")
    data = (lambda b: [int.from_bytes(b[i:i + 4], "big") for i in range(0, len(b), 4)]) if c.name == "md" else list
    head = "/* Made by bake/big.py. Change that, not this. */\n"; folder = ROOT / "consoles/gen" / c.name; folder.mkdir(parents=True, exist_ok=True)
    first = [("tiles", t8, data(B.data)), ("page", t16, bg), ("figures", t16, figs), ("messages", t16, words), ("palettes", t16, row(pals)), ("veils", t16, veils), ("slide", "unsigned char", slide), ("rise", "unsigned char", rise)]
    second = [("sprites", t8, data(normal))]; third = [("large", t8, data(large))]
    if c.name == "md": second += [("small", t8, data(small)), ("floats", t8, data(fl))]
    else: third.append(("corner", t8, data(corner)))
    # Three files: one file's constants must fit a 32 KB bank on the Super Nintendo.
    for name, arrays in (("art.c", first), ("art_sprites.c", second), ("art_large.c", third)): (folder / name).write_text(head + '#include "art.h"\n' + "".join(array(t, "art_" + n, v) for n, t, v in arrays), newline="\n")
    consts = dict(ART_TILES=len(B.seen), ART_W=W // 8, BOARD_X=c.bx + GAP, BOARD_Y=c.by + GAP, STEP=SIZE + GAP, MESSAGE_X=c.bx // 8, MESSAGE_Y=(c.by + 48) // 8, BOX_X=c.px // 8, BOX=c.pw // 8, SCORE_Y=sy // 8 + 2, BEST_Y=ty // 8 + 2, PLAIN=plain, CLEAR=clear, FADING=len(pals) - 1, FLOAT_COLOUR=c.number(c.snap(TEXT)))
    looks = "extern const unsigned char art_owner[18];\n"; (folder / "art.c").open("a", newline="\n").write(array("unsigned char", "art_owner", [0] + [owner[e] for e in range(1, 18)]))
    (folder / "art.h").write_text(head + "".join(f"#define {k} {v}\n" for k, v in consts.items()) + "".join(f"extern const {t} art_{n}[];\n" for n, t, v in first + second + third) + looks, newline="\n")
    # Preview, in the console's own colours.
    show = np.array([pals[own(x // 8 * 8, y // 8 * 8)][c.index(page[y, x][None], pals[own(x // 8 * 8, y // 8 * 8)])[0] - 1] for y in range(H) for x in range(W)]).reshape(H, W, 3)
    for i in range(16):
        e = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 17, 1, 0][i]
        if e: k = c.index(tiles[e], pals[owner[e]]); y, x = c.by + GAP + i // 4 * 37, c.bx + GAP + i % 4 * 37; show[y:y + 32, x:x + 32] = np.where(k[..., None] > 0, pals[owner[e]][k - 1], show[y:y + 32, x:x + 32])
    Image.fromarray(show.round().astype(np.uint8)).resize((W * 2, H * 2), 0).save(PREVIEW / f"{c.name}.png"); print(f"{c.name}: {len(B.seen)} tiles, sprites {len(normal) // 32}, large {len(large) // 32}")


for c in (Console("md", 320, 32, 32, 200, 80, 7, [(1, 2, 3), (4, 5, 6, 7), tuple(range(8, 18))]),
          Console("snes", 256, 8, 32, 168, 80, 31, [(1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11,), tuple(range(12, 18))])):
    if len(sys.argv) < 2 or c.name in sys.argv[1:]: bake(c)
