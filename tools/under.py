"""
What lies beneath the poured tiles, so that no bare ground shows between them: laid by rule (lost.under), then every
one that cuts through another where it can be seen is let down until it does not, or taken away.
    python tools/under.py          writes film/data/under-front.npz and under-back.npz
"""
import os
import sys
from unittest.mock import MagicMock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules[k] = MagicMock()
import numpy as np

import lib as L
import lost

HALF = np.array([0.36, 0.033, 0.25])
G = 0.015


def view(P, Q, box, tilt=0.0, g=G):
    """From above (or leaning `tilt` degrees back towards the lens): which tile is seen at each place, how deep, how far in from its own edge."""
    a = np.radians(tilt)
    T = np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]])
    P = P @ T.T
    R = np.stack([L.quat_rot(Q, np.broadcast_to(e, P.shape)) for e in np.eye(3)], -1)
    R = np.einsum("ij,njk->nik", T, R)
    x0, x1, y0, y1 = box
    nx, ny = int((x1 - x0) / g), int((y1 - y0) / g)
    Z, I, E = np.full((nx, ny), -1e9), np.full((nx, ny), -1), np.zeros((nx, ny))
    r = np.abs(R) @ HALF
    for n in np.flatnonzero((P[:, 0] + r[:, 0] > x0) & (P[:, 0] - r[:, 0] < x1) & (P[:, 1] + r[:, 1] > y0) & (P[:, 1] - r[:, 1] < y1)):
        i0, i1 = max(int((P[n, 0] - r[n, 0] - x0) / g), 0), min(int((P[n, 0] + r[n, 0] - x0) / g) + 1, nx)
        j0, j1 = max(int((P[n, 1] - r[n, 1] - y0) / g), 0), min(int((P[n, 1] + r[n, 1] - y0) / g) + 1, ny)
        if i1 <= i0 or j1 <= j0:
            continue
        X, Y = np.meshgrid(x0 + (np.arange(i0, i1) + 0.5) * g, y0 + (np.arange(j0, j1) + 0.5) * g, indexing="ij")
        o = np.stack([X - P[n, 0], Y - P[n, 1], np.full_like(X, 5.0)], -1) @ R[n]
        d = np.array([0, 0, -1.0]) @ R[n]
        d = np.where(np.abs(d) < 1e-9, 1e-9, d)
        ta, tb = (-HALF - o) / d, (HALF - o) / d
        lo, hi = np.minimum(ta, tb), np.maximum(ta, tb)
        tn, tf = lo.max(-1), hi.min(-1)
        z = P[n, 2] + 5.0 - tn
        ax = lo.argmax(-1)
        m = HALF - np.abs(o + tn[..., None] * d)
        m[np.arange(m.shape[0])[:, None], np.arange(m.shape[1])[None], ax] = 9
        e = np.where(ax == 1, m.min(-1), 0)
        w = (tn < tf) & (z > Z[i0:i1, j0:j1])
        Z[i0:i1, j0:j1][w], I[i0:i1, j0:j1][w], E[i0:i1, j0:j1][w] = z[w], n, e[w]
    return Z, I, E


def cuts(Z, I, E):
    """Pairs of tiles that meet inside both their faces, once for each place where they do."""
    out = []
    for ax in (0, 1):
        a, b = [slice(None)] * 2, [slice(None)] * 2
        a[ax], b[ax] = slice(0, -1), slice(1, None)
        a, b = tuple(a), tuple(b)
        c = (I[a] != I[b]) & (I[a] >= 0) & (I[b] >= 0) & (E[a] > 0.03) & (E[b] > 0.03) & (np.abs(Z[a] - Z[b]) < 0.02)
        out.append(np.stack([I[a][c], I[b][c]], 1))
    return np.concatenate(out)


def main(zone, count):
    p, q, lx = lost.patch(zone, whole=True)
    u, v = lost.rule(zone, lost.SEED[zone], count)
    y0, y1 = lost.SPAN[zone]
    box = (-lx / 2, lx / 2, y0 - 0.5, y1 + 0.5)
    # The patch repeats: where its two ends meet, of any two that cut through each other one is taken away.
    gone = np.zeros(len(p), bool)
    for i in range(4):
        k = np.flatnonzero(~gone)
        Z, I, E = view(np.concatenate([p[k] + [j * lx, 0, 0] for j in (0, -1, 1)]), np.concatenate([q[k]] * 3), box)
        c = cuts(Z, I, E)
        if not len(c):
            break
        pairs = {tuple(sorted(x)) for x in k[c % len(k)].tolist()}
        while pairs:
            ids, num = np.unique(np.array(sorted(pairs)), return_counts=True)
            top = ids[num == num.max()]
            x = int(top[np.argmax(p[top, 2])])
            gone[x] = True
            pairs = {y for y in pairs if x not in y}
        print(zone, "at the join", int(gone.sum()), "taken away", flush=True)
    p, q = p[~gone], q[~gone]
    n, m = len(p), len(u)
    keep = np.ones(m, bool)
    down = np.zeros(m)
    who = np.tile(np.arange(n + m), 3)
    for i in range(9):
        uu = u - np.stack([down * 0, down * 0, down], 1)
        P, Q = np.concatenate([p, uu]), np.concatenate([q, v])
        P3 = np.concatenate([P + [k * lx, 0, 0] for k in (0, -1, 1)])
        Q3 = np.concatenate([Q] * 3)
        P3[np.tile(np.concatenate([np.zeros(n, bool), ~keep]), 3), 2] -= 50
        Z, I, E = view(P3, Q3, box)
        c = cuts(Z, I, E)
        c = who[c] if len(c) else c.reshape(0, 2)
        size = (box[1] - box[0]) * (box[3] - box[2])
        print(zone, i, f"covered {(I >= 0).mean():.4f}, cut lines {len(c) * G / size:.3f} m in each square metre, {keep.sum()} kept", flush=True)
        if not len(c) or i == 8:
            break
        # Of each pair, the one laid by rule goes down; of two such, the lower.
        a, b = c[:, 0], c[:, 1]
        la, lb = a >= n, b >= n
        z = P[:, 2]
        pick = np.where(la & lb, np.where(z[a] < z[b], a, b), np.where(la, a, b))
        pick = pick[pick >= n] - n
        k, num = np.unique(pick, return_counts=True)
        k = k[num > 2]
        down[k] += 0.045
        keep[k[down[k] > 0.20]] = False
    uu = u - np.stack([down * 0, down * 0, down], 1)
    np.savez_compressed(os.path.join(HERE, "..", "film", "data", f"under-{zone}.npz"), pos=uu[keep].astype(np.float32), rot=v[keep].astype(np.float32), gone=np.flatnonzero(gone))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
