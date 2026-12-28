"""
DO THE TILES KEEP OUT OF EACH OTHER'S WAY, AND DOES NONE JUMP? The old line's numbers alone (no Blender).

    python tools/flowcheck.py [from] [to] [step]
"""
import os, sys
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules.setdefault(k, MagicMock())
import numpy as np
import flow as FL, sam as SM, oldpaths as OP, timeline as TM, tile as TL, lib as L

W, D = TL.W, TL.D


def all_at(t):
    """Everything that stands on the first belt, the platform, the climb: names, pos, rot."""
    N, P, R = [], [], []
    n, p, r = FL.on_first(t)
    m = n != FL.SAM_A
    N += [f"a{i}" for i in n[m]]; P.append(p[m]); R.append(r[m])
    p, r, see = FL.queue(t)
    off = np.isfinite(FL.Q.when) & (t >= FL.Q.off)
    see &= ~off
    N += [f"q{i}({FL.Q.seat[i,0]},{FL.Q.seat[i,1]})" for i in np.flatnonzero(see)]; P.append(p[see]); R.append(r[see])
    p, r = SM.at(t)
    N.append("SAM"); P.append(p[None]); R.append(r[None])
    return N, np.concatenate(P), np.concatenate(R)


def corners(P, R):
    """The four corners of each, seen from above (x, y), and its height."""
    a = np.array([[x, y, 0] for x, y in ((W / 2, D / 2), (-W / 2, D / 2), (-W / 2, -D / 2), (W / 2, -D / 2))])
    return np.stack([L.quat_rot(R, np.broadcast_to(c, (len(R), 3)))[:, :2] + P[:, :2] for c in a], 1)


def overlap(A, B):
    """How deep two oblongs (4,2) are in each other (0: apart)."""
    best = 1e9
    for q in (A, B):
        for i in (0, 1):
            e = q[(i + 1) % 4] - q[i]
            n = np.array([-e[1], e[0]]) / (np.linalg.norm(e) + 1e-9)
            a, b = A @ n, B @ n
            d = min(a.max() - b.min(), b.max() - a.min())
            if d <= 0: return 0.0
            best = min(best, d)
    return best


if __name__ == "__main__":
    a, b, h = (float(v) for v in (sys.argv[1:4] + ["-4", "33", "0.04"][len(sys.argv) - 1:]))
    worst = {}
    for t in np.arange(a, b + 1e-9, h):
        N, P, R = all_at(t)
        C = corners(P, R)
        for i in range(len(N)):
            near = np.flatnonzero((np.abs(P[:, 0] - P[i, 0]) < W + .05) & (np.abs(P[:, 1] - P[i, 1]) < W + .05) & (np.abs(P[:, 2] - P[i, 2]) < .5) & (np.arange(len(N)) > i))
            for j in near:
                d = overlap(C[i], C[j])
                if d > 0.004:
                    k = (N[i], N[j])
                    if k not in worst: worst[k] = [t, t, d, t]
                    w = worst[k]; w[1] = t
                    if d > w[2]: w[2], w[3] = d, t
    for k, w in sorted(worst.items(), key=lambda q: q[1][0]):
        print(f"{w[0]:6.2f}-{w[1]:6.2f}  {k[0]:>12s} in {k[1]:12s} by {w[2]*1000:4.0f} mm at {w[3]:.2f}")
    print(len(worst), "overlaps")
