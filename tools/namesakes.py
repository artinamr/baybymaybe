"""
THE SAME NAME AGAIN AND AGAIN IN ONE PICTURE OF THE STORM? The heaps have 32 prints among 55,527 tiles; where fifty of them can be read at once,
chance alone makes five of one. This says for every picture which names can be read how often (the finished pictures' depth says what stands in the way).

    python tools/namesakes.py [5234] [5780] [step=3] [least=12]      (least: how tall the letters are, in points of a picture 1920 wide)

(Needs C:/Nerodyn/story-film/out/storm_in.npz.)
"""
import collections
import math
import os
import sys
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise", "mathutils.kdtree", "mathutils.bvhtree"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
sys.path.append(r"C:\Nerodyn\tools\pylib")
import numpy as np
import cv2

import camera as CAM
import prints as PN
import storm as ST

NAMES = [n for n, *_ in (PN.JOBS + PN.EVENING)]
LOCAL = np.array([(u, -0.0285, v) for u in (-0.31, -0.22, -0.13, -0.04) for v in (0.105, 0.155, 0.20)])
PLATES = "C:/Nerodyn/story-film/final/plates"
NEAR, FAR, W = 0.7, 90.0, 1920


def turn(q, v):
    """v (k,3) turned by every one of q (n,4; w first): (n,k,3)."""
    R = ST.axes(q)                       # rows: the tile's axes in the hall
    return np.einsum("ka,nab->nkb", v, R)


def seen(s, f, least, zm=None, any=False):
    """[(tile, letters' height in points, x, y, metres)] of everything whose name can be read on picture f (zm: metres to what stands there, if the picture isn't drawn). `any`: even one letter of it, and from the side."""
    t = f / 60
    e, l, fov = (np.asarray(v, float) for v in CAM.at(t))
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r)
    B, k = np.stack([r, np.cross(r, d), d], 1), math.tan(math.radians(float(fov)) / 2)
    p, q = s.at(t)
    H = W * 9 / 16
    c = (p - e) @ B
    ok = np.flatnonzero((c[:, 2] > 0.3) & (c[:, 2] < 40) & (np.abs(c[:, 0]) < c[:, 2] * k * 1.2 + 0.5) & (np.abs(c[:, 1]) < c[:, 2] * k * 0.7 + 0.5))
    P, Q = p[ok], q[ok]
    front = turn(Q, np.array([[0, -1.0, 0]]))[:, 0]
    to = e - P
    m = (front * to).sum(1) / np.linalg.norm(to, axis=1)
    g = m > (0.01 if any else 0.2)
    ok, P, Q = ok[g], P[g], Q[g]
    w = turn(Q, LOCAL) + P[:, None]
    C = (w - e) @ B
    x, y = W / 2 * (1 + C[..., 0] / C[..., 2] / k), H / 2 - W / 2 * C[..., 1] / C[..., 2] / k
    tall = np.minimum(np.hypot(x[:, 2] - x[:, 0], y[:, 2] - y[:, 0]), np.hypot(x[:, 9] - x[:, 0], y[:, 9] - y[:, 0]) / 0.27 * 0.135)
    free = (x > 0) & (x < W) & (y > 0) & (y < H) & (C[..., 2] > 0.2)
    z = f"{PLATES}/{f:05d}.z.png"
    z = cv2.imread(z, cv2.IMREAD_UNCHANGED) if zm is None and os.path.exists(z) else None
    if z is not None:
        zm = FAR * 2.0 ** (-((z if z.ndim == 2 else z[..., 0]) / 255.0) * math.log2(FAR / NEAR))
    if zm is not None:
        i, j = np.clip((y / H * zm.shape[0]).astype(int), 0, zm.shape[0] - 1), np.clip((x / W * zm.shape[1]).astype(int), 0, zm.shape[1] - 1)
        free &= C[..., 2] <= (zm[i, j] * 1.10 + 0.25 if any else zm[i, j] * 1.05 + 0.06)
    if any:
        tall = np.maximum(np.hypot(x[:, 2] - x[:, 0], y[:, 2] - y[:, 0]), np.hypot(x[:, 9] - x[:, 0], y[:, 9] - y[:, 0]) / 0.27 * 0.135)
    g = (free.sum(1) >= (1 if any else 8)) & (tall >= least)
    return [(int(a), float(b), float(c_), float(d_), float(h)) for a, b, c_, d_, h in zip(ok[g], tall[g], x[g].mean(1), y[g].mean(1), C[g][:, :, 2].mean(1))], z is not None


if __name__ == "__main__":
    A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    n = [int(a) for a in sys.argv[1:] if "=" not in a] or [5234, 5780]
    d = np.load("C:/Nerodyn/story-film/out/storm_in.npz")
    s = ST.Storm(d["p0"], d["q0"], d["id"], d["tone"])
    ids = np.floor(d["id"] + 0.5).astype(int)
    for f in range(n[0], n[1], int(A.get("step", 3))):
        v, z = seen(s, f, float(A.get("least", 12)))
        c = collections.Counter(NAMES[ids[a]] for a, *_ in v)
        print(f"{f}{' ' if z else '?'} {len(v):4d} can be read; " + ", ".join(f"{k} {m}" for k, m in c.most_common(5)), flush=True)
