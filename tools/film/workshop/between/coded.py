"""
The twelve test places as the page gets them from a decoder: the picture, and under it the strip with the depth (light) and the
moves (colour), as a picture of eight bits a colour, 1920 x 1152. For shader.mjs.

    python -B coded.py            all twelve
"""
import os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import lab as L
from PIL import Image

PLACES = [1.5, 43.8, 47.4, 68.8, 81.3, 88.6, 90.5, 99.2, 117.6, 130.0, 142.6, 152.0]
OUT = f"{HERE}/coded"
for t in PLACES:
    for k, x in enumerate((t, t + 1 / 120, t + 1 / 60)):
        n = "%06d" % round(x * 1000)
        to = f"{OUT}/{n}.png"
        if os.path.exists(to): continue
        pic = np.asarray(Image.open(f"{L.D}/{n}.jpg").convert("RGB"))
        if k == 1:
            low = np.zeros((72, 1920, 3), np.uint8)
        else:
            y, u, v = [q.astype(np.float32) for q in L.strip(*L.raw(n), 1.0, 1.0, 1, 0.6, 10)]
            y, u, v = (y / 4 - 16) / 219, (u / 4 - 128) / 224, (v / 4 - 128) / 224
            U, V = [np.repeat(np.repeat(q, 2, 0), 2, 1) for q in (u, v)]
            low = np.stack([y + 1.5748 * V, y - 0.187324 * U - 0.468124 * V, y + 1.8556 * U], -1)
            low = np.uint8(np.round(np.clip(low, 0, 1) * 255))
        Image.fromarray(np.concatenate([pic, low])).save(to, compress_level=1)
        print(n, end=" ", flush=True)
print()
