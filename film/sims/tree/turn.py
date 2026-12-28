"""Which way round the tree stands best: what of it is in the line's way, and how far it reaches to the left (towards the words)."""
import sys, numpy as np
from unittest.mock import MagicMock
for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules.setdefault(m, MagicMock())
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
import newline as NL
X1 = 27.5
Z = np.load("C:/Nerodyn/story-film/tree/parts.npz")
S, BX, BY = 0.62, 28.2, 3.35
tV = Z["tV"][::3].astype(float) * S
bV, bP = Z["bV"].astype(float) * S, Z["bP"]
n = np.bincount(bP); big = n[bP] > 400
bV = bV[big][::4]; foot = Z["foot"] * S
def world(V, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([BX + V[:, 0] * c - V[:, 1] * s, BY + V[:, 0] * s + V[:, 1] * c, 0.9 + V[:, 2]], 1)
def inway(P, r=0.42):
    """In the tube the jobs run through."""
    z = (P[:, 2] > 2.85) & (P[:, 2] < 4.15)
    q = P[z]
    x, y = q[:, 0], q[:, 1] - 3.35
    # the loop's middle line: straight at y = +-2.6 up to X1, then round
    d = np.where(x < X1, np.abs(np.abs(y) - 2.6), np.abs(np.hypot(x - X1, y) - 2.75))
    return d < r, q
for deg in range(0, 360, 15):
    a = np.radians(deg)
    T, B, F = world(tV, a), world(bV, a), world(foot, a)
    it, qt = inway(T); ib, _ = inway(B)
    low = F[F[:, 2] < 9.0]
    # the leaves that would hang before the bubble (x 22.2 to 26.1, z 4 to 7.2, nearer than y 3.4)
    bub = (np.abs(F[:, 0] - 24.3) < 2.0) & (F[:, 2] < 7.3) & (F[:, 2] > 3.9)
    o = np.hypot(qt[:, 0] - BX, qt[:, 1] - BY)
    print(f"{deg:3d}: stems in the way {it.sum():4d}, limbs {ib.sum():4d} | leaves at the bubble {bub.sum():5d} (in front {(bub & (F[:, 1] < 3.4)).sum():5d}) | left end {np.percentile(F[:, 0], 1):.1f} (below 9 m {np.percentile(low[:, 0], 1):.1f}), right {np.percentile(F[:, 0], 99):.1f}, front {np.percentile(F[:, 1], 1):.1f}, back {np.percentile(F[:, 1], 99):.1f} | stems at line height reach {o.max():.2f}")
