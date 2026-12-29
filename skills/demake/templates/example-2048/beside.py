#!/usr/bin/env python3
"""Takes pictures of the ROM and of the original (headless Chrome, its own page and styles) in the same state, side by side.
The keys stop 150 frames before each picture and the original's animations are skipped to their end, so both are at rest.
For the GBA version (its telemetry holds the board first).   python proof/beside.py INPUT NAME FRAME [FRAME ...]   Set CHROME to the browser."""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading
from pathlib import Path
from PIL import Image, ImageChops
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools")); import play
keys, name, frames = sys.argv[1], sys.argv[2], [int(f) for f in sys.argv[3:]]
chrome = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chrome") or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
work = ROOT / "out/runs/beside"; rows = {}
for f in frames:
    held = {k: v for k, v in play.parse_input(keys).items() if k < f - 150}
    if held: held[max(held) + 1] = set()
    rows[f] = play.run(ROOT / "out/2048.gba", f + 1, work, keys=held, shots=[f], telemetry=True)[-1]
state = {}
def trim(im, edge=24):
    """Cuts the page's empty border down to a thin edge."""
    box = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((0, 0)))).convert("L").point(lambda v: 255 * (v > 24)).getbbox()
    return im.crop((max(box[0] - edge, 0), max(box[1] - edge, 0), min(box[2] + edge, im.width), min(box[3] + edge, im.height)))
class Page(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a): super().__init__(*a, directory=str(ROOT / "ref"))
    def log_message(s, *a): pass
    def do_GET(s):
        if s.path != "/": return super().do_GET()
        html = (ROOT / "ref/index.html").read_text(encoding="utf8").replace("<head>", "<head><script>localStorage.clear();" + "".join(f"localStorage.setItem({json.dumps(k)},{json.dumps(v)});" for k, v in state.items()) + "</script><style>*,*:after{animation-delay:-9s!important}</style>").encode()
        s.send_response(200); s.send_header("Content-Type", "text/html"); s.end_headers(); s.wfile.write(html)
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page); threading.Thread(target=server.serve_forever, daemon=True).start()
pairs = []
for f in frames:
    r = rows[f]; e = [r[3 + i // 6] >> i % 6 * 5 & 31 for i in range(16)]
    cells = [[{"position": {"x": x, "y": y}, "value": 2 ** e[x * 4 + y]} if e[x * 4 + y] else None for y in range(4)] for x in range(4)]
    state.update(bestScore=str(r[7]), gameState=json.dumps(dict(grid=dict(size=4, cells=cells), score=r[6], over=bool(r[8] & 1), won=bool(r[8] & 2), keepPlaying=bool(r[8] & 4))))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}", "--window-size=560,820", "--force-device-scale-factor=2", "--virtual-time-budget=15000", f"--screenshot={work / 'web.png'}", f"http://127.0.0.1:{server.server_port}/"], capture_output=True, timeout=50)
    a, b = trim(Image.open(work / "web.png").convert("RGB")), Image.open(work / f"f{f:05d}.png").convert("RGB").resize((960, 640), Image.NEAREST)
    a = a.resize((round(a.width * 640 / a.height), 640), Image.LANCZOS); im = Image.new("RGBA", (a.width + b.width + 16, 640)); im.paste(a, (0, 0)); im.paste(b, (a.width + 16, 0)); pairs.append(im)
sheet = Image.new("RGBA", (max(p.width for p in pairs), len(pairs) * 656 - 16))
for i, p in enumerate(pairs): sheet.paste(p, (0, i * 656))
sheet.save(ROOT / "out" / name); print("wrote", ROOT.name + "/out/" + name)
