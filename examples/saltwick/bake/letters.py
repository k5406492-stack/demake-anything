"""The game's own small letters, up to five pixels wide and eight high, and writing with them."""
import numpy as np
import gfx

_LOW = """a2:01110 00001 01111 10001 01111|b0:10000 10000 11110 10001 10001 10001 11110|c2:0111 1000 1000 1000 0111|d0:00001 00001 01111 10001 10001 10001 01111|e2:01110 10001 11111 10000 01110|f0:0011 0100 1110 0100 0100 0100 0100
g2:01111 10001 10001 01111 00001 01110|h0:10000 10000 11110 10001 10001 10001 10001|i0:1 0 1 1 1 1 1|j0:01 00 01 01 01 01 01 10|k0:1000 1000 1001 1010 1100 1010 1001|l0:10 10 10 10 10 10 01|m2:11110 10101 10101 10101 10101
n2:11110 10001 10001 10001 10001|o2:01110 10001 10001 10001 01110|p2:11110 10001 10001 11110 10000 10000|q2:01111 10001 10001 01111 00001 00001|r2:1011 1100 1000 1000 1000|s2:0111 1000 0110 0001 1110|t0:0100 0100 1110 0100 0100 0100 0011
u2:10001 10001 10001 10001 01111|v2:10001 10001 10001 01010 00100|w2:10001 10101 10101 10101 01010|x2:10001 01010 00100 01010 10001|y2:10001 10001 10001 01111 00001 01110|z2:1111 0001 0110 1000 1111
!0:1 1 1 1 1 0 1|?0:01110 10001 00001 00110 00100 00000 00100|,5:01 01 10|.5:11 11|'0:1 1|-3:111|+1:00100 00100 11111 00100 00100"""
GLYPHS = {k: v for k, v in gfx.GLYPHS.items() if k.isalnum() or k == ":"}
for _g in _LOW.replace("\n", "|").split("|"):
    _rows = _g[3:].split(); _a = np.zeros((8, len(_rows[0])), int); _a[int(_g[1]):int(_g[1]) + len(_rows)] = [[int(c) for c in r] for r in _rows]; GLYPHS[_g[0]] = _a
GLYPHS = {k: np.pad(v, ((0, 8 - len(v)), (0, 0))) for k, v in GLYPHS.items()}


def write(words):
    """A line of text, 8 pixels high, 0 and 1."""
    parts = [np.pad(GLYPHS[c], ((0, 0), (0, 1))) if c != " " else np.zeros((8, 3), int) for c in words]; return np.concatenate(parts, 1)[:, :-1]


def wrap(words, width):
    """Lines no wider than that, and as even as they can be."""
    def cut(w):
        lines = [""]
        for word in words.split():
            line = (lines[-1] + " " + word).strip()
            if write(line).shape[1] <= w: lines[-1] = line
            else: lines.append(word)
        return lines
    n = len(cut(width)); return next(cut(w) for w in range(40, width + 1) if len(cut(w)) == n and all(write(l).shape[1] <= w for l in cut(w)))
