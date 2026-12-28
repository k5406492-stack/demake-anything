"""Splits a picture into GBA tiles: 8x8 pixels, 16 colours each, sharing up to 15 palettes."""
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

def build(rgb, palettes=15, rounds=8, seed=1):
    """Returns (palettes [P,15,3] in 0-31, palette number per tile, colour index 1-15 per pixel as [tiles,64])."""
    rng = np.random.default_rng(seed); h, w, _ = rgb.shape
    t = to15(rgb).reshape(h // 8, 8, w // 8, 8, 3).swapaxes(1, 2).reshape(-1, 64, 3).astype(np.float32) * WEIGHT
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
            return kmeans(px, 15, 6 if r else 12, rng, pal[p] if r else None)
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
