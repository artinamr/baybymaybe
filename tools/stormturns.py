"""
Does any tile of the storm TURN OVER IN AN INSTANT? For every picture (sixty a second) the turn of each tile since the one before is
compared with its turn just before that: a tile that suddenly swings by more than `least` degrees is one the eye catches, if it is in view.

    python tools/stormturns.py [from=86.9] [to=97.8] [least=8] [list=10]

(Nothing is drawn; film/data/storm.npz holds the heaps.)
"""
import math
import os
import sys
import time
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "film"))

import numpy as np

import camera as CAM
import storm as ST

A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
F0, F1, LEAST, LIST = round(float(A.get("from", 86.9)) * 60), round(float(A.get("to", 97.8)) * 60), float(A.get("least", 8)), int(A.get("list", 10))


def turn(a, b):
    """Degrees between two sets of turns."""
    return np.degrees(2 * np.arccos(np.clip(np.abs((a * b).sum(1)), 0, 1)))


def seen(p, t):
    """Where each stands in the picture (0..1), how far off, and how wide it is there in points of 2880."""
    eye, look, fov = CAM.at(t)[:3]
    eye, look = np.asarray(eye, float), np.asarray(look, float)
    f = look - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= max(np.linalg.norm(r), 1e-9)
    u = np.cross(r, f)
    d = p - eye
    z = d @ f
    k = 0.5 / math.tan(math.radians(fov) / 2)
    x, y = 0.5 + (d @ r) / np.maximum(z, 1e-3) * k, 0.5 - (d @ u) / np.maximum(z, 1e-3) * k * 16 / 9
    return x, y, z, 0.72 / np.maximum(z, 1e-3) * k * 2880


if __name__ == "__main__":
    z = np.load(os.path.join(HERE, "..", "film", "data", "storm.npz"))
    s = ST.Storm(z["p0"], z["q0"], z["id"], z["tone"])
    t0, all_, rows, quick = time.time(), {}, [], {}
    qa = qb = da = None
    for i in range(F0 - 2, F1 + 1):
        t = i / 60
        p, q = s.at(t)
        if qb is not None:
            d = turn(q, qb)
            if da is not None:
                x, y, zz, w = seen(p, t)
                j = d - da
                hit = (j > LEAST) & (zz > 0.3) & (x > -0.02) & (x < 1.02) & (y > -0.03) & (y < 1.03)
                v = (zz > 0.3) & (x > 0) & (x < 1) & (y > 0) & (y < 1) & (w > 60)
                if v.any():
                    quick[i] = (float(np.percentile(d[v], 99.5)), float(d[v].max()))
                if hit.any():
                    all_[i] = (int(hit.sum()), int((hit & (w > 60)).sum()), int((hit & (w > 150)).sum()), float(j[hit].max()))
                    for k in np.flatnonzero(hit & (w > 60)):
                        rows.append((w[k] * min(1, j[k] / 60), i, k, d[k], x[k], y[k], zz[k], w[k], t - s.a[k], (t - (s.b[k] - s.dn[k])) / s.dn[k]))
            da = d
        qb = q
    print(f"{F0 / 60:.2f} to {F1 / 60:.2f}: {time.time() - t0:.0f} s; pictures with a sudden turn in view: {len(all_)} of {F1 - F0 + 1}; turns in view {sum(v[0] for v in all_.values())}, of tiles wider than 60 points {sum(v[1] for v in all_.values())}, than 150 {sum(v[2] for v in all_.values())}")
    b = {}
    for i, v in all_.items():
        a = b.setdefault(i // 30, [0, 0, 0, 0])
        a[0] += v[0]; a[1] += v[1]; a[2] += v[2]; a[3] = max(a[3], v[3])
    print("  half second from: turns in view / >60 points / >150 / worst degrees")
    print("  " + "; ".join(f"{k / 2:.1f}: {v[0]}/{v[1]}/{v[2]}/{v[3]:.0f}" for k, v in sorted(b.items())))
    c = {}
    for i, v in quick.items():
        a = c.setdefault(i // 30, [0, 0])
        a[0], a[1] = max(a[0], v[0]), max(a[1], v[1])
    print("  how quickly they turn, degrees a picture (all but the quickest half per cent / the quickest): " + "; ".join(f"{k / 2:.1f}: {v[0]:.1f}/{v[1]:.1f}" for k, v in sorted(c.items())))
    for r in sorted(rows, reverse=True)[:LIST]:
        print(f"   {r[1]:05d} ({r[1] / 60:.3f} s) tile {r[2]} turns {r[3]:.0f} degrees at ({r[4]:.2f}, {r[5]:.2f}), {r[6]:.1f} m off, {r[7]:.0f} points wide; risen for {r[8]:.2f} s, way down {r[9]:.2f}")
