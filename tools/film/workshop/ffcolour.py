import sys, glob
from PIL import Image
import numpy as np
t = 103.617
import os
P = "C:/Nerodyn/story-film/farm/p3"
fs = sorted(f for f in os.listdir(P) if f[:5].isdigit())
print(fs[:3], fs[-2:], len(fs))
for k in (3108, 3109):
    f = [x for x in fs if x.startswith(f"{k:05d}") and not ".z" in x]
    if not f: continue
    a = np.asarray(Image.open(f"{P}/{f[0]}").convert("RGB"), float)
    h, w = a.shape[:2]
    u0, u1 = 18 / 32, 19 / 32; v0, v1 = 10 / 18, 11 / 18
    g = 0.988; F = lambda x: 0.5 + (x - 0.5) * g
    b = a[int(F(v0) * h):int(F(v1) * h), int(F(u0) * w):int(F(u1) * w)]
    print(f[0], a.shape, "the field's mean", b.mean((0, 1)).round(1), "most common", b[::3, ::3].reshape(-1, 3).mean(0).round(1), "brightest blue", np.percentile(b[..., 2], [5, 50, 95]))
