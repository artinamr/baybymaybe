"""
THE CAMERA: one unbroken move through the whole film. Keys are places it has
to be at given moments, joined by one smooth curve that never overshoots a
key (monotone cubic), so it never stops dead and never swings past.
"""
import math

import numpy as np

import lib as L
import sam as SM
import timeline as TM

K = []


def key(t, eye, at, fov):
    K.append((t, *eye, *at, fov))


def sam(t):
    return SM.at(t)[0]


def rel(t, eye, at, fov, follow=sam):
    """A key measured from Sam's tile."""
    p = follow(t)
    key(t, p + np.array(eye, float), p + np.array(at, float), fov)


PIN = {}


def pin(t, eye, at, fov, speed):
    """A key that is passed at a given speed (seven numbers a second), so that the film beyond it is what it was to the last digit."""
    key(t, eye, at, fov)
    PIN[t] = speed


def way(t, eye, az, el, fov):
    """A key by which way it looks: degrees from down the line (+X) towards the wall, degrees up."""
    a, u = math.radians(az), math.tan(math.radians(el))
    key(t, eye, (eye[0] + 5 * math.cos(a), eye[1] + 5 * math.sin(a), eye[2] + 5 * u), fov)


# --- the open -----------------------------------------------------------------
# Before it starts: the start screen's picture (door.py). Then up over the wheel, to the board.
key(-4.0, (5.4, -15.6, 2.1), (-3.6, 1.3, 4.75), 53)
key(-3.1, (4.9, -12.9, 4.1), (-3.4, 3.4, 6.1), 51.5)
key(-2.0, (2.3, -0.9, 10.4), (-2.6, 12.7, 11.3), 46)
key(0.0, (-3.1, 8.6, 12.62), (-2.9, 12.7, 12.72), 40)
key(1.2, (-2.3, 8.0, 12.60), (-2.0, 12.7, 12.72), 41)
key(3.4, (-1.9, -3.5, 11.4), (-0.7, 12.7, 12.0), 46)
key(6.6, (0.0, -23.2, 4.9), (0, 6.0, 7.3), 52)
key(9.0, (-0.4, -24.6, 4.2), (-0.3, 6.0, 6.7), 52)
key(10.6, (-17.0, -17.0, 3.0), (-22.0, 0.0, 4.0), 53)
key(12.0, (-33.2, -6.6, 2.75), (-36.6, 0.75, 2.6), 46)
rel(13.2, (0.75, -3.45, 0.42), (0.10, 0, 0.30), 42)
rel(14.6, (-0.2, -3.7, 0.60), (0.55, 0, 0.32), 44)
# --- the slow page --------------------------------------------------------------
# (Back from the one tile until the whole phone it is waiting for stands in the picture, then up over the hundred.)
key(16.9, (-45.8, -8.7, 3.3), (-24.2, 1.0, 6.8), 56)
# Down behind the hundred to the lip of the platform, as low as they stand, before the first of them goes. They turn round,
# come up to us and go down past us, one after another and then two at a time, always the one that leaves in the middle and
# near; the page stays to the right of the words. The last two go over beside the ones who stay. Then in, on to the bare
# boards: Sam, at the edge of them, waiting. (Pinned at both ends: before 18 s and after 27.5 the film is what it was.)
PIN[16.9] = (0, -1.17435, 0.17334, 0, 0, 0, 0)
pin(18.4, (-44.90923, -10.03728, 4.67194), (-24.37312, 1.0, 6.49587), 56, (1.08892, -0.66002, 1.14398, -0.20171, 0, -0.35338, 0))
way(19.36, (-40.1, -8.9, 4.45), 33, 5.2, 56)
way(20.02, (-34.0, -7.2, 3.62), 38.5, 4.2, 57)
way(20.80, (-28.9, -5.2, 2.80), 48, 1.4, 56)
way(21.70, (-26.9, -4.55, 2.55), 58, 0.2, 56)
way(22.47, (-25.1, -4.6, 2.60), 73, -1.2, 58)
way(23.32, (-23.1, -4.5, 2.70), 102, -2.8, 58)
way(24.40, (-21.7, -4.5, 2.82), 141, -4.2, 54)
way(24.96, (-22.0, -3.35, 2.84), 140, -3.6, 44.5)
way(25.34, (-22.6, -2.65, 2.82), 138, -3.4, 43)
way(26.31, (-23.1, -4.65, 3.25), 104.5, -4.6, 59)
pin(27.08, (-22.30209, -6.5638, 3.40449), (-20.61192, 0.526, 2.7244), 49.45067, (2.00483, -0.5425, 0.03166, 1.8623, 0.17143, 0.09433, -1.98095))
PIN[28.2] = (2.63583, 0, 0.13184, 1.9392, 0, 0.2462, 0)
key(28.2, (-18.6, -6.9, 3.5), (-18.8, 0.75, 2.9), 48)
# --- the inbox -------------------------------------------------------------------
# (Sam's keeps to the right of the words: up the climb, over the top, and all the way down.)
rel(29.6, (0.9, -6.4, 0.9), (0.40, 0, 0.35), 48)
rel(31.0, (1.0, -6.6, 0.8), (0.12, 0, 0.0), 50)
rel(32.1, (0.7, -6.5, 0.7), (-0.42, 0, -0.30), 50)
for _t in (32.5, 32.75, 33.0, 33.25, 33.5, 33.75):
    # Down with it. The camera lands a moment after the tile does.
    _u = (_t - 32.36) / 1.66
    _u = _u ** 3 * (_u * (_u * 6 - 15) + 10)
    key(_t, (-9.36 - 0.04 * _u, -6.5, 10.45 - 7.35 * _u), (-10.35 + 0.75 * _u, 0.75, 9.35 - 6.60 * _u), 50 - 3 * _u)
key(34.3, (-9.4, -6.5, 3.1), (-9.6, 0.75, 2.75), 47)
key(36.2, (-9.7, -8.0, 5.9), (-9.0, 0.75, 6.0), 48)
key(38.4, (-9.6, -9.0, 9.1), (-8.55, 0.75, 9.25), 50)
key(40.3, (-9.6, -9.2, 9.4), (-8.5, 0.75, 9.35), 50)
key(41.6, (-9.58, -6.6, 4.2), (-9.30, 0.6, 3.0), 46)
key(42.4, (-9.50, -5.5, 2.75), (-9.30, 0.75, 2.45), 45)
rel(43.4, (0.3, -5.5, 0.6), (0.4, 0, 0.1), 46)
PIN[43.4] = (3.34506, 0, 0.41171, 3.61964, 0, 0.21188, 1.5546)
# --- the admin ---------------------------------------------------------------------
# The same details three times, and each time nearer. Over the owner's shoulder as they take hold; along the line beside
# Sam's to the front of the first press, square and still: its number clear of the words, its name whole, the stamp, the card.
# Then along with the card, past the name of the second, down to the height of the belt and round to look back at it, close
# enough to feel the blow. And the third from right in front of it, nearer and nearer as its stamp lifts, until PAID is all
# there is; then straight back, to its name, and away to the right with the belt that climbs.
P1, P2, P3 = TM.PRESS_X
key(44.2, (0.6, -5.6, 2.75), (0.15, 0.0, 2.5), 57)
key(45.2, (4.05, -6.9, 3.02), (4.45, 0.75, 2.98), 46)
key(46.2, (P1 - 1.11, -7.70, 3.22), (P1 - 1.11, 0.75, 3.22), 37.2)
key(47.66, (P1 - 1.10, -7.46, 3.21), (P1 - 1.10, 0.75, 3.21), 37.1)
key(47.90, (6.83, -7.65, 3.09), (6.31, 0.75, 3.15), 48.2)
key(49.13, (12.37, -6.30, 2.50), (11.43, 0.75, 2.97), 48.2)
key(50.18, (P2 + 0.75, -3.20, 2.34), (P2 - 0.545, 0.75, 2.68), 35)
key(50.98, (P2 + 0.74, -3.08, 2.33), (P2 - 0.545, 0.75, 2.67), 35)
key(51.34, (14.06, -4.04, 2.17), (12.42, 0.75, 2.61), 53.4)
key(52.27, (16.81, -5.19, 2.47), (15.42, 0.75, 2.79), 46.5)
key(53.61, (P3 + 0.10, -2.35, 2.44), (P3 - 0.34, 0.75, 2.73), 47)
key(54.5, (P3 + 0.12, -1.70, 2.46), (P3 - 0.35, 0.75, 2.72), 48)
key(55.10, (P3 + 0.14, -1.42, 2.48), (P3 - 0.32, 0.75, 2.69), 49)
key(56.10, (P3 + 0.14, -0.64, 2.55), (P3 - 0.24, 0.75, 2.555), 51)
key(56.35, (P3 + 0.10, -0.68, 2.56), (P3 - 0.26, 0.75, 2.56), 51)
key(57.15, (P3 - 0.92, -4.4, 3.36), (P3 - 0.90, 0.75, 3.34), 54)
# --- after the job ------------------------------------------------------------------
pin(58.2, (21.6, -7.6, 4.3), (22.9, 0.75, 3.9), 50, (2.02707, 0.15972, 0, 2.01654, 0, 0, -0.93444))
key(60.6, (25.4, -7.4, 5.1), (26.3, 0.75, 4.5), 48)
key(62.4, (27.6, -4.9, 5.35), (27.7, 0.75, 4.95), 46)
key(63.5, (27.8, -4.7, 5.2), (27.8, 0.75, 4.8), 46)
key(64.3, (28.0, -4.65, 4.35), (28.0, 0.6, 3.40), 46)
# (It comes to rest on its edge, among the others: a little name standing on a heap.)
key(65.7, (28.22, -3.80, 3.10), (28.24, 0.3, 2.50), 45)
key(68.0, (28.02, -4.70, 3.45), (28.02, 0.4, 2.62), 46)
# --- you -------------------------------------------------------------------------------
key(70.0, (17.0, -8.6, 7.4), (12.0, 1.8, 6.4), 52)
key(71.8, (6.2, -7.4, 5.4), (0.6, -0.4, 3.9), 50)
key(73.4, (1.5, -5.9, 2.75), (0.0, -1.0, 2.45), 48)
key(75.2, (0.5, -7.8, 2.7), (0.0, -0.8, 3.1), 48)
key(77.6, (0.0, -22.6, 4.0), (0, 6.0, 6.4), 52)
key(78.85, (0.0, -23.1, 4.05), (0, 6.0, 6.4), 52)


# --- the turn --------------------------------------------------------------------------
# In to the person's side, to the height of their hands: near enough for the fingers that open. The wheel turns on
# without them, right before us, and runs down; the lamps go. We stay with them, a head's height away. Then slowly
# round behind them, low, as the tiles tremble, until they stand small before all of it; and up through the eye of
# the storm until we look straight down on them, and back out and down to where the film began, by daylight.
# (The climb is worked out in `eye_of`.)
key(79.85, (4.2, -11.8, 3.15), (0.02, -1.25, 2.95), 49)
key(80.85, (1.98, -3.45, 2.76), (0.22, -1.86, 2.74), 42)
key(81.7, (2.12, -3.06, 2.62), (0.02, -1.84, 2.55), 44.5)
key(83.0, (2.40, -3.22, 2.42), (-0.24, -1.88, 2.30), 50)
key(84.6, (2.30, -4.25, 2.16), (-0.20, -1.50, 2.48), 52.5)
key(86.1, (1.22, -6.55, 1.88), (-0.06, -0.92, 3.08), 55.5)
key(87.6, (0.0, -7.6, 1.75), (0, -0.6, 3.6), 58)
TURN = (88.0, 95.0)     # between these the climb takes over, blended in and out
key(95.6, (0.0, -14.6, 12.4), (0, -0.6, 3.6), 62)
key(97.0, (0.0, -22.6, 5.5), (0, 4.6, 5.9), 55)
key(98.1, (0.0, -24.0, 4.5), (0, 5.8, 6.4), 52.5)


def nsam(t):
    import newline as NL

    p = np.array(NL.sam_at(t)[0], float).reshape(-1)[:3]
    return p


# --- the page that is already open ---------------------------------------------------------
# (The words stand at the upper left through all of this: each thing keeps to the right of them.)
# The slow phone's own shot again, by day: the whole phone, and nobody waiting. Then in behind Sam, through the button.
key(100.4, (-41.4, -10.6, 4.3), (-23.0, 0.9, 6.4), 56)
key(102.3, (-39.2, -10.0, 4.2), (-22.8, 0.9, 5.9), 56)
rel(103.6, (-8.4, -3.9, 1.15), (2.4, 0.1, 1.5), 55, nsam)
rel(104.6, (-3.0, -0.72, 0.38), (4.4, 0.05, 0.28), 54, nsam)
rel(105.8, (-2.45, -0.68, 0.34), (4.2, 0.3, 0.34), 53, nsam)
key(106.8, (-18.27, -3.65, 4.37), (-13.67, 1.55, 4.57), 50)
# --- the reply ------------------------------------------------------------------------------
# (The bubble starts at 40% of the width: room for the words beside it on a 16:10 screen too.)
key(108.6, (-11.42, -10.7, 4.35), (-11.42, 2.2, 4.72), 47)
key(112.4, (-11.36, -10.4, 4.35), (-11.36, 2.2, 4.70), 46)
# (Nearer, and there it waits: what is answered above, her card that asks below it, and under that the tray for what needs
# a person, all in one picture. Then down with the tray, to the height of a hand, and with the light they are there, in from
# the left. Then along with the job. The pins keep the film before and after this to the last digit what it was.)
PIN[112.4] = (0.03365, 0.16318, 0, 0.03353, 0, -0.01117, -0.32203)
pin(113.5, (-9.04247, -8.07499, 4.59626), (-9.71458, 1.49827, 4.22799), 45.47848, (3.336, 3.27724, 0.35482, 2.35212, -1.02355, -0.68765, -0.53365))
key(114.75, (-6.85, -5.70, 4.30), (-8.35, 0.80, 4.08), 46)
key(115.98, (-6.60, -5.45, 4.40), (-8.13, 0.75, 4.00), 46)
pin(117.1, (-5.40, -3.2, 2.85), (-7.22, 0.1, 2.12), 46, (0, 0.88592, -0.51698, 0.08247, 0, -0.10733, 0.87452))
key(118.4, (-5.45, -2.25, 2.47), (-7.13, 0.1, 2.05), 47)
key(119.8, (-0.9, -7.6, 3.9), (-1.4, 1.8, 4.1), 52)
# --- once --------------------------------------------------------------------------------------
# The first sheet, whole and large. One breath back: the second beside it, and under it the person whose it is to send,
# from head to foot. And slowly on back, to all three. (The words stand at the upper left, before nothing but the wall
# and the pale door.)
key(121.2, (7.35, -6.0, 4.35), (7.35, 2.35, 4.75), 50)
key(122.3, (7.55, -6.3, 4.30), (7.55, 2.35, 4.62), 51)
key(123.8, (8.75, -9.5, 3.60), (8.75, 2.35, 3.38), 58)
key(126.5, (9.0, -9.8, 3.60), (9.0, 2.35, 3.36), 58)
key(129.6, (9.5, -11.4, 4.55), (9.6, 2.35, 3.90), 62)
# --- a year on ------------------------------------------------------------------------------------
# To what is asked, with Sam's finished deck lying behind it to the right; then, without turning, forward and down until
# the deck is the picture, for the year that goes by on it (no words then); and the same way back, to the same place,
# for what comes at the end of the year.
key(132.5, (17.02, -3.95, 5.98), (22.80, 3.2, 4.38), 61.5)
key(134.9, (17.16, -3.75, 5.92), (22.92, 3.2, 4.38), 61.5)
key(136.8, (22.60, -1.95, 3.05), (28.20, 3.3, 1.62), 56)
key(138.4, (23.00, -1.70, 2.88), (28.35, 3.3, 1.50), 56)
key(140.3, (17.16, -3.75, 5.92), (22.92, 3.2, 4.38), 61.5)
key(142.0, (17.02, -3.95, 5.98), (22.80, 3.2, 4.38), 61.5)
# --- six o'clock --------------------------------------------------------------------------------------
# (Along the tray, where nothing is left, to them: from behind, and so far to the side that one sees what their hand does.)
key(143.3, (13.7, -7.0, 4.75), (11.9, 2.2, 4.05), 57)
key(144.6, (7.4, -8.0, 3.35), (3.7, -0.5, 2.75), 48)
key(146.0, (2.15, -7.0, 2.42), (0.52, -2.2, 1.86), 45)
key(149.9, (1.85, -6.5, 2.35), (0.42, -2.2, 1.84), 45)
# (Back, until the clock, the door, the evening and the one thing that is still answering stand in the picture.)
key(151.3, (1.35, -8.2, 2.5), (0.15, -1.6, 2.30), 47)
key(154.6, (0.0, -23.4, 4.1), (0.0, 6.0, 6.1), 52)
# Out after them, low, under the line: it slides off the top of the picture, and what is left is
# the person, the door and the evening.
key(158.6, (0.20, -2.6, 1.86), (0.16, 12.0, 3.35), 45)
key(160.0, (0.60, 2.6, 1.80), (0.52, 16.0, 3.35), 43)      # (a step to the right: the sun stands clear of their shoulder)


def _tan(T, V):
    """Fritsch and Butland's monotone tangents, for keys at uneven times."""
    h = np.diff(T)[:, None]
    d = np.diff(V, axis=0) / h
    m = np.zeros_like(V)
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    a, b = d[:-1], d[1:]
    with np.errstate(divide="ignore", invalid="ignore"):
        q = (w1 + w2) / (w1 / a + w2 / b)
    m[1:-1] = np.where(a * b > 0, np.nan_to_num(q), 0.0)
    return m


def build():
    A = np.array(sorted(K))
    M = _tan(A[:, 0], A[:, 1:])
    for t, v in PIN.items():
        M[np.flatnonzero(A[:, 0] == t)[0]] = v
    return A[:, 0], A[:, 1:], M


T_, V_, M_ = build()


def raw(t):
    t = min(max(t, T_[0]), T_[-1])
    i = min(max(int(np.searchsorted(T_, t, "right")) - 1, 0), len(T_) - 2)
    h = T_[i + 1] - T_[i]
    u = (t - T_[i]) / h
    u2, u3 = u * u, u * u * u
    return (2 * u3 - 3 * u2 + 1) * V_[i] + (u3 - 2 * u2 + u) * h * M_[i] + (3 * u2 - 2 * u3) * V_[i + 1] + (u3 - u2) * h * M_[i + 1]


# A heavy camera: the keyed path, seen through a short window that rounds what corners are left.
_W = np.linspace(-0.42, 0.42, 15)
_G = np.exp(-((_W / 0.20) ** 2))
_G /= _G.sum()


def _s5(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def _ss(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


PERSON = np.array([0.0, -2.30, 2.25])


def eye_of(t):
    """The climb: once round the person and up through the eye, until we look straight down."""
    u = (t - 87.6) / (91.8 - 87.6)
    go = _ss(u)
    k = _s5(u)
    # round: a whole turn, with the wind
    th = math.radians(-90 + 360 * _s5((t - 88.0) / (93.2 - 88.0)))
    # out: near at first, drawn in over them at the top
    r = 5.3 + 0.5 * math.sin(math.pi * go) - 4.95 * _s5((t - 89.0) / (91.9 - 89.0))
    z = 1.75 + 14.9 * _s5((t - 87.9) / (92.4 - 87.9))
    # and away again, backwards and down
    b = _s5((t - 92.9) / (96.6 - 92.9))
    r = r + 21.0 * b * b
    z = z - 10.5 * b
    eye = np.array([PERSON[0] + r * math.cos(th), PERSON[1] + r * math.sin(th), z])
    # looking up at first, then at them, then at their feet
    look = PERSON + np.array([0, 0, 1.4 * (1 - _ss((t - 87.8) / 1.6)) - 1.0 * _ss((t - 90.6) / 1.4)])
    look = look + np.array([0.0, 3.0 * b, 2.6 * b])
    fov = 58 + 26 * _ss((t - 88.0) / 3.4) - 24 * _ss((t - 93.2) / 3.0)
    return np.array([*eye, *look, fov])


HIT = (1.0, 1.15, 1.1, 1.35)        # how hard each blow is felt


def shock(t):
    """What the blows of the presses do to whoever stands beside them: a thump up through the deck, gone in a third of a second."""
    v = np.zeros(7)
    for ts, k in zip(TM.STAMPS, HIT):
        u = t - ts
        if 0 < u < 0.7:
            a = k * math.exp(-u / 0.105) * math.sin(2 * math.pi * 8.0 * u)
            b = k * math.exp(-u / 0.17) * math.sin(2 * math.pi * 4.3 * u)
            v += np.array([0.0010 * b, 0, -0.0065 * a, 0.004 * b, 0, 0.0125 * a + 0.004 * b, 0])
    return v


def at(t):
    """eye, look-at, field of view."""
    v = sum(g * raw(t + w) for w, g in zip(_W, _G)) + shock(t)
    if TURN[0] - 0.6 < t < TURN[1] + 1.4:
        k = _s5((t - (TURN[0] - 0.6)) / 1.5) * (1 - _s5((t - (TURN[1] - 0.6)) / 2.0))
        if k > 0:
            v = v + (eye_of(t) - v) * k
    return v[0:3], v[3:6], float(v[6])
