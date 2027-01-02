"""
THE NEW PHONE'S LOADING WHEEL, TURNED THE RIGHT WAY ROUND, in the pictures 5958 to 5975 (99.3 to 99.6 s).
Those pictures are two drawings laid over each other (the tree comes in slowly there: fadein.py), and the wheel in both ran backwards. W1 (film/w1.txt) drew them
once more with the wheel as it should be. Nothing else in them is another: so only the wheel's place is taken from the new ones, with a soft edge. (What the tree
does to that place: 0.03 of 255, measured.)

    python tools/wheelin.py <dir of the new ones> [dry]
The pictures as they were go to final/old/wheel; the small looks and the owner's pictures are made again by gallery.py. Run again it changes nothing.
"""
import json
import os
import shutil
import sys
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise", "mathutils.kdtree", "mathutils.bvhtree"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "film")]
import numpy as np

import develop as D
import pack as K

S = r"C:\Nerodyn\story-film\final"
CAM = np.array(json.load(open(os.path.join(S, "..", "film.meta.json")))["camera"])


def box(k, w, h):
    """The wheel's place in picture k (points): left, top, right, bottom."""
    t, e, q, f = (lambda c: (c[0], c[1:4], c[4:8], c[8]))(CAM[int(np.searchsorted(CAM[:, 0], k / 60 - 1e-4))])
    x, y, z, s = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - s * z), 2 * (x * z + s * y)], [2 * (x * y + s * z), 1 - 2 * (x * x + z * z), 2 * (y * z - s * x)], [2 * (x * z - s * y), 2 * (y * z + s * x), 1 - 2 * (x * x + y * y)]])
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    P = np.stack([np.full(48, -20.0 - 0.211), 0.75 - 0.93 * np.cos(a), 0.92 + 5.5 + 1.35 + 0.93 * np.sin(a)], 1)   # (newline.py, `page_mat`)
    v = (P - e) @ R
    F = h / 2 / np.tan(np.radians(f) / 2)
    X, Y = w / 2 - v[:, 0] / v[:, 2] * F, h / 2 + v[:, 1] / v[:, 2] * F
    return X.min(), Y.min(), X.max(), Y.max()


if __name__ == "__main__":
    new, dry = sys.argv[1], "dry" in sys.argv
    os.makedirs(os.path.join(S, "old", "wheel"), exist_ok=True)
    for k in range(5958, 5976):
        n = f"{k:05d}"
        mine, keep = os.path.join(S, "plates", n + ".jxl"), os.path.join(S, "old", "wheel", n + ".jxl")
        if os.path.exists(keep):
            print(n, "was done before")
            continue
        a, b = D.raw16(mine).astype(np.float32), D.raw16(os.path.join(new, n + ".jxl")).astype(np.float32)
        h, w = a.shape[:2]
        x0, y0, x1, y1 = box(k, w, h)
        X, Y = np.arange(w) + 0.5, np.arange(h) + 0.5
        soft = lambda q, lo, hi: np.clip((np.minimum(q - lo, hi - q) + 14) / 12, 0, 1)     # (whole from 2 points outside the wheel on; gone at 14)
        m = (soft(Y, y0, y1)[:, None] * soft(X, x0, x1)[None])[..., None]
        edge = (m > 0) & (m < 0.5)
        d = np.abs(a - b)
        say = f"{n} box {x0:.0f},{y0:.0f} to {x1:.0f},{y1:.0f}; the two at its edge {d[edge[..., 0]].mean() * 255:.2f} of 255 apart (most {d[edge[..., 0]].max() * 255:.1f}), in it most {(d * (m > 0.5)).max() * 255:.0f}, elsewhere {d[m[..., 0] == 0].mean() * 255:.2f}"
        if d[m[..., 0] == 0].mean() > 0.02:
            print(say, "NOT DONE: another moment")
            continue
        if not dry:
            tmp = mine[:-4] + ".wheel.jxl"
            if not K.pack(a * (1 - m) + b * m, tmp):
                print(n, "COULD NOT BE WRITTEN")
                continue
            shutil.copy2(mine, keep)
            os.replace(tmp, mine)
            small = os.path.join(S, "look", n + ".jpg")
            if os.path.exists(small):
                os.remove(small)
        print(say)
