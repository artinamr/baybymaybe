"""
The tree for the film: turned, made smaller, pruned for the line, the jobs and
the second bubble, and nothing left hanging on nothing.

    python film/sims/tree/prune.py [degrees]      parts.npz (parts.py) -> film/data/tree.npz

Needs the system Python with numpy, and scipy from C:/Nerodyn/tools/pylib.
"""
import os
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

SRC = "C:/Nerodyn/story-film/tree/parts.npz"
SCALE = 0.62
AT = (28.2, 3.35)            # where the trunk stands
TURN = float(sys.argv[1]) if len(sys.argv) > 1 else 105.0

Z = np.load(SRC)
c, s = np.cos(np.radians(TURN)), np.sin(np.radians(TURN))
R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
put = lambda V: (V.astype(np.float64) * SCALE) @ R.T + np.array([AT[0], AT[1], NL.FLOOR])

tV, bV = put(Z["tV"]), put(Z["bV"])
V = np.concatenate([tV, bV])
UV = np.concatenate([Z["tUV"], Z["bUV"]])
F = np.concatenate([Z["tI"].astype(np.int64), Z["bI"].astype(np.int64) + len(tV)])
piece = np.concatenate([np.zeros(len(tV), np.int64), Z["bP"].astype(np.int64) + 1])
foot, way, flat = put(Z["foot"]), (Z["way"] * SCALE) @ R.T, Z["flat"] @ R.T
NP = piece.max() + 1


# --- what must stay clear -----------------------------------------------------------
S = np.linspace(0, NL.LOOP, 6000, endpoint=False)
LP, LH = NL.ribbon(S)
near = LP[:, 0] > 15
loop = cKDTree(LP[near, :2])
rng = np.random.default_rng(5)
W = rng.normal(size=(24, 3)) * 1.7
PH = rng.random(24) * 6.283


def wobble(P):
    """-1..1, slow: so the opening the line has does not look drilled."""
    return np.sin(P @ W.T + PH).sum(1) / 7.0


def clear(P, leaf=False):
    """True where a point is in the way of something."""
    out = np.zeros(len(P), bool)
    z = P[:, 2]
    # 1. the jobs' way
    k = np.nonzero((z > 2.75) & (z < 4.75))[0]
    d, _ = loop.query(P[k, :2])
    w = wobble(P[k])
    side = (0.40 if not leaf else 0.46) + 0.07 * w
    top = 4.08 + 0.10 * w
    low = 3.12 - 0.05 * w
    out[k] = (d < side) & (z[k] > low) & (z[k] < top)
    # 2. the second bubble, and the view of it
    w = wobble(P)
    x, y = P[:, 0], P[:, 1]
    g = 0.10 * w
    hw, z1 = 1.81 + 0.28, 7.02 + 0.30
    out |= (np.abs(x - NL.SAY2_X) < hw + g) & (z > 3.55) & (z < z1 + g) & (y < NL.SAY2_Y + 0.42 + g)
    # 3. low over the floor nothing hangs (people walk there)
    return out


bad = clear(V)
print(f"turned {TURN:.0f}: trunk points in the way {bad[:len(tV)].sum()}, branch points {bad[len(tV):].sum()} of {len(bV)}")

# --- who hangs on whom (before anything is cut) ----------------------------------------
parent = np.full(NP, -1)            # the point of wood each piece grows from
rooted = np.zeros(NP, bool)
rooted[0] = True
selfroot = np.full(NP, -1)          # and its own point there
order = np.argsort(piece, kind="stable")
start = np.searchsorted(piece[order], np.arange(NP + 1))
new = np.arange(len(tV))
level = 0
while len(new) and not rooted.all():
    T = cKDTree(V[new])
    idx = np.nonzero(~rooted[piece])[0]
    r = 0.24 if level == 0 else 0.055
    d, j = T.query(V[idx], distance_upper_bound=r, workers=-1)
    best = np.full(NP, np.inf)
    np.minimum.at(best, piece[idx], d)
    got = np.isfinite(best) & ~rooted
    if level == 0:                  # (only the limbs reach deep into the trunk; a twig must touch its bark)
        n = np.diff(start)
        got &= (best < 0.03) | (n > 200)
    hit = got[piece[idx]] & (d == best[piece[idx]])
    parent[piece[idx][hit]] = new[j[hit]]
    selfroot[piece[idx][hit]] = idx[hit]
    rooted |= got
    new = np.nonzero(got[piece])[0]
    level += 1
    print(f"  level {level}: {got.sum()} pieces", end="")
print(f"\npieces hanging on nothing to begin with: {(~rooted).sum()} of {NP}")

# --- cut -----------------------------------------------------------------------------
keepF = ~bad[F].any(1)
Fk = F[keepF]
q = np.round(V * 20000).astype(np.int64)
q -= q.min(0)
m = q.max(0) + 1
_, weld = np.unique((q[:, 0] * m[1] + q[:, 1]) * m[2] + q[:, 2], return_inverse=True)
J = weld[Fk]
n = weld.max() + 1
e = np.concatenate([J[:, [0, 1]], J[:, [1, 2]]])
_, lab = connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
sub = lab[weld]                     # which part of its piece a point belongs to, after the cuts
sub[bad] = -1
alive = np.zeros(sub.max() + 2, bool)
low = np.argmin(np.where(bad[:len(tV)], 1e9, V[:len(tV), 2]))
alive[sub[low]] = True
todo = np.nonzero(rooted)[0]
todo = todo[todo != 0]
while True:
    par, own = parent[todo], selfroot[todo]
    ok = (sub[par] >= 0) & alive[sub[par]] & (sub[own] >= 0)
    more = ok & ~alive[np.maximum(sub[own], 0)]
    if not more.any():
        break
    alive[sub[own[more]]] = True
stay = (sub >= 0) & alive[np.maximum(sub, 0)]
Fk = Fk[stay[Fk].all(1)]
gone = 1 - len(Fk) / len(F)

# --- the leaves -----------------------------------------------------------------------
_, w = cKDTree(V).query(foot, workers=-1)
tip = foot + way
ok = stay[w] & ~clear(foot, True) & ~clear(foot + 0.5 * way, True) & ~clear(tip, True)
print(f"wood gone {100 * gone:.1f}%, leaves gone {100 * (~ok).mean():.1f}% ({ok.sum()} stay)")

# --- close the cuts: a clean saw cut, a hair domed ---------------------------------------
Jk = weld[Fk]
E = np.concatenate([Jk[:, [0, 1]], Jk[:, [1, 2]], Jk[:, [2, 0]]])
code = E[:, 0].astype(np.int64) * n + E[:, 1]
rev = E[:, 1].astype(np.int64) * n + E[:, 0]
open_ = ~np.isin(code, rev)
was = F
Jo = weld[was]
Eo = np.concatenate([Jo[:, [0, 1]], Jo[:, [1, 2]], Jo[:, [2, 0]]])
codeo = Eo[:, 0].astype(np.int64) * n + Eo[:, 1]
old = np.isin(code[open_], codeo[~np.isin(codeo, Eo[:, 1].astype(np.int64) * n + Eo[:, 0])])
Eo2 = E[open_][~old]                # edges the cut has made
nxt = {int(a): int(b) for a, b in Eo2}
rep = np.zeros(n, np.int64)
rep[weld] = np.arange(len(V))
caps = []
seen = set()
for a in list(nxt):
    if a in seen:
        continue
    ring, x = [], a
    while x in nxt and x not in seen:
        seen.add(x)
        ring.append(x)
        x = nxt[x]
    if len(ring) >= 5 and x == a:
        caps.append(rep[np.array(ring)])
cv, cf, cuv = [], [], []
base = len(V)
sizes = []
for ring in caps:
    P = V[ring]
    mid = P.mean(0)
    rad = np.linalg.norm(P - mid, axis=1).mean()
    sizes.append(rad)
    k = len(ring)
    nrm = np.zeros(3)
    for i in range(k):
        nrm += np.cross(P[i] - mid, P[(i + 1) % k] - mid)
    nrm /= np.linalg.norm(nrm) + 1e-12
    # (its own points, so the edge stays sharp; the ring runs with the wood's edge, so the cap turns the other way)
    cv += [P, (mid - nrm * rad * 0.10)[None]]
    cf += [(base + (i + 1) % k, base + i, base + k) for i in range(k)]
    cuv += [np.zeros((k + 1, 2)) - 5.0]
    base += k + 1
print(f"cuts closed: {len(caps)}, radius (cm) {np.round(100 * np.array(sorted(sizes)[::-1][:12]), 1)}")

# --- away ------------------------------------------------------------------------------
if caps:
    V = np.concatenate([V, *cv])
    UV = np.concatenate([UV, *cuv]).astype(np.float32)
    Fc = np.array(cf, np.int64)
else:
    Fc = np.zeros((0, 3), np.int64)
isT = Fk[:, 0] < len(tV)
out = {}
o = np.array([AT[0], AT[1], NL.FLOOR])
for name, G in (("trunk", Fk[isT]), ("branch", Fk[~isT]), ("cut", Fc)):
    u, inv = np.unique(G, return_inverse=True)
    out[name + "V"] = (V[u] - o).astype(np.float32)
    out[name + "UV"] = UV[u].astype(np.float32)
    out[name + "F"] = inv.reshape(-1, 3).astype(np.int32)
out.update(foot=(foot[ok] - o).astype(np.float32), way=way[ok].astype(np.float32), flat=flat[ok].astype(np.float32), at=np.array([*AT, NL.FLOOR]))
P = os.path.join(FILM, "data", "tree.npz") if len(sys.argv) < 2 else f"C:/Nerodyn/story-film/tree/tree{TURN:.0f}.npz"
np.savez_compressed(P, **out)
print({k: v.shape for k, v in out.items()}, f"{os.path.getsize(P) / 1e6:.1f} MB")
