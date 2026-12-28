"""
THE QUEUE at the slow page: a hundred jobs standing in front of a phone the
height of a house. When its count comes to three they start to turn away;
fifty-three go to the edge and over. No Blender in here: the simulation and
the film read the same numbers (and flow.py has them come and go).
"""
import numpy as np

import timeline as TM

LANES, ROWS = 8, 13
LP, RP = 0.80, 0.80
X0 = -21.95
EDGE = 3.42  # from the middle to the platform's edge
Z = TM.BELT + 0.25  # a tile's middle: it stands on its own edge there
W0, W1 = 19.25, 22.5  # the first gives up, the last
UPSET = 53
SAM_ROW, SAM_LANE = 5, 3  # everyone in front of Sam gives up
SAM_A = -9  # Sam's place on the single belt


def qz(a):
    a = np.asarray(a, float)
    z = np.zeros_like(a)
    return np.stack([np.cos(a / 2), z, z, np.sin(a / 2)], -1)


def ss(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


class Crowd:
    def __init__(self):
        rng = np.random.default_rng(53)
        # (The middle of the last row stays open: whoever comes when all hundred stand has somewhere to go.)
        late = [(12, 2), (12, 5), (12, 3), (12, 4)]
        seats = [(i, j) for i in range(ROWS) for j in range(LANES) if (i, j) not in late]
        self.hundred = len(seats)  # Sam's among them
        assert self.hundred == 100
        seats += late
        self.seat = np.array(seats)
        n = self.n = len(seats)
        row, lane = self.seat[:, 0], self.seat[:, 1]
        self.x = X0 - RP * row + rng.uniform(-0.035, 0.035, n)
        self.y = TM.LINE_Y + (lane - (LANES - 1) / 2) * LP + rng.uniform(-0.03, 0.03, n)
        self.yaw = np.pi / 2 + np.clip(rng.normal(0, 0.035, n), -0.08, 0.08)
        self.sam = s = seats.index((SAM_ROW, SAM_LANE))
        self.x[s], self.y[s], self.yaw[s] = X0 - RP * SAM_ROW, TM.LINE_Y + (SAM_LANE - (LANES - 1) / 2) * LP, np.pi / 2
        self.phase = rng.uniform(0, 6.283, n)
        self.rate = rng.uniform(1.3, 2.4, n)
        # Prints: no name twice within reach of the eye.
        self.id = np.zeros(n, int)
        for k in range(n):
            near = [self.id[m] for m in range(k) if abs(row[m] - row[k]) <= 2 and abs(lane[m] - lane[k]) <= 2]
            self.id[k] = rng.choice([i for i in range(32) if i not in near])
        self.tone = 0.55 + 0.45 * rng.random(n)

        # ------------------------------------------------------------------
        # Who comes off the single belt while we are here, by the number on it (Sam's is SAM_A).
        self.number = np.full(n, 0)
        self.arrives = np.zeros(n, bool)

        def give(st, k):
            i = seats.index(st)
            self.number[i], self.arrives[i] = k, True

        give((SAM_ROW, SAM_LANE), SAM_A)
        for i, r in enumerate(range(6, 12)):  # behind Sam, in Sam's own lane
            give((r, SAM_LANE), SAM_A + 1 + i)
        before = [(9, 0), (9, 7)] + [(r, j) for r in (10, 11) for j in (0, 7, 1, 6, 5, 2, 4)] + [(12, 0), (12, 7), (12, 1), (12, 6)]
        for i, st in enumerate(before):
            give(st, SAM_A - len(before) + i)
        for i, st in enumerate(late):
            give(st, SAM_A + 7 + i)

        # ------------------------------------------------------------------
        # Who gives up, and by which side: all forty in front of Sam, and thirteen from behind.
        left = np.zeros(ROWS, int)
        right = np.zeros(ROWS, int)
        left[:SAM_ROW], right[:SAM_ROW] = 4, 4  # lanes 0..3 to the left, 4..7 to the right
        for r, a, b in ((5, 1, 2), (6, 2, 1), (7, 1, 1), (8, 0, 2), (9, 1, 0), (10, 0, 1), (11, 1, 0)):
            left[r], right[r] = a, b
        assert left.sum() + right.sum() == UPSET
        self.when = np.full(n, np.inf)
        self.side = np.zeros(n)
        order = []
        for r in range(ROWS):
            for m, sd in ((left[r], -1), (right[r], 1)):
                a = 0.42 * r + rng.uniform(0, 1.6)
                for k in range(m):
                    order.append((a, (r, k if sd < 0 else LANES - 1 - k), sd))
                    a += rng.uniform(0.4, 1.7)
        order.sort(key=lambda q: q[0])
        # One, then another, then all at once, then the last few.
        u = (np.arange(UPSET) + 0.5) / UPSET
        T = W0 + (W1 - W0) * (0.62 * u ** 0.55 + 0.38 * u ** 2.2)
        last = {}
        for (key, st, sd), t in zip(order, T):
            k = seats.index(st)
            assert k != self.sam
            # (Never before the one beside it, who is in the way.)
            t = max(t, last.get((st[0], sd), 0) + 0.46)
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

    def stand(self, t):
        """Where each stands at t, up to the edge: pos, yaw."""
        x, y, yaw = self.x.copy(), self.y.copy(), self.yaw.copy()
        # Impatience: a slow shift from foot to foot, growing as they wait.
        k = float(ss((t - 17.6) / 2.4)) * float(ss((26.6 - t) / 1.0))
        yaw += 0.055 * k * np.sin(self.rate * t + self.phase) * (np.arange(self.n) != self.sam)
        x += 0.018 * k * np.sin(self.rate * 0.7 * t + self.phase * 1.7)
        fin = np.isfinite(self.when)
        w = np.where(fin, t - np.where(fin, self.when, 0), -1.0)
        yaw = yaw + np.where(self.side > 0, np.pi / 2, -np.pi / 2) * ss(w / self.turn) * fin  # face out over the edge
        s = np.clip(w - self.turn * 0.75, 0, None) * fin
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
        V[i] = (rng.normal(0, 0.12), C.side[k] * max(C.vedge[k], 1.15), 0)
        W[i] = (-C.side[k] * rng.uniform(0.9, 2.0), rng.normal(0, 0.5), rng.normal(0, 0.5))  # tips over the way it is going
    y = TM.LINE_Y
    boxes = np.array([[-26.5, y, 2.2 - 0.16, 11.9, EDGE * 2 - 0.12, 0.30], [-16.75, -0.8, 0.45, 82.5, 6.8, 0.9]])
    np.savez(sys.argv[1], pos=P, rot=R, vel=V, spin=W, when=C.off[g], t0=20.0, t1=30.0, boxes=boxes)
    print(len(g), "leave; first", C.when[g].min().round(2), "last over the edge", C.off[g].max().round(2), "per side", (C.side < 0).sum(), (C.side > 0).sum(), "slowest at the edge", C.vedge[g].min().round(2))
