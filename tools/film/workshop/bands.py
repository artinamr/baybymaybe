"""bands.py <plate.png> <seconds> <tag>: does rounding to eight bits show as steps in the dark? (the film's own grade, read only)"""
import importlib.util, os, sys
import numpy as np
from PIL import Image
T = r"C:\Nerodyn\wt\farm\tools"
sys.dont_write_bytecode = True
sys.path.insert(0, T)
spec = importlib.util.spec_from_file_location("develop", os.path.join(T, "develop.py"))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
src, t, tag = sys.argv[1], float(sys.argv[2]), sys.argv[3]
p = D.read16(src)
a = D.develop(p, t)
print(os.path.basename(src), p.shape, "plate", round(float(p.min()), 3), round(float(p.max()), 3), "picture", np.round(np.percentile(a, [1, 10, 50, 90]), 3))
h, w = a.shape[:2]
e = (a * 255 + 0.5).astype(np.uint8)
# Where is it smooth and dark? The gradient of the float picture, in codes of eight bits, over 24 pixels.
g = a.mean(2) * 255
k = 24
small = g[: h // k * k, : w // k * k].reshape(h // k, k, w // k, k)
flat = small.max((1, 3)) - small.min((1, 3))
m = small.mean((1, 3))
smooth = (flat < 2.5) & (flat > 0.3) & (m < 90)
print("smooth dark blocks:", round(100 * smooth.mean(), 1), "% of the picture; median code there", np.median(m[smooth]) if smooth.any() else None)
# The biggest patch of them.
ys, xs = np.nonzero(smooth)
if len(ys):
    best, at = -1, None
    for y in range(0, h // k - 9, 2):
        for x in range(0, w // k - 15, 2):
            s = smooth[y : y + 10, x : x + 16].mean()
            if s > best:
                best, at = s, (y, x)
    y, x = at[0] * k, at[1] * k
    c = slice(y, y + 240), slice(x, x + 384)
    def amp(v):
        lo, hi = np.percentile(a[c] * 255, [1, 99])
        return np.clip((v - lo + 0.5) / max(6, hi - lo + 1) * 255, 0, 255).astype(np.uint8)
    rng = np.random.default_rng(3)
    d = np.floor(a[c] * 255 + rng.random(a[c].shape))
    out = np.concatenate([amp(a[c] * 255), amp(e[c].astype(float)), amp(d)], 1)
    Image.fromarray(out).save(f"C:/Nerodyn/story-film/player/shots/bands-{tag}.png")
    print("patch at", x, y, "smooth share", round(best, 2), "codes from", *np.percentile(a[c] * 255, [1, 99]).round(1))
