"""slit.py <out.png> <folder> <first> <last> <y 0..1> [y ...]: one row of every picture under the other: time runs down, so what slides is a slant and what flickers is a ladder."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
out, D, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
ys = [float(v) for v in sys.argv[5:]]
K = 6
cols = []
for y in ys:
    rows = []
    for n in range(a, b + 1):
        im = Image.open(f"{D}/{n:05d}.jpg").convert("RGB")
        r = np.asarray(im)[int(y * im.height) - 1:int(y * im.height) + 2].mean(axis=0, keepdims=True)
        rows.append(np.repeat(r, K, axis=0))
    cols.append(np.concatenate(rows)); cols.append(np.full((len(cols[0]), 8, 3), 200.0))
im = Image.fromarray(np.concatenate(cols[:-1], axis=1).astype(np.uint8))
d = ImageDraw.Draw(im); font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
for n in range(a, b + 1):
    if n % 15 == 0: d.text((4, (n - a) * K), f"{n / 30:.1f}", fill=(255, 0, 90), font=font, stroke_width=2, stroke_fill=(255, 255, 255)); d.line((0, (n - a) * K, 30, (n - a) * K), fill=(255, 0, 90))
im.save(out); print(im.size)
