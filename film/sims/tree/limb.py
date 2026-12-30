"""
THE LIMB BESIDE THE SECOND BUBBLE GOES ON. The bubble's place was cut out of the crown (prune.py), and right beside
it one thick limb ended in a saw cut: a thumb with a pale nail, in the middle of what one looks at. Its own branch
had gone straight across the bubble. Here it gets that branch back, turned round: the limb goes on in its own bark,
bends upright and thins, and its branch stands on it and goes up into the crown, with its twigs, flowers and leaves.

    python film/sims/tree/limb.py [out.npz]      parts.npz (parts.py) + data/tree.npz -> data/limb.npz

tree.npz is only read: up to 107 s the film is drawn with the tree as it was. tree.py shows this with Sam's deck.
"""
import math
import os
import sys
from unittest.mock import MagicMock

import numpy as np

sys.path.append(r"C:\Nerodyn\tools\pylib")
from scipy.spatial import cKDTree

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
FILM = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, FILM)
import newline as NL

SCALE, AT, TURN = 0.62, (28.2, 3.35), 105.0             # (as in prune.py)
O = np.array([AT[0], AT[1], NL.FLOOR])                  # everything here is measured from the tree's own foot
CUT = np.array([26.13, 2.81, 6.405]) - O                # the saw cut
BRANCH = 10593                                          # the branch that grew there
SIZE = float(os.environ.get("SIZE", 0.84))              # how much of its size it keeps
UP = float(os.environ.get("UP", 66))                    # how steeply it sets off now, degrees over the level
WAY = float(os.environ.get("WAY", 38))                  # and which way: degrees from +x towards +y (away from the lens)
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def spin(a, w):
    """Turn by w (radians) round the axis a."""
    a = unit(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(w) * K + (1 - math.cos(w)) * K @ K


def between(a, b):
    a, b = unit(a), unit(b)
    return spin(np.cross(a, b), math.acos(float(np.clip(a @ b, -1, 1))))


# --- the edge of the saw cut, in order, with the picture's coordinates on both sides of every point ----------------------
T = np.load(os.path.join(FILM, "data", "tree.npz"))
V, F, UV = T["trunkV"].astype(float), T["trunkF"].astype(np.int64), T["trunkUV"].astype(float)
q = np.round(V * 20000).astype(np.int64)
q -= q.min(0)
m = q.max(0) + 1
_, weld = np.unique((q[:, 0] * m[1] + q[:, 1]) * m[2] + q[:, 2], return_inverse=True)
n = weld.max() + 1
A = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
face = np.tile(np.arange(len(F)), 3)
E = weld[A]
op = np.nonzero(~np.isin(E[:, 0] * n + E[:, 1], E[:, 1] * n + E[:, 0]))[0]
op = op[np.linalg.norm(V[A[op, 0]] - CUT, axis=1) < 0.30]
nxt = {int(E[e, 0]): e for e in op}
x = a = int(E[op[0], 0])
ring = []
while True:
    ring.append(nxt[x])
    x = int(E[nxt[x], 1])
    if x == a:
        break
ring = np.array(ring)
N = len(ring)
P = V[A[ring, 0]]                                       # edge j runs from point j to point j + 1
uv0, uv1 = UV[A[ring, 0]], UV[A[ring, 1]]
c0 = P.mean(0)
# Which way the limb runs there: from its middle a hand's length and more below the cut.
a0 = unit([-0.60, -0.28, 0.75])
# How the bark's picture runs per metre up the limb.
g = np.zeros((N, 2))
for j, f in enumerate(face[ring]):
    p, u = V[F[f]], UV[F[f]]
    g[j] = np.stack([u[1] - u[0], u[2] - u[0]], 1) @ np.linalg.pinv(np.stack([p[1] - p[0], p[2] - p[0]], 1)) @ a0
g = np.stack([np.median(g[(np.arange(N)[:, None] + np.arange(-6, 7)) % N, k], axis=1) for k in (0, 1)], 1)
g = np.stack([g[(np.arange(N)[:, None] + np.arange(-4, 5)) % N, k].mean(1) for k in (0, 1)], 1)

# --- the branch, and everything that hangs on it ---------------------------------------------------------------------------
Z = np.load("C:/Nerodyn/story-film/tree/parts.npz")
c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
R0 = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
put = lambda v: (v.astype(np.float64) * SCALE) @ R0.T
bV, bUV, bP, bI = put(Z["bV"]), Z["bUV"].astype(float), Z["bP"].astype(np.int64), Z["bI"].astype(np.int64)
foot, way, flat = put(Z["foot"]), (Z["way"] * SCALE) @ R0.T, Z["flat"] @ R0.T
k = bP.max() + 1
o = np.argsort(bP, kind="stable")
at = np.searchsorted(bP[o], np.arange(k + 1))
lo, hi, size = np.minimum.reduceat(bV[o], at[:-1]), np.maximum.reduceat(bV[o], at[:-1]), np.diff(at)
fam = np.zeros(k, bool)
fam[BRANCH] = True
new = bV[bP == BRANCH]
while len(new):
    cand = np.nonzero(~fam & (hi > new.min(0) - 0.03).all(1) & (lo < new.max(0) + 0.03).all(1) & (size < 1000))[0]
    i = np.nonzero(np.isin(bP, cand))[0]
    d, _ = cKDTree(new).query(bV[i], distance_upper_bound=0.02, workers=-1)
    got = np.unique(bP[i[np.isfinite(d)]])
    fam[got] = True
    new = bV[np.isin(bP, got)] if len(got) else np.zeros((0, 3))
d, j = cKDTree(bV).query(foot, distance_upper_bound=0.05, workers=-1)
mine = np.isfinite(d)
mine[mine] = fam[bP[j[mine]]]
# Its foot: the open ring nearest to the cut; and the way it sets off from there.
B = bV[bP == BRANCH]
f0 = B[np.linalg.norm(B - (np.array([26.03, 2.74, 6.41]) - O), axis=1) < 0.125].mean(0)
b0 = unit(B[(np.linalg.norm(B - f0, axis=1) > 0.16) & (np.linalg.norm(B - f0, axis=1) < 0.34)].mean(0) - f0)

# --- the line the limb takes now: on, and round until it stands as steeply as the branch sets off -----------------------------
a1 = np.array([math.cos(math.radians(UP)) * math.cos(math.radians(WAY)), math.cos(math.radians(UP)) * math.sin(math.radians(WAY)), math.sin(math.radians(UP))])
S0, S1, END = 0.06, 0.60, 0.66                          # straight, then the bend, then straight
axis, full = np.cross(a0, a1), math.acos(float(a0 @ a1))
S = np.linspace(-0.25, END + 0.06, 400)
turned = [spin(axis, full * float(ease((v - S0) / (S1 - S0)))) for v in S]
D = np.array([r @ a0 for r in turned])
C = np.cumsum(D * np.gradient(S)[:, None], 0)
C += c0 - np.array([np.interp(0.0, S, C[:, i]) for i in range(3)])
line = lambda v: np.stack([np.interp(v, S, C[:, i]) for i in range(3)], -1)
R1 = 0.083 * SIZE                                       # as thick as the branch's own foot


X0 = unit(np.cross(a0, [0, 0, 1.0]))
Y0 = np.cross(a0, X0)
K = 44
along = (P - c0) @ a0
beside = P - c0 - along[:, None] * a0
# The cut's edge is jagged and here and there doubles back: within a hand's breadth its points go over into even order round the limb.
own, rad = np.unwrap(np.arctan2(beside @ Y0, beside @ X0)), np.linalg.norm(beside, axis=1)
way_ = np.sign(own[-1] - own[0])
even = way_ * 2 * np.pi * np.arange(N) / N
near = (np.arange(N)[:, None] + np.arange(-5, 6)) % N
order = even + (own - even)[near].mean(1)
print("round the limb in order:", bool((np.diff(order) * way_ > 0).all()), "; moved by at most %.0f mm" % (1000 * (np.abs(order - own) * rad).max()))
rad_ = rad[near].mean(1)


def surface(i, v):
    """Where point i of the cut's edge has got to at v along the limb."""
    si, h = along[i], ease((v - along[i]) / 0.06)
    r0, th = rad[i] + (rad_[i] - rad[i]) * h, own[i] + (order[i] - own[i]) * h
    u = float(ease((v - si) / (END - si)))
    lump = 0.030 * math.sin(3 * th + 7.0 * v + 1.0) + 0.022 * math.sin(5 * th - 11.0 * v + 2.2) + 0.014 * math.sin(9 * th + 17.0 * v)
    r = (r0 + (R1 * 1.05 - r0) * u) * (1 + lump * ease((v - si) / 0.12) * (1 - 0.6 * u))
    return line(v) + spin(axis, full * float(ease((v - S0) / (S1 - S0)))) @ (X0 * math.cos(th) + Y0 * math.sin(th)) * r


G = np.linspace(0, 1, K + 1)
grid = np.zeros((K + 1, N, 3))
far = np.zeros((K + 1, N))
for i in range(N):
    for kk, u in enumerate(G):
        v = along[i] + (END - along[i]) * u
        grid[kk, i] = P[i] if kk == 0 else surface(i, v)
        far[kk, i] = v - along[i]
# (and closed with a low dome, out of which the branch stands)
top = line(END)
for h, r in ((0.016, 0.93), (0.028, 0.74), (0.035, 0.45), (0.038, 0.10)):
    grid = np.concatenate([grid, (top + (grid[K] - top) * r + a1 * h)[None]])
    far = np.concatenate([far, (far[K] + h + (1 - r) * R1)[None]])
M = len(grid)
# Round, so the points are shared; but every face has its own corners in the bark's picture, so nothing is smeared over the
# picture's seam. The bark runs back the way it came. (The cut's edge runs with the wood's faces: the new ones turn the other way along it.)
lV, lF, lUV = grid.reshape(-1, 3), [], []
for j in range(N):
    j1 = (j + 1) % N
    for kk in range(M - 1):
        lF.append((kk * N + j1, kk * N + j, (kk + 1) * N + j, (kk + 1) * N + j1))
        lUV += [uv1[j] - g[j1] * far[kk, j1], uv0[j] - g[j] * far[kk, j], uv0[j] - g[j] * far[kk + 1, j], uv1[j] - g[j1] * far[kk + 1, j1]]
lF, lUV = np.array(lF), np.array(lUV)
n_ = np.cross(lV[lF[:, 1]] - lV[lF[:, 0]], lV[lF[:, 2]] - lV[lF[:, 0]])
mid = lV[lF].mean(1)
axle = np.array([line(v) for v in np.linspace(-0.2, END, 60)])
out_ = mid - axle[np.linalg.norm(mid[:, None] - axle[None], axis=2).argmin(1)]
print("faces that look outwards: %.3f" % ((n_ * out_).sum(1) > 0).mean())

# --- the branch on top of it -------------------------------------------------------------------------------------------------
# It is lifted in the upright plane it already grows in, and then turned round the upright: so its twigs still hang the right way.
el, az = math.asin(b0[2]), math.atan2(b0[1], b0[0])
lift = spin(np.cross([math.cos(az), math.sin(az), 0], [0, 0, 1.0]), math.radians(UP) - el)
turn = spin([0, 0, 1.0], math.radians(WAY) - az)
Q = turn @ lift
root = top - a1 * 0.030
move = lambda p: (p - f0) @ Q.T * SIZE + root


def in_the_way(p, more=0.0):
    """In the second bubble's place, or before it as the lens sees it from where it rests."""
    w = p + O + np.array([0, 0, 0.035])
    a = NL.SAY2_TURN
    dx, dy = w[:, 0] - NL.SAY2_X, w[:, 1] - NL.SAY2_Y
    u, v = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
    return (np.abs(u) < 1.81 + 0.10 + more) & (v < 0.11 + 0.16 + more) & (w[:, 2] < 7.02 + 0.10 + more) & (w[:, 2] > 3.7)


i = np.nonzero(fam[bP])[0]
wV = move(bV[i])
bad = np.zeros(k, bool)
bad[np.unique(bP[i[in_the_way(wV)]])] = True
print("pieces of the branch in the way:", int(bad.sum()), "the branch itself:", bool(bad[BRANCH]))
keep = fam & (~bad | (np.arange(k) == BRANCH))
i = np.nonzero(keep[bP])[0]
no = np.full(len(bP), -1)
no[i] = np.arange(len(i))
wV, wUV = move(bV[i]), bUV[i]
wF = no[bI]
wF = wF[(wF >= 0).all(1)]
wF = wF[~in_the_way(wV)[wF].any(1)]
ft, wy = move(foot[mine]), way[mine] @ Q.T * SIZE
ok = ~(in_the_way(ft, 0.08) | in_the_way(ft + wy, 0.08) | in_the_way(ft + 0.25 * wy, 0.12))
out = dict(limbV=lV.astype(np.float32), limbF=lF.astype(np.int32), limbC=lUV.astype(np.float32), woodV=wV.astype(np.float32), woodF=wF.astype(np.int32), woodUV=wUV.astype(np.float32),
           foot=ft[ok].astype(np.float32), way=wy[ok].astype(np.float32), flat=(flat[mine][ok] @ Q.T).astype(np.float32))
# (the first ring is the old wood's own edge, to the last bit)
gap = np.abs(out["limbV"][:N] - T["trunkV"][A[ring, 0]]).max()
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FILM, "data", "limb.npz")
np.savez_compressed(OUT, **out)
w = O + [0, 0, 0.035]
print({a: b.shape for a, b in out.items()}, f"{os.path.getsize(OUT) / 1e6:.2f} MB; the joint fits to {gap:.1e} m")
print("the limb now ends at", np.round(top + w, 2), "going", np.round(a1, 2), "; bend", round(math.degrees(full)), "degrees; the branch from", np.round(wV.min(0) + w, 2), "to", np.round(wV.max(0) + w, 2))
