"""SAM'S JOB, all the way through the old half: where the tile is at t, how it is turned, what is printed on it."""
import math
import os

import numpy as np

import crowd as CR
import flow as FL
import lib as L
import oldpaths as OP
import tile as TL
import timeline as TM

Y = TM.LINE_Y
SLOT_A = FL.SAM_A  # its place on the first belt
SLOT_B = FL.SAM_B  # and on the second


def ss(t, a, b):
    u = np.clip((t - a) / (b - a), 0, 1)
    return float(u * u * (3 - 2 * u))


def sm(t, a, b):
    u = np.clip((t - a) / (b - a), 0, 1)
    return float(u * u * u * (u * (u * 6 - 15) + 10))


def qy(a):
    return np.array([np.cos(a / 2), 0, np.sin(a / 2), 0])


ME = FL.Q.sam
SEAT = tuple(FL.SEAT)
JOIN = float(FL.ARR[ME])  # leaves the single belt for the platform
SIT = float(FL.SIT[ME])  # stands in the queue
GO = FL.GO  # the shutter is up
THROUGH = FL.THROUGH  # in a shoe of the climbing belt
_tt = np.linspace(28, 36, 8001)
TOP = float(np.interp(OP.CLIMB.len, FL.climb(_tt), _tt))  # over the top
HANG = 0.03
TRAY = FL.TRAY  # the tray's floor
_z0, _z1 = OP.CLIMB.p[-1, 1] + FL.STAND, TRAY + TL.D / 2
LAND = TOP + HANG + float(np.sqrt(2 * (_z0 - _z1) / FL.G))
OUT = float(FL.starts_out(SLOT_B))  # pushed out at the bottom
_fall = None
EASE = 0.60                     # how long what is left of the teetering takes to go out of the fall


def fall():
    """
    Sam's fall, from the moment it goes (sims/ends.py): pos, rot, and how much faster it goes and turns there than it did on the edge.
    (It was given a push of its own there, so that it comes down where it should. Nobody pushes it: see `at`.)
    """
    global _fall
    if _fall is None:
        z = np.load(os.path.join(L.HERE, "data", "end.npz"))
        i = int(round((DROP - float(z["t0"])) * 60))
        P, Q, h = z["pos"][i:, -1].astype(float), z["rot"][i:, -1].astype(float), 1 / 960
        a, b = teeter(DROP - TIP - h), teeter(DROP - TIP)
        dv = (P[1] - P[0]) * 60 + np.array([0, 0, 0.09]) - (b[0] - a[0]) / h
        _fall = (P, Q, dv, L.quat_turn(Q[0], Q[1]) * 60 - L.quat_turn(a[1], b[1]) / h)
    return _fall


TIP = 62.05       # its middle comes to the edge
DROP = 63.55      # and over it goes
EDGE = (27.45, TM.RAMP[2])  # what it pivots on: the lip of the last plate


def teeter(w):
    """Going over the lip, w seconds after TIP: position, turn. (Its last third of a second, and what the fall sets out from; before that: `edge`.)"""
    T = DROP - TIP
    u = np.clip(w / T, 0, 1)
    a = 0.115 * np.sin(2 * np.pi * w / 0.98) * np.exp(-(((w - 0.52) / 0.34) ** 2)) + 0.92 * u ** 5.2
    cx = -0.045 + 0.150 * (u * (2 - u))
    h = 0.275
    x = EDGE[0] + cx * np.cos(a) + h * np.sin(a)
    z = EDGE[1] - cx * np.sin(a) + h * np.cos(a)
    return np.array([x, Y, z]), qy(a), a


# THE LAST PLATE. The belt has turned under, and it slides on by itself, slower and slower, and stops with its middle a hand's
# breadth short of the lip. It leans out as it stops, hangs there, comes back and sits down: nearly saved. But its back
# corner sits on the belt again, and that pushes it on. Now its weight is over the edge, and it goes, for good.
BRAKE = 61.80     # its shoe is gone
STAYS = -0.040    # its middle from the lip, where it stops
FLAT = None       # how it stands there: as the plate lies
LEANS = (0.28, 0.30, math.radians(6.0))           # seconds after TIP: the furthest it leans out, half as long as that takes; how far
NUDGE, PACE = 0.46, 0.38                          # pushed from here on, at most this fast
OVER = 0.62                                       # and it does not come back after this
SAME = 1.20                                       # (from here it is `teeter` to the last digit)


def _out(w):
    """How far its middle is past the lip."""
    last = 0.95
    if w >= last:
        u = min(w / (DROP - TIP), 1)
        return -0.045 + 0.150 * (u * (2 - u))
    k, rise = 3.0, PACE / 3.0
    if w < NUDGE:
        return STAYS
    if w < NUDGE + rise:
        return STAYS + k * (w - NUDGE) ** 2 / 2
    c = STAYS + PACE * rise / 2
    w2 = NUDGE + rise + (0.045 - c) / PACE
    if w < w2:
        return c + PACE * (w - NUDGE - rise)
    h, u = last - w2, (w - w2) / (last - w2)
    e, ve = _out(last), (_out(last + 2e-4) - _out(last + 1e-4)) / 1e-4
    return 0.045 * (1 + 2 * u) * (1 - u) ** 2 + e * u * u * (3 - 2 * u) + h * (PACE * u * (1 - u) ** 2 - ve * u * u * (1 - u))


def _goes(w):
    """And how far it has turned over the lip, from how it stood."""
    if w <= OVER:
        return 0.0
    f = lambda x: teeter(x)[2]
    if w >= SAME:
        return f(w) - FLAT
    d, h = 1e-3, SAME - OVER
    e, v, a = f(SAME) - FLAT, (f(SAME + d) - f(SAME - d)) / (2 * d) * h, (f(SAME + d) - 2 * f(SAME) + f(SAME - d)) / d ** 2 * h * h
    u = (w - OVER) / h
    return (10 * e - 4 * v + a / 2) * u ** 3 + (-15 * e + 7 * v - a) * u ** 4 + (6 * e - 3 * v + a / 2) * u ** 5


def _leans(w):
    """The one time it leans out and comes back (a plate on its edge: slow at the top), and the tap as it sits down."""
    top, half, far = LEANS
    v = (w - top) / half
    if abs(v) < 1:
        k = math.sqrt(FL.G * 0.275 / (0.0684 + 0.275 ** 2)) * half
        return far * (math.cosh(k) - math.cosh(k * v)) / (math.cosh(k) - 1) * ss(v, -1, -0.45)
    b = (w - top - half) / 0.10
    return math.radians(0.55) * 4 * b * (1 - b) if 0 < b < 1 else 0.0


def edge(t):
    """From BRAKE to DROP: position, turn."""
    global FLAT
    e = FL.JOIN_B + OP.RAMP.len
    turn = lambda q: 2 * math.atan2(float(q[0][2]), float(q[0][0]))
    if FLAT is None:
        FLAT = turn(FL.ride_second(e)[1])
    w = t - TIP
    if w >= SAME:
        p, q, _ = teeter(w)
        return p + np.array([0, 0, settle(t, e)]), q
    x0 = float(FL.slot_x(BRAKE, SLOT_B))
    v0 = (x0 - float(FL.slot_x(BRAKE - 1 / 120, SLOT_B))) * 120
    far = e - x0 + STAYS + EDGE[0] - float(OP.RAMP.p[-1, 0])
    T = 2 * far / v0
    d = min(t - BRAKE, T)
    xb = x0 + v0 * d - v0 * d * d / (2 * T)
    if xb < e:
        p, q = FL.ride_second(xb)
        p, a = p[0], turn(q)
    else:
        c, a = _out(w) if t - BRAKE >= T else STAYS - (x0 + far - xb), FLAT
        up = FL.ride_second(e)[0][0, 2] - (EDGE[1] - (float(OP.RAMP.p[-1, 0]) - EDGE[0]) * math.sin(a) + 0.275 * math.cos(a))
        p = np.array([EDGE[0] + c * math.cos(a) + 0.275 * math.sin(a), Y, EDGE[1] - c * math.sin(a) + 0.275 * math.cos(a) + up * (1 - ss(w, 0.2, 0.8))])
    # (It leans and goes over the lip.)
    b = _leans(w) + _goes(w)
    r = p - np.array([EDGE[0], Y, EDGE[1]])
    p = np.array([EDGE[0] + r[0] * math.cos(b) + r[2] * math.sin(b), Y, EDGE[1] - r[0] * math.sin(b) + r[2] * math.cos(b)])
    return p + np.array([0, 0, settle(t, min(xb, e))]), qy(a + b)


def settle(t, xb):
    """Its shoe turns under with the belt, and it stands on the plate itself: a finger lower."""
    e = FL.JOIN_B + OP.RAMP.len
    return -0.023 * ss(xb, e - FL.SHORT, e - 0.06) * (1 - ss(t, TIP + 0.5, DROP))


LEAN = 22.9       # degrees


def tips(t):
    """Down on its edge it does not stay: it tips back, against one of the lost ones that stands there (lost.PROP)."""
    u = (t - 65.80) / 0.40
    if u <= 0 or t > 74:                    # (nobody sees it after that; the storm takes it from where it stood)
        return 0.0
    if u < 1:
        return LEAN * u ** 2.6
    w = t - 66.20
    return LEAN * (1 - 0.13 * abs(math.sin(math.pi * w / 0.17)) * math.exp(-9 * w))


def slow(t):
    """The time it lives in once it falls: it slows as it leaves, and comes back as it lands."""
    w = np.linspace(0, 8, 1601)
    r = _slow_rate(w)
    c = np.concatenate([[0], np.cumsum((r[1:] + r[:-1]) / 2 * np.diff(w))])
    return float(np.interp(t - DROP, w, c))


def clock(t):
    """The simulation's own seconds at film time t: everything on the heap keeps the time Sam's tile does."""
    return t if t <= DROP else DROP + slow(t)


def _slow_rate(w):
    s = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
    return 1 - 0.70 * s(w / 0.30) + 0.70 * s((w - 1.55) / 0.35)


def at(t):
    """(position, rotation) of Sam's tile at t, t < 90."""
    qz = lambda a: CR.qz(np.array(a))
    if t < JOIN:
        return np.array([FL.A0 + float(FL.first(t)) - SLOT_A * TM.PITCH, Y, TM.BELT + FL.STAND]), qz(0.0)
    if t < GO:
        p, yaw = FL.arriving(t, np.array([ME]))
        rock = 0.02 * ss(t, 20, 22) * (1 - ss(t, GO - 0.9, GO)) * np.sin(1.7 * t)
        return p[0], qz(yaw[0] + rock)
    if t < THROUGH:
        # Through the doorway, and round to face us again on the far side.
        T = THROUGH - GO
        u = (t - GO) / T
        d = FL.XB - SEAT[0]
        x = SEAT[0] + d * u * u * (3 - 2 * u) + FL.V * T * (u ** 3 - u * u)
        y = SEAT[1] + (Y - SEAT[1]) * sm(t, GO + 0.1, GO + 1.0)
        z = FL.FOOT + (FL.ZB - FL.FOOT) * ss(x, -19.45, -19.0)
        return np.array([x, y, z]), FL.onto(np.array([x]), np.pi / 2 * (1 - sm(t, THROUGH - 0.84, THROUGH - 0.17)))[0]
    if t < TOP:
        p, q = FL.on(OP.CLIMB, float(FL.climb(t)))
        return p[0], q[0]
    if t < OUT:
        xe, d = OP.CLIMB.p[-1, 0], TM.INBOX_X - OP.CLIMB.p[-1, 0]
        w = t - TOP
        T = LAND - TOP
        u = np.clip(w / T, 0, 1)
        x = xe + d * np.tanh(FL.V * w / d)
        z = max(_z0 - 0.5 * FL.G * max(w - HANG, 0) ** 2, _z1)
        # Tips forward over the end, turns its face up, and lies.
        roll = -np.pi / 2 * sm(t, TOP + 0.02, TOP + 0.72)
        yaw = 0.24 * np.sin(np.pi * u) ** 2 * np.cos(2.2 * u)
        nose = 0.46 * np.sin(np.pi * np.clip(u / 0.92, 0, 1)) * (1 - 0.25 * u)
        q = L.quat_mul(qy(nose), L.quat_mul(qz(yaw), FL.qx(roll)))
        b = t - LAND
        if b > 0:
            z += 0.085 * np.exp(-b * 9) * abs(np.sin(b * 16))
            q = L.quat_mul(qy(0.05 * np.exp(-b * 8) * np.sin(b * 34)), FL.FLAT)
        return np.array([x, Y, z]), q
    xb = float(FL.slot_x(t, SLOT_B))
    if t < BRAKE:
        if xb < FL.UP:
            # Out from under all of them, lying down; then up on its edge, and into its shoe.
            p, q = FL.out_of(xb, np.array([TM.INBOX_X, Y, _z1]), 0.0)
        else:
            p, q = FL.ride_second(xb)
        return p[0] + np.array([0, 0, settle(t, xb)]), q[0]
    # The end of the line.
    if t < DROP:
        return edge(t)
    P, Q, dv, dw = fall()
    f = np.clip(slow(t) * 60, 0, len(P) - 1.001)
    i = int(f)
    # It leaves with the speed and the turning it had on the edge; the rest comes to it over the first of the fall.
    k = float(L.fade_v(t - DROP, EASE))
    q = L.quat_on(L.slerp(Q[i], Q[i + 1], f - i), -dw * k)
    p, k = P[i] + (P[i + 1] - P[i]) * (f - i) - dv * k, tips(t)
    if k:
        # (About its own lower back edge.)
        a = p + L.quat_rot(q, np.array([0, TL.D / 2, -TL.H / 2]))
        b = L.quat_axis(L.quat_rot(q, np.array([1.0, 0, 0])), -np.radians(k))
        p, q = a + L.quat_rot(b, p - a), L.quat_mul(b, q)
    return p, q
