"""
WHERE EVERY TILE OF THE OLD LINE IS, at any moment: from the single belt to
the queue, through the gate, up the climb, into the tray, out at the bottom
of it and along to the broken end.

No tile comes or goes while it can be seen. Each has one number and is handed
on from place to place; every belt is a loop, and its shoes go round the
drums and back underneath. (No Blender in here beyond lib: tools/flowcheck.py
runs it on its own.)
"""
import json
import os
from functools import lru_cache

import numpy as np

import crowd as CR
import lib as L
import oldpaths as OP
import tile as TL
import timeline as TM

G = 9.81
Y = TM.LINE_Y
PITCH = TM.PITCH
RT = 0.131                     # the belt's outer face where it goes round a drum
STAND = TL.H / 2 + 0.025       # a tile's middle over the belt, standing in its shoe
DZ = 0.0565                    # tiles lying on each other
TRAY = 2.235                   # the tray's floor
TX = TM.INBOX_X


def sm(t, a, b):
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return u * u * u * (u * (u * 6 - 15) + 10)


def ss(t, a, b):
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def qx(a):
    a = np.asarray(a, float)
    z = np.zeros_like(a)
    return np.stack([np.cos(a / 2), np.sin(a / 2), z, z], -1)


def qy(a):
    a = np.asarray(a, float)
    z = np.zeros_like(a)
    return np.stack([np.cos(a / 2), z, np.sin(a / 2), z], -1)


qz = CR.qz
FLAT = np.array([np.cos(-np.pi / 4), np.sin(-np.pi / 4), 0.0, 0.0])    # lying, its print up


# --------------------------------------------------------------------------
# how far each belt has run
# --------------------------------------------------------------------------
# The first belt runs with the wheel.
A0, A1 = -58.0, -32.24         # the first belt's drums
SAM_A = -9                     # Sam's place on it


def first(t):
    return TM.phase(t)


# The climb: idling with the wheel while the page is stuck; quick once the way is open; at night it
# races, and winds down with the dawn. Sam's shoe is at s = 0.6 at THROUGH.
THROUGH = 28.55
V = OP.climb_speed
STAY = (39.42, 44.0)           # it stands still between these
RACE = (32.75, 34.55, 36.35)   # speeding up from, at full pace by, slowing from


def _slope(t, v):
    t = np.asarray(t, float)
    a = 1.0 + (V - 1.0) * ss(t, 25.9, 28.2)
    a = np.where(t < 0, ss(t, TM.START, TM.START + TM.GIVE), a)
    a = a + (v - V) * ss(t, RACE[0], RACE[1])
    u = np.clip((t - RACE[2]) / (STAY[0] - RACE[2]), 0, 1)
    return a * np.where(t < STAY[0], (1 - u) * (1 - u * u) ** 0.5, 0)


GRID = np.arange(-4.0, 44.0 + 1e-9, 1 / 480)


@lru_cache(None)
def _climb():
    """The night's pace is whatever brings the last of the 128 over the top just before it stops."""
    def run(v):
        a = _slope(GRID, v)
        c = np.concatenate([[0], np.cumsum((a[1:] + a[:-1]) / 2 / 480)])
        return c - np.interp(THROUGH, GRID, c) + 0.6

    want = OP.CLIMB.len + PITCH * LAST_SLOT - AHEAD + 0.62     # (the next one stops with its edge at the drum)
    lo, hi = 2.0, 16.0
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if run(m)[-1] < want else (lo, m)
    return run((lo + hi) / 2), (lo + hi) / 2


def climb(t):
    """How far the climbing belt has run: slot m (Sam's is 0, the next behind it 1) is at climb(t) - m * PITCH."""
    t = np.asarray(t, float)
    c = np.interp(t, GRID, _climb()[0])
    return c + np.where(t > 44.0, 3.0 * (TM.phase(t) - TM.phase(44.0)), 0)


# The second belt and the ramp: with the wheel by day; it stands still overnight, and starts again with Sam's.
B0 = -8.16                     # its first drum, at the tray's lip
SAM_B = 39
ORIGIN = -8.45                 # slot k is at ORIGIN + second(t) - k * PITCH
MORNING = 42.35                # Sam's is pushed out
_R = MORNING - 0.375


def second(t):
    t = np.asarray(t, float)
    a = t - 41.6
    b = 33.0 - t
    day = np.where(t < 32.0, _R - 0.5 - (32.0 - TM.run(t)), _R - 0.5 * np.clip(b, 0, 1) ** 2)
    return np.where(t >= MORNING, TM.phase(t), np.where(t > 41.6, _R + 0.5 * a * a / 0.75, day))


BARE = (37, 46)                # an old belt: there are no shoes in this stretch of it but Sam's, so Sam's rides alone


def filled(k):
    """Does slot k carry a job (Sam's aside)?"""
    m = np.mod(np.asarray(k), LOOPS["b"].n)
    return (m < BARE[0]) | (m > BARE[1])


def shod(k):
    """Has the belt a shoe there?"""
    m = np.mod(np.asarray(k), LOOPS["b"].n)
    return (m < BARE[0]) | (m > BARE[1]) | (m == SAM_B)


@lru_cache(None)
def _second_inverse():
    t = np.concatenate([[-60.0], np.arange(TM.START, 90, 1 / 240)])
    s = second(t)
    s[0] -= 100.0
    return s, t


def second_at(m):
    """When the second belt has run m metres."""
    s, t = _second_inverse()
    return np.interp(m, s, t)


# --------------------------------------------------------------------------
# a belt's loop
# --------------------------------------------------------------------------
class Loop:
    """A belt round two drums: a place on it, by how far along the loop it is."""

    def __init__(self, path):
        self.p = path
        self.arc = np.pi * RT
        self.n = int(round((2 * path.len + 2 * self.arc) / PITCH))
        self.len = self.n * PITCH
        self.back = (self.len - path.len - 2 * self.arc) / path.len     # (the return is a hair stretched, so the shoes come out even)

    def at(self, u):
        """u metres along (0 at the first drum's top): the belt's face there (x, z) and its turn about y."""
        p = self.p
        u = np.mod(np.asarray(u, float), self.len)
        a, b, c = p.len, p.len + self.arc, p.len + self.arc + p.len * self.back
        s = np.where(u <= a, u, np.where(u < b, p.len, np.where(u <= c, p.len - (u - b) / self.back, 0.0)))
        s = np.clip(s, 0, p.len)
        turn = np.where(u <= a, 0.0, np.where(u < b, (u - a) / RT, np.where(u <= c, np.pi, np.pi + (u - c) / RT)))
        q, d = p.at(s), p.dir(s)
        up = np.stack([-d[..., 1], d[..., 0]], -1)
        k = q - up * RT
        h = np.arctan2(d[..., 1], d[..., 0]) - turn                    # the way it runs there
        out = np.stack([-np.sin(h), np.cos(h)], -1)
        return k + out * RT, -h

    def shoes(self, run):
        """Every shoe on it: (n,3), (n,4)."""
        x, a = self.at(run - PITCH * np.arange(self.n))
        return np.stack([x[:, 0], np.full(self.n, Y), x[:, 1]], 1), qy(a)


PATH_A = L.Path([(A0, TM.BELT), ((A0 + A1) / 2, TM.BELT), (A1, TM.BELT)], 400)
JOIN_B = 18.8                  # where the ramp's own path starts
SHORT = 0.32                   # the belt turns back this far before the end; the last of it is a fixed plate


class Part:
    """A stretch of a path (or two, end to end), as a path of its own: its points, and the way it runs at each (worked out from the
    points it went in steps: see lib.Path)."""

    def __init__(self, P, D, n):
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        self.len, self.closed = float(d[-1]), False
        self.s = np.linspace(0, self.len, n)
        self.p = np.stack([np.interp(self.s, d, P[:, k]) for k in (0, 1)], 1)
        t = np.stack([np.interp(self.s, d, D[:, k]) for k in (0, 1)], 1)
        self.t = t / np.linalg.norm(t, axis=1, keepdims=True)

    at, dir = L.Path.at, L.Path.dir


_r = np.linspace(0, OP.RAMP.len - SHORT, 700)
PATH_B = Part(np.concatenate([np.stack([np.linspace(B0, JOIN_B, 400)[:-1], np.full(399, TM.BELT)], 1), OP.RAMP.at(_r)]),
              np.concatenate([np.tile([1.0, 0.0], (399, 1)), OP.RAMP.dir(_r)]), 3000)
LOOPS = dict(a=Loop(PATH_A), climb=Loop(OP.CLIMB), b=Loop(PATH_B))


def on(path, s, lift=STAND):
    """Standing on a path at s: pos (n,3), rot (n,4)."""
    s = np.atleast_1d(np.asarray(s, float))
    q, d = path.at(s), path.dir(s)
    up = np.stack([-d[:, 1], d[:, 0]], 1)
    return np.stack([q[:, 0] + up[:, 0] * lift, np.full(len(s), Y), q[:, 1] + up[:, 1] * lift], 1), qy(-np.arctan2(d[:, 1], d[:, 0]))


# --------------------------------------------------------------------------
# prints: never the same name twice among neighbours
# --------------------------------------------------------------------------
EARLY, LATE = range(0, 19), range(19, 32)      # prints.JOBS: sent before Sam's; and after, through the night
ROUND = 32                                     # prints.EVENING starts here, with the first belt's number -28


@lru_cache(None)
def prints(seed, pool=EARLY, n=400, apart=7):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        left = [i for i in pool if i not in out[-apart:]]
        out.append(int(rng.choice(left)))
    return np.array(out), 0.55 + 0.45 * rng.random(n)


def face_first(n):
    """The print and the tone of the first belt's tile n: as they come, minute by minute. (It keeps them in the queue.)"""
    n = np.asarray(n)
    a, b = prints(41, apart=18), prints(43, LATE, apart=12)
    i = np.where(n < -28, a[0][np.mod(n, 400)], np.where(n > 3, b[0][np.mod(n, 400)], ROUND + 28 + np.clip(n, -28, 3)))
    return i, a[1][np.mod(n, 400)]


def face_second(k):
    """And of slot k's on the second (and in the tray before it, and on the climb): the day's, then the night's."""
    a, b = prints(47, apart=18), prints(49, (*LATE, *range(ROUND, ROUND + 32)), apart=22)       # (as many apart as ever stand in one picture)
    m = np.mod(np.asarray(k) + 100, 400)
    return np.where(np.asarray(k) < 41, a[0][m], b[0][m]), a[1][m]


def lies(k):
    """How slot k's lies in the tray before it leaves: (n,3) at the bottom of it, yaw."""
    k = np.mod(np.atleast_1d(k), 400)
    rng = np.random.default_rng(53)
    a = np.convolve(np.cumsum(rng.normal(0, 1, 440)), np.ones(9) / 9, "same")
    b = np.convolve(np.cumsum(rng.normal(0, 1, 440)), np.ones(9) / 9, "same")
    a, b = a - np.convolve(a, np.ones(61) / 61, "same"), b - np.convolve(b, np.ones(61) / 61, "same")
    x = 0.040 * np.clip(a / 4.0, -1, 1) + np.clip(rng.normal(0, 0.009, 440), -0.02, 0.02)
    y = 0.034 * np.clip(b / 4.0, -1, 1) + np.clip(rng.normal(0, 0.008, 440), -0.018, 0.018)
    w = np.clip(rng.normal(0, 0.030, 440), -0.08, 0.08)
    return np.stack([TX + x[k], Y + y[k], np.full(len(k), TRAY + TL.D / 2)], 1), w[k]


# --------------------------------------------------------------------------
# the first belt
# --------------------------------------------------------------------------
@lru_cache(None)
def _first_inverse():
    t = np.arange(TM.START, 44, 1 / 240)
    return first(t), t


def leaves_a(n):
    """When tile n comes to the end of the first belt (long ago, if it had when the works started)."""
    m = (A1 - A0) + PITCH * np.asarray(n, float)
    s, t = _first_inverse()
    return np.where(m < s[0], -1e9, np.interp(m, s, t))


def on_first(t):
    """The jobs on it: numbers, pos, rot."""
    r = float(first(t))
    n = np.arange(int(np.floor((r - (A1 - A0)) / PITCH + 1e-9)) + 1, int(np.floor(r / PITCH)) + 1)
    x = A0 + r - PITCH * n
    P = np.stack([x, np.full(len(n), Y), np.full(len(n), TM.BELT + STAND)], 1)
    return n, P, np.tile([1.0, 0, 0, 0], (len(n), 1))


# --------------------------------------------------------------------------
# the platform
# --------------------------------------------------------------------------
Q = CR.Crowd()
Q.id[Q.arrives], Q.tone[Q.arrives] = (v[Q.arrives] for v in face_first(np.where(Q.arrives, Q.number, 0)))


NAMED = (18.0, 27.5)           # (before and after nobody whose name is another then can be read: tools/names.py, `kept`)
SEATS = os.path.join(L.HERE, "data", "seats.json")


def _seat_names():
    """
    Who the others are. By chance first, only not the same side by side (`Q.old`): so they stand where nobody can read them.
    While they stand and fall right before the lens (NAMED), which name each reads is worked out from what it can read
    (tools/names.py), so that no name is in the picture twice; those names are the queue's own sheet's (prints.QUEUE).
    """
    rng = np.random.default_rng(11)
    use = np.zeros(32)
    for i in range(Q.n):
        if Q.arrives[i]:
            continue
        d = np.abs(Q.seat - Q.seat[i])
        near = set(Q.id[np.flatnonzero((d[:, 0] <= 2) & (d[:, 1] <= 3) & ((np.arange(Q.n) < i) | Q.arrives))].astype(int))
        left = [k for k in EARLY if k not in near] or list(EARLY)
        m = min(use[k] for k in left)
        k = int(rng.choice([k for k in left if use[k] <= m + 1]))
        Q.id[i] = k
        use[k] += 1
    Q.old = Q.id.copy()
    Q.id[:] = json.load(open(SEATS))["id"]


_seat_names()
FOOT = CR.Z                    # a tile's middle on the platform: it stands on its own edge there
GO = 26.0                      # Sam moves off: the way is open
SEAT = np.array([Q.x[Q.sam], Q.y[Q.sam]])
FIRST_IN = 2                   # the first of the others takes the second place behind Sam's
XF = -23.2                     # from here they all keep one pace, so they fall in line without touching
STEP = PITCH / V
_up = on(OP.CLIMB, 0.6)        # where the climbing belt has a tile as it takes it: not quite the level belt's height, and a hair tipped
XB, ZB, QB = _up[0][0, 0], _up[0][0, 2], _up[1][0]


def travel(k=None):
    """How long an arrival takes from the belt's end to its place."""
    return 1.15 + (Q.x - A1) / 4.0


ARR = np.where(Q.arrives, leaves_a(np.where(Q.arrives, Q.number, 0)), -1e9)
SIT = ARR + travel()


def arriving(t, k):
    """Places k (indices) on their way from the belt's end: pos, yaw, by one curve each."""
    T = travel()[k]
    u = np.clip((t - ARR[k]) / T, 0, 1)
    d = Q.x[k] - A1
    x = A1 + d * (u * u * (3 - 2 * u)) + 1.0 * T * (u - 2 * u * u + u ** 3)
    dy = Q.y[k] - Y
    far = np.abs(dy) > 0.6
    # Across first, while it is still edge-on, then round to face the page.
    e = np.where(far, 0.80, 0.42)
    y = Y + dy * sm(u, 0.0, e)
    yaw = Q.yaw[k] * np.where(far, sm(u, 0.35, 1.0), sm(u, 0.36, 0.95))
    z = TM.BELT + STAND + (FOOT - TM.BELT - STAND) * ss(t, ARR[k] + 0.10, ARR[k] + 0.34)
    return np.stack([x, y, z], 1), yaw


ORDER = np.array(sorted((i for i in range(Q.n) if not np.isfinite(Q.when[i]) and i != Q.sam and Q.seat[i, 0] < 13), key=lambda i: (Q.seat[i, 0], abs(Q.seat[i, 1] - 3.2))))
PLACE = np.full(Q.n, -1)
PLACE[ORDER] = FIRST_IN + np.arange(len(ORDER))        # each one's slot on the climb


def onto(x, yaw):
    """Turned by yaw, and by the little the climbing belt tips it as it comes on."""
    k = ss(x, -19.45, -19.0)
    a = np.asarray(yaw, float)
    return L.quat_mul(L.slerp(np.tile([1.0, 0, 0, 0], (len(k), 1)), np.tile(QB, (len(k), 1)), k), qz(a))


def _run_in(t, k):
    """The others on their way in: from standing to one common pace, into line, round to face us, up on the belt. Place, turn, which go, which are up."""
    slot = PLACE[k]
    thr = THROUGH + slot * STEP
    Ta = 1.25
    d = XF - Q.x[k]
    tau = (XB - XF) / V
    start = thr - tau - (d + V * Ta / 2) / V
    w = np.clip(t - start, 0, None)
    u = np.clip(w / Ta, 0, 1)
    x = Q.x[k] + V * Ta * (u ** 3 - u ** 4 / 2) + V * np.clip(w - Ta, 0, None)
    y = Q.y[k] + (Y - Q.y[k]) * sm(x, XF, -20.85)
    yaw = Q.yaw[k] + (np.pi / 2 - Q.yaw[k]) * ss(w, 0, 0.8)
    yaw = yaw * (1 - sm(x, -20.15, XB - 0.05))
    z = FOOT + (ZB - FOOT) * ss(x, -19.45, -19.0)
    return np.stack([x, y, z], 1), onto(x, yaw), w > 0, t >= thr


def queue(t):
    """
    All the jobs of the queue, from the belt's end until the tray: pos, rot, seen (by Q's own index; Sam's is left out).
    The ones that go over the edge are the simulation's from `Q.off` on (see phone.py).
    """
    n = Q.n
    P, yaw = Q.stand(t)
    P[:, 2] = FOOT
    R = qz(yaw)
    see = np.ones(n, bool)
    k = np.flatnonzero(Q.arrives & (t < SIT))
    if len(k):
        p, a = arriving(t, k)
        P[k], R[k] = p, qz(a)
        see[k] = t >= ARR[k]
    k = np.flatnonzero(PLACE >= 0)
    if t > 25:
        p, a, going, up = _run_in(t, k)
        P[k[going]], R[k[going]] = p[going], a[going]
        s = climb(t) - PITCH * PLACE[k]
        if up.any():
            p, q = on(OP.CLIMB, s[up])
            P[k[up]], R[k[up]] = p, q
        # Over the top they belong to the tray. The later ones follow in the dark, with nobody to see them.
        see[k] &= ~((s >= OP.CLIMB.len) | ((PLACE[k] > FIRST_IN + SINGLES - 1) & (t > 33.3)))
    see[Q.sam] = False
    return P, R, see


# --------------------------------------------------------------------------
# the night: the first few come singly, the rest in bundles, each pushed up by its shoe
# --------------------------------------------------------------------------
N = 128                        # with Sam's
SLIDERS = 11                   # go over in the morning
SINGLES = 6
BUNDLES = [3, 4, 5, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 2, 1]
assert SINGLES + sum(BUNDLES) == N - 1, SINGLES + sum(BUNDLES)
WAITING = [0, 2, 1, 1, 2, 1, 2, 1, 1, 1, 2, 1, 1]     # still on the belt when it stops (the first shoe goes over the top just before: empty)
AHEAD = 0.53                   # a bundle's middle is this far ahead of the shoe that pushes it
LAST_SLOT = FIRST_IN + SINGLES + len(BUNDLES)         # the first that is not wanted any more
LAYER = 0.0035                 # and it comes loose a little as it falls


class Night:
    """The 127 that come down on Sam's: the slot each rides in, when it goes over, when it lies."""

    def __init__(self, x, y, yaw):
        """x, y, yaw: how each lies in the pile (0 is Sam's)."""
        self.x, self.y, self.yaw = x, y, yaw
        slot, layer = [-1], [0]
        for i in range(SINGLES):
            slot.append(FIRST_IN + i), layer.append(0)
        for b, m in enumerate(BUNDLES):
            for j in range(m):
                slot.append(FIRST_IN + SINGLES + b), layer.append(j)
        self.slot, self.layer = np.array(slot), np.array(layer)
        self.flat = self.slot >= FIRST_IN + SINGLES
        rng = np.random.default_rng(17)
        n = len(self.slot)
        # In its bundle: never quite square.
        self.bx, self.by = rng.normal(0, 0.011, n), rng.normal(0, 0.012, n)
        self.byaw = np.clip(rng.normal(0, 0.030, n), -0.07, 0.07)
        self.wob = np.clip(rng.normal(0, 1, (n, 2)), -1.7, 1.7)
        lead = np.where(self.flat, AHEAD, 0.0)
        c = _climb()[0]
        self.lead = lead
        want = OP.CLIMB.len + PITCH * self.slot - lead
        m = GRID > 28.6
        self.off = np.interp(want, c[m], GRID[m])                      # when its middle comes to the drum
        self.v = np.interp(self.off, GRID, np.gradient(c, 1 / 480))
        self.z0 = OP.CLIMB.p[-1, 1] + np.where(self.flat, TL.D / 2 + 0.004 + self.layer * DZ, STAND)
        self.zl = TRAY + TL.D / 2 + np.arange(n) * DZ
        self.hang = 0.05 / np.maximum(self.v, 0.4)                     # it is let go when its weight is past the drum
        self.go = self.off + self.hang + LAYER * self.layer
        self.T = np.sqrt(2 * np.maximum(self.z0 - self.zl, 1e-4) / G)
        self.land = self.go + self.T
        self.land[0] = 0
        self.id, self.tone = (v.copy() for v in prints(29, LATE))
        self.id, self.tone = self.id[:n], self.tone[:n]
        self.id[1:SINGLES + 1], self.tone[1:SINGLES + 1] = Q.id[ORDER[:SINGLES]], Q.tone[ORDER[:SINGLES]]

    def at(self, t):
        """pos, rot, seen, lying: from the climb to where it comes to rest (the pile's own sway is added there)."""
        n = len(self.slot)
        P, R, see = np.zeros((n, 3)), np.tile(FLAT, (n, 1)), np.zeros(n, bool)
        s = climb(t) - PITCH * self.slot + self.lead
        # Riding up.
        up = (t < self.off) & (s > 0.4) & (self.slot > 0) & (t > 33.3)
        up &= self.flat                                                # (the six that come singly are the queue's until the top)
        if up.any():
            p, q = on(OP.CLIMB, s[up], 0.0)
            d = OP.CLIMB.dir(s[up])
            h = TL.D / 2 + 0.004 + self.layer[up] * DZ
            P[up] = p + np.stack([-d[:, 1] * h + d[:, 0] * self.bx[up], self.by[up], d[:, 0] * h + d[:, 1] * self.bx[up]], 1)
            R[up] = L.quat_mul(q, L.quat_mul(qz(self.byaw[up]), np.tile(FLAT, (int(up.sum()), 1))))
            see[up] = True
        # Over the drum and down.
        w = t - self.off
        f = (w >= 0) & (self.slot > 0)
        if f.any():
            i = np.flatnonzero(f)
            xe = OP.CLIMB.p[-1, 0] + np.where(self.flat[i], self.bx[i], 0)
            d = self.x[i] - xe
            ww = w[i]
            x = xe + d * np.tanh(self.v[i] * ww / d)
            g = np.clip(t - self.go[i], 0, None)
            u = np.clip(g / self.T[i], 0, 1)
            z = np.maximum(self.z0[i] - 0.5 * G * g * g, self.zl[i])
            e = u * u * (3 - 2 * u)
            y0 = np.where(self.flat[i], self.by[i], 0)
            y = Y + y0 + (self.y[i] - Y - y0) * e
            yaw0 = np.where(self.flat[i], self.byaw[i], 0)
            big = np.minimum(self.T[i], 1.0)
            tw = self.wob[i, 0] * 0.13 * np.sin(np.pi * u) ** 2 * big
            yaw = yaw0 + (self.yaw[i] - yaw0) * e + tw
            # Its nose dips as it leaves the belt; it rocks on the air, and lies flat when it lands.
            nose = 0.30 * np.exp(-self.v[i] / 2.6) * np.sin(np.pi * np.clip(u / 0.9, 0, 1)) + self.wob[i, 1] * 0.085 * np.sin(2 * np.pi * u) * big * (1 - u)
            nose = np.where(self.T[i] < 0.3, nose * self.T[i] / 0.3, nose)
            roll = np.where(self.flat[i], -np.pi / 2, -np.pi / 2 * sm(g, -0.02, 0.62))
            q = L.quat_mul(qy(nose), L.quat_mul(qz(yaw), qx(roll)))
            b = np.maximum(t - self.land[i], 0)
            z = z + 0.035 * np.exp(-b * 13) * np.abs(np.sin(b * 21)) * (b > 0) * big
            P[i] = np.stack([x, y, z], 1)
            R[i] = q
            see[i] = True
        return P, R, see, t >= self.land

    def count(self, t):
        return int((self.land[1:] <= t).sum()) + 1


def waiting(t):
    """What is still on the climb when it stops in the morning, and goes on when it starts again: pos, rot, which."""
    P, R, I = [], [], []
    i = 0
    for b, m in enumerate(WAITING):
        s = float(climb(t)) - PITCH * (LAST_SLOT + b) + AHEAD
        for j in range(m):
            if 0.4 < s < OP.CLIMB.len and 33.3 < t < 48:
                p, q = on(OP.CLIMB, s, 0.0)
                d = OP.CLIMB.dir(np.array([s]))[0]
                h = TL.D / 2 + 0.004 + j * DZ
                P.append(p[0] + np.array([-d[1] * h, 0.010 * np.sin(5.1 * i), d[0] * h]))
                R.append(L.quat_mul(q[0], L.quat_mul(qz(np.array(0.035 * np.sin(3.3 * i + 1))), FLAT)))
                I.append(i)
            i += 1
    return np.array(P).reshape(-1, 3), np.array(R).reshape(-1, 4), np.array(I, int)


# --------------------------------------------------------------------------
# out of the tray and on to the second belt
# --------------------------------------------------------------------------
OUT, UP = -9.0, -7.62          # a tile starts out when its shoe passes the first, and stands at the second
CLEAR = 0.50                   # by then it is out from under the others, and they come down by one


def _hermite(u, a, b, ma, mb, h):
    return a * (1 + 2 * u) * (1 - u) ** 2 + b * u * u * (3 - 2 * u) + h * (ma * u * (1 - u) ** 2 - mb * u * u * (1 - u))


def out_of(xb, p0, yaw0):
    """
    From lying at the bottom of the tray (p0, yaw0) to standing in its shoe, by how far the shoe has come:
    it shoots out from under the others, flips up on its edge, and drops into the shoe as that comes round.
    -> pos (n,3), rot (n,4)
    """
    xb = np.atleast_1d(np.asarray(xb, float))
    w = xb - OUT
    p0 = np.atleast_2d(p0)
    a, b = 0.55, 1.25
    g = np.where(w < a, _hermite(np.clip(w / a, 0, 1), 0, 0.82, 0, 1.25, a), np.where(w < b, _hermite(np.clip((w - a) / (b - a), 0, 1), 0.82, b, 1.25, 1.0, b - a), w))
    k = sm(w, 0.1, 0.9)
    f = np.pi / 2 * sm(w, 0.47, 1.20)                              # 0 lying, a quarter turn standing
    hop = 0.075 * np.sin(np.pi * np.clip((w - 0.50) / 0.86, 0, 1)) ** 2
    x = p0[:, 0] + (OUT - p0[:, 0]) * k + g
    y = p0[:, 1] + (Y - p0[:, 1]) * k
    z = p0[:, 2] + (TM.BELT + STAND - p0[:, 2]) * np.sin(f) + hop
    return np.stack([x, y, z], 1), L.quat_mul(qz(np.atleast_1d(yaw0) * (1 - k)), qx(f - np.pi / 2))


# The last one out when the wheel is let go: the belt has no more push for it, so what it still has to do it does by its own
# weight. It is over on its edge and down in its shoe before the shoe comes to rest (and not left hanging over it).
LAST_OUT = 90
GOES, SITS = 81.90, 82.98      # from here on by itself; in its shoe


def last_out(t, p0, yaw0):
    """out_of for that one, by the time: pos (3), rot (4)."""
    w = lambda x: float(slot_x(x, LAST_OUT)) - OUT
    if t <= GOES:
        p, q = out_of(OUT + w(t), p0, yaw0)
        return p[0], q[0]
    w0, h = w(GOES), SITS - GOES
    v0 = (w(GOES + 1e-3) - w(GOES - 1e-3)) / 2e-3
    u = min((t - GOES) / h, 1.0)
    # (As far on in its turn as the others are, a shoe's way from standing; it goes on as fast as it went, and ever faster.)
    on = w0 + v0 * h * u + (1.36 - w0 - v0 * h) * u ** 1.9
    p, q = out_of(OUT + on, p0, yaw0)
    # And over its shoe, wherever that is by now.
    lead = lambda x: float(out_of(OUT + x, p0, yaw0)[0][0, 0]) - OUT - x
    a = lead(w0)
    m = (lead(w0 + 1e-3) - lead(w0 - 1e-3)) / 2e-3 * v0
    p[0, 0] = OUT + w(t) + _hermite(u, a, 0.0, m, 0.0, h)
    return p[0], q[0]


def slot_x(t, k):
    return ORIGIN + float(second(t)) - PITCH * np.asarray(k, float)


def starts_out(k):
    """When slot k's tile starts out of the tray."""
    return second_at(OUT - ORIGIN + PITCH * np.asarray(k, float))


def ride_second(xb):
    """Standing on the second belt or the ramp, xb metres along from its origin: pos, rot."""
    xb = np.atleast_1d(np.asarray(xb, float))
    P = np.stack([xb, np.full(len(xb), Y), np.full(len(xb), TM.BELT + STAND)], 1)
    R = np.tile([1.0, 0, 0, 0], (len(xb), 1))
    m = xb >= JOIN_B
    if m.any():
        P[m], R[m] = on(OP.RAMP, xb[m] - JOIN_B)
    return P, R


END_B = JOIN_B + OP.RAMP.len - 0.02


class Ends:
    """The ones that go over the broken end while we look (sims/ends.py), by their slot."""

    SLOTS = np.arange(33, 39)

    def __init__(self):
        z = np.load(os.path.join(L.HERE, "data", "end.npz"))
        self.when = z["when"].astype(float)[:-1]                 # (the last one is Sam's: sam.py)
        self.sim = L.Taken(z["pos"].astype(float), z["rot"].astype(float), float(z["t0"]), self.when, lambda i, t: [v[0] for v in ride_second(slot_x(t, self.SLOTS[i : i + 1]))])

    def at(self, t):
        """Slots that have gone over, pos, rot."""
        i = np.flatnonzero((t >= self.when) & filled(self.SLOTS))
        import sam

        P, R = self.sim.at(t, i, sam.clock(t))
        return self.SLOTS[i], P, R


ENDS_FROM = 57.7


@lru_cache(None)
def ends():
    return Ends()


def on_second(t):
    """The jobs on the second belt and the ramp, standing: slots, pos, rot."""
    s = float(second(t))
    k = np.arange(int(np.floor((ORIGIN + s - END_B) / PITCH)), int(np.floor((ORIGIN + s - UP) / PITCH)) + 1)
    xb = slot_x(t, k)
    m = filled(k) & (xb < END_B) & (xb >= UP)
    if t > ENDS_FROM:                              # (those the simulation has taken)
        m &= ~np.isin(k, ends().at(t)[0])
    P, R = ride_second(xb[m])
    return k[m], P, R


def coming_out(t):
    """Slots whose tile is on its way out of the tray."""
    s = float(second(t))
    k = np.arange(int(np.floor((ORIGIN + s - UP) / PITCH)), int(np.floor((ORIGIN + s - OUT) / PITCH)) + 1)
    xb = slot_x(t, k)
    m = filled(k) & (xb >= OUT) & (xb < UP)
    return k[m], xb[m]


# The day's own tray, before Sam's falls into it: one goes each time a shoe comes by, and none come (the page is stuck).
DAY = (7, BARE[0] - 1)         # in it when the film starts: slots 7 to 36
# And the evening's, a year on: as many come as go.
EVE = 47.0                     # (we have looked away; from here the tray is another day's)
EVE_N = 58


def dropped(t, k0, k1):
    """How far down the pile has come since slot k0's went: whole tiles, each in a tenth of a second."""
    k = np.arange(k0, k1 + 1)
    k = k[filled(k)]
    w = np.clip((t - starts_out(k) - CLEAR) / 0.10, 0, 1) if len(k) else np.zeros(0)
    return float((w * w).sum())


def day_tray(t):
    """The day's pile: slots, height in whole tiles."""
    k = np.arange(DAY[0], DAY[1] + 1)
    k = k[slot_x(t, k) < OUT]
    return k, k - DAY[0] - dropped(t, DAY[0], DAY[1])


EVE_MANY = 112                 # places for them


def _eve():
    return int(np.ceil((ORIGIN + float(second(EVE)) - OUT) / PITCH))


EVE0 = _eve()                  # the first slot that leaves it then


@lru_cache(None)
def _eve_slots():
    """
    The climb's slot that brings the tile that will leave in slot k: every third shoe, and the
    phase of it such that none hangs over the top when the belt has run down.
    """
    stop = float(climb(TM.STILL)) - OP.CLIMB.len                    # what has gone over the top by then, in metres
    best = max(range(3), key=lambda m: min((stop / PITCH - m) % 3, (m - stop / PITCH) % 3))
    first_ = int(np.ceil((float(climb(EVE)) - OP.CLIMB.len) / PITCH))
    while first_ % 3 != best:
        first_ += 1
    return first_


def eve_slot(k):
    return _eve_slots() + 3 * (np.asarray(k) - EVE0 - EVE_N)


@lru_cache(None)
def _climb_inverse():
    t = np.arange(44, 90, 1 / 240)
    c = climb(t)
    m = np.concatenate([[True], np.diff(c) > 1e-9])
    return c[m], t[m]


def eve_top(k):
    """When it comes over the top (for ever, if it never does)."""
    s, t = _climb_inverse()
    w = OP.CLIMB.len + PITCH * eve_slot(k)
    return np.where(w > s[-1] - 1e-6, 1e9, np.interp(w, s, t))


def evening(t):
    """All of that evening's that are on the climb, in the air or in the tray: slots, pos, rot."""
    k = np.arange(EVE0, EVE0 + EVE_MANY + 20)
    k = k[slot_x(t, k) < OUT]
    gone = dropped(t, EVE0, int(k[0]) - 1) if k[0] > EVE0 else 0.0
    s = float(climb(t)) - PITCH * eve_slot(k)
    here = (k < EVE0 + EVE_N) | (s > 0.4)
    k, s = k[here], s[here]
    p, a = lies(k)
    p[:, 2] += (k - EVE0 - gone) * DZ
    q = L.quat_mul(qz(a), np.tile(FLAT, (len(k), 1)))
    up = (s < OP.CLIMB.len) & (k >= EVE0 + EVE_N)
    if up.any():
        p[up], q[up] = on(OP.CLIMB, s[up])
    top = np.where(k >= EVE0 + EVE_N, eve_top(k), -1e9)
    f = (k >= EVE0 + EVE_N) & (s >= OP.CLIMB.len)
    v = 3.0
    z0 = OP.CLIMB.p[-1, 1] + STAND
    for i in np.flatnonzero(f):
        w = t - top[i]
        hang = 0.03
        T_ = np.sqrt(2 * (z0 - p[i, 2]) / G)
        u = np.clip((w - hang) / T_, 0, 1)
        if u >= 1 and w > T_ + 1.0:
            continue
        xe = OP.CLIMB.p[-1, 0]
        d = p[i, 0] - xe
        x = xe + d * np.tanh(v * w / d)
        e = u * u * (3 - 2 * u)
        z = max(z0 - 0.5 * G * max(w - hang, 0) ** 2, p[i, 2])
        b = w - hang - T_
        if b > 0:
            z += 0.03 * np.exp(-b * 13) * abs(np.sin(b * 21))
        nose = 0.34 * np.sin(np.pi * np.clip(u / 0.92, 0, 1)) * (1 - 0.3 * u)
        r = -np.pi / 2 * float(sm(w, 0.02, max(hang + T_ * 0.94, 0.3)))
        q[i] = L.quat_mul(qy(np.array(nose)), L.quat_mul(qz(np.array(a[i] * e)), qx(np.array(r))))
        p[i] = (x, Y + (p[i, 1] - Y) * e, z)
    return k, p, q


def eve_count(t):
    """How many lie in it."""
    k = np.arange(EVE0, EVE0 + EVE_MANY + 20)
    k = k[t < starts_out(k) + CLEAR]
    p = lies(k)[0][:, 2] + (k - EVE0 - (dropped(t, EVE0, int(k[0]) - 1) if k[0] > EVE0 else 0.0)) * DZ
    land = np.where(k < EVE0 + EVE_N, -1e9, eve_top(k) + 0.03 + np.sqrt(np.maximum(2 * (OP.CLIMB.p[-1, 1] + STAND - p) / G, 0)))
    return int((land <= t).sum())
