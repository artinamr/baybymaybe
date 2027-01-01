"""
DOES ANYTHING TREMBLE? A thing that goes 4, 1, 6, 0, 6, 1 points from picture to picture instead of 3, 3, 3, 3 shivers 30 times a second; one
sees a buzz at its edges. (The old belts' path was made of short straight pieces: a card's lean changed in steps. In pictures 30 a second
it can't be seen, so the preview never showed it.)
Every point is followed through five pictures (how far away it is, the cameras, its own movement: final/moves), and of its own movement only what
goes to and fro from each picture to the next is kept: v0 - 4 v1 + 6 v2 - 4 v3 + v4, over 16. A thing that trembles by +-a points has 2a.

    python tools/tremble.py <folder of .m.png> [from=<sixtieth>] [to=<sixtieth>] [least=0.4] [size=60] [map=<out.npy>]

`least`: points of 1920 in a sixtieth of a second. The flap board, the storm and a stamp's blow are meant to go like that.
"""
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np

import halts as HA
from halts import B, LOG, SX, SY, at, cv2, load, number, rim, step


def stretch(job):
    d, K, least = job
    cv2.setNumThreads(1)
    out = []
    S, C = [load(d, k) for k in K[:4]], [B.Lens(k / 60) for k in K[:4]]
    for k in K[4:]:
        S.append(load(d, k)); C.append(B.Lens(k / 60))
        x, y, z, v, ok, V = SX, SY, S[0][0], S[0][1], rim(S[0][0]) == 0, [S[0][1]]
        for i in range(4):
            x, y, n = step(z, v, x, y, C[i], C[i + 1])
            z, v = at(S[i + 1][0], x, y), at(S[i + 1][1], x, y)
            ok = ok & (np.abs(z - n) * LOG < 0.07) & (x > 0.004) & (x < 0.996) & (y > 0.006) & (y < 0.994)
            V.append(v)
            if i == 1:
                mx, my = x, y
        t = np.linalg.norm(V[0] - 4 * V[1] + 6 * V[2] - 4 * V[3] + V[4], axis=-1) / 16
        hit = cv2.erode((ok & (t > least)).astype(np.uint8), np.ones((2, 2), np.uint8)) > 0
        n = int(hit.sum())
        if n:
            s = np.where(hit, t, 0)
            # where most of it is
            g = cv2.GaussianBlur(s, (0, 0), 6)
            j, i = np.unravel_index(int(g.argmax()), g.shape)
            out.append((k - 2, n, float(np.median(t[hit])), float(np.percentile(t[hit], 95)), float(mx[j, i]), float(my[j, i])))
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
    jobs = [(D, r[i:i + 104], float(A.get("least", 0.4))) for r in runs for i in range(0, max(1, len(r) - 4), 100)]
    with ProcessPoolExecutor(int(A.get("many", 5))) as ex:
        R = [r for q in ex.map(stretch, [j for j in jobs if len(j[1]) > 4]) for r in q]
    print(len(K), "pictures;", len(R), "with something that trembles")
    if "map" in A:
        np.save(A["map"], np.array(R))
    b = {}
    for r in R:
        a = b.setdefault(r[0] // 30, [0, 0, []])
        a[0] += 1; a[1] += r[1]; a[2].append(r)
    print("  half second: pictures, points of 480 x 270 at once, how much (the middle one, 95 of 100), where")
    for h, (n, p, q) in sorted(b.items()):
        if p / n < float(A.get("size", 60)) or n < 3:
            continue
        m = max(q, key=lambda r: r[1] * r[2])
        print(f"   {h / 2:6.1f} s  {n:3d} pictures {p / n:7.0f} points  {np.median([r[2] for r in q]):5.2f} {np.median([r[3] for r in q]):5.2f}   most {m[0]:05d} at ({m[4]:.2f}, {m[5]:.2f}) {m[1]} points")
