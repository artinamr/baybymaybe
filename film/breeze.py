"""
THE BREEZE: when the great door stands open, the wind off the sea brings some of the tree's blossom over the
golden floor. Where every one of them is was worked out beforehand (sims/breeze.py -> data/breeze.npz).
"""
import os

import numpy as np

import lib as L
import tree as T

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "data", "breeze.npz")
ON = 150.7
# Seven of them lie in the picture when all of this begins. They must not just be there: as the door opens a crack, the first
# draught brings them in over the floor from beyond the left edge, in low hops, and leaves them where the wind finds them.
# number: (how far they come from, in metres: x, y; when they are there; how long it took them)
FIRST = {
    137: ((-1.74, 0.34), 151.60, 0.80),
    131: ((-2.81, 0.22), 151.89, 1.05),
    148: ((-1.54, -0.42), 151.77, 0.75),
    129: ((-2.49, -0.30), 151.99, 1.05),
    140: ((-3.81, 0.46), 152.20, 1.30),
    138: ((-3.42, -0.18), 152.31, 1.25),
    144: ((-3.86, -0.50), 152.30, 1.30),
}


class Breeze:
    def __init__(self):
        z = np.load(FILE)
        self.P, self.Q, self.t0, self.fps = z["P"].astype(float), z["Q"].astype(float), float(z["t0"]), float(z["fps"])
        n = self.P.shape[1]
        self.c = L.collection("breeze")
        m = T.petal_mat("petal.wind", (0.80, 0.85, 1.75))
        self.cp = [L.Copies(f"breeze{k}", T.bloom(20 + k, m), len(range(k, n, 3)), self.c) for k in range(3)]
        for k, cp in enumerate(self.cp):
            cp.set(size=np.repeat(z["size"][k::3, None].astype(float), 3, 1) * L.K("breeze.size", 1.45), tone=z["tone"][k::3].astype(float), id=np.random.default_rng(k).random(len(z["size"][k::3])))

    def pose(self, t):
        x = np.clip((t - self.t0) * self.fps, 0, len(self.P) - 1.001)
        i, u = int(x), x - int(x)
        P = self.P[i] + (self.P[i + 1] - self.P[i]) * u
        Q = self.Q[i].copy() if u < 1e-6 else L.slerp(self.Q[i], self.Q[i + 1], np.full(len(P), u))
        self.come(t, P, Q)
        for k, cp in enumerate(self.cp):
            cp.set(pos=P[k::3], rot=Q[k::3])

    @staticmethod
    def come(t, P, Q):
        """The first seven on their way in: what is still to go grows less as it does for anything that the floor slows down."""
        for j, ((dx, dy), there, took) in FIRST.items():
            s = (there - t) / took
            if s <= 0:
                continue
            if s >= 1:                       # (not on its way yet, and where it will come from may still be in the picture)
                P[j, 2] = -9.0
                continue
            left, far = s ** 1.8, float(np.hypot(dx, dy))
            P[j, 0] += dx * left
            P[j, 1] += dy * left
            hop = 0.5 - 0.5 * np.cos(2 * np.pi * far * left / (0.24 + 0.20 * s))             # (lower and shorter as it slows)
            P[j, 2] += (0.010 + 0.060 * s) * hop * min(1.0, 5 * s)
            n = np.array([-dy, dx, 0.35 * far]) / far                                          # (it turns over the way it goes, and a little round itself)
            Q[j] = L.quat_mul(L.quat_axis(-n[None], np.array([far * left / 0.085])), Q[j][None])[0]

    def show(self, on):
        self.c.hide_render = self.c.hide_viewport = not on
