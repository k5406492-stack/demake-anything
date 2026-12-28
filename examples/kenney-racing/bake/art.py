"""Turns the raw renders into GBA art: a map and foreground layer in shared 16-colour palettes, and 16-colour sprites."""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
HERE = Path(__file__).parent; RAW = HERE / "raw"; OUT = HERE / "../gba/gfx"; OUT.mkdir(exist_ok=True)
M = json.loads((RAW / "meta.json").read_text()); W, H, S = M["W"], M["H"], M["SCALE"]
to15 = lambda a: (np.clip(np.round(np.asarray(a, float) / 255 * 31), 0, 31) * 255 / 31).round().astype(np.uint8)

def shrink(im, w, h, sharp=60):
    return im.resize((w, h), Image.BOX).filter(ImageFilter.UnsharpMask(0.6, sharp, 0))

# --- map
full = Image.new("RGB", (W, H))
for f in RAW.glob("map_*_*.png"):
    x, y = map(int, f.stem.split("_")[1:]); i = Image.open(f).convert("RGB"); full.paste(shrink(i, i.width // 4, i.height // 4), (x, y))
sys.path.insert(0, str(HERE / "../../../skills/demake/tools")); import gfx
LAND, own, idx = gfx.build(np.asarray(full)); pal = LAND; P5 = lambda v: (v * 255 / 31).round().astype(np.uint8)
ground = P5(pal[own[:, None], idx - 1]).reshape(H // 8, W // 8, 8, 8, 3).swapaxes(1, 2).reshape(H, W, 3)
Image.fromarray(ground).save(RAW / "map_gba.png")

# --- foreground: scenery that sits between the camera and where the truck can be
def depth(n):
    b = np.frombuffer((RAW / f"depth_{n}.bin").read_bytes(), np.uint8).reshape(H, W, 4)[::-1].astype(np.int64)
    return ((b[..., 0] << 16) + (b[..., 1] << 8) + b[..., 2]) / 16777215 * 120
sc, co = depth("scene"), depth("corridor")
front = (co < 119) & (sc < co - 0.02)
# The arch casts no doubt: drop single stray pixels, keep the rest.
n = sum(np.roll(np.roll(front, a, 0), b, 1).astype(int) for a in (-1, 0, 1) for b in (-1, 0, 1)); front &= n > 3
cover = front.reshape(H // 8, 8, W // 8, 8).swapaxes(1, 2).reshape(-1, 64)
sheet = gfx.TileSet(); EMPTY = 0xffff
g = np.array([sheet.add(i) for i in idx], np.uint16); f = np.array([sheet.add(np.where(c, i, 0).astype(np.uint8)) if c.any() else EMPTY for i, c in zip(idx, cover)], np.uint16)
(OUT / "tiles.bin").write_bytes(sheet.data); (OUT / "map.bin").write_bytes(g.tobytes()); (OUT / "front.bin").write_bytes(f.tobytes()); (OUT / "colours.bin").write_bytes(own.astype(np.uint8).tobytes())

# --- how much video memory the busiest view needs, with spare rows: agb gives backgrounds 1022 tiles
G, F = (v.reshape(H // 8, W // 8) for v in (g & 0x3fff, np.where(f == EMPTY, EMPTY, f & 0x3fff)))
worst = max((len(set(G[y:y+25, x:x+31].ravel().tolist() + F[y:y+25, x:x+31].ravel().tolist())), x, y) for y in range(H // 8 - 24) for x in range(W // 8 - 30))
err = np.abs(ground.astype(int) - np.asarray(full).astype(int)).mean()
print(f"map {W}x{H}: {len(sheet.seen)} tiles, average colour error {err:.1f} of 255; busiest screen {worst[0]} tiles of 1022"); assert worst[0] < 1000

# --- 16-colour sprites, packed as raw GBA tiles
def pack(idx):
    h, w = idx.shape; o = bytearray()
    for y in range(0, h, 8):
        for x in range(0, w, 8):
            t = idx[y:y+8, x:x+8].ravel(); o += bytes(int(t[i]) | int(t[i+1]) << 4 for i in range(0, 64, 2))
    return bytes(o)
def rgb15(c): return sum((int(round(v / 255 * 31)) & 31) << 5 * i for i, v in enumerate(c))
names = [f"truck_{s}_{i:02d}" for s in range(3) for i in range(M["HEADINGS"])]
def load(n):
    im = Image.open(RAW / f"{n}.png").convert("RGBA"); a = np.asarray(im, float); al = a[..., 3:] / 255
    pre = np.concatenate([a[..., :3] * al, al], 2); k = im.width // 48; p = pre.reshape(48, k, 48, k, 4).mean((1, 3))
    c = p[..., :3] / np.maximum(p[..., 3:], 1e-6); return np.where(p[..., 3:] > 0, c, 0)[8:40, 8:40], p[8:40, 8:40, 3], p[..., 3]
T = [load(n) for n in names]
edge = max(max(np.argwhere(t[2] > .5).max(), 47 - np.argwhere(t[2] > .5).min()) for t in T); assert edge < 40, "truck does not fit in 32x32"
px = np.concatenate([t[0][t[1] > .5] for t in T]); strip = Image.fromarray(px[None].clip(0, 255).astype(np.uint8))
pal = np.array(strip.quantize(15, method=Image.Quantize.MEDIANCUT, kmeans=8).getpalette()[:45]).reshape(15, 3); pal = to15(pal)
def index(c, a, pal): d = ((c[..., None, :] - pal[None, None].astype(float)) ** 2 * [2, 4, 3]).sum(-1); return np.where(a > .5, d.argmin(-1) + 1, 0)
blob = b"".join(pack(index(t[0], t[1], pal)) for t in T); (OUT / "truck.bin").write_bytes(blob)
sh = [load(f"shadow_{i:02d}") for i in range(M["HEADINGS"])]; (OUT / "shadow.bin").write_bytes(b"".join(pack((t[1] > .5).astype(int)) for t in sh))

# Skid marks: a short dark streak at 16 angles, as the ground sees it.
right, down = M["right"], M["down"]; marks = b""
for k in range(16):
    a = k / 16 * math.pi; dx, dz = math.sin(a), math.cos(a); ux, uy = (dx - dz) * right, (dx + dz) * down; L = math.hypot(ux, uy); ux, uy, half = ux / L, uy / L, L * .5 * .34
    m = np.zeros((8, 8), int)
    for y in range(8):
        for x in range(8):
            px_, py_ = x - 3.5, y - 3.5; along, across = px_ * ux + py_ * uy, -px_ * uy + py_ * ux
            if abs(along) <= half + .3 and abs(across) <= .75: m[y, x] = 1
    marks += pack(m)
(OUT / "skid.bin").write_bytes(marks)

# Smoke: the original's puff, at four sizes.
im = Image.open(HERE / "../compare/ref/sprites/smoke.png").convert("RGBA"); smoke = b""
for s in (6, 9, 12, 15):
    a = np.asarray(im.resize((s, s), Image.BOX), float)[..., 3] / 255; c = np.zeros((16, 16), int); o = (16 - s) // 2; c[o:o+s, o:o+s] = (a > .35) * 1 + (a > .8) * 1; smoke += pack(c)
(OUT / "smoke.bin").write_bytes(smoke)
cols = lambda l: "[" + ", ".join(f"Rgb15({v:#06x})" for v in (l + [0] * 16)[:16]) + "]"
land = [cols([0] + [int(c[0]) | int(c[1]) << 5 | int(c[2]) << 10 for c in p]) for p in LAND]
(HERE / "../gba/src/art.rs").write_text(f"""// Made by bake/art.py. Do not edit.
use agb::display::{{Palette16, Rgb15}};
pub const HEADINGS: i32 = {M['HEADINGS']};
pub const MAP_W: i32 = {W};
pub const MAP_H: i32 = {H};
/// Screen pixels per world unit, Q16: across for (x - z), down for (x + z).
pub const RIGHT: i32 = {round(right*65536)};
pub const DOWN: i32 = {round(down*65536)};
/// Map pixel under world point (0, 0).
pub const ORIGIN: (i32, i32) = ({round(W/2 - (M['CENTRE'][0]-M['CENTRE'][1])*right)}, {round(H/2 - (M['CENTRE'][0]+M['CENTRE'][1])*down)});
pub static LAND_COLOURS: [Palette16; {len(land)}] = [{', '.join(f'Palette16::new({c})' for c in land)}];
pub static TRUCK_COLOURS: Palette16 = Palette16::new({cols([0] + [rgb15(c) for c in pal])});
pub static DARK_COLOURS: Palette16 = Palette16::new({cols([0, 0])});
pub static SKID_COLOURS: Palette16 = Palette16::new({cols([0, rgb15((24,24,30))])});
pub static SMOKE_COLOURS: Palette16 = Palette16::new({cols([0, rgb15((150,152,166)), rgb15((190,192,204))])});
""")
