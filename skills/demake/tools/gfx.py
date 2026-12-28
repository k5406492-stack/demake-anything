"""Picture tools for GBA games. Needs numpy; Pillow to open files.

    import gfx, numpy as np; from PIL import Image
    palettes, which, pixels = gfx.build(np.asarray(Image.open("map.png").convert("RGB")))   # big background
    tiles = gfx.TileSet(); numbers = [tiles.add(p) for p in pixels]                          # shared, mirrored
    colours, frames = gfx.sprites([rgba_array, ...])                                         # 16-colour sprites
    font = gfx.font()                                                                        # 8x8 letters
"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np

def to15(a): return np.clip(np.round(np.asarray(a, np.float32) / 255 * 31), 0, 31).astype(np.int32)
WEIGHT = np.array([2, 4, 3], np.float32) ** .5           # eyes notice green most

def kmeans(px, k, rounds, rng, start=None):
    c = start if start is not None else px[rng.choice(len(px), k, replace=len(px) < k)].copy()
    for _ in range(rounds):
        i = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1); n = np.bincount(i, minlength=k)
        for d in range(3): c[:, d] = np.where(n > 0, np.bincount(i, px[:, d], k) / np.maximum(n, 1), c[:, d])
        lost = np.flatnonzero(n == 0)
        if len(lost):                                      # give unused colours to the worst-matched pixels
            err = ((px - c[i]) ** 2).sum(-1); c[lost] = px[np.argsort(err)[-len(lost):]]
    return c

def shared_colours(rgb, count):
    """The picture redrawn in `count` colours, so that one surface is the same colour in every tile it crosses."""
    from PIL import Image
    q = Image.fromarray(np.asarray(rgb, np.uint8)).quantize(count, method=Image.Quantize.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE).convert("RGB")
    return to15(np.asarray(q))

def build(rgb, palettes=15, rounds=8, seed=1, shared=96):
    """Returns (palettes [P,15,3] in 0-31, palette number per tile, colour index 1-15 per pixel as [tiles,64]).
    All palettes pick from `shared` colours, or flat areas would show square patches where palettes change."""
    rng = np.random.default_rng(seed); h, w, _ = rgb.shape; flat = shared_colours(rgb, shared)
    t = flat.reshape(h // 8, 8, w // 8, 8, 3).swapaxes(1, 2).reshape(-1, 64, 3).astype(np.float32) * WEIGHT
    allowed = np.unique(flat.reshape(-1, 3), axis=0).astype(np.float32) * WEIGHT
    # Start by grouping tiles whose average colour and spread are alike.
    feat = np.concatenate([t.mean(1), t.std(1), np.quantile(t, .9, axis=1), np.quantile(t, .1, axis=1)], 1)
    g = feat[rng.choice(len(feat), palettes, replace=False)]
    for _ in range(15):
        own = ((feat[:, None] - g[None]) ** 2).sum(-1).argmin(1)
        g = np.stack([feat[own == p].mean(0) if (own == p).any() else feat[rng.integers(len(feat))] for p in range(palettes)])
    pal = [None] * palettes
    for r in range(rounds):
        picks = [rng.integers(1 << 30) for _ in range(palettes)]
        def refine(p):
            rng = np.random.default_rng(picks[p]); px = t[own == p].reshape(-1, 3)
            if not len(px): px = t[rng.integers(len(t))]
            if len(px) > 6000: px = px[rng.choice(len(px), 6000, replace=False)]
            c = kmeans(px, 15, 6 if r else 12, rng, pal[p] if r else None)
            # Snap to shared colours; give any slot this wastes to the shared colour the tiles miss most.
            c = np.unique(allowed[((c[:, None] - allowed[None]) ** 2).sum(-1).argmin(1)], axis=0)
            while len(c) < 15:
                miss = ((px[:, None] - c[None]) ** 2).sum(-1).min(1)
                if miss.max() == 0: break
                u, inv = np.unique(px, axis=0, return_inverse=True); c = np.concatenate([c, u[np.bincount(inv.ravel(), miss).argmax()][None]])
            return np.concatenate([c, np.repeat(c[:1], 15 - len(c), 0)])
        with ThreadPoolExecutor(8) as pool: pal = list(pool.map(refine, range(palettes)))
        miss = lambda q: np.concatenate([((c[:, :, None] - q[None, None]) ** 2).sum(-1).min(-1).sum(1) for c in np.array_split(t, 32)])
        with ThreadPoolExecutor(8) as pool: err = np.stack(list(pool.map(miss, pal)), 1)
        own = err.argmin(1)
    out = np.clip(np.round(np.stack(pal) / WEIGHT), 0, 31).astype(np.int32); idx = np.empty((len(t), 64), np.uint8)
    for p in range(palettes):
        m = np.flatnonzero(own == p); q = out[p] * WEIGHT
        for c in np.array_split(m, 8): idx[c] = ((t[c][:, :, None] - q[None, None]) ** 2).sum(-1).argmin(-1) + 1
    return out, own, idx

class TileSet:
    """Collects tiles, reusing any it already has, mirrored ones included."""
    def __init__(s): s.seen, s.data = {}, bytearray()
    def add(s, i):
        """Returns tile number with flip flags in bits 14 (sideways) and 15 (upside down)."""
        i = i.reshape(8, 8)
        for flag, v in ((0, i), (1 << 14, i[:, ::-1]), (1 << 15, i[::-1]), (3 << 14, i[::-1, ::-1])):
            n = s.seen.get(v.tobytes())
            if n is not None: return n | flag
        n = s.seen[i.tobytes()] = len(s.seen); f = i.ravel(); s.data += (f[::2] | f[1::2] << 4).astype(np.uint8).tobytes()
        assert n < 1 << 14, "too many different tiles"
        return n


def rgb15(c):
    """An (r, g, b) in 0-255 as the GBA's 15-bit number."""
    r, g, b = (int(v) for v in to15(c)); return r | g << 5 | b << 10

def pack(idx):
    """Colour numbers 0-15 as [height, width], multiples of 8, into the GBA's sprite and tile byte order."""
    h, w = idx.shape; o = bytearray()
    for y in range(0, h, 8):
        for x in range(0, w, 8):
            t = np.asarray(idx[y:y+8, x:x+8]).ravel().astype(np.uint8); o += (t[::2] | t[1::2] << 4).tobytes()
    return bytes(o)

def sprites(frames, colours=15, seed=1):
    """RGBA pictures (0-255, all sharing one palette) to ([r,g,b] palette in 0-255, list of packed frames).
    Colour 0 is see-through. Sizes must be ones the GBA has: 8, 16, 32 or 64 square, or 16x8, 32x8, 32x16, 64x32 and those turned."""
    frames = [np.asarray(f, np.float32) for f in frames]; solid = [f[..., 3] > 127 for f in frames]
    px = np.concatenate([f[s][:, :3] for f, s in zip(frames, solid)]) * WEIGHT; rng = np.random.default_rng(seed)
    if len(px) > 60000: px = px[rng.choice(len(px), 60000, replace=False)]
    exact = np.unique(np.round(px / WEIGHT), axis=0)
    pal = exact * WEIGHT if len(exact) <= colours else kmeans(px, colours, 20, rng)
    near = lambda f: (((f[..., None, :3] * WEIGHT) - pal) ** 2).sum(-1).argmin(-1) + 1
    return (pal / WEIGHT).round().astype(int).tolist(), [pack(np.where(s, near(f), 0)) for f, s in zip(frames, solid)]

_FONT = """0:01110 10001 10011 10101 11001 10001 01110|1:00100 01100 00100 00100 00100 00100 01110|2:01110 10001 00001 00110 01000 10000 11111
3:11110 00001 00001 01110 00001 00001 11110|4:00010 00110 01010 10010 11111 00010 00010|5:11111 10000 11110 00001 00001 10001 01110
6:01110 10000 10000 11110 10001 10001 01110|7:11111 00001 00010 00100 01000 01000 01000|8:01110 10001 10001 01110 10001 10001 01110
9:01110 10001 10001 01111 00001 00001 01110|A:01110 10001 10001 11111 10001 10001 10001|B:11110 10001 10001 11110 10001 10001 11110
C:01110 10001 10000 10000 10000 10001 01110|D:11110 10001 10001 10001 10001 10001 11110|E:11111 10000 10000 11110 10000 10000 11111
F:11111 10000 10000 11110 10000 10000 10000|G:01110 10001 10000 10111 10001 10001 01110|H:10001 10001 10001 11111 10001 10001 10001
I:01110 00100 00100 00100 00100 00100 01110|J:00111 00010 00010 00010 00010 10010 01100|K:10001 10010 10100 11000 10100 10010 10001
L:10000 10000 10000 10000 10000 10000 11111|M:10001 11011 10101 10101 10001 10001 10001|N:10001 11001 10101 10011 10001 10001 10001
O:01110 10001 10001 10001 10001 10001 01110|P:11110 10001 10001 11110 10000 10000 10000|Q:01110 10001 10001 10001 10101 10010 01101
R:11110 10001 10001 11110 10100 10010 10001|S:01111 10000 10000 01110 00001 00001 11110|T:11111 00100 00100 00100 00100 00100 00100
U:10001 10001 10001 10001 10001 10001 01110|V:10001 10001 10001 10001 10001 01010 00100|W:10001 10001 10001 10101 10101 10101 01010
X:10001 10001 01010 00100 01010 10001 10001|Y:10001 10001 01010 00100 00100 00100 00100|Z:11111 00001 00010 00100 01000 10000 11111
.:00000 00000 00000 00000 00000 01100 01100|-:00000 00000 00000 11111 00000 00000 00000|':00100 00100 01000 00000 00000 00000 00000"""
GLYPHS = {g[0]: np.array([[int(c) for c in r] for r in g[2:].split()]) for l in _FONT.split("\n") for g in l.split("|")}
GLYPHS[":"] = np.array([[int(c) for c in r] for r in "00000 01100 01100 00000 01100 01100 00000".split()])
LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-':"

def outlined(m, w, h, x=1, y=0, shades=(1, 1)):
    """Ink with a dark edge (colour 2) all round, so text reads on any background. Shades colour the top and bottom half."""
    s = np.zeros((h + 2, w + 2), int); s[y+1:y+1+m.shape[0], x+1:x+1+m.shape[1]] = m; edge = np.zeros_like(s)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): edge |= np.roll(np.roll(s, a, 0), b, 1)
    ink, edge = s[1:-1, 1:-1], edge[1:-1, 1:-1]; rows = np.arange(h)[:, None]
    return np.where(ink > 0, np.where(rows < y + m.shape[0] / 2, *shades), np.where(edge > 0, 2, 0))

def font():
    """Packed 8x8 sprites for LETTERS, in order, 6 pixels apart when written."""
    return b"".join(pack(outlined(GLYPHS[c], 8, 8)) for c in LETTERS)

def word(text, scale=1):
    """A word as 0/1 pixels, for titles."""
    m = np.concatenate([np.pad(GLYPHS[c], ((0, 0), (0, 1))) if c in GLYPHS else np.zeros((7, 4), int) for c in text], 1); return np.kron(m, np.ones((scale, scale), int))
