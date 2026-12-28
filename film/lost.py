"""
EVERY JOB THE LINE EVER DROPPED: some 34,000 tiles lying where Bullet let them
come to rest (sims/sea.py), and later the storm and the floor they become.
"""
import os

import numpy as np

import lib as L
import mats as M
import tile as TL

HEAP_X = 27.75
DATA = os.path.join(L.HERE, "data")


def patch(name):
    z = np.load(os.path.join(DATA, name + ".npz"))
    return z["pos"].astype(float), z["rot"].astype(float), float(z["lx"])


def under(zone, seed, n):
    """What lies beneath: the same drift (sims/sea.py), covered once, so no bare ground shows through."""
    LX = 16.0
    Y0, Y1 = (-21.0, -3.4) if zone == "front" else (3.0, 14.4)
    ph = np.random.default_rng(seed).uniform(0, 2 * np.pi, 12)
    k = 2 * np.pi / LX

    def dune(x, y):
        v = np.clip((y - Y0) / (Y1 - Y0), 0, 1)
        w = 0.5 + 0.30 * np.sin(k * x + ph[0] + 0.25 * y) + 0.20 * np.sin(2 * k * x + ph[1] - 0.32 * y) + 0.12 * np.sin(3 * k * x + ph[2] + 0.55 * y)
        if zone == "front":
            return np.clip(w, 0.05, None) * (0.32 + 0.75 * np.exp(-(((v - 0.8) / 0.2) ** 2)) + 0.45 * np.exp(-(((v - 0.33) / 0.22) ** 2)))
        return np.clip(w, 0.08, None) * (0.4 + 2.9 * v ** 1.35)

    rng = np.random.default_rng(seed + 1)
    x, y = rng.uniform(-LX / 2, LX / 2, n), rng.uniform(Y0, Y1, n)
    z = dune(x, y)
    e = 0.05
    gx, gy = (dune(x + e, y) - dune(x - e, y)) / (2 * e), (dune(x, y + e) - dune(x, y - e)) / (2 * e)
    nrm = np.stack([-gx, -gy, np.ones(n)], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    ax = np.cross(np.tile([0, 0, 1.0], (n, 1)), nrm)
    ang = np.arccos(np.clip(nrm[:, 2], -1, 1))
    lean = L.quat_axis(ax + 1e-9, ang)
    spin = L.quat_axis(np.tile([0, 0, 1.0], (n, 1)), rng.uniform(0, 6.283, n))
    jit = L.quat_axis(rng.normal(size=(n, 3)), rng.normal(0, 0.16, n))
    up = np.where(rng.random(n) < 0.6, -np.pi / 2, np.pi / 2)
    lay = L.quat_axis(np.tile([1.0, 0, 0], (n, 1)), up)
    return np.stack([x, y, z - 0.03 + rng.uniform(-0.03, 0.05, n)], 1), L.quat_mul(lean, L.quat_mul(spin, L.quat_mul(jit, lay)))


def heap():
    """The paid jobs under the broken end: what Bullet poured, over a mound that is covered all the way through."""
    p, q = (lambda z: (z["pos"].astype(float), z["rot"].astype(float)))(np.load(os.path.join(DATA, "heap.npz")))
    rng = np.random.default_rng(31)
    n = 900
    r = 3.7 * np.sqrt(rng.random(n)) ** 1.15
    a = rng.uniform(0, 6.283, n)
    x, y = r * np.cos(a), r * np.sin(a) / 1.12

    def f(x, y):
        return 1.95 * np.exp(-((np.hypot(x, y * 1.12) / 2.15) ** 2)) + 0.12 * np.sin(1.7 * x + 0.6) * np.exp(-((np.hypot(x, y * 1.12) / 3.5) ** 2))

    e = 0.05
    gx, gy = (f(x + e, y) - f(x - e, y)) / (2 * e), (f(x, y + e) - f(x, y - e)) / (2 * e)
    nrm = np.stack([-gx, -gy, np.ones(n)], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    lean = L.quat_axis(np.cross(np.tile([0, 0, 1.0], (n, 1)), nrm) + 1e-9, np.arccos(np.clip(nrm[:, 2], -1, 1)))
    spin = L.quat_axis(np.tile([0, 0, 1.0], (n, 1)), rng.uniform(0, 6.283, n))
    jit = L.quat_axis(rng.normal(size=(n, 3)), np.abs(rng.normal(0, 0.24, n)))
    lay = L.quat_axis(np.tile([1.0, 0, 0], (n, 1)), np.where(rng.random(n) < 0.7, -np.pi / 2, np.pi / 2))
    P = np.concatenate([p, np.stack([x, y, f(x, y) + rng.uniform(-0.04, 0.12, n)], 1)])
    Q = np.concatenate([q, L.quat_mul(lean, L.quat_mul(spin, L.quat_mul(jit, lay)))])
    return P + np.array([HEAP_X, 0.75, 0.0]), Q


class Lost:
    def __init__(self, reps=range(-3, 4), coll=None):
        self.c = coll or L.collection("lost")
        rng = np.random.default_rng(12)
        P, Q = [], []
        for nme, dy in (("front", -0.95), ("back", 0.15)):
            p, q, lx = patch(nme)
            up, uq = under(nme, 11 if nme == "front" else 23, 1500 if nme == "front" else 1300)
            p, q = np.concatenate([p, up]), np.concatenate([q, uq])
            for r in reps:
                a = p.copy()
                a[:, 0] += r * lx + (lx * 0.37 if nme == "back" else 0)
                a[:, 1] += dy
                P.append(a)
                Q.append(q)
        self.pos, self.rot = np.concatenate(P), np.concatenate(Q)
        n = self.n = len(self.pos)
        self.id = rng.integers(0, 32, n)
        self.tone = rng.random(n)
        self.tiles = L.Copies("lost.tiles", TL.mesh("lost", [M.china()]), n, self.c)
        self.tiles.set(pos=self.pos, rot=self.rot, id=self.id, tone=self.tone, glow=np.zeros(n))
        self.hpos, self.hrot = heap()
        k = len(self.hpos)
        self.heap = L.Copies("heap.tiles", TL.mesh("heap", [M.china()]), k, self.c)
        self.hid, self.htone = rng.integers(0, 32, k), rng.random(k)
        self.heap.set(pos=self.hpos, rot=self.hrot, id=self.hid, tone=self.htone, glow=np.zeros(k))
