#!/usr/bin/env python3
"""Draws every picture for the 8-bit consoles, from the original's colours and font, inside each console's own palette rules.

    python bake/small.py          writes consoles/gen/<console>/art.h and art.c, and previews to out/art/
"""
import io, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx

FONT = (ROOT / "ref/style/fonts/ClearSans-Bold-webfont.woff").read_bytes(); PREVIEW = ROOT / "out/art"; PREVIEW.mkdir(parents=True, exist_ok=True)
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
# The original's colours (style/main.css). e is the power of two: tile 1 is the "2", 12 stands for everything above 2048.
TRUE = dict(page="faf8ef", board="bbada0", cell="cdc1b4", text="776e65", bright="f9f6f2", **{f"t{e}": c for e, c in enumerate("eee4da ede0c8 f2b179 f59563 f67c5f f65e3b edcf72 edcc61 edc850 edc53f edc22e 3c3a32".split(), 1)})
TILES = [f"t{e}" for e in range(1, 13)]
inks = {f"t{e}": "text" if e < 3 else "bright" for e in range(1, 13)}
half = lambda a, b: tuple((x + y) // 2 for x, y in zip(a, b))


class Look:
    """What one console can show: colours by name, palettes as lists of names, and how its tiles are stored."""
    def __init__(s, name, colours, palettes, wide, flips, depth, same=None, edge=(), soft=False):
        s.name, s.wide, s.flips, s.depth, s.edge, s.soft = name, wide, flips, depth, edge, soft
        s.same = {t: t for t in TILES} | (same or {}); s.c = {k: rgb(v) if isinstance(v, str) else v for k, v in colours.items()}
        if soft:
            for t in TILES: s.c["m" + t] = snap(name, half(s.c[t], s.c[inks[t]]))
        s.palettes = palettes; s.w, s.h = (32, {"nes": 30}.get(name, 24)) if wide else (20, 18)
        s.bx, s.by = {"nes": (4, 8), "sms": (2, 4)}.get(name, (2, 2))


def snap(name, c):
    if name == "sms": return tuple(round(v / 85) * 85 for v in c)
    if name == "gg": return tuple(round(v / 17) * 17 for v in c)
    if name == "gbc": return tuple(round(round(v * 31 / 255) * 255 / 31) for v in c)
    return c


GREY = dict(page=(255,) * 3, board=(85,) * 3, cell=(170,) * 3, text=(0,) * 3, bright=(255,) * 3) | {f"t{e}": ((255,) if e < 3 else (85,) if e < 7 else (0,)) * 3 for e in range(1, 13)}
# Master System: 64 colours in all. NES: its fixed colours, by number, with roughly what a television makes of them.
SMS = dict(page=(255, 255, 255), board=(170, 85, 85), cell=(170, 170, 170), text=(85, 85, 85), bright=(255, 255, 255), t1=(255, 255, 255), t2=(255, 255, 170), t3=(255, 170, 85), t4=(255, 85, 85), t5=(255, 85, 0), t6=(255, 0, 0), t7=(170, 170, 0), t8=(170, 170, 0), t9=(170, 170, 0), t10=(170, 170, 0), t11=(255, 170, 0), t12=(0, 0, 0))
NES_RGB = {0x00: "666666", 0x10: "adadad", 0x30: "fffeff", 0x2d: "4f4f4f", 0x0f: "000000", 0x27: "ea9e22", 0x16: "b53120", 0x26: "ff8170", 0x28: "bcbe00", 0x37: "f7d8a5", 0x36: "fecdc5", 0x17: "994e00", 0x18: "6b6d00", 0x38: "e4e594", 0x07: "561d00", 0x08: "333500"}
NES = dict(page=0x30, board=0x00, cell=0x10, text=0x2d, bright=0x30, t1=0x30, t2=0x37, t3=0x27, t5=0x16, t7=0x18, t12=0x0f)
nes_same = {"t4": "t3", "t6": "t5", **{f"t{e}": "t7" for e in range(8, 12)}}
MID = lambda es: [k for e in es for k in (f"t{e}", f"mt{e}")]
true = lambda n: {k: snap(n, rgb(v)) for k, v in TRUE.items()}
LOOKS = [
    Look("gb", GREY, [["page", "cell", "board", "text"]], False, False, 2, edge=("t3", "t4", "t5", "t6")),
    Look("gbc", true("gbc"), [["page", "board", "bright", "text"], ["board", "cell", "page", "text"], *(["board", f"t{e}", f"t{e + 1}", inks[f"t{e}"]] for e in range(1, 12, 2))], False, True, 2),
    Look("nes", {k: rgb(NES_RGB[v]) for k, v in NES.items()}, [["board", "page", "text", "cell"], ["board", "t1", "t2", "text"], ["board", "t3", "t5", "bright"], ["board", "t7", "t12", "bright"]], True, False, 2, same=nes_same),
    Look("sms", SMS, [["page", "board", "cell", "text", "bright", *MID((1, 2, 3, 4, 5))], ["board", "bright", *MID((6, 7, 8, 9, 10, 11, 12))]], True, True, 4, soft=True),
    Look("gg", true("gg"), [["page", "board", "cell", "text", "bright", *MID((1, 2, 3, 4, 5))], ["board", "bright", *MID((6, 7, 8, 9, 10, 11, 12))]], False, True, 4, soft=True),
]


def ink(text, size, width=None):
    """Coverage 0-1 of a line in the original's font, cut to its edges."""
    big = 8 if width else 1; f = ImageFont.truetype(io.BytesIO(FONT), round(size * big)); l, t, r, b = f.getbbox(text)
    im = Image.new("L", (r - l + 2, b - t + 2)); ImageDraw.Draw(im).text((1 - l, 1 - t), text, 255, f); im = im.crop(im.getbbox())
    if width: im = im.resize((width, round(im.height / big)), Image.LANCZOS)
    return np.asarray(im, float) / 255


class Canvas:
    """A picture made of colour names."""
    def __init__(s, w, h, ground): s.a = np.full((h, w), ground, object)
    def box(s, x, y, w, h, colour, round_=1):
        for j in range(h):
            for i in range(w):
                if min(i, w - 1 - i) + min(j, h - 1 - j) >= round_: s.a[y + j, x + i] = colour
    def ink(s, m, x, y, colour, mid=None):
        for j, i in zip(*np.nonzero(m > (.25 if mid else .5))): s.a[y + j, x + i] = colour if m[j, i] > (.66 if mid else .5) else mid
    def centre(s, m, x, y, w, h, colour, mid=None): s.ink(m, x + (w - m.shape[1] + 1) // 2, y + (h - m.shape[0] + 1) // 2, colour, mid)


FIT = {1: (17, None), 2: (16, None), 3: (13, None), 4: (11, 26), 5: (10, 26), 6: (10, 27)}
def stamp(L, e, size=28):
    c = Canvas(32, 32, "board"); o = (32 - size) // 2
    if not e: c.box(2, 2, 28, 28, "cell"); return c
    t = L.same[f"t{min(e, 12)}"]; c.box(o, o, size, size, t)
    if t in L.edge:
        c.box(o, o, size, size, "bright"); c.box(o + 1, o + 1, size - 2, size - 2, t)
    text = str(2 ** e); s, w = FIT[len(text)]; i = inks[t]
    c.centre(ink(text, s, w), 0, 0, 32, 32, i, "m" + t if L.soft else None); return c
def small(L, e):
    c = stamp(L, 0); t = L.same[f"t{min(e, 12)}"]; c.a[8:24, 8:24] = t; return c


def page(L):
    c = Canvas(L.w * 8, L.h * 8, "page"); word = gfx.word
    c.box(L.bx * 8, L.by * 8, 128, 128, "board", 2 if L.wide else 0)
    if not L.wide:
        for x, name in ((0, "SCORE"), (104, "BEST")): c.box(x, 0, 56, 16, "board"); c.centre(word(name), x, 0, 56, 7, "bright")
        c.centre(ink("2048", 17), 56, 0, 48, 16, "text"); return c, dict(SCORE_X=0, SCORE_Y=1, BEST_X=13, BEST_Y=1, BOX=7)
    x, y = (L.bx + 17) * 8, L.by * 8; c.centre(ink("2048", 27 if L.name == "nes" else 33), x, y, 80, 32, "text")
    for dy, name in ((34, "SCORE"), (66, "BEST")): c.box(x, y + dy, 80, 25, "board"); c.centre(word(name), x, y + dy + 3, 80, 8, "bright")
    k = "1" if L.name == "sms" else "START"; m, n = word(k), word("NEW"); w = m.shape[1] + 5
    if L.name == "nes": letters(c, "START NEW", x + 8, y + 112, "text")
    else: c.box(x, y + 112, 80, 16, "text"); c.box(x + 3, y + 114, w, 12, "bright"); c.ink(m, x + 6, y + 117, "text"); c.centre(n, x + w, y + 112, 80 - w, 17, "bright")
    for i, line in enumerate(("JOIN THE NUMBERS AND", "GET TO THE 2048 TILE!")): letters(c, line, L.bx * 8, y + 136 + i * 8, "text")
    X = L.bx + 17; return c, dict(SCORE_X=X, SCORE_Y=L.by + 6, BEST_X=X, BEST_Y=L.by + 10, BOX=10)


def letters(c, text, x, y, colour):
    """Words on the tile grid, so that a letter costs one tile however often it is used."""
    for i, ch in enumerate(text): c.ink(np.array([[1], [1], [1], [1], [1], [0], [1]]) if ch == "!" else gfx.word(ch), x + i * 8 + (3 if ch == "!" else 1), y, colour)


def message(L, won):
    c = Canvas(128, 48, "page"); title = "You win!" if won else "Game over!"; a, start = ("2", "1") if L.name == "sms" else ("2" if L.name == "gg" else "A", "START")
    if L.name == "nes": letters(c, title.upper(), 24 + 8 * won, 8, "text")
    else: c.centre(ink(title, 15), 0, 4, 128, 16, "text")
    for i, (k, t) in enumerate([(a, "KEEP GOING"), (start, "TRY AGAIN")] if won else [(start, "TRY AGAIN")]):
        m = gfx.word(k); n = (m.shape[1] + 4 + 7) // 8; x = (16 - n - 1 - len(t)) // 2 * 8; y = 24 + i * 8 if won else 32
        c.box(x + 8 * n - m.shape[1] - 4, y, m.shape[1] + 3, 8, "text", 0); c.ink(m, x + 8 * n - m.shape[1] - 2, y, "page"); letters(c, t, x + 8 * n + 8, y, "text")
    return c


class Bank:
    """Numbers tiles, reusing equal ones (mirrored ones too, where the console can mirror)."""
    def __init__(s, L): s.L, s.seen, s.data = L, {}, bytearray()
    def add(s, names):
        L = s.L; used = {L.c[k] for k in names.ravel()}; held = [[L.c[k] for k in q] for q in L.palettes]; p = next((i for i, q in enumerate(held) if used <= set(q)), None)
        assert p is not None, (L.name, "no palette holds", set(names.ravel()))
        idx = np.vectorize(lambda k: held[p].index(L.c[k]))(names).astype(np.uint8)
        for f, v in enumerate((idx, idx[:, ::-1], idx[::-1], idx[::-1, ::-1])[:4 if L.flips else 1]):
            if v.tobytes() in s.seen: return s.seen[v.tobytes()], p, f
        n = s.seen[idx.tobytes()] = len(s.seen); s.data += pack(L.name, idx); return n, p, 0
    def grid(s, c): h, w = c.a.shape; return [[s.add(c.a[y:y + 8, x:x + 8]) for x in range(0, w, 8)] for y in range(0, h, 8)]


def pack(name, idx):
    planes = [np.packbits(idx >> b & 1, axis=1)[:, 0] for b in range(4)]
    if name in ("gb", "gbc", "nes"): return np.stack(planes[:2], 1).astype(np.uint8).tobytes()     # GBDK turns this order into the NES's own
    return np.stack(planes, 1).astype(np.uint8).tobytes()


def attribute(name, n, p, f):
    """Bank, palette and mirroring, in the console's own bits."""
    if name == "gbc": return p | (n >> 8) << 3 | (f & 1) << 5 | (f >> 1) << 6
    if name in ("sms", "gg"): return n >> 8 | (f & 1) << 1 | (f >> 1) << 2 | p << 3
    return p


def hardware(L, c):
    if L.name == "nes": return next(k for k, v in NES_RGB.items() if rgb(v) == c)
    if L.name == "sms": return sum(round(v / 85) << 2 * i for i, v in enumerate(c))
    if L.name == "gg": return sum(round(v / 17) << 4 * i for i, v in enumerate(c))
    return sum(round(v * 31 / 255) << 5 * i for i, v in enumerate(c))


def c_array(t, name, v, const="const "):
    v = list(v); return f"{const}{t} {name}[{len(v)}] = {{\n" + "".join("  " + ",".join(map(str, v[i:i + 24])) + ",\n" for i in range(0, len(v), 24)) + "};\n"


def bake(L):
    B = Bank(L); P, where = page(L); blank = B.grid(P); stamps = [stamp(L, 0)] + [stamp(L, e) for e in range(1, 18)] + [stamp(L, e, 32 if e < 7 or L.name not in ("gb", "nes") else 28) for e in range(1, 18)] + [small(L, e) for e in range(1, 13)]
    cells = [B.grid(s) for s in stamps]; figures = []
    for d in range(10): c = Canvas(8, 8, "board"); c.centre(gfx.GLYPHS[str(d)], 0, 0, 8, 8, "bright"); figures.append(B.add(c.a))
    plain = B.add(Canvas(8, 8, "board").a); msgs = [B.grid(message(L, w)) for w in (False, True)]
    floats = b""
    plus = np.array([[0] * 5, [0, 0, 1, 0, 0], [0, 0, 1, 0, 0], [1] * 5, [0, 0, 1, 0, 0], [0, 0, 1, 0, 0], [0] * 5])
    for g in [gfx.GLYPHS[str(d)] for d in range(10)] + [plus]:
        i = np.zeros((8, 8), np.uint8); i[0:7, 1:6] = np.asarray(g) * (15 if L.depth == 4 else 3); floats += pack(L.name, i)
    n = len(B.seen); limit = {"gbc": 512, "sms": 373, "gg": 373}.get(L.name, 256); assert n <= limit, (L.name, n, "tiles")
    flat = lambda gs: [t for g in gs for row in g for t in row]
    out = f'/* Made by bake/small.py. Change that, not this. */\n' + ("#pragma bank 1\n" if L.name == "nes" else "") + '#include "art.h"\n' + c_array("unsigned char", "art_tiles", B.data)
    for name, gs in (("page", [blank]), ("cells", cells), ("figures", [[figures]]), ("messages", msgs)):
        if L.depth == 4: out += c_array("unsigned short", f"art_{name}", [t[0] & 255 | attribute(L.name, *t) << 8 for t in flat(gs)]); continue      # tile and look side by side, as the screen chip wants them
        out += c_array("unsigned char", f"art_{name}", [t[0] & 255 for t in flat(gs)])
        if L.name != "gb": out += c_array("unsigned char", f"art_{name}_look", [attribute(L.name, *t) for t in flat(gs)])
    size = {"gbc": 4, "sms": 16, "gg": 16, "nes": 4, "gb": 4}[L.name]; t = "unsigned short" if L.name in ("gbc", "gg") else "unsigned char"
    row = lambda c: [hardware(L, c[k]) for p in L.palettes for k in p + ["board"] * (size - len(p))]
    veils = []
    if L.name in ("gbc", "sms", "gg"):
        for sheet in ("t1", "t11"):                        # the sheet over the board at the end: half way to its colour, in four steps
            for step in range(1, 5):
                mixed = {k: (v if k in ("page", "text") else snap(L.name, tuple(round(a + (b - a) * step / 8) for a, b in zip(v, L.c[sheet])))) for k, v in L.c.items()}
                r = row(mixed); veils += row(L.c)[:4] + r[4:] if L.name == "gbc" else r
    if L.name != "gb": out += c_array(t, "art_palettes", row(L.c)) + (c_array(t, "art_veils", veils) if veils else "")
    out += c_array("unsigned char", "art_floats", floats)
    folder = ROOT / "consoles/gen" / L.name; folder.mkdir(parents=True, exist_ok=True); (folder / "art.c").write_text(out, newline="\n")
    consts = dict(ART_TILES=n, ART_W=L.w, ART_H=L.h, BOARD_X=L.bx, BOARD_Y=L.by, PLAIN=plain[0] & 255 | (attribute(L.name, *plain) << 8 if L.depth == 4 else 0), PLAIN_LOOK=attribute(L.name, *plain), PALETTES=len(L.palettes), **where)
    decl = ["tiles", "floats"] + ([] if L.name == "gb" or L.depth == 4 else [f"{k}_look" for k in ("page", "cells", "figures", "messages")])
    (folder / "art.h").write_text("/* Made by bake/small.py. Change that, not this. */\n" + "".join(f"#define {k} {v}\n" for k, v in consts.items()) + "".join(f"extern const unsigned char art_{k}[];\n" for k in decl) + "".join(f"extern const {'unsigned short' if L.depth == 4 else 'unsigned char'} art_{k}[];\n" for k in ("page", "cells", "figures", "messages")) + (f"extern const {t} art_palettes[];\n" if L.name != "gb" else "") + (f"extern const {t} art_veils[];\n" if veils else ""), newline="\n")
    # Previews: the page with every tile on it, and both messages.
    look = lambda c: np.array([[L.c[v] for v in r] for r in c.a], np.uint8); im = look(P); X, Y = L.bx * 8, L.by * 8
    for i in range(16): im[Y + i // 4 * 32:, X + i % 4 * 32:][:32, :32] = look(stamps[[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 17, 17 + 5, 35 + 2][i]])
    im2 = im.copy(); im2[Y + 40:Y + 88, X:X + 128] = look(message(L, True)); Image.fromarray(np.concatenate([im, im2], 1)).resize((im.shape[1] * 4, im.shape[0] * 2), 0).save(PREVIEW / f"{L.name}.png")
    print(f"{L.name}: {n} tiles, {len(out) // 1024} KB of C")


for L in LOOKS:
    if len(sys.argv) < 2 or L.name in sys.argv[1:]: bake(L)
