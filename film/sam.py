"""SAM'S JOB, all the way through the old half: where the tile is at t, how it is turned, what is printed on it."""
import os

import numpy as np

import crowd as CR
import lib as L
import oldpaths as OP
import tile as TL
import timeline as TM

Y = TM.LINE_Y
SLOT_A = -9   # its place on the first belt
SLOT_B = 39   # and on the second


def ss(t, a, b):
    u = np.clip((t - a) / (b - a), 0, 1)
    return float(u * u * (3 - 2 * u))


def sm(t, a, b):
    u = np.clip((t - a) / (b - a), 0, 1)
    return float(u * u * u * (u * (u * 6 - 15) + 10))


def qy(a):
    return np.array([np.cos(a / 2), 0, np.sin(a / 2), 0])


SEAT = (CR.X0 - CR.RP * CR.SAM_ROW, Y + (CR.SAM_LANE - (CR.LANES - 1) / 2) * CR.LP)
JOIN = 14.9      # leaves the single belt for the platform
SIT = 17.7       # stands in the queue
GO = 26.75       # the shutter is up
THROUGH = 28.55  # on the climbing belt
TOP = 32.35      # over the top
LAND = TOP + 0.10 + np.sqrt(2 * 6.95 / 9.81)
TRAY = 2.235     # the tray's floor
OUT = 42.35      # pushed out at the bottom
UP = 43.35       # and stood up on the belt
_fall = None


def fall():
    """Sam's fall, from the moment it goes (sims/ends.py)."""
    global _fall
    if _fall is None:
        z = np.load(os.path.join(L.HERE, "data", "end.npz"))
        i = int(round((DROP - float(z["t0"])) * 60))
        _fall = (z["pos"][i:, -1].astype(float), z["rot"][i:, -1].astype(float))
    return _fall


TIP = 62.05       # its middle comes to the last roller
DROP = 63.55      # and over it goes
EDGE = (27.45, TM.RAMP[2])  # what it pivots on


def teeter(w):
    """Standing on the last roller, w seconds after TIP: position, turn."""
    T = DROP - TIP
    u = np.clip(w / T, 0, 1)
    a = 0.115 * np.sin(2 * np.pi * w / 0.98) * np.exp(-(((w - 0.52) / 0.34) ** 2)) + 0.92 * u ** 5.2
    cx = -0.045 + 0.150 * (u * (2 - u))
    h = 0.275
    x = EDGE[0] + cx * np.cos(a) + h * np.sin(a)
    z = EDGE[1] - cx * np.sin(a) + h * np.cos(a)
    return np.array([x, Y, z]), qy(a), a


def slow(t):
    """The time it lives in once it falls: it slows as it leaves, and comes back as it lands."""
    w = np.linspace(0, 8, 1601)
    r = _slow_rate(w)
    c = np.concatenate([[0], np.cumsum((r[1:] + r[:-1]) / 2 * np.diff(w))])
    return float(np.interp(t - DROP, w, c))


def _slow_rate(w):
    s = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
    return 1 - 0.70 * s(w / 0.30) + 0.70 * s((w - 1.55) / 0.35)


def at(t):
    """(position, rotation) of Sam's tile at t, t < 90."""
    qz = lambda a: CR.qz(np.array(a))
    if t < JOIN:
        x = -58 + t - SLOT_A * TM.PITCH
        return np.array([x, Y, TM.RIDE + 0.005]), qz(0.0)
    if t < GO:
        x0 = -58 + JOIN - SLOT_A * TM.PITCH
        T = SIT - JOIN
        u = np.clip((t - JOIN) / T, 0, 1)
        # Starts at the belt's speed, comes to rest.
        d = SEAT[0] - x0
        m = 1.0 * T
        h = u * u * (3 - 2 * u)
        x = x0 + d * h + m * (u - 2 * u * u + u ** 3)
        k = sm(t, JOIN + 0.25, SIT - 0.35)
        rock = 0.02 * ss(t, 20, 22) * np.sin(1.7 * t)
        return np.array([x, Y + (SEAT[1] - Y) * k, TM.RIDE + 0.005]), qz(np.pi / 2 * sm(t, JOIN + 0.35, SIT - 0.2) + rock)
    if t < THROUGH:
        # Through the doorway, and round to face us again on the far side.
        T = THROUGH - GO
        u = (t - GO) / T
        x1 = OP.CLIMB.at(0.6)[0]
        v1 = OP.climb_speed * T
        h01 = u * u * (3 - 2 * u)
        x = SEAT[0] + (x1 - SEAT[0]) * h01 + v1 * (u ** 3 - u * u)
        y = SEAT[1] + (Y - SEAT[1]) * sm(t, GO + 0.1, GO + 1.0)
        return np.array([x, y, TM.RIDE + 0.005]), qz(np.pi / 2 * (1 - sm(t, GO + 1.15, THROUGH)))
    if t < TOP:
        s = 0.6 + OP.climb_speed * (t - THROUGH)
        return OP.ride(OP.CLIMB, s)
    s1 = 0.6 + OP.climb_speed * (TOP - THROUGH)
    if t < OUT:
        p0, q0 = OP.ride(OP.CLIMB, s1)
        w = t - TOP
        land = np.array([TM.INBOX_X, Y, TRAY + TL.D / 2])
        T = LAND - TOP
        u = np.clip(w / T, 0, 1)
        p = p0 + (land - p0) * np.array([1 - (1 - u) ** 1.6, 1, 0])
        z = p0[2] + 0.10 * np.clip(w / 0.1, 0, 1) * 0 - 0.5 * 9.81 * np.clip(w - 0.10, 0, None) ** 2
        # Tips forward over the end and turns over once more on the way down.
        roll = -np.pi / 2 * (sm(t, TOP - 0.05, TOP + 0.55)) - 2 * np.pi * 0
        p[2] = max(z, land[2])
        q = L.quat_mul(qz(0.22 * np.sin(6 * u) * (1 - u)), L.quat_mul(np.array([np.cos(roll / 2), np.sin(roll / 2), 0, 0]), qy(-0.5 * np.sin(np.pi * u))))
        b = t - LAND
        if b > 0:
            p[2] += 0.10 * np.exp(-b * 9) * abs(np.sin(b * 16))
            q = np.array([np.cos(-np.pi / 4), np.sin(-np.pi / 4), 0, 0])
            q = L.quat_mul(qy(0.05 * np.exp(-b * 8) * np.sin(b * 34)), q)
        return p, q
    if t < 62.05 and t >= OUT:
        xb = -7.6 + float(TM.phase(t)) - 0.85 - SLOT_B * TM.PITCH
        if t < UP + 0.6 and t < 44.0:
            # Out from under all of them, lying down; then the belt's shoe stands it up.
            k = sm(t, OUT, UP)
            x = TM.INBOX_X * (1 - k) + xb * k if t < UP else xb
            r = -np.pi / 2 * (1 - sm(t, OUT + 0.42, UP + 0.05))
            z0 = TRAY + TL.D / 2
            z = z0 + (TM.RIDE + 0.005 - z0) * np.sin(np.pi / 2 * (1 + r / (np.pi / 2))) ** 1.0 if r < 0 else TM.RIDE + 0.005
            return np.array([x, Y, z]), np.array([np.cos(r / 2), np.sin(r / 2), 0, 0])
        if xb < 18.8:
            return np.array([xb, Y, TM.RIDE + 0.005]), np.array([1.0, 0, 0, 0])
        return OP.ride(OP.RAMP, xb - 18.8)
    # The end of the line.
    if t < DROP:
        w = t - TIP
        p, q, _ = teeter(w)
        p0, q0 = OP.ride(OP.RAMP, -7.6 + float(TM.phase(TIP)) - 0.85 - SLOT_B * TM.PITCH - 18.8)
        k = ss(t, TIP, TIP + 0.25)
        return p0 + (p - p0) * k, L.slerp(q0, q, k)
    P, Q = fall()
    f = np.clip(slow(t) * 60, 0, len(P) - 1.001)
    i = int(f)
    q = L.slerp(Q[i], Q[i + 1], f - i)
    # Half a cartwheel more on the way down. (Turned half round a tile takes up the
    # same room, so it lands exactly as Bullet had it, with its name the right way up.)
    q = L.quat_mul(q, L.quat_axis([0, 1.0, 0], np.array(np.pi * ss(slow(t), 0.03, 0.55))))
    return P[i] + (P[i + 1] - P[i]) * (f - i), q
