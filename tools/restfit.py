"""
DO THE LAMP'S SURFACES FIT THE FILM? At a rest by night the page lights the finished picture with the surfaces under it (matt colour, facing, nearness:
shot.py g=1). Drawn on another day than the film they may stand elsewhere: then the light has edges beside the things. This lays the edges of the two
over each other, piece by piece, and says by how many points of a picture 1920 wide they are apart.

    python tools/restfit.py <dir of *.g.jxl> [<dir of plates>] [sheet=<jpg>]
"""
import os
import sys
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise", "mathutils.kdtree", "mathutils.bvhtree"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "film")]
sys.path.append(r"C:\Nerodyn\tools\pylib")
import numpy as np
import cv2

import develop as D

W, H = 1440, 810


def edges(a):
    """Where something changes, whatever its colour and however strong the light: each direction by itself, evened out."""
    g = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.0)
    m = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    return np.sqrt(m / (cv2.GaussianBlur(m, (0, 0), 24) + 0.15 * m.mean() + 1e-6))


def one(d, plates, n):
    g = D.raw16(os.path.join(d, n + ".g.png"))
    h = g.shape[0] // 4
    matt, near = g[:h].mean(-1), g[3 * h:][..., 1]
    p = np.clip(D.develop(D.raw16(os.path.join(plates, n + ".png")), D.when(n)), 0, 1).mean(-1)
    p = cv2.resize(p.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    a, b = edges(p), edges(matt) + edges(near)
    out = []
    bw, bh = 180, 162
    for y in range(0, H - bh + 1, bh):
        for x in range(0, W - bw + 1, bw):
            r = 24
            y0, y1, x0, x1 = max(r, y), min(H - r, y + bh), max(r, x), min(W - r, x + bw)
            t = b[y0:y1, x0:x1]
            if t.std() < 0.25:
                continue
            c = cv2.matchTemplate(a[y0 - r:y1 + r, x0 - r:x1 + r].astype(np.float32), t.astype(np.float32), cv2.TM_CCOEFF_NORMED)
            _, v, _, (i, j) = cv2.minMaxLoc(c)
            if v < 0.3 or i in (0, 2 * r) or j in (0, 2 * r):
                out.append((x, y, None, None, v))
                continue
            sub = lambda l, m, q: (l - q) / (2 * (l - 2 * m + q) - 1e-9)
            out.append((x, y, (i - r + sub(c[j, i - 1], v, c[j, i + 1])) * 1920 / W, (j - r + sub(c[j - 1, i], v, c[j + 1, i])) * 1920 / W, v))
    return n, out, p, matt


if __name__ == "__main__":
    d = sys.argv[1]
    plates = next((a for a in sys.argv[2:] if "=" not in a), r"C:\Nerodyn\story-film\final\plates")
    for f in sorted(os.listdir(d)):
        n = f.split(".")[0]
        if ".g." not in f or not any(os.path.exists(os.path.join(plates, n + e)) for e in (".jxl", ".png")):
            continue
        n, out, *_ = one(d, plates, n)
        q = [(float(np.hypot(u, w)), x, y, u, w) for x, y, u, w, v in out if u is not None]
        q.sort(reverse=True)
        mid = np.median([a[0] for a in q]) if q else -1
        print(f"{n} {int(n) / 60:7.2f}s  {len(q):2d} pieces compared, {sum(1 for o in out if o[2] is None):2d} not clear;  apart: middle {mid:.2f}, most " + "  ".join(f"{a:.1f} at ({x},{y}) [{u:+.1f} {w:+.1f}]" for a, x, y, u, w in q[:4]), flush=True)
