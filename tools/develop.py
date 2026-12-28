"""
Plates to pictures: the farm sends log plates (shot.py plates=1); the grade is decided here.
    python tools/develop.py <dir of plates> <out dir> [height] [from to]        names stay as they are (.jpg)
"""
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
sys.path.append(r"C:\Nerodyn\tools\pylib")
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules[k] = MagicMock()
import numpy as np

import comp as C
import look

_INV = np.linalg.inv(C._IN.T).astype(np.float32)
LO, HI = -12.47393, 4.026069


def lin(p):
    """A plate (0..1, log) back to light."""
    x = np.exp2(p.astype(np.float32) * (HI - LO) + LO)
    x[p <= 0] = 0
    return x @ _INV


def grade_at(t):
    g = look.grade(look.s5(t, 88.8, 93.6), look.night_at(t))
    g["ev"] += 0.45 * look.ss(t, 88.9, 89.9) * (1 - look.ss(t, 90.8, 91.9))
    return g


def read16(path):
    """A plate as 0..1 (kept as png or, smaller, as jxl)."""
    import keep
    return keep.read(path)


def when(name):
    """The moment a picture's name stands for: six figures are thousandths of a second, five a sixtieth; n before them: so long before the start."""
    n = name.lstrip("n")
    return (-1 if name[0] == "n" else 1) * int(n) / (1000 if len(n) == 6 or name[0] == "n" else 60)


def develop(p, t):
    return np.clip(C.film(lin(p), **grade_at(t)), 0, 1)


if __name__ == "__main__":
    from PIL import Image

    src, out = sys.argv[1], sys.argv[2]
    h = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    lo, hi = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else (-9, 1e9)
    os.makedirs(out, exist_ok=True)
    import keep

    fs = [f + ".png" for f in keep.names(src) if lo <= when(f) <= hi]
    if os.environ.get("ONLY_NEW"):
        fs = [f for f in fs if not os.path.exists(os.path.join(out, f[:-4] + ".jpg"))]

    def one(f):
        a = develop(read16(os.path.join(src, f)), when(f[:-4]))
        im = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
        if h and im.height != h:
            im = im.resize((h * 16 // 9, h), Image.LANCZOS)
        im.save(os.path.join(out, f[:-4] + ".jpg"), quality=95, subsampling=0)

    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, fs))
    print(len(fs), "pictures")
