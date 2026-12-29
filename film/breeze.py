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
ON = 151.0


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
        Q = self.Q[i] if u < 1e-6 else L.slerp(self.Q[i], self.Q[i + 1], np.full(len(P), u))
        for k, cp in enumerate(self.cp):
            cp.set(pos=P[k::3], rot=Q[k::3])

    def show(self, on):
        self.c.hide_render = self.c.hide_viewport = not on
