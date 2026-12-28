"""Puts screenshots side by side, enlarged:  python tools/sheet.py out.png columns scale a.png b.png ..."""
import sys
from PIL import Image
out, cols, k = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); pics = [Image.open(p).convert("RGB") for p in sys.argv[4:]]
w, h = pics[0].size; sheet = Image.new("RGB", (cols * (w * k + 6), -(-len(pics) // cols) * (h * k + 6)))
for i, p in enumerate(pics): sheet.paste(p.resize((w * k, h * k), Image.NEAREST), (i % cols * (w * k + 6), i // cols * (h * k + 6)))
sheet.save(out)
