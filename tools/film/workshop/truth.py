"""truth.py [folder of frames] [digits] [ext]: the page's pictures (harness/truth.mjs) against the frames they were made from."""
import json, sys
import numpy as np
from PIL import Image, ImageFilter
src = sys.argv[1] if len(sys.argv) > 1 else "C:/Nerodyn/story-film/m1/c"
S = "C:/Nerodyn/story-film/player/shots/"
tiles = []
for r in json.load(open(S + "truth.json")):
    page = Image.open(f"{S}truth-{r['t']:g}.png").convert("RGB")
    im = Image.open(f"{src}/{round(r['frame']):05d}.jpg").convert("RGB"); w, h = im.size
    cx, cy, hx, hy = r["v"]
    want = im.resize(page.size, Image.BICUBIC, box=((cx - hx) * w, (cy - hy) * h, (cx + hx) * w, (cy + hy) * h))
    a, b = (np.asarray(x.filter(ImageFilter.GaussianBlur(3)), float) for x in (page, want))
    d = a - b
    lum = b.mean(2)
    bands = [(0, 24), (24, 64), (64, 128), (128, 200), (200, 256)]
    print(f"{r['t']:6.1f} s  off by (r, g, b) {np.round(np.median(d, (0, 1)), 1).tolist()}, nine tenths within {np.quantile(np.abs(d), 0.9):.1f};  by lightness: " +
          "  ".join(f"{lo}-{hi - 1}: {np.median(d[(lum >= lo) & (lum < hi)]):+.1f}" for lo, hi in bands if ((lum >= lo) & (lum < hi)).mean() > 0.01))
    pair = Image.new("RGB", (page.width, page.height // 2)); half = (page.width // 2, page.height // 2)
    pair.paste(want.resize(half, Image.LANCZOS), (0, 0)); pair.paste(page.resize(half, Image.LANCZOS), (half[0], 0)); tiles.append(pair)
sheet = Image.new("RGB", (tiles[0].width, sum(t.height for t in tiles)))
y = 0
for t in tiles: sheet.paste(t, (0, y)); y += t.height
sheet.resize((sheet.width * 3 // 4, sheet.height * 3 // 4), Image.LANCZOS).save(S + "truth.jpg", quality=88)
