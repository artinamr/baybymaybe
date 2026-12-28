"""Skins for solid shapes: naive surface nets over a grid of signed values (negative inside)."""
import numpy as np


def blur(a, r, axis=None):
    """A small binomial blur, r times, along each axis (or one)."""
    for ax in (range(a.ndim) if axis is None else [axis]):
        for _ in range(r):
            p = np.pad(a, [(1, 1) if i == ax else (0, 0) for i in range(a.ndim)], mode="edge")
            s = lambda i, j: tuple(slice(i, j) if q == ax else slice(None) for q in range(a.ndim))
            n = a.shape[ax]
            a = 0.25 * p[s(0, n)] + 0.5 * p[s(1, n + 1)] + 0.25 * p[s(2, n + 2)]
    return a


def nets(f, lo, h):
    """f[i,j,k] at lo + h*(i,j,k) -> verts, quads (outside is where f > 0)."""
    n = np.array(f.shape)
    c = n - 1
    P, W = np.zeros((*c, 3)), np.zeros(c)
    o = [(a, b, d) for a in (0, 1) for b in (0, 1) for d in (0, 1)]
    at = lambda q: f[q[0]:q[0] + c[0], q[1]:q[1] + c[1], q[2]:q[2] + c[2]]
    for a in o:
        for ax in range(3):
            if a[ax] == 0:
                b = tuple(1 if i == ax else a[i] for i in range(3))
                x, y = at(a), at(b)
                k = (x < 0) != (y < 0)
                t = np.where(k, x / np.where(k, x - y, 1), 0)
                for i in range(3):
                    P[..., i] += k * (a[i] + (t if i == ax else 0))
                W += k
    live = W > 0
    idx = -np.ones(c, int)
    idx[live] = np.arange(live.sum())
    I = np.argwhere(live)
    V = np.asarray(lo) + h * (I + P[live] / W[live][:, None])
    Q = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        sl = lambda d: tuple(slice(1, n[i] - 1) if i != ax else slice(d, n[i] - 1 + d) for i in range(3))
        x, y = f[sl(0)], f[sl(1)]
        for flip in (False, True):
            k = (x < 0) & (y >= 0) if not flip else (x >= 0) & (y < 0)
            E = np.argwhere(k) + np.array([1 if i != ax else 0 for i in range(3)])
            eu, ev = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
            g = lambda d: idx[tuple((E - d).T)]
            q = np.stack([g(eu + ev), g(ev), g(0 * eu), g(eu)], 1)
            Q.append(q[:, ::-1] if flip else q)
    return V, np.concatenate(Q)


def relax(V, F, n=1, k=0.5):
    """A little smoothing that keeps the size (Taubin)."""
    E = np.concatenate([F[:, [i, (i + 1) % F.shape[1]]] for i in range(F.shape[1])])
    E = np.unique(np.sort(E, 1), axis=0)
    d = np.maximum(np.bincount(E.ravel(), minlength=len(V)), 1)[:, None]
    def lap(V):
        o = np.zeros_like(V)
        for a in range(3):
            o[:, a] = np.bincount(E[:, 0], V[E[:, 1], a], len(V)) + np.bincount(E[:, 1], V[E[:, 0], a], len(V))
        return o / d - V
    for _ in range(n):
        V = V + k * lap(V)
        V = V - (k + 0.03) * lap(V)
    return V
