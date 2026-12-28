"""
WHICH PICTURES OF THE FILM ARE RENDERED, and which are worked out between them (RIFE): the film
plays at 60 a second; every second one is rendered, and in the fast turns and the storm all of them.

    python tools/plan.py [film/plan.txt]        writes the list of frames (60 a second), prints what it costs
"""
import os
import sys
from unittest.mock import MagicMock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules[k] = MagicMock()
import math

import numpy as np

import camera as CAM

FPS = 60
END = 160
FAST = 12      # pixels a sixtieth of a second: above this every picture is rendered
# Where something in the picture moves fast by itself: (from, to, one in so many)
MUST = [
    (-4.0, 0.0, 1),        # the way in
    (33.9, 39.3, 1),       # the night: bundles come down faster than their own depth
    (86.4, 96.6, 1),       # the storm
    (113.2, 114.2, 1),     # night falls, and what was written goes
    (117.2, 118.6, 1),     # and it is day again
    (136.8, 140.4, 1),     # a year of suns
]


def pace(t, W=1920):
    """How far the picture moves between two sixtieths of a second, in pixels, at a few depths."""
    d = 1 / FPS
    e, l, f = CAM.at(t)
    e2, l2, f2 = CAM.at(min(END, t + d))

    def base(e, l):
        v = (l - e) / np.linalg.norm(l - e)
        r = np.cross(v, [0, 0, 1.0])
        r /= np.linalg.norm(r)
        return np.stack([r, np.cross(r, v), v])

    A, B = base(e, l), base(e2, l2)
    ka, kb = W / 2 / math.tan(math.radians(f) / 2), W / 2 / math.tan(math.radians(f2) / 2)
    dist = np.linalg.norm(l - e)
    out = []
    for q in (0.6, 1.0, 1.8):
        for x in (-0.7, 0, 0.7):
            for y in (-0.35, 0, 0.35):
                p = e + dist * q * (A[2] + A[0] * x * W / 2 / ka + A[1] * y * W / 2 / ka)
                s = B @ (p - e2)
                if s[2] < 0.2:
                    continue
                out.append(math.hypot(s[0] / s[2] * kb - x * W / 2, s[1] / s[2] * kb - y * W / 2))
    return float(np.percentile(out, 80))


def main():
    n = END * FPS + 1
    p = np.array([pace(i / FPS) for i in range(0, n, 6)])
    p = np.interp(np.arange(n), np.arange(0, n, 6), p)
    step = np.where(p > FAST, 1, 2)
    for a, b, k in MUST:
        i = slice(int(a * FPS), int(b * FPS) + 1)
        step[i] = np.minimum(step[i], k)
    # A stretch keeps the closest spacing within a few pictures of it, and changes only where both spacings meet.
    s2 = step.copy()
    for i in range(n):
        s2[i] = step[max(0, i - 6):i + 7].min()
    keep = [i for i in range(n) if i % s2[i] == 0]
    # (Between two kept pictures the gap must be 1, 2 or 4.)
    full = [keep[0]]
    for i in keep[1:]:
        g = i - full[-1]
        while g not in (1, 2, 4):
            full.append(full[-1] + (1 if g % 2 else 2))
            g = i - full[-1]
        if g:
            full.append(i)
    gaps = np.diff(full)
    print(len(full), "pictures to render of", n, {int(k): int((gaps == k).sum()) for k in np.unique(gaps)})
    if len(sys.argv) > 1:
        open(sys.argv[1], "w").write("\n".join(map(str, full)) + "\n")


if __name__ == "__main__":
    main()
