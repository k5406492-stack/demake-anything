"""Makes the pictures in media/ from plain captures: nothing is drawn on them. Needs the two films first:
node compare/film.mjs out/bot0.keys.json out/film 4 840 2;  node compare/film.mjs out/bot0.keys.json out/still 20 840 34 2
gbarun.py with the same keys, --every 1, --telemetry out/filmg.csv and --out out/filmg"""
import csv
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent; OUT, MEDIA = ROOT / "out", ROOT / "media"
rows = [[int(v) for v in r] for r in list(csv.reader(open(OUT / "filmg.csv")))[1:]]; frame = {r[1]: r[0] for r in rows if r[12] == 1}
STILLS = {"start": 20, "corner": 428, "pits": 632}
def gba(t, n): return Image.open(OUT / f"filmg/f{frame[t] + 1:05d}.png").convert("RGB").resize((240 * n, 160 * n), Image.NEAREST)
def original(t, folder="film"): return Image.open(OUT / f"{folder}/o{t:05d}.png").convert("RGB")
def pair(t):
    im = Image.new("RGBA", (968, 320)); im.paste(original(t), (0, 0)); im.paste(gba(t, 2), (488, 0)); return im
def save(name, frames, ms, **how):
    frames[0].save(MEDIA / name, save_all=True, append_images=frames[1:], duration=ms, loop=0, **how); print(name, len(frames), "frames", round((MEDIA / name).stat().st_size / 1e6, 1), "MB")
if __name__ == "__main__":
    MEDIA.mkdir(exist_ok=True)
    for name, t in STILLS.items(): original(t, "still").resize((720, 480), Image.LANCZOS).save(MEDIA / f"{name}-original.png", optimize=True); gba(t, 3).save(MEDIA / f"{name}-gba.png", optimize=True)
    save("racing.webp", [gba(t, 3) for t in range(4, 800, 2)], 33, lossless=True, quality=60, method=3)
    save("side-by-side.webp", [pair(t) for t in range(4, 800, 4)], 67, quality=82, method=3)
