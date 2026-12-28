"""
When a place is in the picture (its edges only: nothing here knows what stands in front of it).

    python tools/seen.py x0,x1,y0,y1,z0,z1 [more boxes...]
"""
import os, sys
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film")); sys.path.insert(0, HERE)
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules.setdefault(k, MagicMock())
import numpy as np
import meta


def ranges(P, step=0.1, a=-4.0, b=160.0, edge=0.02):
    out, was = [], None
    for t in np.arange(a, b + 1e-9, step):
        s = meta.see(P, t)
        on = ((s[:, 2] > 0.1) & (s[:, 0] > -edge) & (s[:, 0] < 1 + edge) & (s[:, 1] > -edge) & (s[:, 1] < 1 + edge)).any()
        if on and was is None: was = t
        if not on and was is not None: out.append((round(was, 1), round(t - step, 1))); was = None
    if was is not None: out.append((round(was, 1), b))
    return out


def grid(x0, x1, y0, y1, z0, z1, n=9):
    return np.array([(x, y, z) for x in np.linspace(x0, x1, n) for y in np.linspace(y0, y1, 3) for z in np.linspace(z0, z1, 3)])


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(a, ranges(grid(*map(float, a.split(",")))))
