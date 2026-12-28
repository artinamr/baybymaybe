"""
THE FILM'S CLOCK. Everything in the film is a function of t, in seconds of
film. One scalar, phase(t), is how far the old line's belt has run (metres):
the wheel, the gears, the line shaft and every belt turn with it.
"""
import numpy as np

FPS = 30
CH = {
    "open": (0.0, 14.0),
    "website": (14.0, 29.0),
    "inbox": (29.0, 44.0),
    "admin": (44.0, 58.0),
    "followup": (58.0, 68.0),
    "you": (68.0, 79.0),
    "turn": (79.0, 98.0),
    "new-website": (98.0, 108.0),
    "new-ai": (108.0, 120.0),
    "new-platform": (120.0, 131.0),
    "new-followup": (131.0, 143.0),
    "new-you": (143.0, 156.0),
    "end": (156.0, 160.0),
}
END = 160.0

# --- where the stations stand along the line (x, metres) ----------------------
LINE_Y = 0.75
DECK = 0.9       # the old deck; the new floor is laid at the same height
BELT = 2.2       # the old belt's top; a tile stands on it, its middle at RIDE
RIDE = BELT + 0.27

PITCH = 1.10     # between tiles on the old line
PHONE_X = -20.0
FORECOURT = (-32.0, -20.7)
INBOX_X = -9.0
WHEEL = (0.0, -1.6, DECK + 1.25)   # the helm's hub: the person stands on its near side, back to us
PRESS_X = (7.5, 13.0, 18.5)
RAMP = (21.2, 27.4, 4.7)           # from x, to x, up to this belt height
NEW_RIDE = 3.62  # the new line runs overhead: the middle of a tile on it

# --- the old line's stops at the presses: Sam is under press 1, 2, 3 ----------
STOPS = [(46.0, 47.9), (49.5, 51.4), (53.0, 56.2)]
STAMPS = [46.75, 50.25, 53.75, 55.25]   # the blow lands (the last one is PAID)
LET_GO = 81.0    # hands off the wheel
STILL = 84.6     # it has run down


def _seg(t, a, b):
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return u * u * u * (u * (u * 6 - 15) + 10)


def phase(t):
    """How far the old belt has run by t (metres), smooth, never backwards."""
    t = np.asarray(t, float)
    v = 1.0
    p = v * np.minimum(t, 44.0)
    p = p + 14.85 * _seg(t, 44.0 - 1.2, STOPS[0][0])          # to press 1
    p = p + 5.5 * _seg(t, STOPS[0][1], STOPS[1][0])
    p = p + 5.5 * _seg(t, STOPS[1][1], STOPS[2][0])
    # and away again: briskly up the ramp, then at the pace of the person at the wheel
    u = t - STOPS[2][1]
    run = _ramp(u, 0.0, 1.2) * 1.9 - _ramp(u, 4.4, 6.2) * 0.9
    w = np.clip(t - LET_GO, 0, STILL - LET_GO)
    d = STILL - LET_GO
    coast = w - w * w / d + w ** 3 / (3 * d * d)
    full = _ramp(LET_GO - STOPS[2][1], 0.0, 1.2) * 1.9 - _ramp(LET_GO - STOPS[2][1], 4.4, 6.2) * 0.9
    return p + np.where(t < LET_GO, run, full + coast)


def _ramp(u, a, b):
    """The distance run by a speed that rises evenly from 0 to 1 between a and b."""
    u = np.asarray(u, float)
    k = np.clip(u - a, 0, b - a)
    return k * k / (2 * (b - a)) + np.clip(u - b, 0, None)


def wheel(t):
    """
    The helm's turn (radians, clockwise as we see it): the person's own steady
    pace, whatever the machines do with it; hands off at LET_GO, then it runs down.
    """
    t = np.asarray(t, float)
    d = STILL - LET_GO
    w = np.clip(t - LET_GO, 0, d)
    return 0.94 * (np.minimum(t, LET_GO) + w - w * w / d + w ** 3 / (3 * d * d))


# --- the film's own time of day (hours after the first midnight) -------------
PILE = (33.95, 39.3)     # emails come down on Sam's, all night
SLIDE = 40.25            # eleven of them go
REWIND = (92.0, 96.5)    # the turn: the clock goes back


def _s5(u):
    u = np.clip(u, 0, 1)
    return u * u * u * (u * (u * 6 - 15) + 10)


def _night(t):
    """How far through the night's pile we are (0..1): slow, then a flood, then slow."""
    return _s5((np.asarray(t, float) - PILE[0]) / (PILE[1] - PILE[0]))


def hours(t):
    t = float(t)
    if t < 32.35:
        return 19 + (24 + 16 * max(0.0, t) / 32.35) / 60
    if t < PILE[0]:
        return 19 + 40 / 60
    if t < 44.0:
        return 19 + 40 / 60 + (13 + 33 / 60) * float(_night(t))
    if t < 58.0:
        return 33.217 + (t - 44) / 14 * 6.2
    if t < REWIND[0]:
        return 47 + 47 / 60
    if t < REWIND[1]:
        return 47 + 47 / 60 + (19 + 38 / 60 - 47 - 47 / 60) * float(_s5((t - REWIND[0]) / (REWIND[1] - REWIND[0])))
    return 19 + 38 / 60
