"""How fast the picture moves: python tools/pace.py [from] [to] [step]
For each moment: how many pixels (at 1920 wide, 60 a second) things at the look-at distance travel."""
import os, sys
from unittest.mock import MagicMock
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules[k] = MagicMock()
import numpy as np, camera as C
a, b, st = (float(x) for x in (sys.argv[1:4] + ["0", "160", "0.5"][len(sys.argv) - 1:]))
def basis(e, l):
    f = (l - e) / np.linalg.norm(l - e); up = np.array([0, 0, 1.0])
    r = np.cross(f, up); r /= max(np.linalg.norm(r), 1e-9); return r, np.cross(r, f), f
def proj(P, c):
    e, l, fov = c; r, u, f = basis(e, l); k = 960 / np.tan(np.radians(fov / 2)); v = P - e; z = v @ f
    return np.stack([v @ r / z * k, v @ u / z * k], -1)
out = []
for t in np.arange(a, b + 1e-6, st):
    c0, c1 = C.at(t), C.at(t + 1 / 60)
    e, l, fov = c0; r, u, f = basis(e, l); d = np.linalg.norm(l - e); k = np.tan(np.radians(fov / 2))
    P = np.array([e + f * d + r * d * k * x + u * d * k * 0.56 * y for x in (-.7, 0, .7) for y in (-.7, 0, .7)])
    m = np.linalg.norm(proj(P, c1) - proj(P, c0), axis=1)
    out.append((t, m.mean(), m.max(), d))
for t, m, x, d in out:
    print(f"{t:6.2f} {m:5.1f} px {x:5.1f} max  dist {d:5.1f} {'#' * int(m / 1.5)}")
