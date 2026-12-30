"""
THE BRANCH BEHIND THE WORDS. On the far side of the tree one long low branch came out from behind the second bubble, to
its left: loose clusters just where the last words of two lines stand. While Sam's deck is there the lens does not see it
(tree.py); its wood, its flowers and its leaves are all still there, and so is their shade on the floor. What comes down
out of it comes from the nearest twig that is seen.

    python film/sims/tree/aside.py [out.npz]      data/tree.npz -> data/aside.npz

    places     which places for a flower and a leaf are the branch's
    instead    for each of them, the nearest place that is not, no lower than it
    faces      which faces of the thin wood are the branch's (one bit each)
"""
import math
import os
import sys
from unittest.mock import MagicMock

import numpy as np

sys.path.append(r"C:\Nerodyn\tools\pylib")
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise", "mathutils.geometry"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
FILM = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, FILM)
import camera as C
import newline as NL

T = np.load(os.path.join(FILM, "data", "tree.npz"))
AT = np.array([float(T["at"][0]), float(T["at"][1]), NL.FLOOR + 0.035])
V, F, trunk = T["branchV"].astype(float) + AT, T["branchF"], T["trunkV"].astype(float) + AT
foot, way, off = T["foot"].astype(float) + AT, T["way"].astype(float), T["off"]

# --- the branch --------------------------------------------------------------------------------------------------------------
# The wood lies in the file bough by bough, once for each fineness: so a branch and all that hangs on it are four runs of pieces.
RUNS = ((2417, 2460), (7110, 7231), (9689, 9748), (26182, 27504))
a, b = np.concatenate([F[:, 0], F[:, 1]]), np.concatenate([F[:, 1], F[:, 2]])
p = connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(len(V), len(V))), directed=False)[1]
mine = np.zeros(p.max() + 1, bool)
for a, b in RUNS:
    mine[a:b + 1] = True
W = V[mine[p]]
assert (W.min(0) > [23.0, 5.8, 4.3]).all() and (W.max(0) < [26.8, 9.0, 7.4]).all(), "the tree's file is another one: look for the branch again"
faces = mine[p[F[:, 0]]]
d, j = cKDTree(np.concatenate([V, trunk])).query(foot, workers=-1)
own = ~off & (j < len(V)) & mine[p[np.minimum(j, len(V) - 1)]]

# --- from where its flowers fall instead -----------------------------------------------------------------------------------------
# (The nearest that is not lower, so that they come from above as before.)
rest = np.flatnonzero(~off & ~own)
places = np.flatnonzero(own)
d, j = cKDTree(foot[rest]).query(foot[places], k=400, workers=-1)
ok = foot[rest][j][:, :, 2] > foot[places][:, None, 2] - 0.05
assert ok.any(1).all()
instead = rest[j[np.arange(len(places)), ok.argmax(1)]]

# --- is that all? ------------------------------------------------------------------------------------------------------------------
def left(t, P, reach):
    """How many of the things at P stand in the words' corner at t."""
    e, a, f = C.at(t)
    e, a = np.array(e, float), np.array(a, float)
    d = (a - e) / np.linalg.norm(a - e)
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    q, k = P - e, 0.5 / math.tan(math.radians(f) / 2)
    z = q @ d
    x, y, s = 0.5 + k * (q @ r) / z, 0.5 - k * 16 / 9 * (q @ np.cross(r, d)) / z, k * reach / z
    return int(((z > 0) & (x - s < 0.41) & (x > 0) & (y + s * 16 / 9 > 0.10) & (y - s * 16 / 9 < 0.42)).sum())


head = foot + 0.25 * way + [0, 0, 0.09]
for t in (132.0, 133.4, 134.9, 140.3, 141.75, 142.0):
    print("%.2f s: left of 0.41 and from 0.10 to 0.42 of the picture: %d places and %d points of wood before, %d and %d now" % (
        t, left(t, head[~off], 0.16), left(t, V, 0) + left(t, trunk, 0), left(t, head[~off & ~own], 0.16), left(t, V[~mine[p]], 0) + left(t, trunk, 0)))
out = dict(places=places.astype(np.int32), instead=instead.astype(np.int32), faces=np.packbits(faces))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FILM, "data", "aside.npz")
np.savez_compressed(OUT, **out)
print("%d places and %d of %d faces, from %s to %s; the flowers fall from %.1f m beside, at most %.1f; %d KB" % (
    len(places), faces.sum(), len(faces), W.min(0).round(1), W.max(0).round(1), np.median(np.linalg.norm(foot[instead] - foot[places], axis=1)), np.linalg.norm(foot[instead] - foot[places], axis=1).max(), os.path.getsize(OUT) // 1024))
