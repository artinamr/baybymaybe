"""
THE EVENING'S PICTURE, MADE FIT TO STAND BEHIND SOMEBODY. The sun on the water is
thousands of times as bright as the water; a figure before that has steps for an
outline, and the path itself is a slab of white. Here the water's light is laid
between gold and white by how many times brighter it is, so its glitter shows, and
what is taken away comes back as a glow round it.

    <blender's python> -I tools/eveningtone.py <full.exr> film/tex/evening.exr [preview.jpg]
"""
import sys
import numpy as np
import OpenImageIO as oiio

src, dst = sys.argv[1], sys.argv[2]
a = oiio.ImageBuf(src).get_pixels(oiio.FLOAT)[..., :3]
H, W = a.shape[:2]


def blur(x, r):
    for ax in (0, 1):
        for _ in range(3):
            n = x.shape[ax]
            p = np.concatenate([np.repeat(np.take(x, [0], ax), r + 1, ax), x, np.repeat(np.take(x, [n - 1], ax), r, ax)], ax)
            c = np.cumsum(p, ax, dtype=np.float64)
            i = np.arange(n)
            x = ((np.take(c, i + 2 * r + 1, ax) - np.take(c, i, ax)) / (2 * r + 1)).astype(np.float32)
    return x


L = a.max(2)
rows = np.flatnonzero((L > 40).any(1))
gap = np.flatnonzero(np.diff(rows) > 8)         # the disc, a stretch of sky, and then the water
sea = rows[gap[0] + 1] if len(gap) else 0
KNEE = 2.0
m = np.maximum(a.max(2, keepdims=True), 1e-6)
up = np.log2(np.maximum(m / KNEE, 1.0))         # doublings over the gold of the water
print("doublings in the path, 5..95%:", np.percentile(up[sea:][up[sea:] > 0.5], [5, 25, 50, 75, 95]).round(1))
u = np.clip(up / 10.5, 0, 1)
lum = KNEE + 1.7 * u ** 1.7                       # how bright it is drawn
white = np.clip((up - 0.8) / 8.6, 0, 1) ** 1.25   # and how white
gold = a / m
tone = lum * (gold * (1 - white) + white)
over = np.clip(a - 2.6, 0, 26)
over[:sea] = 0
glow = 0.0025 * blur(over, 6) + 0.005 * blur(over, 18) + 0.010 * blur(over, 60)
glow[:sea] *= 0.6
out = np.minimum(a, 6.0)                        # the sky as it is, and the sun as white as it gets
out[sea:] = np.where(m[sea:] > KNEE, tone[sea:], a[sea:])
out += glow
print("rows of the disc and the path:", rows[0], rows[gap[0]] if len(gap) else None, rows[-1], "most", out.max((0, 1)).round(2), "glow", glow.max().round(3))
b = oiio.ImageBuf(oiio.ImageSpec(W, H, 3, oiio.HALF))
b.specmod().attribute("compression", "dwaa:45")
b.set_pixels(oiio.ROI(), out.astype(np.float32))
assert b.write(dst), b.geterror()
if len(sys.argv) > 3:
    def show(v):
        v = np.clip(v * 0.574, 0, None)
        m = np.maximum(v.max(-1, keepdims=True), 1e-6)
        n = np.where(m > 0.7, 0.7 + 0.3 * (1 - np.exp(-(np.maximum(m, 0.7) - 0.7) / 0.3 / (1 + np.maximum(m - 0.7, 0) / 1.9))), m)
        g = 1 - 1 / (0.10 * np.maximum(m - n, 0) + 1)
        y = np.clip(v * n / m * (1 - g) + n * g, 0, 1)
        return np.where(y <= 0.0031308, y * 12.92, 1.055 * np.maximum(y, 1e-8) ** (1 / 2.4) - 0.055)
    x0, x1 = int(W * 0.43), int(W * 0.65)
    y0, y1 = rows[0] - 40, min(rows[-1] + 20, H)
    p = np.concatenate([show(a[y0:y1, x0:x1]), show(out[y0:y1, x0:x1])], 1).astype(np.float32)
    q = oiio.ImageBuf(oiio.ImageSpec(p.shape[1], p.shape[0], 3, oiio.UINT8))
    q.set_pixels(oiio.ROI(), p)
    q.write(sys.argv[3])
