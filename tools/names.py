"""
Who is who in the queue: no name twice in one picture.
    python tools/names.py            works out what the lens can read, and when; deals the names; writes film/data/seats.json
    python tools/names.py check      only says whether any name is in a picture twice
Run it again whenever the camera between 17 and 28 s changes, or who falls when. (No Blender.)

Three kinds keep the name they have: who comes in on the belt (we have read it there), who can still be read after the queue
(27.5 s on), and the six who go on into the tray. The others get theirs so that two of the same are never in a picture, and
come back, if they must, as late and as small as can be: whoever falls past the lens has a name of their own.
"""
import json
import math
import os
import sys
from unittest.mock import MagicMock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(k, MagicMock())
import numpy as np

import lib as L

for a in [a for a in sys.argv if a.startswith("try=")]:       # (as shot.py takes it: try=name:value/...)
    L.TRY.update(q.split(":") for q in a[4:].split("/"))
    sys.argv.remove(a)
import camera as CAM
import flow as FL
import prints as PN
import sam as SM

Q = FL.Q
DATA = os.path.join(HERE, "..", "film", "data")
NAMES = [n for n, *_ in PN.QUEUE]
_z = np.load(os.path.join(DATA, "crowd.npz"))
FP, FR, FT0 = _z["pos"].astype(float), _z["rot"].astype(float), float(_z["t0"])
# Where a name stands on a tile.
LOCAL = np.array([(u, -0.0285, v) for u in (-0.31, -0.22, -0.13, -0.04, 0.05) for v in (0.10, 0.155, 0.205)])
BOX = np.array([0.36, 0.028, 0.25])
T0, T1, STEP = 17.0, 27.5, 0.05
LEAST = 7.5                    # letters lower than this (pixels of a picture 1440 wide) nobody reads while things move
AFTER = np.arange(T1, 34.0, 0.25)


def turn(q, v):
    return L.quat_rot(np.tile(q, (len(v), 1)), v)


def tiles(t):
    """Everybody's place, as phone.py poses them."""
    p, r, see = FL.queue(t)
    g = Q.go
    off = t >= Q.off[g]
    if off.any():
        f = np.clip((t - FT0) * 60, 0, len(FP) - 1.001)
        i, u = int(f), f - int(f)
        m = g[off]
        p[m] = (FP[i] + (FP[i + 1] - FP[i]) * u)[off]
        a, b = FR[i], FR[i + 1]
        q = a + (np.where((a * b).sum(1, keepdims=True) < 0, -b, b) - a) * u
        r[m] = (q / np.linalg.norm(q, axis=1, keepdims=True))[off]
    return p, r, see


def readable(t, W=1440, least=LEAST):
    """{who (Sam is -1): how tall the letters of the name are, in pixels of a picture 1440 wide}"""
    e, l, f = CAM.at(t)
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    B, k, H = np.stack([r, np.cross(r, d), d], 1), math.tan(math.radians(f) / 2), W * 9 / 16
    p, q, see = tiles(t)
    sp, sq = SM.at(t)
    p, q, see = np.r_[p, [sp]], np.r_[q, [sq]], np.r_[see, True]
    who = np.r_[np.arange(len(p) - 1), -1]
    out = {}
    for i in np.flatnonzero(see):
        if turn(q[i], np.array([[0, -1.0, 0]]))[0] @ (e - p[i]) <= 0:
            continue
        w = turn(q[i], LOCAL) + p[i]
        c = (w - e) @ B
        if (c[:, 2] < 0.15).any():
            continue
        S = np.stack([W / 2 * (1 + c[:, 0] / c[:, 2] / k), H / 2 - W / 2 * c[:, 1] / c[:, 2] / k], 1)
        free = (S[:, 0] > 0) & (S[:, 0] < W) & (S[:, 1] > 0) & (S[:, 1] < H)
        tall = min(np.linalg.norm(S[2] - S[0]) * 0.095 / 0.105, np.linalg.norm(S[9] - S[0]) / 0.27 * 0.135)
        if free.sum() < 5 or tall < least:
            continue
        for j in np.flatnonzero(see & (np.linalg.norm(p - e, axis=1) < np.linalg.norm(p[i] - e) + 0.4)):       # who stands in the way
            if j != i:
                inv = q[j] * np.array([1, -1, -1, -1])
                a, b = turn(inv, w - p[j]), turn(inv, (e - p[j])[None])[0]
                with np.errstate(divide="ignore", invalid="ignore"):
                    x, y = (-BOX - b) / (a - b), (BOX - b) / (a - b)
                lo, hi = np.minimum(x, y).max(1), np.maximum(x, y).min(1)
                free &= ~((lo < hi) & (hi > 0) & (lo < 0.995))
        if free.sum() >= 5:
            out[int(who[i])] = round(float(tall), 1)
    return out


def twice(R, ids):
    """[(first and last moment, name, how tall the smaller one is at most)]"""
    out = {}
    for t, r in R:
        s = {}
        for i in r:
            if i >= 0:
                s.setdefault(NAMES[int(ids[i])], []).append(i)
        for k, v in s.items():
            if len(v) > 1:
                a = out.setdefault((k, *sorted(v)), [t, t, 0.0])
                a[1], a[2] = t, max(a[2], sorted(r[i] for i in v)[-2])
    return [(round(a, 2), round(b, 2), k[0], h) for k, (a, b, h) in sorted(out.items(), key=lambda q: q[1][0])]


def kept():
    """Whose name stays what it is."""
    late = set()
    for t in AFTER:
        late |= {i for i in readable(float(t), least=3.0) if i >= 0}
    return late | {int(i) for i in np.flatnonzero(Q.arrives)} | {int(i) for i in FL.ORDER[:FL.SINGLES]}


def deal(R, steps=160000):
    seen = {}
    for t, r in R:
        for i, h in r.items():
            if i >= 0 and i != Q.sam:
                seen.setdefault(i, {})[round(t / STEP)] = h
    fixed = kept()
    ids = Q.id.copy().astype(int)
    who = sorted(set(seen) | fixed)
    n = len(who)
    tall = np.array([max(seen[i].values()) if i in seen else 0.0 for i in who])
    span = [(min(seen[i]) * STEP, max(seen[i]) * STEP) if i in seen else None for i in who]
    # How bad the same name on two of them is: out of the question together in a picture, else the less the longer it is in between and the smaller they are.
    W = np.zeros((n, n))
    for a in range(n):
        for b in range(a):
            if span[a] is None or span[b] is None:
                continue
            if set(seen[who[a]]) & set(seen[who[b]]):
                W[a, b] = 1e4
            else:
                gap = max(span[a][0] - span[b][1], span[b][0] - span[a][1], 0.0)
                W[a, b] = min(tall[a], 60) * min(tall[b], 60) / 100 * math.exp(-gap / 5.0)
    W += W.T
    label = {}                                             # (the same name may stand on the sheet in two places)
    lab = np.array([label.setdefault(k, len(label)) for k in NAMES])
    pool = np.arange(32)
    rng = np.random.default_rng(5)
    col = np.array([int(ids[i]) for i in who])
    free = np.array([a for a in range(n) if who[a] not in fixed])
    col[free] = rng.choice(pool, len(free))
    M = (lab[None, :len(NAMES)] == lab[:, None]).astype(float)
    S = W @ M[col]                                          # (n, names): what it costs a to read k
    best, keep = np.inf, None
    for s in range(steps):
        a = int(free[rng.integers(len(free))])
        k = int(pool[rng.integers(32)])
        d = S[a, k] - S[a, col[a]]
        if d <= 0 or rng.random() < math.exp(-d / (40.0 * (1 - s / steps) ** 2 + 1e-3)):
            S += np.outer(W[:, a], M[k] - M[col[a]])
            col[a] = k
            if s % 50 == 0 or d < 0:
                c = float(S[np.arange(n), col].sum()) / 2
                if c < best:
                    best, keep = c, col.copy()
    for a in range(n):
        ids[who[a]] = keep[a]
    # Nobody can read the others: only not the same side by side.
    for i in range(Q.n):
        if i in seen or i in fixed or i == Q.sam:
            continue
        d = np.abs(Q.seat - Q.seat[i])
        near = {int(ids[j]) for j in range(Q.n) if j != i and d[j, 0] <= 2 and d[j, 1] <= 3 and (j < i or j in seen or j in fixed)}
        ids[i] = int(rng.choice([k for k in pool if k not in near]))
    return ids, who, tall, span, best


if __name__ == "__main__":
    R = [(float(t), readable(float(t))) for t in np.arange(T0, T1 + 1e-6, STEP)]
    most = max(R, key=lambda q: len(q[1]))
    print(f"{len(set().union(*[r for _, r in R]))} can be read at some time, {len(most[1])} at once at most (at {most[0]:.2f})")
    if sys.argv[1:] != ["check"]:
        ids, who, tall, span, cost = deal(R)
        json.dump(dict(id=[int(i) for i in ids]), open(os.path.join(DATA, "seats.json"), "w"))
        Q.id[:] = ids
        back = {}
        for a, i in enumerate(who):
            if span[a]:
                back.setdefault(NAMES[int(ids[i])], []).append((round(span[a][0], 1), round(span[a][1], 1), float(tall[a])))
        for k, v in back.items():
            if len(v) > 1:
                print("  comes back:", k, sorted(v))
        print("cost", round(cost, 1))
    bad = twice(R, Q.id)
    print("a name twice in one picture:", bad or "never")
