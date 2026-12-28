"""Joins the two films side by side into docs/side-by-side.webp and .gif. Run film.mjs and gbarun.py --every 1 first."""
import csv, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).parent; OUT = HERE / "../out"; DOCS = HERE / "../../../docs"
rows = [[int(v) for v in r] for r in list(csv.reader(open(OUT / "filmg.csv")))[1:]]; frame = {r[1]: r[0] for r in rows if r[12] == 1}
keys = json.load(open(OUT / "bot0.keys.json"))
def font(size, bold=True):
    for n in (["segoeuib.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"] if bold else ["segoeui.ttf", "DejaVuSans.ttf", "Arial.ttf"]):
        try: return ImageFont.truetype(n, size)
        except OSError: pass
    return ImageFont.load_default(size)
INK, BG, DIM, HOT = (244, 239, 226), (38, 39, 46), (170, 172, 184), (255, 206, 84)
def panel(t):
    s = Image.new("RGB", (968, 392), BG); d = ImageDraw.Draw(s)
    d.text((2, 5), "Original", INK, font(18)); d.text((82, 8), "three.js in a browser", DIM, font(14, False)); d.text((490, 5), "Demake", INK, font(18)); d.text((564, 8), "Game Boy Advance, 240 x 160", DIM, font(14, False))
    s.paste(Image.open(OUT / f"film/o{t:05d}.png").convert("RGB"), (0, 34)); s.paste(Image.open(OUT / f"filmg/f{frame[t]+1:05d}.png").convert("RGB").resize((480, 320), 0), (488, 34))
    x, z = keys[t - 1]
    d.text((334, 365), "Same keys:", DIM, font(14, False))
    for i, (name, on) in enumerate((("left", x < 0), ("right", x > 0), ("gas", z > 0), ("brake", z < 0))):
        d.rounded_rectangle((414 + i * 58, 363, 466 + i * 58, 385), 5, HOT if on else (56, 58, 67)); d.text((440 + i * 58, 374), name, BG if on else DIM, font(13), anchor="mm")
    return s
def make(step, size=None):
    with ThreadPoolExecutor(8) as p: f = list(p.map(panel, range(4, 841, step)))
    return [i.resize(size, Image.LANCZOS) for i in f] if size else f
if __name__ == "__main__":
    f = make(4); f[100].save(OUT / "strip.png"); f[0].save(DOCS / "side-by-side.webp", save_all=True, append_images=f[1:], duration=67, loop=0, quality=62, method=3)
    g = [i.quantize(96, dither=Image.Dither.NONE) for i in make(6, (726, 294))]; g[0].save(DOCS / "side-by-side.gif", save_all=True, append_images=g[1:], duration=100, loop=0, optimize=False)
    for n in ("webp", "gif"): print(n, round((DOCS / f"side-by-side.{n}").stat().st_size / 1e6, 1), "MB")
