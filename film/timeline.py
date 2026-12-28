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


# --- the way in: the picture behind the title stands still; then the wheel gives, and all of it runs ---
START = -4.0
GIVE = 1.3158    # seconds until it runs at its own pace (at rest the helm stands with two handles up, at half past ten and half past one)


def run(t):
    """The seconds the works have run: t, but at rest until START and coming up to speed from there."""
    t = np.asarray(t, float)
    u = np.clip((t - START) / GIVE, 0, 1)
    return np.where(u < 1, START + GIVE / 2 + GIVE * (u ** 3 - u ** 4 / 2), t)


def phase(t):
    """How far the old belt has run by t (metres), smooth, never backwards."""
    t = np.asarray(t, float)
    p = np.minimum(run(t), 44.0)
    p = p + 14.85 * _seg(t, 44.0 - 1.2, STOPS[0][0])          # to press 1
    p = p + 5.5 * _seg(t, STOPS[0][1], STOPS[1][0])
    p = p + 5.5 * _seg(t, STOPS[1][1], STOPS[2][0])
    # and away again: briskly up the ramp, then at the pace of the person at the wheel
    u = t - STOPS[2][1]
    away = _ramp(u, 0.0, 1.2) * 1.9 - _ramp(u, 4.4, 6.2) * 0.9
    w = np.clip(t - LET_GO, 0, STILL - LET_GO)
    d = STILL - LET_GO
    coast = w - w * w / d + w ** 3 / (3 * d * d)
    full = _ramp(LET_GO - STOPS[2][1], 0.0, 1.2) * 1.9 - _ramp(LET_GO - STOPS[2][1], 4.4, 6.2) * 0.9
    return p + np.where(t < LET_GO, away, full + coast)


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
    return 0.94 * (np.minimum(run(t), LET_GO) + w - w * w / d + w ** 3 / (3 * d * d))


# --- the film's own time of day (hours after the first midnight) -------------
PILE = (33.95, 39.3)     # emails come down on Sam's, all night
SLIDE = 40.25            # eleven of them go
REWIND = (90.4, 95.9)    # the turn: the clock goes back


def _s5(u):
    u = np.clip(u, 0, 1)
    return u * u * u * (u * (u * 6 - 15) + 10)


def _night(t):
    """How far through the night's pile we are (0..1): slow, then a flood, then slow."""
    return _s5((np.asarray(t, float) - PILE[0]) / (PILE[1] - PILE[0]))


def _sweep(u, a=0.22, b=0.30):
    """0 to 1 at an even pace, eased in over the first a of it and out over the last b."""
    u = np.clip(u, 0, 1)
    k = 1 / (1 - (a + b) / 2)
    i = np.where(u < a, a * ((u / a) ** 3 - (u / a) ** 4 / 2), u - a / 2)
    w = np.clip((u - (1 - b)) / b, 0, 1)
    return k * np.where(u > 1 - b, (1 - b - a / 2) + b * (w - w ** 3 + w ** 4 / 2), i)


# The evening, minute by minute: (film time, minutes after 7 o'clock).
_EVENING = [(START, 32.0), (9.0, 36.0), (12.2, 38.0), (27.2, 39.0), (32.6, 40.0), (PILE[0], 40.8)]
_MORNING = 14 * 60 + 13.02          # (9:13)


def hours(t):
    """What the hall's clock says: hours from the first midnight. The wall clock and the board both read it here."""
    t = float(t)
    if t < PILE[0]:
        a, b = zip(*_EVENING)
        return 19 + float(np.interp(t, a, b)) / 60
    if t < 44.0:
        m0 = _EVENING[-1][1]
        return 19 + (m0 + (_MORNING - m0) * float(_sweep((t - PILE[0]) / (PILE[1] - PILE[0]))) + 0.35 * max(0.0, t - PILE[1])) / 60
    if t < 58.0:
        return 33.25 + (t - 44) / 14 * 6.2
    if t < REWIND[0]:
        return 47 + 47.02 / 60
    if t < REWIND[1]:
        return 47 + 47.02 / 60 + (19 + 38.02 / 60 - 23 - 47.02 / 60) * float(_s5((t - REWIND[0]) / (REWIND[1] - REWIND[0])))
    return 43 + 38.02 / 60
