"""
THE LIGHT IN THE AIR, HELD AGAINST THE TRUTH: works comp.air out for the moments tools/airdump.py put down, in the way
the film does it and with a great many slices, and says how far apart they are on the finished picture (of 255).

    python tools/aircheck.py <dir of .pkl> [old=1] [sheet=out.jpg] [only=n031]        (old=1: 72 fixed slices, as it was)
"""
import glob
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import MagicMock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "film")]
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(k, MagicMock())
import numpy as np

import comp as C
import hall as H

A = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)


def roof(c):
    d, half, n, pen, w, x0 = (c[k] for k in ("d", "half", "n", "pen", "w", "x0"))

    def g(P):
        u = np.maximum(H.ROOF - P[..., 2], 0.0) / d[2]
        x = P[..., 0] + d[0] * u
        y = P[..., 1] + d[1] * u
        i = np.clip(np.round((x - x0) / w).astype(np.int32), 0, n - 1)
        out = np.ones_like(x)
        e = 0.03 + u * pen
        for j in (-1, 0, 1):
            k = np.clip(i + j, 0, n - 1)
            f = np.abs(x - (x0 + k * w)) - half[k]
            v = np.clip(f / e + 0.5, 0, 1)
            out = out * v * v * (3 - 2 * v)
        out = np.where((y > H.WALL_Y - 44) & (y < H.WALL_Y) & (np.abs(x) < 53), out, 0)
        return np.where(P[..., 2] < H.ROOF, out, 0).astype(np.float32)

    return g


def door(d, k_):
    def g(P):
        u = np.maximum(H.WALL_Y - P[..., 1], 0.0) / d[1]
        x = P[..., 0] + d[0] * u
        z = P[..., 2] + d[2] * u
        k = k_ * H.DOOR_W / 2
        e = 0.05 + u * 0.016
        a = np.clip((k - np.abs(x)) / e + 0.5, 0, 1) * np.clip((0.0 + H.DOOR_H - z) / e + 0.5, 0, 1)
        return np.where(P[..., 1] < H.WALL_Y, a, 0).astype(np.float32)

    return g


def depth(name, w, h):
    from PIL import Image

    for p in (f"C:/Nerodyn/story-film/final/plates/{name if name[0] == 'n' else f'{round(int(name) * 60 / 1000):05d}'}.z.png", *glob.glob(f"C:/Nerodyn/story-film/farm/ck*/{name}*.z.png")):
        if os.path.exists(p):
            c = np.asarray(Image.open(p).resize((w, h), Image.NEAREST), np.float32) / 255
            return C.FAR * (C.NEAR / C.FAR) ** c, p
    return None, None


def one(p):
    d = pickle.load(open(p, "rb"))
    n = os.path.basename(p)[:-4]
    w, h = 480, 270
    z, src = depth(n, w, h)
    if z is None:
        z = np.full((h, w), 30.0, np.float32)
    suns = []
    for u, g, k in zip(d["suns"], d["gates"], d["names"]):
        suns.append(dict(u, gate=roof(g) if k.startswith("gate") else door(np.asarray(u["dir"], np.float32), d["k"])))
    cam = d["cam"]
    cam.w, cam.h = w, h
    zero = np.zeros((h, w, 3), np.float32)
    # On a middling grey, so that what the eye would see of it is counted.
    base = zero + 0.03
    kw = dict(lamps=d["lamps"], sun=suns, seed=d["t"], low=4, **d["air"])
    s0 = time.time()
    a = C.air(base, z, cam, slices=72, near=False, **kw) if A.get("old") == "1" else C.air(base, z, cam, **kw)
    s1 = time.time()
    b = C.air(base, z, cam, slices=1100, near=False, **kw)
    f = [np.clip(C.film(x, **d["grade"]), 0, 1) * 255 for x in (a, b)]
    q = np.abs(f[0] - f[1]).max(-1)
    y, x = np.unravel_index(int(q.argmax()), q.shape)
    return n, float(q.max()), (x / w, y / h), float(np.percentile(q, 99)), float((f[0] - f[1]).mean()), s1 - s0, src is not None, f


if __name__ == "__main__":
    P = sorted(glob.glob(os.path.join(sys.argv[1], "*.pkl")), key=lambda p: (-int(os.path.basename(p)[1:-4]) if os.path.basename(p)[0] == "n" else int(os.path.basename(p)[:-4])))
    P = [p for p in P if A.get("only", "") in os.path.basename(p)]
    with ProcessPoolExecutor(3) as ex:
        R = list(ex.map(one, P))
    for n, m, (x, y), q, mean, s, z, _ in R:
        print(f"{n:>7}  most {m:5.1f} at ({x:.2f}, {y:.2f})   one in a hundred over {q:4.1f}   on the whole {mean:+.2f}   {s:4.1f} s{'' if z else '   (depth not known: 30 m)'}")
    if "sheet" in A:
        from PIL import Image

        W = Image.new("RGB", (960, 270 * len(R)))
        for i, r in enumerate(R):
            for j in (0, 1):
                W.paste(Image.fromarray(r[7][j].astype(np.uint8)), (480 * j, 270 * i))
        W.save(A["sheet"], quality=92)
