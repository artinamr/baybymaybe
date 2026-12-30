"""python -B pool.py <tag> <P> <hand suffix> <x,y> : how the light the lamp adds falls off round the hand (rings of a tenth of the height)."""
import sys, numpy as np
from PIL import Image
tag, P, suf, at = sys.argv[1:5]
x, y = [float(v) for v in at.split(",")]
a, b = [np.asarray(Image.open(f"shots/{tag}-{P}-{n}.png").convert("RGB")).astype(np.float32) @ np.array([.3, .59, .11]) for n in ("page", "hand" + suf)]
h, w = a.shape
yy, xx = np.mgrid[0:h, 0:w]
r = np.hypot(xx - x * w, yy - y * h) / h
d = b - a
print(P, at, " ".join(f"{k/10:.1f}:{d[(r >= k/10) & (r < (k+1)/10)].mean():.0f}" for k in range(0, 13)), "| film there", " ".join(f"{a[(r >= k/10) & (r < (k+1)/10)].mean():.0f}" for k in range(0, 13, 2)))
