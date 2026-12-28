"""
THE QUEUE at the slow page: a hundred jobs standing in front of a phone the
height of a house. After three seconds they start to turn away; fifty-three
walk to the edge and go over. No Blender in here: the simulation and the film
read the same numbers.
"""
import numpy as np

import timeline as TM

LANES, ROWS = 8, 13
LP, RP = 0.80, 0.80
X0 = -21.95
EDGE = 3.42  # from the middle to the platform's edge
Z = TM.RIDE + 0.0
W0, W1 = 19.2, 23.4  # the first gives up, the last
UPSET = 53
SAM_ROW, SAM_LANE = 5, 3  # in the middle of them; everyone in front of Sam gives up


def qz(a):
    a = np.asarray(a, float)
    z = np.zeros_like(a)
    return np.stack([np.cos(a / 2), z, z, np.sin(a / 2)], -1)


class Crowd:
    def __init__(self):
        rng = np.random.default_rng(53)
        seats = [(i, j) for i in range(ROWS) for j in range(LANES)]
        for s in ((12, 0), (12, 7), (12, 1), (12, 6)):
            seats.remove(s)
        self.seat = np.array(seats)
        self.n = len(seats)  # 100, Sam's among them
        self.x = X0 - RP * self.seat[:, 0] + rng.uniform(-0.035, 0.035, self.n)
        self.y = TM.LINE_Y + (self.seat[:, 1] - (LANES - 1) / 2) * LP + rng.uniform(-0.03, 0.03, self.n)
        self.yaw = np.pi / 2 + rng.normal(0, 0.035, self.n)
        self.sam = seats.index((SAM_ROW, SAM_LANE))
        self.x[self.sam], self.y[self.sam], self.yaw[self.sam] = X0 - RP * SAM_ROW, TM.LINE_Y + (SAM_LANE - (LANES - 1) / 2) * LP, np.pi / 2
        self.id = rng.integers(0, 32, self.n)
        self.tone = rng.random(self.n)
        self.phase = rng.uniform(0, 6.283, self.n)
        self.rate = rng.uniform(1.3, 2.4, self.n)
        # Who leaves, and by which side: always the outer ones first, so each has a way out.
        a, b = np.zeros(ROWS, int), np.zeros(ROWS, int)
        a[:SAM_ROW] = SAM_LANE + 1
        left = UPSET - a.sum()
        while left:
            i = int(rng.integers(0, ROWS))
            side = a if rng.random() < 0.4 else b
            lim = 0 if (i < SAM_ROW and side is a) else (3 if i <= 11 else 1)
            if side[i] - (a[i] if i < SAM_ROW and side is a else 0) < lim:
                side[i] += 1
                left -= 1
        self.when = np.full(self.n, np.inf)
        self.side = np.zeros(self.n)
        order = []
        for i in range(ROWS):
            for k in range(a[i]):
                order.append((k + rng.uniform(0, 2.2), (i, k + (1 if i == 12 else 0) * 2), -1))
            for k in range(b[i]):
                order.append((k + rng.uniform(0, 2.2), (i, LANES - 1 - k - (1 if i == 12 else 0) * 2), 1))
        order.sort(key=lambda q: q[0])
        # One, then another, then all at once, then the last few.
        u = (np.arange(UPSET) + 0.5) / UPSET
        T = W0 + (W1 - W0) * (0.62 * u ** 0.55 + 0.38 * u ** 2.2)
        last = {}
        for (key, st, sd), t in zip(order, T):
            if st not in seats or seats.index(st) == self.sam:
                continue
            k = seats.index(st)
            # (Never before the one beside it, who is in the way.)
            t = max(t, last.get((st[0], sd), 0) + 0.42)
            last[(st[0], sd)] = t
            self.when[k], self.side[k] = t, sd
        self.go = np.where(np.isfinite(self.when))[0]
        # From the turn to the edge: how long, and how fast it is going there.
        self.turn = 0.42
        self.acc = 3.4
        self.vmax = 1.9
        d = EDGE - np.abs(self.y - TM.LINE_Y)
        ta = self.vmax / self.acc
        da = 0.5 * self.acc * ta * ta
        self.travel = np.where(d < da, np.sqrt(2 * np.maximum(d, 0.01) / self.acc), ta + (d - da) / self.vmax)
        self.vedge = np.where(d < da, self.acc * self.travel, self.vmax)
        self.off = self.when + self.turn * 0.75 + self.travel
        self_row = self.seat[:, 0]
        self.arrive = np.where(self_row < SAM_ROW, 0.0, 17.4 + 0.20 * (self_row - SAM_ROW) + 0.05 * self.seat[:, 1] + rng.uniform(0, 0.2, self.n))

    def stand(self, t):
        """Where each stands at t, up to the edge: pos, yaw."""
        x, y, yaw = self.x.copy(), self.y.copy(), self.yaw.copy()
        # Impatience: a slow shift from foot to foot, growing as they wait.
        k = np.clip((t - 18.5) / 2.0, 0, 1) * np.clip((27.0 - t) / 0.8, 0, 1)
        yaw += 0.055 * k * np.sin(self.rate * t + self.phase) * (np.arange(self.n) != self.sam)
        x += 0.018 * k * np.sin(self.rate * 0.7 * t + self.phase * 1.7)
        u = np.clip((t - self.when) / self.turn, 0, 1)
        u = np.where(np.isfinite(self.when), u, 0)
        u = u * u * (3 - 2 * u)
        yaw = yaw + np.where(self.side > 0, np.pi / 2, -np.pi / 2) * u  # face out over the edge
        s = np.clip(np.where(np.isfinite(self.when), t - self.when - self.turn * 0.75, 0), 0, None)
        ta = self.vmax / self.acc
        dist = np.where(s < ta, 0.5 * self.acc * s * s, 0.5 * self.acc * ta * ta + self.vmax * (s - ta))
        y = y + self.side * dist
        return np.stack([x, y, np.full(self.n, Z)], 1), yaw


if __name__ == "__main__":
    import sys

    C = Crowd()
    g = C.go
    P = np.zeros((len(g), 3))
    R = np.zeros((len(g), 4))
    V = np.zeros((len(g), 3))
    W = np.zeros((len(g), 3))
    rng = np.random.default_rng(6)
    for i, k in enumerate(g):
        p, yaw = C.stand(C.off[k])
        P[i], R[i] = p[k], qz(yaw[k])
        V[i] = (rng.normal(0, 0.12), C.side[k] * C.vedge[k], 0)
        W[i] = (-C.side[k] * rng.uniform(0.9, 2.0), rng.normal(0, 0.5), rng.normal(0, 0.5))  # tips over the way it is going
    y = TM.LINE_Y
    boxes = np.array([[-26.5, y, 2.2 - 0.16, 11.9, EDGE * 2 - 0.12, 0.30], [-16.75, -0.8, 0.45, 82.5, 6.8, 0.9]])
    np.savez(sys.argv[1], pos=P, rot=R, vel=V, spin=W, when=C.off[g], t0=20.0, t1=30.0, boxes=boxes)
    print(len(g), "leave; first", C.when[g].min().round(2), "last over the edge", C.off[g].max().round(2), "per side", (C.side < 0).sum(), (C.side > 0).sum())
