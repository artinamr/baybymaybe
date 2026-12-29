"""How fast things go by themselves, and how near they are then: what the strip's colour has to hold (and what is cut off where the card hands it over as red, green and blue)."""
import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Nerodyn\wt\farm\tools"); sys.path.append(r"C:\Nerodyn\tools\pylib")
import numpy as np, cv2, between as B
D, M = "C:/Nerodyn/story-film/farm/y2", "C:/Nerodyn/story-film/out/mv1"
names = sorted(f[:6] for f in os.listdir(M))
def rgb(e, c, sy, y0, sc):
    y = y0 + sy * e
    cb, cr = c[..., 0] * sc / 2, c[..., 1] * sc / 2
    return np.stack([y + 1.5748 * cr, y - 0.187324 * cb - 0.468124 * cr, y + 1.8556 * cb], -1)
for n in names:
    z = cv2.imread(f"{D}/{n}.z.png", -1).astype(np.float32) / 255
    v = B.read(f"{M}/{n}.m.png")
    e, w = B.field(z, v)
    s = np.hypot(w[..., 0], w[..., 1])
    e2 = e[::2, ::2]
    c = B.code(w)
    out = []
    for sy, y0, sc in ((1, 0, 1), (0.7, 0.15, 0.5), (0.7, 0.15, 0.6), (0.6, 0.2, 0.6), (0.8, 0.1, 0.5)):
        q = rgb(e2, c, sy, y0, sc)
        bad = ((q < 0) | (q > 1)).any(-1)
        out.append(f"{bad.mean() * 100:5.2f}")
    print(n, "still %4.1f%%" % ((s < 0.01).mean() * 100), "  tiny (under .1) %4.1f%%" % (((s >= 0.01) & (s < 0.1)).mean() * 100), "  points: median of what moves %5.2f, 99th %6.1f, most %6.1f" % (np.median(s[s >= 0.01]) if (s >= 0.01).any() else 0, np.percentile(s, 99), s.max()), "  e %.2f..%.2f" % (e.min(), e.max()), "  cut off %:", *out)
