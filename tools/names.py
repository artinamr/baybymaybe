"""
Who is who in the queue: no name twice in one picture.
    python tools/names.py            works out what the lens can read, and when; deals the names; writes film/data/seats.json
    python tools/names.py check      only says whether any name is in a picture twice
Run it again whenever the camera between 18 and 29 s changes, or who falls when. (No Blender.)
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

import camera as CAM
import flow as FL
import lib as L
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
T0, T1, STEP = 17.0, 29.0, 0.1
AGAIN = 1.6                    # a name may come back in another place after so many seconds out of the picture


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


def readable(t, W=1440, least=11.0):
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
    """[(t, name, who, who)]"""
    out = []
    for t, r in R:
        s = {}
        for i in r:
            if i >= 0:
                s.setdefault(int(ids[i]), []).append(i)
        out += [(round(t, 1), NAMES[k], *v) for k, v in s.items() if len(v) > 1]
    return out


def deal(R):
    """One name for each, the largest first; what all can read keeps one name to itself as long as there are names."""
    seen = {}
    for t, r in R:
        for i, h in r.items():
            seen.setdefault(i, []).append((t, h))
    seen.pop(-1, None)
    ids = Q.id.copy().astype(int)
    fixed = [i for i in range(Q.n) if Q.arrives[i]]            # (they had theirs on the belt already)
    up = set(int(i) for i in FL.ORDER[:FL.SINGLES])            # (and these go on into the tray, which has the day's sheet)
    when = {i: (min(t for t, _ in v), max(t for t, _ in v)) for i, v in seen.items()}
    used = {}
    for i in fixed:
        if i in seen:
            used.setdefault(int(ids[i]), []).append(i)
    rng = np.random.default_rng(5)
    todo = sorted((i for i in seen if i not in fixed), key=lambda i: (i not in up, -max(h for _, h in seen[i])))
    for i in todo:
        pool = [k for k in range(19 if i in up else 32)]
        rng.shuffle(pool)

        def apart(k):
            """How long this name is out of the picture before or after (inf: nobody else has it)."""
            return min((max(when[i][0] - when[j][1], when[j][0] - when[i][1]) for j in used.get(k, [])), default=np.inf)

        k = max(pool, key=apart)
        assert apart(k) > AGAIN, (NAMES[k], apart(k))
        ids[i] = k
        used.setdefault(k, []).append(i)
    # Nobody can read the others: only not the same side by side.
    for i in range(Q.n):
        if i in seen or i in fixed or i == Q.sam:
            continue
        d = np.abs(Q.seat - Q.seat[i])
        near = {int(ids[j]) for j in range(Q.n) if j != i and d[j, 0] <= 2 and d[j, 1] <= 3 and (j < i or j in seen or j in fixed)}
        pool = [k for k in range(19 if i in up else 32) if k not in near]
        ids[i] = int(rng.choice(pool))
    return ids, seen, used


if __name__ == "__main__":
    R = [(float(t), readable(float(t))) for t in np.arange(T0, T1 + 1e-6, STEP)]
    most = max(R, key=lambda q: len(q[1]))
    print(f"{len(set().union(*[r for _, r in R]))} can be read at some time, {len(most[1])} at once at most (at {most[0]:.1f})")
    if sys.argv[1:] != ["check"]:
        ids, seen, used = deal(R)
        json.dump(dict(id=[int(i) for i in ids]), open(os.path.join(DATA, "seats.json"), "w"))
        Q.id[:] = ids
        for k, v in used.items():
            if len(v) > 1:
                print("  comes back:", NAMES[k], [f"{min(t for t, _ in seen[i]):.1f} to {max(t for t, _ in seen[i]):.1f}" for i in v])
    bad = twice(R, Q.id)
    print("a name twice in one picture:", bad or "never")
