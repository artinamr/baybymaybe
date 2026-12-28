"""The film's first picture against the way in's last: which zoom and shift lays one on the other."""
import numpy as np
from PIL import Image
T = "C:/Nerodyn/story-film/door-test/way/"
W, H = 960, 540
def edges(f):
    a = np.asarray(Image.open(f).convert("L").resize((W, H), Image.LANCZOS), np.float32)
    g = np.hypot(*np.gradient(np.sqrt(a + 1)))
    return g
def fit(fa, fb):
    a, b = edges(fa), edges(fb)
    y, x = np.mgrid[20:H - 20:2, 20:W - 20:2].astype(np.float32)
    ref = b[20:H - 20:2, 20:W - 20:2]
    ref = (ref - ref.mean()) / ref.std()
    def score(z, dx, dy):
        u = (x - W / 2 - dx) / z + W / 2; v = (y - H / 2 - dy) / z + H / 2
        i, j = np.clip(u, 0, W - 2), np.clip(v, 0, H - 2)
        i0, j0 = i.astype(int), j.astype(int); fx, fy = i - i0, j - j0
        s = (a[j0, i0] * (1 - fx) + a[j0, i0 + 1] * fx) * (1 - fy) + (a[j0 + 1, i0] * (1 - fx) + a[j0 + 1, i0 + 1] * fx) * fy
        s = (s - s.mean()) / s.std()
        return float((s * ref).mean())
    best = max((score(z, dx, dy), z, dx, dy) for z in np.arange(.94, 1.071, .01) for dx in range(-24, 25, 4) for dy in range(-24, 25, 4))
    step = [.005, 2, 2]
    while step[1] > .05:
        _, z, dx, dy = best
        c = [(score(z + i * step[0], dx + j * step[1], dy + k * step[2]), z + i * step[0], dx + j * step[1], dy + k * step[2]) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
        n = max(c)
        if n[0] <= best[0] + 1e-6: step = [s / 2 for s in step]
        else: best = n
    return best
for name, a, b in [("way 000000 -> film 0", T + "000000.jpg", "C:/Nerodyn/story-film/m1/c/00000.jpg"), ("way n00033 -> 000000", T + "n00033.jpg", T + "000000.jpg"), ("way n00100 -> n00067", T + "n00100.jpg", T + "n00067.jpg"), ("film 0 -> film 1", "C:/Nerodyn/story-film/m1/c/00000.jpg", "C:/Nerodyn/story-film/m1/c/00001.jpg"), ("film 0 -> film 6", "C:/Nerodyn/story-film/m1/c/00000.jpg", "C:/Nerodyn/story-film/m1/c/00006.jpg"), ("film 0 -> film 15", "C:/Nerodyn/story-film/m1/c/00000.jpg", "C:/Nerodyn/story-film/m1/c/00015.jpg")]:
    s, z, dx, dy = fit(a, b)
    print(f"{name}: {z:.4f} times as large, moved {dx * 2:+.1f} right and {dy * 2:+.1f} down (of 1920; agreement {s:.2f})")
