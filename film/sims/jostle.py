"""
ELBOW ROOM IN THE STORM. The wind (storm.py) says where every tile wants to be;
near the lens one can see that many of them want the same place. Here they are
bodies: each is drawn along its own way by a soft spring, keeps clear of its
neighbours, of the lens, of the line of sight to the person and of Sam's, and
has weight, so nothing changes its mind from one frame to the next.

    python film/sims/jostle.py [in=C:/Nerodyn/story-film/out/storm_in.npz] [out=film/data/jostle.npz]

(Plain Python with numpy. The input: python tools/bl.py tools/stormdump.py -- <file>.
Again whenever the storm, the heaps or the camera between 86 and 97 s change.)
"""
import math
import os
import sys
import time
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import numpy as np

import camera as CAM
import storm as ST
import tile as TL

A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
FPS, SUB = 60, 4
T0, T1 = 86.9, 96.6
REACH = 15.0                 # metres round the lens in which they are bodies
HALF = np.array([TL.W, TL.D, TL.H]) / 2 + 0.008
SPRING = float(A.get("spring", 2.6))       # how firmly the wind keeps them on their way
PUSH = float(A.get("push", 900))           # metres a second squared for each metre one is inside another
LENS, WIDE = float(A.get("lens", 230)), float(A.get("wide", 5.0))
MOST = float(A.get("most", 140))           # the hardest push


def main():
    z = np.load(A.get("in", "C:/Nerodyn/story-film/out/storm_in.npz"))
    s = ST.Storm(z["p0"], z["q0"], z["id"], z["tone"])
    check = ST.stamp(z["p0"])
    T = np.arange(int(round(T0 * FPS)), int(round(T1 * FPS)) + 1) / FPS
    c0 = time.time()

    def eye(t):
        return CAM.at(t)[0]

    def sam(t):
        i = min(max(int(np.searchsorted(z["T"], t)) - 1, 0), len(z["T"]) - 2)
        u = min(max((t - z["T"][i]) / (z["T"][i + 1] - z["T"][i]), 0), 1)
        return z["sam_p"][i] * (1 - u) + z["sam_p"][i + 1] * u

    # who ever comes near the lens
    hot = np.zeros(s.n, bool)
    for t in np.arange(T0, T1, 0.1):
        p, _, free = s.way(t)
        hot |= (np.linalg.norm(p - eye(t), axis=1) < REACH + 1.5) & (free > 0)
    ids = np.flatnonzero(hot)
    n = len(ids)
    print(n, "bodies", round(time.time() - c0, 1), "s", flush=True)
    # their own ways, all worked out first
    G = np.zeros((len(T), n, 3), np.float32)
    F = np.zeros((len(T), n), np.float32)
    for f, t in enumerate(T):
        p, _, fr = s.way(t, ids)
        G[f], F[f] = p, fr
    E = np.stack([eye(t) for t in T])
    S = np.stack([sam(t) for t in T])
    print("ways", round(time.time() - c0, 1), "s", flush=True)
    d, v = np.zeros((n, 3)), np.zeros((n, 3))
    out = np.zeros((len(T), n, 3), np.float32)
    dt = 1 / (FPS * SUB)
    ahead = [(0, 1.0), (9, 0.8), (18, 0.6), (27, 0.4)]        # frames: they see the lens coming
    for f in range(1, len(T)):
        R = ST.axes(s.way(T[f], ids)[1])
        AX = R * HALF[None, :, None]
        gv = (G[f] - G[f - 1]) * FPS
        for k in range(SUB):
            u = (k + 0.5) / SUB
            tgt = G[f - 1] * (1 - u) + G[f] * u
            free = F[f - 1] * (1 - u) + F[f] * u
            loose = np.minimum(1, free * 3)
            e = E[f - 1] * (1 - u) + E[f] * u
            x = tgt + d
            acc = -(SPRING ** 2) * d - 2 * 0.95 * SPRING * v
            # the lens, now and where it will be
            r = x - e
            g = np.maximum(np.linalg.norm(r, axis=1), 0.05)
            for h, w in ahead:
                j = min(f + h, len(T) - 1)
                r1 = (G[j] + d + v * (h / FPS) * 0.5 - E[j]) if h else r
                g1 = np.maximum(np.linalg.norm(r1, axis=1), 0.05)
                acc += r1 * (w * LENS * np.maximum(1 - g1 / WIDE, 0) ** 2 / g1 * loose)[:, None]
            # the sight of the person
            w = np.array([ST.CX, ST.CY, 1.75]) - e
            far = np.linalg.norm(w)
            w = w / far
            q = r @ w
            side = r - q[:, None] * w
            h = np.linalg.norm(side, axis=1)
            q = q / far
            wide = 1.5 * (0.5 + 1.0 * np.clip(q, 0, 1))
            acc += side * (110 * np.maximum(1 - h / wide, 0) ** 1.5 / np.maximum(h, 0.12) * ST.ss(q, 0.05, 0.25) * (1 - ST.ss(q, 1.02, 1.12)) * loose)[:, None]
            # Sam's
            if T[f] < 94.4:
                y = x - (S[f - 1] * (1 - u) + S[f] * u)
                h = np.maximum(np.linalg.norm(y, axis=1), 0.05)
                acc += y * (110 * np.maximum(1 - h / 1.7, 0) ** 1.5 / h * loose)[:, None]
            # each other: plates, with edges and faces
            wt = loose * (1 - ST.ss(g, REACH - 3.5, REACH))
            if k == 0:
                m = np.flatnonzero(wt > 0.02)
                pair = tuple(m[z] for z in ST.near(x[m], 0.98)) if len(m) > 1 else (np.empty(0, int),) * 2
            i, j = pair
            if len(i):
                c = x[j] - x[i]
                i, j, c = (z[np.einsum("na,na->n", c, c) < 0.80] for z in (i, j, c))
                best = np.full(len(i), 9.0)
                nor = np.zeros((len(i), 3))
                for z in range(6):
                    ax = R[i, z] if z < 3 else R[j, z - 3]
                    o = np.einsum("na,na->n", c, ax)
                    pen = np.abs(np.einsum("nka,na->nk", AX[i], ax)).sum(1) + np.abs(np.einsum("nka,na->nk", AX[j], ax)).sum(1) - np.abs(o)
                    less = pen < best
                    best = np.where(less, pen, best)
                    nor[less] = (ax * np.where(o < 0, -1.0, 1.0)[:, None])[less]
                on = best > 0
                i, j, c, best = i[on], j[on], nor[on], best[on]
                close = -(((v[j] + gv[j]) - (v[i] + gv[i])) * c).sum(1)
                force = np.clip(PUSH * best + 14.0 * np.maximum(close, 0), 0, 130) * np.sqrt(np.maximum(wt[i] * wt[j], 0))
                Q = c * force[:, None]
                for ax in range(3):
                    acc[:, ax] += np.bincount(j, Q[:, ax], n) - np.bincount(i, Q[:, ax], n)
            L = np.linalg.norm(acc, axis=1)
            acc *= np.minimum(1, MOST / np.maximum(L, 1e-6))[:, None]
            v += acc * dt
            sp = np.linalg.norm(v, axis=1)
            v *= np.minimum(1, 9.0 / np.maximum(sp, 1e-6))[:, None]
            d += v * dt
            # (nobody goes through the floor)
            low = ST.FLOOR - 0.35 - (tgt[:, 2] + d[:, 2])
            hit = (low > 0) & (free > 0.3)
            d[hit, 2] += low[hit]
            v[hit, 2] = np.maximum(v[hit, 2], 0)
        out[f] = d
        if f % 60 == 0:
            print(f"{T[f]:.2f} s  most {np.linalg.norm(d, axis=1).max():.2f} m, pairs {len(pair[0])}, touching {len(best) if len(pair[0]) else 0}, {round(time.time() - c0)} s", flush=True)
    # what is left of the corners in time
    w = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2)
    w /= w.sum()
    pad = np.concatenate([np.repeat(out[:1], 4, 0), out, np.repeat(out[-1:], 4, 0)])
    out = sum(w[k] * pad[k:k + len(T)] for k in range(9))
    keep = np.abs(out).max((0, 2)) > 0.004
    o = np.round(np.clip(out[:, keep], -8, 8) * 4000).astype(np.int16)
    # (Every second moment is kept: what lies between is worked out.)
    f = A.get("out", os.path.join(HERE, "..", "data", "jostle.npz"))
    np.savez_compressed(f, ids=ids[keep].astype(np.int32), t0=T[0], fps=FPS / 2, off=o[::2], check=check)
    print(keep.sum(), "kept,", round(os.path.getsize(f) / 1e6, 1), "MB,", round(time.time() - c0), "s")


if __name__ == "__main__":
    main()
