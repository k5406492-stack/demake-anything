"""Pictures for every console but the Game Boy Advance (that one has gfx.py). Needs numpy; Pillow to open files.

    import tiles
    bank = tiles.Bank("nes")                                            # tiles, each kept once, mirrored ones reused where the console can
    font = tiles.letters(bank, "0123456789ABC ", ink=(255,255,255), paper=(0,0,0))       # {letter: map entry}
    page = tiles.picture(bank, rgb_array, palettes=2)                   # .map .looks .palettes .preview
    hero = tiles.Bank("nes"); start = tiles.sprite(hero, rgba_array, palette)            # tiles in the order the console wants them
    tiles.write("gen/nes", "nes", dict(tiles=bank, sprites=hero, map=page.map), dict(W=32))        # art.h and art.c

Consoles: gb gbc nes sms gg md snes. Colours are (red, green, blue), 0 to 255. A palette is a list of them, colour 0 first.
"""
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import gfx

# free: colours a background palette can hold besides colour 0. zero: what colour 0 is. square: how many pixels share a palette.
SPECS = {
    "gb":   dict(free=3, zero="own", palettes=1, square=8, flips=False, planes="pairs", bits=2),
    "gbc":  dict(free=3, zero="own", palettes=8, square=8, flips=True, planes="pairs", bits=2),
    "nes":  dict(free=3, zero="shared", palettes=4, square=16, flips=False, planes="pairs", bits=2),
    "sms":  dict(free=15, zero="own", palettes=2, square=8, flips=True, planes="rows", bits=4),
    "gg":   dict(free=15, zero="own", palettes=2, square=8, flips=True, planes="rows", bits=4),
    "md":   dict(free=15, zero="clear", palettes=4, square=8, flips=True, planes="chunky", bits=4),
    "snes": dict(free=15, zero="clear", palettes=8, square=8, flips=True, planes="snes", bits=4),
}
NES = """666666 002a88 1412a7 3b00a4 5c007e 6e0040 6c0600 561d00 333500 0b4800 005200 004f08 00404d 000000 000000 000000
adadad 155fd9 4240ff 7527fe a01acc b71e7b b53120 994e00 6b6d00 388700 0c9300 008f32 007c8d 000000 000000 000000
fffeff 64b0ff 9290ff c676ff f36aff fe6ecc fe8170 ea9e22 bcbe00 88d800 5ce430 45e082 48cdde 4f4f4f 000000 000000
fffeff c0dfff d3d2ff e8c8ff fbc2ff fec4ea feccc5 f7d8a5 e4e594 cfef96 bdf4ab b3f3cc b5ebf2 b8b8b8 000000 000000""".split()
NES_RGB = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in NES], float); _NES_USE = [i for i in range(64) if i % 16 < 14 and i not in (13, 0x20)]   # 13 upsets televisions; 0x0f is the black to use
ROOM = dict(gb=256, gbc=512, nes=256, sms=448, gg=448, md=1300, snes=1024)       # tiles the background can use, at most
STEPS = {"gbc": 31, "sms": 3, "gg": 15, "md": 7, "snes": 31}


def snap(rgb, console):
    """The nearest colours the console can show. Look at the result: rounding can turn beige green. Then choose by eye."""
    a = np.clip(np.asarray(rgb, float), 0, 255)
    if console == "gb": return np.repeat(np.round((a @ np.array([.3, .59, .11]))[..., None] / 85) * 85, 3, -1)
    if console == "nes":
        far = (((a[..., None, :] - NES_RGB[_NES_USE]) * gfx.WEIGHT) ** 2).sum(-1); return NES_RGB[np.array(_NES_USE)[far.argmin(-1)]]
    return np.round(np.round(a / 255 * STEPS[console]) * 255 / STEPS[console])


def number(rgb, console):
    """A colour as the console writes it."""
    c = snap(rgb, console)
    if console == "gb": return int(3 - round(float(c[0]) / 85))
    if console == "nes": n = [i for i in _NES_USE if (NES_RGB[i] == c).all()][0]; return 15 if not c.any() else n
    r, g, b = (int(round(float(v) / 255 * STEPS[console])) for v in c)
    return {"gbc": r | g << 5 | b << 10, "snes": r | g << 5 | b << 10, "sms": r | g << 2 | b << 4, "gg": r | g << 4 | b << 8, "md": b << 9 | g << 5 | r << 1}[console]


def pack(i, console):
    """One 8 x 8 tile of colour numbers, as the console stores it."""
    kind = SPECS[console]["planes"]; i = np.asarray(i, np.uint8).reshape(8, 8)
    if kind == "chunky": return (i[:, ::2] << 4 | i[:, 1::2]).astype(np.uint8).tobytes()
    p = [np.packbits(i >> b & 1, axis=1)[:, 0] for b in range(SPECS[console]["bits"])]
    if kind == "snes": return np.stack(p[:2], 1).tobytes() + np.stack(p[2:], 1).tobytes()
    return np.stack(p, 1).tobytes()            # GBDK takes the NES's tiles in this order too, and turns them round itself


class Bank:
    """Collects tiles. `first` is the number of the first one in the console's memory."""
    def __init__(s, console, first=0, reuse=True): s.console, s.first, s.reuse, s.seen, s.data = console, first, reuse, {}, bytearray()
    def __len__(s): return len(s.data) // (8 * SPECS[s.console]["bits"])
    def add(s, i):
        """Returns (number, mirrored sideways, upside down)."""
        i = np.asarray(i, np.uint8).reshape(8, 8)
        for f, v in enumerate((i, i[:, ::-1], i[::-1], i[::-1, ::-1]) if SPECS[s.console]["flips"] else (i,)):
            if s.reuse and v.tobytes() in s.seen: return s.seen[v.tobytes()], f & 1, f >> 1
        n = s.seen[i.tobytes()] = s.first + len(s); s.data += pack(i, s.console); return n, 0, 0


def entry(console, tile, palette=0, sideways=0, upside_down=0, front=0):
    """What goes into the background map. For gb, gbc and nes: (tile, look), as they are written separately."""
    if console == "md": return tile | sideways << 11 | upside_down << 12 | palette << 13 | front << 15
    if console == "snes": return tile | palette << 10 | front << 13 | sideways << 14 | upside_down << 15
    if console in ("sms", "gg"): return tile | sideways << 9 | upside_down << 10 | palette << 11 | front << 12
    if console == "gbc": return tile, palette | sideways << 5 | upside_down << 6 | front << 7
    return tile, palette


def nearest(px, palette): return (((np.asarray(px, float)[..., None, :3] - np.asarray(palette, float)) * gfx.WEIGHT) ** 2).sum(-1).argmin(-1)


def fit(blocks, console, count, keep=()):
    """Palettes for blocks [n, pixels, 3] of snapped colours: (list of palettes, palette of each block)."""
    spec = SPECS[console]; keep = [tuple(c) for c in snap(np.array(keep, float).reshape(-1, 3), console)]; zero = keep[0] if keep else None
    if console == "gb": return [[(255,) * 3, (170,) * 3, (85,) * 3, (0,) * 3]], np.zeros(len(blocks), int)
    if zero is None:
        u, n = np.unique(blocks.reshape(-1, 3), axis=0, return_counts=True); zero = tuple(u[n.argmax()])
    room = spec["free"] + (spec["zero"] == "own"); lead = [zero] if spec["zero"] == "shared" else []
    sets = [frozenset(map(tuple, np.unique(b, axis=0))) - set(lead) for b in blocks]
    # If every block's colours fit without loss, use exactly those.
    groups = []
    for s in sorted(set(sets), key=len, reverse=True):
        best = min((g for g in groups if len(g | s) <= room), key=lambda g: len(g | s) - len(g), default=None)
        if best is not None: best |= s
        else: groups.append(set(s))
    if len(groups) <= count and all(len(g) <= room for g in groups): return _finish(groups, keep, spec, zero, room), np.array([next(k for k, g in enumerate(groups) if s <= g) for s in sets])
    # Otherwise group blocks that look alike, choose colours for each group, let every block pick again, and repeat.
    w = blocks * gfx.WEIGHT; rng = np.random.default_rng(1); feat = np.concatenate([w.mean(1), w.std(1)], 1); own = ((feat[:, None] - gfx.kmeans(feat, count, 12, rng)[None]) ** 2).sum(-1).argmin(1)
    for _ in range(8):
        groups = []
        for p in range(count):
            px = w[own == p].reshape(-1, 3) if (own == p).any() else w[rng.integers(len(w))]; px = px[rng.choice(len(px), min(len(px), 6000), replace=False)]
            groups.append({tuple(c) for c in snap(gfx.kmeans(px, room, 10, rng) / gfx.WEIGHT, console)} - set(lead))
        err = np.stack([((w[:, :, None] - np.array(lead + list(g))[None, None] * gfx.WEIGHT) ** 2).sum(-1).min(-1).sum(1) for g in groups], 1); own = err.argmin(1)
    return _finish(groups, keep, spec, zero, room), own


def _finish(groups, keep, spec, zero, room):
    out = []
    for g in groups:
        rest = sorted(g - {zero}, key=sum, reverse=True); p = [zero] + rest if spec["zero"] == "shared" or zero in g else rest
        if spec["zero"] == "clear": p = [zero] + sorted(g, key=sum, reverse=True)       # colour 0 is see-through: what is used starts at 1
        size = spec["free"] + 1; out.append((p + [p[-1]] * size)[:size])
    return out


def picture(bank, rgb, palettes=None, keep=()):
    """A background picture, sizes in multiples of 8 (16 for the NES). `keep[0]` is the colour behind everything.

    Returns .map (rows of entries), .looks (gb, gbc, nes: palettes, for the NES packed as set_bkg_attributes_nes16x16 wants them),
    .palettes, .preview (what the console will show) and .w, .h in tiles."""
    con = bank.console; spec = SPECS[con]; q = spec["square"]; a = snap(np.asarray(rgb)[..., :3], con); h, w, _ = a.shape; assert not h % q and not w % q, f"sizes must be multiples of {q}"
    blocks = a.reshape(h // q, q, w // q, q, 3).swapaxes(1, 2).reshape(-1, q * q, 3); pals, own = fit(blocks, con, palettes or spec["palettes"], keep)
    clear = spec["zero"] == "clear"; idx = np.empty((h, w), np.uint8); own = own.reshape(h // q, w // q); show = np.empty_like(a)
    for y in range(h // q):
        for x in range(w // q):
            s = np.s_[y * q:y * q + q, x * q:x * q + q]; p = pals[own[y, x]]; idx[s] = nearest(a[s], p[1:]) + 1 if clear else nearest(a[s], p); show[s] = np.array(p)[idx[s]]
    m = [entry(con, *(lambda t: (t[0], int(own[y // q, x // q]), t[1], t[2]))(bank.add(idx[y:y + 8, x:x + 8]))) for y in range(0, h, 8) for x in range(0, w, 8)]; looks = None
    if con in ("gb", "gbc", "nes"): looks = [e[1] for e in m]; m = [e[0] for e in m]
    if con == "nes":
        o = np.pad(own, ((0, own.shape[0] % 2), (0, own.shape[1] % 2))); looks = [int(o[y, x] | o[y, x + 1] << 2 | o[y + 1, x] << 4 | o[y + 1, x + 1] << 6) for y in range(0, o.shape[0], 2) for x in range(0, o.shape[1], 2)]
    return SimpleNamespace(map=m, looks=looks, palettes=pals, preview=show.astype(np.uint8), w=w // 8, h=h // 8)


def sprite(bank, rgba, palette, columns=None):
    """Adds a picture with see-through parts (alpha under 128) and returns its first tile's number. The bank must have reuse=False.
    Colour 0 of the palette is the see-through one. Tiles go down the columns for md (and gb, gbc, nes, sms, gg in 8 x 16 mode: columns=2), else along the rows."""
    a = np.asarray(rgba); h, w = a.shape[:2]; assert not bank.reuse and not h % 8 and not w % 8; start = bank.first + len(bank)
    i = np.where(a[..., 3] > 127, nearest(snap(a[..., :3], bank.console), palette[1:]) + 1, 0); cut = lambda y, x: bank.add(i[y:y + 8, x:x + 8])
    if bank.console == "md": [cut(y, x) for x in range(0, w, 8) for y in range(0, h, 8)]
    elif columns == 2: [cut(y + k, x) for y in range(0, h, 16) for x in range(0, w, 8) for k in (0, 8)]
    else: [cut(y, x) for y in range(0, h, 8) for x in range(0, w, 8)]
    return start


def letters(bank, text, palette, ink=-1, paper=0):
    """8 x 8 letters (capitals, figures and . - ' : and space). ink and paper are colours, or their numbers in the palette. Returns {letter: tile number}."""
    out = {}; ink, paper = (v if isinstance(v, int) else int(nearest(snap(v, bank.console), palette)) for v in (ink, paper)); ink %= len(palette)
    for c in text:
        i = np.full((8, 8), paper, np.uint8); g = gfx.GLYPHS.get(c)
        if g is not None: i[:7, 1:6] = np.where(g > 0, ink, paper)
        keep, bank.reuse = bank.reuse, False; out[c] = bank.add(i)[0]; bank.reuse = keep       # in the order given, so that code can count on it
    return out


def colours(palettes, console): return [number(c, console) for p in palettes for c in p]


def write(folder, console, arrays, numbers={}, wide=()):
    """art.c and art.h. An array may be a Bank, a list of numbers or bytes. Names get art_ in front, and numbers are #defined.
    A list becomes bytes if all of it fits, else 16-bit numbers. Name it in `wide` to have 16 bits always, so that its type cannot change by itself."""
    head = "/* Made by a script in bake/. Change that, not this. */\n"; c, h = [head + '#include "art.h"\n'], [head]; folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    for name, v in arrays.items():
        if isinstance(v, Bank) and len(v) > ROOM[console]: print(f"{console}: {name} has {len(v)} tiles, and there is room for {ROOM[console]}. Simplify the picture, or load part of it later")
        if isinstance(v, Bank) and console == "md": kind = "unsigned long"; v = [int.from_bytes(v.data[i:i + 4], "big") for i in range(0, len(v.data), 4)]
        else: v = list(v.data if isinstance(v, Bank) else v); kind = "unsigned char" if max(v, default=0) < 256 and name not in ("palettes", *wide) and not (name == "map" and console in ("md", "snes", "sms", "gg")) else "unsigned short"
        if name == "palettes" and console in ("gb", "nes", "sms"): kind = "unsigned char"
        h.append(f"extern const {kind} art_{name}[{len(v)}];\n"); c.append(f"const {kind} art_{name}[{len(v)}] = {{\n" + "".join("  " + ",".join(map(str, v[i:i + 24])) + ",\n" for i in range(0, len(v), 24)) + "};\n")
    h += [f"#define {k} {v}\n" for k, v in numbers.items()]; (folder / "art.c").write_text("".join(c), newline="\n"); (folder / "art.h").write_text("".join(h), newline="\n")
