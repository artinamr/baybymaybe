"""blinks.py: where the preview shows something for one single picture (it is there, and neither before nor after): the
most suspicious blocks of 16 x 16 points, as seconds and places. What falls or flies past is one too: look at them."""
import os, sys
import numpy as np
from PIL import Image
D = "C:/Nerodyn/story-film/player/m2/c"
names = sorted(os.listdir(D))
B = 20
def load(n):
    a = np.asarray(Image.open(f"{D}/{n}").convert("RGB"), dtype=np.float32)
    h, w = a.shape[0] // B * B, a.shape[1] // B * B
    return a[:h, :w]
def blocks(d):
    h, w = d.shape[0] // B, d.shape[1] // B
    return d.mean(axis=2).reshape(h, B, w, B).mean(axis=(1, 3))
out = []
a, b = load(names[0]), load(names[1])
ab = blocks(np.abs(a - b))
for i in range(2, len(names)):
    c = load(names[i])
    bc, ac = blocks(np.abs(b - c)), blocks(np.abs(a - c))
    s = np.minimum(ab, bc) - ac * 1.3
    for y, x in zip(*np.where(s > 7)):
        out.append((float(s[y, x]), int(names[i - 1][:5]) / 15, int(x), int(y), float(ac[y, x])))
    a, b, ab = b, c, bc
out.sort(reverse=True)
by = {}
for s, t, x, y, q in out:
    by.setdefault(round(t, 2), []).append((s, x, y))
print(len(out), "blocks in", len(by), "pictures")
for t in sorted(by):
    v = by[t]
    print(f"{t:7.2f} s: {len(v):3d} blocks, worst {v[0][0]:.0f} at {(v[0][1] + .5) * B / 640:.2f},{(v[0][2] + .5) * B / 360:.2f}")
