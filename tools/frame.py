"""Where things stand in the picture, in per cent: python tools/frame.py <what,what> <from:to:step>"""
import os, sys, math
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules[k] = MagicMock()
import numpy as np
import camera as CAM
import newline as NL


def see(P, t):
    e, l, f = CAM.at(t)
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, d)
    q = np.asarray(P, float) - e
    z = q @ d
    k = math.tan(math.radians(f) / 2)
    x = (q @ r) / np.maximum(z, 1e-3) / k
    y = (q @ u) / np.maximum(z, 1e-3) / (k * 9 / 16)
    return np.stack([50 + 50 * x, 50 - 50 * y, z], -1)


def box(P, t):
    s = see(P, t)
    if (s[:, 2] < 0.05).any(): return "behind"
    a, b = s[:, :2].min(0), s[:, :2].max(0)
    return f"x {a[0]:4.0f}..{b[0]:3.0f}  y {a[1]:4.0f}..{b[1]:3.0f}"


def tile(t, dx=0.0):
    c = np.array(NL.sam_at(t)[0]).ravel()[:3] + (dx, 0, 0)
    return [c + (x * 0.36, 0, z * 0.25) for x in (-1, 1) for z in (-1, 1)]


if __name__ == "__main__":
    a, b, st = map(float, sys.argv[2].split(":"))
    for t in np.arange(a, b + 1e-6, st):
        out = [f"{t:6.1f}"]
        for w in sys.argv[1].split(","):
            P = tile(t) if w == "sam" else (NL.AREAS[w] if w == 'site' else NL.AREAS[w][:4]) if w in NL.AREAS else None
            out.append(f"{w}: {box(P, t)}")
        print(" | ".join(out))
