"""
DOES ANYTHING LEAP? Every picture's own movement (tools/moves.py: how far each point goes until the next picture, the camera's part left out)
is held against that of the picture before and the one after: a point that moves far more than anything near it did just before and
does just after has jumped or turned over in an instant (the storm's 4,200 of 1 January were found by eye; this finds them all).

    python tools/leaps.py <folder of .m.png> [<folder>] [from=<sixtieth>] [to=<sixtieth>] [least=6] [list=40]

A picture is taken from the first folder that has it. `least`: points of 1920 beyond what is near.
"""
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np

cv2.setNumThreads(1)
A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
D = [a for a in sys.argv[1:] if "=" not in a]
LEAST = float(A.get("least", 6))


def number(n):
    return -round(int(n[1:]) * 60 / 1000) if n[0] == "n" else int(n)


def load(p):
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if a is None or a.ndim != 3:
        return None
    v = (a[..., 1:].astype(np.float32) - 32768) / 64
    return np.hypot(v[..., 0], v[..., 1]), a[..., 0].astype(np.float32) / 257


def stretch(job):
    """One run of pictures in a row: (picture, how far beyond, points, where)."""
    out, K = [], np.ones((21, 21), np.uint8)
    was = here = None
    for k, p in job + [(None, None)]:
        nxt = load(p) if p else None
        if was is not None and here is not None and nxt is not None:
            m = here[0]
            near = np.maximum(cv2.dilate(was[0], K), cv2.dilate(nxt[0], K))
            over = m - 1.6 * near - LEAST
            hit = cv2.erode((over > 0).astype(np.uint8), np.ones((2, 2), np.uint8))
            n = int(hit.sum())
            if n:
                y, x = np.nonzero(hit)
                b = int(np.argmax(over[y, x]))
                out.append((last, float(over[y, x][b]), n, round(float(x[b]) / m.shape[1], 2), round(float(y[b]) / m.shape[0], 2), float(m[y[b], x[b]]), float(near[y[b], x[b]])))
        was, here, last = here, nxt, k
    return out


if __name__ == "__main__":
    F = {}
    for d in reversed(D):
        F.update({number(f[:-6]): os.path.join(d, f) for f in os.listdir(d) if re.fullmatch(r"n?\d+\.m\.png", f)})
    lo, hi = int(A.get("from", -999)), int(A.get("to", 99999))
    K = sorted(k for k in F if lo <= k <= hi)
    jobs = []
    for i, k in enumerate(K):
        if not jobs or jobs[-1][-1][0] != k - 1 or len(jobs[-1]) > 130:
            jobs.append(([] if not jobs or jobs[-1][-1][0] != k - 1 else jobs[-1][-2:]) + [(k, F[k])])
        else:
            jobs[-1].append((k, F[k]))
    with ProcessPoolExecutor(int(A.get("at", 2))) as ex:
        R = [r for q in ex.map(stretch, jobs) for r in q]
    print(len(K), "pictures;", len(R), "with something that leaps")
    b = {}
    for r in R:
        a = b.setdefault(r[0] // 60, [0, 0, 0.0])
        a[0] += 1; a[1] += r[2]; a[2] = max(a[2], r[1])
    print("  second: pictures/points/most beyond  " + "; ".join(f"{k}: {v[0]}/{v[1]}/{v[2]:.0f}" for k, v in sorted(b.items())))
    for r in sorted(R, key=lambda r: -r[1] * min(r[2], 30))[:int(A.get("list", 40))]:
        print(f"   {r[0]:05d} ({r[0] / 60:.3f} s) {r[2]} points at ({r[3]}, {r[4]}): moves {r[5]:.1f}, near it before and after at most {r[6]:.1f}")
