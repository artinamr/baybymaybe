"""A chart of flat colours as AVIF in several ways; what Pillow reads back; and the same numbers for the browser to check."""
import json
import numpy as np
from PIL import Image
D = "C:/Nerodyn/story-film/player/avif/"
rng = np.random.default_rng(1)
cols = [(g, g, g) for g in range(8, 250, 6)] + [tuple(int(v) for v in rng.integers(20, 235, 3)) for _ in range(23)]
cols = cols[:64]
a = np.zeros((512, 512, 3), np.uint8)
for i, c in enumerate(cols): a[i // 8 * 64:i // 8 * 64 + 64, i % 8 * 64:i % 8 * 64 + 64] = c
im = Image.fromarray(a)
im.save(D + "chart.png")
kinds = {"q62-420": dict(quality=62, subsampling="4:2:0"), "q95-420": dict(quality=95, subsampling="4:2:0"), "q95-444": dict(quality=95, subsampling="4:4:4"),
         "q95-420-lim": dict(quality=95, subsampling="4:2:0", range="limited"), "q62-420-lim": dict(quality=62, subsampling="4:2:0", range="limited")}
Y = np.array([.2126, .7152, .0722])
def off(got):
    d = []
    for i, c in enumerate(cols):
        p = got[i // 8 * 64 + 16:i // 8 * 64 + 48, i % 8 * 64 + 16:i % 8 * 64 + 48].reshape(-1, 3).astype(float).mean(0)
        e = p - np.array(c, float); y = e @ Y
        d.append([y, (e[2] - y) / 1.8556, (e[0] - y) / 1.5748])
    return np.mean(d, 0)
for k, o in kinds.items():
    im.save(D + k + ".avif", "AVIF", speed=4, **o)
    print("Pillow", k, off(np.asarray(Image.open(D + k + ".avif").convert("RGB"))).round(3))
json.dump({"cols": cols, "kinds": list(kinds)}, open(D + "chart.json", "w"))
