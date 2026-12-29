"""
ONE LOW LIMB OFF. Beside the second bubble, right behind Sam's tile, the tip of a long low limb hung down: its
tree out of sight behind the bubble, it looked like a violet ball in the air. It goes, with all that grows on it.

    python film/sims/tree/trim.py          data/tree.npz -> data/tree.npz (the old one is kept as C:/Nerodyn/story-film/tree/tree-before-trim.npz)

The places for flowers and leaves stay in the file, all of them, with a mark on those that are gone (`off`), so
that every other flower keeps its own chance numbers and stays just as it was.
"""
import os
import shutil
import sys
from unittest.mock import MagicMock

import numpy as np

sys.path.append(r"C:\Nerodyn\tools\pylib")
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
FILM = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, FILM)
import newline as NL

P = os.path.join(FILM, "data", "tree.npz")
OLD = "C:/Nerodyn/story-film/tree/tree-before-trim.npz"
if not os.path.exists(OLD):
    shutil.copy2(P, OLD)
Z = dict(np.load(OLD))
at = np.array([float(Z["at"][0]), float(Z["at"][1]), NL.FLOOR + 0.035])
V, F = Z["branchV"].astype(float) + at, Z["branchF"].astype(np.int64)
T = Z["trunkV"].astype(float) + at
foot = Z["foot"].astype(float) + at


def pieces(V, F):
    q = np.round(V * 20000).astype(np.int64)
    q -= q.min(0)
    m = q.max(0) + 1
    _, w = np.unique((q[:, 0] * m[1] + q[:, 1]) * m[2] + q[:, 2], return_inverse=True)
    J, n = w[F], w.max() + 1
    e = np.concatenate([J[:, [0, 1]], J[:, [1, 2]]])
    return connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1][w]


lab = pieces(V, F)
_, lab = np.unique(lab, return_inverse=True)
n = lab.max() + 1
size = np.bincount(lab)
mid = np.stack([np.bincount(lab, V[:, k]) for k in range(3)], 1) / size[:, None]


def corner(Q):
    return (Q[:, 0] < 25.60) & (Q[:, 2] < 4.95) & (Q[:, 1] > 3.3) & (Q[:, 1] < 5.6)


def rooted(alive):
    """Which pieces still hang on the trunk, one touching the other (as prune.py has it)."""
    ok = np.zeros(n, bool)
    new, level = T, 0
    while len(new):
        idx = np.nonzero(~ok[lab] & alive[lab])[0]
        if not len(idx):
            break
        d, _ = cKDTree(new).query(V[idx], distance_upper_bound=0.24 if level == 0 else 0.055, workers=-1)
        best = np.full(n, np.inf)
        np.minimum.at(best, lab[idx], d)
        got = np.isfinite(best) & ~ok
        if level == 0:
            got &= (best < 0.03) | (size > 200)
        ok |= got
        new, level = V[got[lab]], level + 1
    return ok


all_ = np.ones(n, bool)
was = rooted(all_)
gone = corner(mid)
stay = rooted(~gone) & ~gone
loose = was & ~gone & ~stay
print(f"{gone.sum()} pieces lie in the corner ({size[gone].sum()} points), {loose.sum()} more hung on them ({size[loose].sum()} points); not rooted before either: {(~was).sum()}")
keep = stay | (~was & ~gone)
# The flowers and leaves of what is gone.
own = np.concatenate([keep[lab], np.ones(len(T), bool)])
_, w = cKDTree(np.concatenate([V, T])).query(foot, workers=-1)
off = ~own[w] | corner(foot)
q = foot[off]
print(f"{off.sum()} of {len(foot)} places for flowers go: from {np.round(q.min(0), 2)} to {np.round(q.max(0), 2)}")
k = keep[lab]
new = np.cumsum(k) - 1
kf = k[F].all(1)
Z["branchV"], Z["branchUV"], Z["branchF"] = Z["branchV"][k], Z["branchUV"][k], new[F[kf]].astype(Z["branchF"].dtype)
Z["off"] = off
np.savez_compressed(P, **Z)
print("written", P, os.path.getsize(P) // 1000, "kB")
