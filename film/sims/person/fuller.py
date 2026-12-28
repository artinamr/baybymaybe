"""A working hand: a broader wrist, thicker fingers with blunter ends. fuller(V) -> the body's points with the hands made so."""
import numpy as np
from common import *
g = P.rig()
s01 = lambda x, a=0.0, b=1.0: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
ease = lambda x, xs, ys: np.interp(x, xs, ys)


def normals_of(V, F):
    n = np.zeros_like(V)
    t = vw.tris(F)
    c = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    for k in range(3):
        np.add.at(n, t[:, k], c)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def fuller(V, amount=1.0):
    V = np.array(V, float)
    n = normals_of(V, BF)
    names = np.array(g.names)
    D = np.zeros_like(V)
    for s in "lr":
        e = g.hand[s]
        own = lambda t: np.where(BW[:, [i for i, b in enumerate(names) if t(b) and b.endswith("_" + s)]].sum(1) > 1e-3)[0]
        # the fingers
        for f in range(1, 6):
            ids = [g.i[f"f{f}{m}_{s}"] for m in (1, 2, 3)]
            w = BW[:, ids].sum(1)
            me = np.where(w > 1e-3)[0]
            j = [g.head[i] for i in ids] + [g.tail[ids[2]]]
            d = P.unit(j[3] - j[0])
            N = P.unit(e["N"] - d * (e["N"] @ d))
            if f == 1:
                # (the thumb faces across the palm)
                N = P.unit(np.cross(d, P.unit(np.cross(P.unit(e["N"] * 0.75 - e["T"] * 0.65), d))))
            X = np.cross(d, N)
            L = np.linalg.norm(j[3] - j[0])
            u = ((V[me] - j[0]) @ d) / L
            side, face, end = n[me] @ X, n[me] @ N, n[me] @ d
            grow = ease(u, [0.0, 0.35, 0.75, 1.0], [0.55, 0.95, 1.25, 1.45]) * (0.85 if f == 1 else 1.0 if f < 5 else 0.95)
            a = side[:, None] * X * 1.15 + face[:, None] * N * np.where(face > 0, 0.40, 0.95)[:, None] + end[:, None] * d * 0.25
            D[me] += a * (grow * w[me])[:, None] * 0.001
        # the palm and the wrist
        W, E = g.H(f"hand_{s}"), g.H(f"fore1_{s}")
        d = P.unit(W - E)
        L = np.linalg.norm(W - E)
        F_, N, T = e["F"], e["N"], e["T"]
        me = own(lambda b: b.startswith(("hand", "meta", "fore")))
        w = BW[np.ix_(me, [i for i, b in enumerate(names) if b.endswith("_" + s) and b.startswith(("hand", "meta", "fore"))])].sum(1)
        x = V[me] - W
        up = -(x @ d) / L                                  # up the forearm: 0 at the wrist, 1 at the elbow
        down = (x @ F_) / 0.095                            # down the hand: 1 at the knuckles
        bell = np.where(up > 0, s01(up, 0.52, 0.02), s01(down, 0.62, 0.0))
        side, face = n[me] @ T, n[me] @ N
        # (more on the little finger's side of the wrist, where it is pinched, than on the thumb's)
        a = side[:, None] * T * np.where(side > 0, 3.6, 3.4)[:, None] + face[:, None] * N * np.where(face > 0, 1.2, 1.4)[:, None]
        D[me] += a * (bell * w)[:, None] * 0.001
        # the heel and the outer edge of the hand, the back of it
        edge = s01(down, 0.0, 0.35) * s01(down, 1.15, 0.8)
        a = np.minimum(side, 0)[:, None] * T * 1.6 + face[:, None] * N * np.where(face > 0, 0.7, 0.9)[:, None]
        D[me] += a * (edge * w)[:, None] * 0.001
    # even it out over the skin, so nothing shows where one part takes over from the next
    q = np.unique(np.sort(np.concatenate([BF[:, [0, 1]], BF[:, [1, 2]], BF[:, [2, 3]], BF[:, [3, 0]]]), 1), axis=0)
    q = q[(np.linalg.norm(D[q[:, 0]], axis=1) + np.linalg.norm(D[q[:, 1]], axis=1)) > 0]
    dg = np.bincount(q.ravel(), minlength=len(V))[:, None]
    for _ in range(3):
        o = np.zeros_like(D)
        np.add.at(o, q[:, 0], D[q[:, 1]])
        np.add.at(o, q[:, 1], D[q[:, 0]])
        D = np.where(dg > 0, 0.5 * D + 0.5 * o / np.maximum(dg, 1), D)
    return V + D * amount


if __name__ == "__main__":
    F = fuller(BV)
    print("moved most (mm)", round(1000 * np.linalg.norm(F - BV, axis=1).max(), 2))
