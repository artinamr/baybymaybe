"""How far the picture moves at each rest while the film breathes (half a second of film each way): by the camera and the
depth picture, in pixels of a 1920-wide picture; and by comparing the frames themselves (blocks), for what moves by itself."""
import json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
m = json.load(open("C:/Nerodyn/story-film/film.meta.json", encoding="utf-8"))
ts = open("C:/Nerodyn/wt/story/components/story/timeline.ts", encoding="utf-8").read()
stops = ts[ts.index("const STOPS"):ts.index("export const RESTS")]
R = [float(a) for a in re.findall(r"\[([\d.]+), [\d.]+\]", stops)] + [29.6]
mp = m["map"]
def t_of(P):
    for (p0, t0), (p1, t1) in zip(mp, mp[1:]):
        if P <= p1: return t0 + (t1 - t0) * (P - p0) / (p1 - p0)
    return mp[-1][1]
cam = np.array(m["camera"], float)
def pose(t):
    i = min(len(cam) - 2, max(0, int(np.searchsorted(cam[:, 0], t, "right") - 1)))
    f = (t - cam[i, 0]) / (cam[i + 1, 0] - cam[i, 0])
    a, b = cam[i, 1:].copy(), cam[i + 1, 1:].copy()
    if np.dot(a[3:7], b[3:7]) < 0: b[3:7] *= -1
    c = a + (b - a) * f
    c[3:7] /= np.linalg.norm(c[3:7])
    return c
def rot(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
Z = Path("C:/Nerodyn/story-film/m1/z")
C = Path("C:/Nerodyn/story-film/m1/c")
zf = sorted(Z.glob("*.*")); cf = sorted(C.glob("*.*"))
fps = 30
num = lambda f: int(re.search(r"\d+", f.stem).group())
zi = {num(f): f for f in zf}; ci = {num(f): f for f in cf}
print("frames", len(cf), cf[0].name, cf[1].name, cf[-1].name, "depth", len(zf))
near, far = m["depth"]["near"], m["depth"]["far"]
def moved(t, dt):
    k = min(ci, key=lambda i: abs(i - round(t * fps)))
    d = np.asarray(Image.open(zi[min(zi, key=lambda i: abs(i - k))]).convert("L").resize((96, 54), Image.BOX), float) / 255
    dist = far * (near / far) ** d   # white = near (log)
    a, b = pose(t), pose(min(cam[-1, 0], max(0, t + dt)))
    fa = 0.5 / np.tan(np.radians(a[7]) / 2); fb = 0.5 / np.tan(np.radians(b[7]) / 2)
    v, u = np.mgrid[0:54, 0:96]
    u = (u + 0.5) / 96; v = (v + 0.5) / 54
    X = np.stack([(u - 0.5) * (16 / 9) / fa * dist, -(v - 0.5) / fa * dist, -dist], -1)
    W = X @ rot(a[3:7]).T + a[:3]
    Y = (W - b[:3]) @ rot(b[3:7])
    z = np.maximum(1e-3, -Y[..., 2])
    u2 = 0.5 + Y[..., 0] / z * fb / (16 / 9); v2 = 0.5 - Y[..., 1] / z * fb
    px = np.hypot((u2 - u) * 1920, (v2 - v) * 1080)
    return np.median(px), np.percentile(px, 95)
print(" P      t       camera, px each way at half a second: median / 95th of the picture;   px a second")
for P in R:
    t = t_of(P)
    A = [moved(t, d) for d in (-0.5, 0.5)]
    s = moved(t, 0.05)
    print(f"{P:6.2f} {t:7.2f}   back {A[0][0]:6.1f} / {A[0][1]:6.1f}   on {A[1][0]:6.1f} / {A[1][1]:6.1f}   speed {s[0]*20:6.1f} / {s[1]*20:6.1f}")
