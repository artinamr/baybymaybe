"""strips.py <folder> <from s> <to s> [w h]: how light the picture is where the page's top bar, its foot and its words stand (percentiles of relative luminance 0..1),
and what ink (#0a0b10) and paper (#f4f1ea) would have for contrast on the worst tenth of it, without any ground."""
import sys, os
import numpy as np
from PIL import Image
D, a, z = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
W, H = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1425, 810)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
lum = lambda im: (lin(im / 255.0) * [0.2126, 0.7152, 0.0722]).sum(-1)
ink, paper = lum(np.array([10, 11, 16.0])), lum(np.array([244, 241, 234.0]))
con = lambda p, q: (max(p, q) + 0.05) / (min(p, q) + 0.05)
# (cover fit of the 16:9 picture in the window)
k = max(W / 16, H / 9); vw, vh = W / (16 * k), H / (9 * k)
def box(im, x0, y0, x1, y1):
    h, w = im.shape[:2]
    f = lambda x, v: 0.5 + (x - 0.5) * v
    return im[int(f(y0, vh) * h):max(int(f(y1, vh) * h), int(f(y0, vh) * h) + 2), int(f(x0, vw) * w):int(f(x1, vw) * w)]
AREAS = dict(top=(0.02, 0.02, 0.98, 0.075), foot=(0.02, 0.925, 0.98, 0.965), title=(0.025, 0.15, 0.40, 0.36), line=(0.025, 0.36, 0.36, 0.45))
print("   s    " + "".join(f"{n:>30s}" for n in AREAS)); print("        " + "   5%   50%   95%  ink paper  " * len(AREAS))
for f in sorted(os.listdir(D)):
    if not f.endswith(".jpg"): continue
    s = int(f[:-4]) / 30
    if not a <= s <= z: continue
    im = np.asarray(Image.open(f"{D}/{f}").convert("RGB")).astype(float)
    row = f"{s:7.2f}"
    for n, b in AREAS.items():
        v = lum(box(im, *b)); p = np.percentile(v, [5, 50, 95])
        row += f"   {p[0]:.2f} {p[1]:.2f} {p[2]:.2f}  {con(ink, np.percentile(v, 10)):4.1f} {con(paper, np.percentile(v, 90)):4.1f}"
    print(row)
