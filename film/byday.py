"""
BY DAY: ONE HAND, ONE TOUCH. What the person does in the new way, from the night to the lamp (115 to 150 s).

By night it was the whole body against a wheel. By day it is three times the same quiet gesture: a hand laid down on
something as high as the lamp (person.lamp_off). On Aroha's card at 118.0; on the button that sends the quote at
125.55; on the lamp at 150.0. Each touch is worked out in the lamp's own place and in the lamp's own seconds (T, the
finger down at PRESS) and then carried to where it happens. So what is touched is always where the lamp's knob would
be, and the folds are those that were worked out for the lamp and for the walk (person.FOLD): no cloth of its own.

    act(t)          the pose at film time t, or None where person.act has it
    CARD, SEND      the first two touches: where, when, and how they stand to it
"""
import math
from functools import lru_cache

import numpy as np

import person as PE
from person import (AHEAD, ANKLE, ARC, ASIDE, EASE, EASE_THUMB, CLOSE, ELBOW, FLOOR, HEEL_AT, HEEL_UP, LAMP_TIME, LANDED, LAY, OVER, POINT, POINT_LAY, POINT_NEAR, POINT_THUMB, PRESS, PUSH, STAND_CYCLE, STAND_Z,
                    STEP, SWITCH, TAU, THERE, _bow, _build, _down_to, _flow, _hand, _hop, _lamp_state, _landing, _on_lamp, _path, _rolled, _stand_state, _to, cross, mat, quat, rig, rz, slerp, smooth, soft, unit)



class Touch:
    """
    One touch: where the hand comes down, and when; where they stand to it (the place where the lamp's knob would be if
    the lamp stood there: a little nearer than what is touched, where the arm has to reach further), and how far they
    are turned (degrees, + to the left).
    """

    def __init__(self, at, hand, stand, turn):
        self.at, self.hand, self.stand, self.R = at, np.array(hand, float), np.array([*stand, 0.0]) - [*SWITCH[:2], 0.0], rz(math.radians(turn))
        self.c = np.array([*SWITCH[:2], 0.0])
        self.turn = turn
        self.by = self.here(self.hand) - SWITCH          # from the lamp's knob to what is touched, as they stand

    def there(self, v):
        """A place of the lamp's own scene, in the film."""
        return (np.asarray(v, float) - self.c) @ self.R.T + self.c + self.stand

    def here(self, v):
        """A place in the film, in the lamp's own scene."""
        return (np.asarray(v, float) - self.c - self.stand) @ self.R + self.c

    def carried(self, P):
        return PE.at(P, self.stand[0], self.stand[1], self.turn, SWITCH[:2])


H = float(SWITCH[2])
CARD = Touch(118.0, (-6.86, 0.0, H), (-6.97, -0.075), 42.0)
SEND = Touch(125.55, (11.75, -0.85, H), (11.75, -0.85), 0.0)


# --------------------------------------------------------------------------
# walking in
# --------------------------------------------------------------------------
class Way:
    """
    Somebody comes walking and stops where the lamp scene has them. The feet go by the clock, at one pace, until the
    left one is down and stops them and the right one comes up beside it; the body runs on over the left foot and
    comes to rest. The way there may bend (`turn` degrees, between `a` and `b` metres before its end).
    """

    def __init__(self, pace, left, right, brake, end, turn=0.0, a=0.0, b=1.0, to_r=None, full=0.5, steps=11, ready=None):
        self.v, self.tl, self.tr, self.t0, self.t1, self.ready = pace, left, right, *brake, ready
        d = np.arange(-0.8, 12.0, 0.005)
        u = np.clip((d - a) / (b - a), 0, 1)
        yaw = turn * u * u * (3 - 2 * u)
        go = np.stack([-np.sin(np.radians(yaw)), np.cos(np.radians(yaw))], 1)
        s = np.concatenate([[[0.0, 0.0]], np.cumsum((go[1:] + go[:-1]) / 2 * 0.005, 0)])
        s -= np.array([np.interp(0.0, d, s[:, i]) for i in (0, 1)])
        self.d, self.yaw, self.p = d, yaw, np.asarray(end, float) - s
        foot = self.before(left) - AHEAD           # (how far before the end of the way the left foot stops them)
        F = []
        for i in range(steps, 0, -1):
            k, side = ("r", 1) if i % 2 else ("l", -1)
            F.append([k, self.beside(foot + i * STEP, side), -i * STEP, -(i - 1) * STEP + 0.13, 1.0 if i > 1 else full, 17.0])
        F.append(["l", THERE["l"], 0.0, 1e9, 1.0, 13.0])
        F.append(["r", THERE["r"] if to_r is None else to_r, pace * (right - left), 1e9, 1.0, 3.0])
        self.F = F

    def at(self, d):
        """The place d metres before the end, and the heading there."""
        return float(np.interp(d, self.d, self.p[:, 0])), float(np.interp(d, self.d, self.p[:, 1])), float(np.interp(d, self.d, self.yaw))

    def beside(self, d, side):
        x, y, a = self.at(d)
        r = math.radians(a)
        return x + side * 0.056 * math.cos(r), y + side * 0.056 * math.sin(r), a + (-8 if side > 0 else 7)

    def before(self, T):
        """How far the body still has to go."""
        w = self.t1 - self.t0
        if T <= self.t0:
            return self.v * (w / 2 + self.t0 - T)
        u = min((T - self.t0) / w, 1.0)
        return self.v * w * (0.5 - u + u ** 3 - u ** 4 / 2)

    def state(self, T):
        """The body and the feet T seconds on (person.walk's own step, once it has its pace)."""
        s = self.v * (T - self.tl)
        go = smooth(T, self.t1, self.t0 - 0.10)
        n = 2 + (s - AHEAD) / STEP                      # (even: over the left foot, odd: over the right one)
        ph = math.pi * n
        right, sway = -math.cos(ph), math.cos(ph - 0.45)
        lead = lambda lag: math.cos(math.pi * (n - 1.0 + (AHEAD - lag) / STEP))
        bob = math.cos(TAU * (n - 0.13))
        x, y, a = self.at(self.before(T))
        r = math.radians(a)
        S = dict(p=np.array([x + 0.021 * right * go * math.cos(r), y + 0.021 * right * go * math.sin(r), STAND_Z - 0.0125 + 0.0165 * bob * go, a + 5.0 * lead(0) * go, 2.5, 3.2 * sway * go]),
                 sp=np.array([8.0 + 0.8 * bob, -2.6 * sway, -9.5 * lead(0)]) * [1, go, go], nk=np.array([5.0 - bob, -0.6 * sway, 4.0 * lead(0)]) * [1, go, go])
        for k, q, swing in (("r", -1, 1.0), ("l", 1, 0.92)):
            if k == "r" and self.ready:                 # (the hand that is about to reach does not swing back any more)
                swing *= 1 - 0.8 * smooth(T, *self.ready)
            w, late = q * lead(0.03) * swing * go, q * lead(0.09) * swing * go
            S["a" + k] = np.array([-1.0, 3.0 + 3.0 * w, 2.0 + 17.0 * w, 8.3 + 0.8 * w, 7 + 5 * w, 21.0 + 9.0 * late, 24, 5 - 5 * late, 3.0])
            S["h" + k] = _hand(EASE + ([1.5, 1.5, 1] if k == "l" else 0), EASE_THUMB, 0, LAY + (2 if k == "l" else 0), CLOSE)
            S["f" + k] = _tread(k, s, self.F)
            S["f" + k][5] = 3.0 - go
        return S, n


def _tread(k, s, F):
    """
    A foot, s metres into a walk: on its heel, flat, on its ball, or on its way (person._footfall, with every place told).
    F: side, (x, y, yaw), lands at, lifts at, how much of a full step it goes off with, how far up the toes are as it lands.
    """
    M = [q for q in F if q[0] == k]
    i = max(j for j, q in enumerate(M) if s >= q[2])
    _, (x, y, yaw), land, lift, full, heel = M[i]
    r = math.radians
    over, fast = 66 * full + 30 * (1 - full), PUSH * full + 250 * (1 - full)      # how far over it has rolled as it leaves, and how fast (degrees a metre)
    if s <= lift:
        roll = heel * (1 - soft(s - land, 0.0, 0.115))
        if lift < 1e6:
            n = min(lift - land, 0.77)
            roll -= _path(s - lift + n, [0.35 * n / 0.77, *(q * n / 0.77 for q in HEEL_AT), n], [0, *(q * over / 66 for q in HEEL_UP), over], 0.0, fast)
        return np.array([x, y, 0, yaw, roll, 2.0])
    _, there, land, _, _, end = M[i + 1]
    far = land - lift
    v = (s - lift) / far
    m = v * v * (3 - 2 * v)
    most = over + 9.0 * min(fast * far / 150, 1.0)
    roll = _path(v, [0, 0.10, 0.42, 0.72, 1.0], [-over, -most, -30 * full - 8 * (1 - full), 5, end], -fast * far)

    def ankle(p, a):
        fwd, high, _ = _rolled(a)
        return np.array([p[0] - math.sin(r(p[2])) * fwd, p[1] + math.cos(r(p[2])) * fwd, high])
    here = (x, y, yaw)
    A, B = ankle(here, -over), ankle(there, end)
    # (off with the speed the toes give it, down onto the heel with a little way on)
    da = (ankle(here, -over - 1) - ankle(here, -over + 1)) / 2 * fast * far
    db = np.array([-math.sin(r(there[2])) * 0.30, math.cos(r(there[2])) * 0.30, -0.18]) * far * (0.3 + 0.7 * min(end / 17, 1.0))
    way = (1 - m) * A + m * B + (v - 2 * v * v + v ** 3) * da + (v ** 3 - v * v) * db
    up = np.array(OVER[1]) * (1 - full) + np.array(OVER[2]) * full
    up[0] += A[2] + 0.046 * full * (1 - full)
    way[2] = _bow(v, OVER[0], (A[2], *up, B[2]), da[2], db[2])
    yaw = yaw * (1 - m) + there[2] * m
    fwd, high, _ = _rolled(roll)
    return np.array([way[0] + math.sin(r(yaw)) * fwd, way[1] - math.cos(r(yaw)) * fwd, way[2] - high, yaw, roll, 2.0, smooth(v, 0.02, 0.36) * smooth(v, 1.0, 0.80)])


def _onto(a, b, w):
    """From state a towards b, the feet where a has them."""
    return {k: a[k] if k in ("fr", "fl") else a[k] * (1 - w) + b[k] * w for k in a}


def _walk_folds(n):
    """The folds of a walk, n steps on: out of the film's own last walk, where the same foot is down (never going round, so they never jump)."""
    return "walk", (n - 3) / 2 + 4


# --------------------------------------------------------------------------
# looking, and touching
# --------------------------------------------------------------------------
def _see(S, *what):
    """
    The neck that brings the face round to look at something. what: (a point here, how much of the way the head goes, how
    far it has got there: 0..1), one after the other.
    """
    f = PE.Fig()
    f.pelvis(S["p"][:3], *S["p"][3:])
    f.spine(*S["sp"])
    R, eye = f.at("spine5")[0], f.pos("head") + np.array([0, 0.06, 0.08])
    nk = S["nk"].copy()
    for p, much, k in what:
        if k <= 0:
            continue
        v = R.T @ unit(np.asarray(p, float) - eye)
        turn, flex = -math.degrees(math.atan2(v[0], v[1])), -math.degrees(math.asin(np.clip(v[2], -1, 1)))
        # (as far as a neck goes, and never into the stop)
        turn, flex = 58 * math.tanh(turn * much / 58), 52 * math.tanh(flex * much / 52)
        nk = nk + (np.array([flex, 0.10 * turn, turn]) - nk) * k
    return nk


def _touch(S, k, W, R, w=None, row=None, elbow=ELBOW, arc=ARC):
    """
    The right hand k of the way from where S's arm has it to a place (the wrist at W, the hand turned R), over an arc,
    the elbow leading, the wrist bent from how it hangs to `w`, how it rests (person.lamp_off's own way of reaching).
    """
    if k <= 0:
        return _build(S)
    q = soft(k, 0.10, 0.85)
    S = dict(S, hr=S["hr"] * (1 - q) + (_hand(POINT, POINT_THUMB, 0, POINT_LAY, POINT_NEAR) if row is None else row) * q)
    f = _build(S)
    W0, mid = f.pos("hand_r"), f.elbow["r"] - 0.5 * (f.pos("arm1_r") + f.pos("hand_r"))
    f.arm("r", W, R, elbow)
    end = f.arm_read("r")[6:]
    w = end if w is None else w(end)
    w = S["ar"][6:] + (w - S["ar"][6:]) * smooth(k, 0.12, 1.0)
    way = W0 * (1 - k) + W * k + np.array(arc) * math.sin(math.pi * k)
    hint = unit(mid) * (1 - k) + unit(np.asarray(elbow, float)) * k
    H = R
    for _ in range(3):
        f.arm("r", way, H, hint, S["ar"][0] * (1 - k), S["ar"][1] * (1 - k), rhythm=k)
        _, F, _, _, n, _ = f.bent["r"]
        H = f.turned("r", F, unit(n), *w)
    f.arm("r", way, H, hint, S["ar"][0] * (1 - k), S["ar"][1] * (1 - k), rhythm=k)
    return f


class Flat:
    """
    A whole hand laid on something. The surface: the place `tip` on it where the middle finger ends, and its own directions
    (to the right, ahead, out of it). The hand points `az` degrees to the right of ahead and slopes down to it by `slope`;
    its wrist is `back` behind that place and `up` off the surface; `row`: the fingers. All worked out from the hand's own
    skin (dev/day/flat_card.py, flat_send.py), so that every finger lies on what it touches. It comes down fingers first,
    and then the palm; and what gives (`give` metres) goes down under it. `elbow`: where the elbow points, in the lamp's scene.
    """

    def __init__(self, touch, tip, axes, az, slope, back, up, row, give=0.0, off=False, elbow=ELBOW):
        self.to, self.tip, self.X, self.give, self.off, self.elbow = touch, np.asarray(tip, float), [np.asarray(v, float) for v in axes], give, off, np.asarray(elbow, float)
        a = math.radians(az)
        self.go = self.X[0] * math.sin(a) + self.X[1] * math.cos(a)
        self.slope, self.back, self.up, self.row = slope, back, up, row

    def at(self, T):
        """The wrist and the hand's turn at the lamp's own second T, in the lamp's own scene."""
        d = 7.0 * (1 - soft(T, PRESS - 0.15, PRESS + 0.16))                      # (how much steeper it still is, about its fingertips)
        over = 0.030 * (1 - soft(T, PRESS - 0.30, PRESS - 0.02)) - self.give * math.exp(-((T - PRESS) / 0.10) ** 2)
        if self.off:
            over += 0.030 * soft(T, PRESS + 0.24, PRESS + 0.50)
        c, n, out = math.cos(math.radians(d)), math.sin(math.radians(d)), self.X[2]
        W = self.tip - self.go * (self.back * c - self.up * n) + out * (self.up * c + self.back * n + over)
        s = math.radians(self.slope + d)
        F = self.go * math.cos(s) - out * math.sin(s)
        N = -(out + F * math.sin(s)) / math.cos(s)
        h = rig().hand["r"]
        R = np.stack([F, N, cross(F, N)], 1) @ np.stack([h["F"], h["N"], h["T"]], 1).T
        return self.to.here(W), self.to.R.T @ R


EVEN = ("seat", 1.0, 0.0)      # (the seat of the trousers drawn even: the lens is near, and behind them; person.Folds.seat)
ELBOW_EVEN = ("elbow", 1.0, 0.0)      # (at the card, where it is nearest, also the fold on the outer side of the right elbow ironed out: person.Folds._ironed)
ARRIVED = 0.508, -2.391, -9.7         # where the pelvis is, and how it is turned, as the hand comes down (in the lamp's scene)


def _laid(S, T, by=0.0, k=None, arc=ARC, near=1.0, flat=None):
    """
    The hand on what stands where the lamp's knob is, or `by` so much beside it, at the lamp's own second T. `near` (0..1):
    while they are still walking up to it the hand is held out before them, as far as it will be from them in the end.
    `flat`: not a finger on a knob but a whole hand (Flat).
    """
    if k is None:
        k = smooth(T, PRESS - 1.12, PRESS - 0.05) * smooth(T, PRESS + 1.20, PRESS + 0.28)
    row, elbow, bend = None, ELBOW, lambda end: _landing() + (end - _landing()) * smooth(T, PRESS - 0.43, LANDED)
    if flat is None:
        W, R = _on_lamp(T)
    else:
        (W, R), row, elbow, bend = flat.at(T), flat.row, flat.elbow, None
    if near < 1:
        r = rz(math.radians(0.55 * (S["p"][3] - ARRIVED[2])))          # (the arm does not swing round with the whole of their turn)
        out = np.array([*S["p"][:2], 0.0]) + r @ (W + by - [*ARRIVED[:2], 0.0]) - W - by
        by, R = by + out * (1 - near), mat(slerp(quat(R), quat(r @ R), 1 - near))
    return _touch(S, k, W + by, R, bend, row, elbow, arc)


# --------------------------------------------------------------------------
# twelve past three, and the morning after: Aroha's card
# --------------------------------------------------------------------------
@lru_cache(None)
def _to_card():
    return Way(1.30, 2.36, 2.80, (2.25, 3.05), (0.390, -2.325), turn=-80.0, a=-0.25, b=1.1, full=0.95, ready=(1.10, 1.75))


def _rise(t):
    """How far the tray has gone up again with the card (newline.tray)."""
    import newline as NL

    return NL.DOWN * NL._s5(t, *NL.B["lift"])


# four fingers over its upper edge (it is 56 mm deep), the thumb before it
ON_CARD = Flat(CARD, (-6.866, 0.0445, H), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), -6.0, 12.0, 0.194, 0.052, _hand([[-25.0, 6, 3], [-24.0, 8, 4], [-19.9, 8, 4], [-18.0, 7, 3]], (-6, 10, 12, 10), 0, 30.0, 0.9), 0.004,              # (the tray gives a little under it: newline.tray)
               elbow=(0.6, -0.5, -0.4))           # (raised, or the sleeve hangs before the A of her name)

OFF = 118.55            # until then the hand goes up with the card; then it lets it go


def _lift(t):
    """The hand on the card as that goes up: with it at first, then slower, and back off its edge (metres back, metres up)."""
    up = _rise(min(t, OFF))
    if t > OFF:
        v = (_rise(OFF) - _rise(OFF - 1e-3)) / 1e-3
        up += v * 0.15 * (1 - math.exp(-(t - OFF) / 0.15))
    u = max(t - 118.38, 0.0)
    return 0.15 * (1 - math.exp(-((u / 0.17) ** 2))), up


def card(t):
    """They come in with the light, lay a hand on her card, and it is answered; the card goes up, and they look after it."""
    T = t - CARD.at + PRESS
    q = T - 0.45 * smooth(T, 2.74, 3.55)              # (the hand stays on it longer than on the lamp, and goes up with it)
    S, n = _to_card().state(T)
    B = _lamp_state(max(q, 0.0))
    rest = smooth(q, 3.05, 4.2)
    if rest > 0:
        B = _to(B, _stand_state(t - 118.0, ASIDE), rest)
    w, wx = smooth(T, 2.05, 3.00), smooth(T, 2.20, 2.80)
    p, b = S["p"], B["p"]
    A = _onto(S, B, w)
    A["p"][:2] = p[0] + (b[0] - 0.390) * wx, p[1] + (b[1] + 2.325) * w
    if T > 2.86:
        A["fr"], A["fl"] = B["fr"], B["fl"]
    away = smooth(t, 118.42, 119.0)                   # (their weight goes back as it comes up before them)
    A["p"] = A["p"] + away * np.array([*(np.array([0.0, -0.062, 0.0]) @ CARD.R)[:2], 0.0, 0.0, -2.0, 0.0])
    A["sp"] = A["sp"] + away * np.array([-5.0, 0.0, 0.0])
    A["nk"] = _see(A, (CARD.here((-6.92, 0.02, 1.74 + _rise(t))), 0.86, 1.0), (CARD.here((-5.2, 0.75, 3.7)), 0.86, smooth(t, 119.0, 119.8)))
    A["al"] = A["al"] + np.array([0, 0, 0, 5.5, 0, 0, 0, 0, 0]) * smooth(T, 1.72, 2.06) * smooth(T, 2.62, 2.26)       # (room for the thigh that comes round)
    A = _down_to(A, 0.996)
    card.state = A
    back, up = _lift(t)
    k = smooth(T, PRESS - 1.06, PRESS - 0.04) * smooth(t, 119.08, 118.35)
    f = _laid(A, q, np.array([0.0, -back, 0.0]) @ CARD.R + [0, 0, up], k, np.array(ARC) + ([0, 0, 0.05] if t > CARD.at + 0.3 else 0), smooth(T, 2.30, PRESS + 0.12), ON_CARD)        # (up and out of the way of the tray)
    card.last = f
    k = soft(T, 1.90, 2.6)
    return CARD.carried(f.done([(*_walk_folds(n), 1 - k), ("lamp", min(q, LAMP_TIME) / LAMP_TIME, k), EVEN, ELBOW_EVEN]))


# --------------------------------------------------------------------------
# the Quote: you check the price and send
# --------------------------------------------------------------------------
BESIDE = (0.455, -2.270, -22.0)       # where the right foot stands until the last small step to the lamp (person.OVER_TO)


@lru_cache(None)
def _to_quote():
    return Way(1.12, 1.28, 1.77, (1.25, 2.05), (0.385, -2.330), turn=62.0, a=0.10, b=1.4, to_r=BESIDE)


ROUND = 22.0            # how far round to the right the hand lies on it (degrees): the way the forearm comes from


@lru_cache(None)
def _on_button():
    """The flat hand on its cushion, pressing it (newline.BTN: its middle, its own directions; it gives 4.5 mm)."""
    import newline as NL

    B, a = NL.BTN, math.radians(ROUND)
    X, Y = np.asarray(B["right"]), np.asarray(B["up"])
    go, side = X * math.sin(a) + Y * math.cos(a), X * math.cos(a) - Y * math.sin(a)
    return Flat(SEND, np.asarray(B["c"]) + go * (0.197 - 0.140) - side * 0.006, (X, Y, B["out"]), ROUND, -5.0, 0.197, 0.0286, _hand([[-16.9, 12, 5], [-14.2, 14, 6], [-12.0, 14, 6], [-15.1, 12, 5]], (-12, 8, 8, -14), 0, 30.0, 0.75), 0.0045, True, (0.3, -0.5, -0.8))


def _written(t):
    """How far down the Quote is written (newline: its line of light)."""
    u = max(t - 123.60, 0.0)
    return max(6.76 - 2.15 * (u - 0.22 * (1 - math.exp(-u / 0.22))), 4.24)


def send(t):
    """Along under Sam's tile to the button; they read the Quote down to its price as it is written, send it, and see it accepted."""
    import newline as NL

    T = t - SEND.at + PRESS
    q = T - 0.14 * smooth(T, 2.74, 3.12)
    S, n = _to_quote().state(T)
    B = _lamp_state(max(q, 0.0))
    rest = smooth(q, 3.05, 4.4)
    if rest > 0:
        B = _to(B, _stand_state(t - 119.0, ASIDE), rest)
    w = smooth(T, 1.20, 2.05)
    p, b = S["p"], B["p"]
    A = _onto(S, B, w)
    A["p"][:2] = p[0] + (b[0] - 0.385) * w, p[1] + (b[1] + 2.330) * w
    if T > 1.81:
        A["fr"], A["fl"] = B["fr"], np.array([*THERE["l"][:2], 0, THERE["l"][2], 0, 3.0])
    sam = np.array(NL.sam_at(t)[0], float).reshape(-1)[:3]
    read, down, done, on = smooth(t, 123.35, 124.0), smooth(t, 125.02, 125.40), smooth(t, 125.58, 126.05), smooth(t, 126.6, 127.5)
    A["sp"] = A["sp"] + np.array([-9.0, 0, 0]) * smooth(t, 123.2, 124.2) * smooth(t, 125.5, 124.9)          # (the chest opens as they look up)
    A["nk"] = _see(A, (SEND.here(sam), 0.82, 1.0), (SEND.here((11.95, 2.35, _written(t))), 0.90, read), (SEND.here((11.75, -0.85, 1.99)), 0.62, down),
                   (SEND.here((11.3, 2.35, 4.24)), 0.90, done), (SEND.here(sam), 0.85, on))
    A["ar"] = A["ar"] + np.array([0, 0, 0, 4.0, 0, 0, 0, 0, 0]) * smooth(T, 0.0, 0.38) * smooth(T, 1.0, 0.62)
    A = _down_to(A, 0.996)
    f = _laid(A, q, flat=_on_button())
    send.last = f
    k, s = soft(T, 1.25, 1.95), soft(q, 3.2, 4.6)
    return SEND.carried(f.done([(*_walk_folds(n), 1 - k), ("lamp", min(max(q, 0.0), LAMP_TIME) / LAMP_TIME, k * (1 - s)), ("stand", ((t - 119.0) / STAND_CYCLE) % 1.0, k * s), EVEN]))


# --------------------------------------------------------------------------
# six o'clock: the laptop, and the lamp
# --------------------------------------------------------------------------
LID = (146.0, 147.15)                       # it is shut, softly
LAP = dict(x=1.160, y=-2.320, z=FLOOR + 0.7445 + 0.0042, w=0.282, d=0.198, turn=15.0, open=96.0)     # the laptop's middle on the table, its size, how it is turned (its front is towards them), how far it stands open


def lid(t):
    """How far the laptop is open, degrees."""
    return LAP["open"] * (1 - smooth(t, *LID))


def _lap(v):
    """A place on the laptop (x away from them, y along it, z up; from its middle), in the film."""
    return rz(math.radians(LAP["turn"])) @ np.asarray(v, float) + [LAP["x"], LAP["y"], LAP["z"]]


def _on_lid(a):
    """The hand on the edge of the lid that stands a degrees open: the wrist, the turn, the fingers' row."""
    r, d = math.radians(a), LAP["d"]
    # the lid: hinged at the far side, its edge towards them when it is shut; the fingers lie over the edge, on its back
    in_, out = np.array([math.cos(r), 0, -math.sin(r)]), np.array([math.sin(r), 0, math.cos(r)])       # (from the edge to the hinge; and out of its back)
    tip = np.array([d / 2, 0, 0.004]) - in_ * (d - 0.024) + out * 0.0065 + np.array([0, -0.028, 0])
    k = min(a / 90.0, 1.0)
    row = _hand(np.array([[13, 12, 8], [15, 14, 9], [17, 15, 9], [17, 15, 10]], float) * (1 - k) + np.array([[52, 34, 16], [56, 38, 18], [58, 38, 20], [56, 36, 20]], float) * k, (4, 8, 10, 8), 0, 18.0, 0.75)
    along, palm = np.array([0.93, 0.10, -0.34 + 0.10 * k]), np.array([-0.30, 0.0, -0.95])
    W, R = _tip(_lap(tip), along, palm, row)
    return W, R, row


def _tip(tip, along, palm, row):
    """The wrist and turn of the right hand with its first fingertip at `tip`, pointing along, the palm facing `palm` (person._point, for any row of fingers)."""
    g = rig()
    h = g.hand["r"]
    R = np.stack([unit(along), unit(palm - unit(along) * (palm @ unit(along))), np.zeros(3)], 1)
    R[:, 2] = cross(R[:, 0], R[:, 1])
    R = R @ np.stack([h["F"], h["N"], h["T"]], 1).T
    f = PE.Fig()
    f.fingers("r", *PE._told(row))
    M, t = f.at("f23_r")
    return np.asarray(tip) - R @ (M @ g.tail[g.i["f23_r"]] + t - g.H("hand_r")), R


LEFT = np.array([0, 0, -12.0, 7.0, 0, 4.0, 0, 0, 0])      # how the left arm hangs meanwhile (added to person.HANG): the hand before the left thigh, or its fingertips show between the legs, lit by the lamp


def six(t):
    """The day's last small thing: they shut the laptop, look up at the line that runs on by itself, and put out the lamp."""
    T = t - PE.LAMP_AT + PRESS
    L_ = _lamp_state(max(T, 0.0))
    feet = {"f" + s: np.array([*THERE[s][:2], 0, THERE[s][2], 0, 3.0]) for s in "rl"}
    b = math.sin(TAU * t / 3.9)
    # bent to it a little, the weight on the right foot; then easy again, a hand still on the lid
    A = dict(p=np.array([0.592, -2.318, STAND_Z - 0.030, -36.0, 10.0, -1.0]), sp=np.array([17.0 - 0.9 * b, 2.0, -34.0]), nk=np.zeros(3),
             ar=PE.HANG["r"].copy(), al=PE.HANG["l"] + LEFT + [b, 0, 0, 0, 0, 0, 0, 0, 0], hr=L_["hr"], hl=L_["hl"], **feet)
    E = dict(A, p=np.array([0.578, -2.320, STAND_Z - 0.022, -34.0, 8.0, -1.4]), sp=np.array([14.0 - 0.9 * b, 2.0, -33.0]))
    S = _to(A, E, smooth(t, 147.0, 148.0))
    w = smooth(T, 1.30, 2.40)
    S = _to(S, L_, {"": w, "fr": 1.0 if T >= 2.31 else 0.0, "fl": 1.0 if T >= 2.31 else 0.0})
    if T < 2.31:
        S["fr"][2], S["fr"][4] = 0.0007 * smooth(T, 1.75, 2.31), -2.973 * smooth(T, 1.75, 2.31)          # (the heel goes a little as they lean over)
    look = np.array([1.15, -2.27, 1.72])
    line = np.array([2.6 + 0.35 * math.sin(t * 0.8), 0.75, 3.6])
    if w < 1:
        nk = _see(S, (look, 0.80, 1.0), (line, 0.80, smooth(t, 147.25, 147.95)), (SWITCH, 0.62, smooth(t, 148.75, 149.35)))
        S["nk"] = nk + (L_["nk"] - nk) * smooth(T, 1.7, 2.5)
    S = _down_to(S, 0.996)
    W0, R0, row0 = _on_lid(lid(t))
    k = smooth(T, 1.56, 2.63)
    f = _build(dict(S, hr=row0))
    if k <= 0:
        f.arm("r", W0, R0, ELBOW)
    else:
        W1, R1 = _on_lamp(T)
        q = soft(k, 0.10, 0.85)
        f = _build(dict(S, hr=row0 * (1 - q) + _hand(POINT, POINT_THUMB, 0, POINT_LAY, POINT_NEAR) * q))
        way = W0 * (1 - k) + W1 * k + np.array([-0.045, -0.035, 0.06]) * math.sin(math.pi * k)
        f.arm("r", way, mat(slerp(quat(R0), quat(R1), smooth(k, 0.05, 0.95))), ELBOW)
    six.last = f
    c = soft(t, 149.1, 149.9)
    return f.done([("end", 150.10, 1 - c), ("end", t, c), *PE.evened(t)])


# --------------------------------------------------------------------------
def act(t):
    if 115.0 <= t < 120.3:
        return card(t)
    if 120.3 <= t < 134.0:
        return send(t)
    if 134.0 <= t < PE.LAMP_AT - 0.03:
        return six(t)
    return None
