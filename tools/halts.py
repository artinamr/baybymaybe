"""
DOES THE RECORD OF MOVEMENT STUMBLE? (tools/leaps.py finds what leaps; this finds what halts for one picture, or goes only half the way.)
Every point of a picture is followed into the next and the one after (how far away it is, the cameras, its own movement: final/moves). What it
does by itself in the middle one should lie between what it does before and after. Where before and after agree and the middle one doesn't,
the record is wrong: a thing was handed from one holder to the next in that very moment (moves.py then saw only one side of it).
(Only what goes along steadily: a flap that falls or a machine that shakes under its stamp is meant to do that.)

    python tools/halts.py <folder of .m.png> [from=<sixtieth>] [to=<sixtieth>] [least=1.0] [list=40] [save=<file of the pictures' numbers>]

`least`: points of 1920 in a sixtieth of a second.
"""
import math
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np

import between as B
from changes import SX, SY, name, number, rim

LOG = math.log2(B.FAR / B.NEAR)
NEAR = dict(interpolation=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)


def load(d, k):
    m = cv2.imread(os.path.join(d, name(k) + ".m.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    return m[..., 0] / 65535, np.dstack([m[..., 2] - 32768, m[..., 1] - 32768]) / 64


def step(z, v, sx, sy, p, q):
    """Where a point seen at sx, sy by camera p (z how near it is, v its own movement) is seen by camera q, and how near it is by then."""
    R = np.array([[i @ j for j in (p.r, p.u, p.d)] for i in (q.r, q.u, q.d)])
    o = np.array([i @ (p.e - q.e) for i in (q.r, q.u, q.d)])
    m = B.FAR * np.exp2(-z * LOG)
    a, b = (2 * sx - 1) * p.k * m, (1 - 2 * sy) * p.kv * m
    X, Y, Z = [R[j, 0] * a + R[j, 1] * b + R[j, 2] * m + o[j] for j in range(3)]
    Z = np.maximum(Z, 0.05)
    return 0.5 + 0.5 * X / Z / q.k + v[..., 0] / 1920, 0.5 - 0.5 * Y / Z / q.kv + v[..., 1] / 1080, -np.log2(Z / B.FAR) / LOG


def at(a, sx, sy):
    return cv2.remap(a, (sx * B.DW - 0.5).astype(np.float32), (sy * B.DH - 0.5).astype(np.float32), **NEAR)


def stretch(job):
    d, K, least = job
    cv2.setNumThreads(1)
    out, S, C = [], [load(d, k) for k in K[:2]], [B.Lens(k / 60) for k in K[:2]]
    for k in K[2:]:
        S.append(load(d, k)); C.append(B.Lens(k / 60))
        (za, va), (zb, vb), (zc, vc) = S
        x1, y1, n1 = step(za, va, SX, SY, C[0], C[1])
        zb1, vb1 = at(zb, x1, y1), at(vb, x1, y1)
        x2, y2, n2 = step(zb1, vb1, x1, y1, C[1], C[2])
        vc1 = at(vc, x2, y2)
        ok = (np.abs(zb1 - n1) * LOG < 0.07) & (np.abs(at(zc, x2, y2) - n2) * LOG < 0.07) & (rim(za) == 0)
        for x, y in ((x1, y1), (x2, y2)):
            ok &= (x > 0.004) & (x < 0.996) & (y > 0.006) & (y < 0.994)
        mid = (va + vc1) / 2
        e, r, big = np.linalg.norm(vb1 - mid, axis=-1), np.linalg.norm(va - vc1, axis=-1), np.linalg.norm(mid, axis=-1)
        slow = np.minimum(np.linalg.norm(va, axis=-1), np.linalg.norm(vc1, axis=-1))
        hit = cv2.erode((ok & (slow > 1.5) & (r < 0.35 * slow) & (e > np.maximum(least, 0.2 * big)) & (r < 0.5 * e)).astype(np.uint8), np.ones((2, 2), np.uint8))
        n = int(hit.sum())
        if n:
            s = np.where(hit > 0, e, 0)
            y, x = np.unravel_index(int(s.argmax()), s.shape)
            h = hit > 0
            out.append((k - 1, n, float(np.median(e[h])), float(e[y, x]), float(x1[y, x]), float(y1[y, x]), tuple(va[y, x]), tuple(vb1[y, x]), tuple(vc1[y, x]), float(np.median(np.linalg.norm(vb1[h], axis=-1) / np.maximum(big[h], 0.1)))))
        S.pop(0); C.pop(0)
    return out


if __name__ == "__main__":
    A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    D = [a for a in sys.argv[1:] if "=" not in a][0]
    lo, hi = int(A.get("from", -999)), int(A.get("to", 99999))
    K = sorted(k for k in (number(f[:-6]) for f in os.listdir(D) if re.fullmatch(r"n?\d{5}\.m\.png", f)) if lo <= k <= hi)
    runs = []
    for k in K:
        if runs and runs[-1][-1] == k - 1:
            runs[-1].append(k)
        else:
            runs.append([k])
    jobs = [(D, r[i:i + 102], float(A.get("least", 1))) for r in runs for i in range(0, max(1, len(r) - 2), 100)]
    with ProcessPoolExecutor(int(A.get("many", 5))) as ex:
        R = [r for q in ex.map(stretch, [j for j in jobs if len(j[1]) > 2]) for r in q]
    print(len(K), "pictures;", len(R), "whose record stumbles;", sum(r[1] for r in R), "points of", B.DW, "x", B.DH)
    for r in sorted(R, key=lambda r: -r[1] * r[2])[:int(A.get("list", 40))]:
        f = lambda v: f"({v[0]:.1f} {v[1]:.1f})"
        print(f"   {r[0]:05d} ({r[0] / 60:8.3f} s) {r[1]:5d} points, {r[2]:5.1f} off, most {r[3]:5.1f} at ({r[4]:.3f}, {r[5]:.3f}): before {f(r[6])} here {f(r[7])} after {f(r[8])}; goes {r[9]:.2f} of its way")
    if "save" in A:
        open(A["save"], "w").write("\n".join(str(r[0]) for r in sorted(R)))
