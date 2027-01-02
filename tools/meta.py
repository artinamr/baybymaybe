"""
What the picture alone can't say, for the player: python tools/meta.py <out.json> [step]
(the map from scroll to film time, what must stay in view, the lamp, the parts you can point at, the camera)
"""
import json, math, os, sys
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules[k] = MagicMock()
import numpy as np
import camera as CAM
import cards as K
import crowd as CR
import flow as FL
import newline as NL
import sam as SM
import timeline as TM

END = TM.END
r4 = lambda v: [round(float(x), 5) for x in v]


def basis(t):
    e, l, f = CAM.at(t)
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r)
    return e, r, np.cross(r, d), d, f


def see(P, t):
    """0..1 across and down, and the depth."""
    e, r, u, d, f = basis(t)
    q = np.asarray(P, float).reshape(-1, 3) - e
    z = q @ d
    k = math.tan(math.radians(f) / 2)
    return np.stack([0.5 + 0.5 * (q @ r) / np.maximum(z, 1e-3) / k, 0.5 - 0.5 * (q @ u) / np.maximum(z, 1e-3) / (k * 9 / 16), z], -1)


def quat(R):
    """A turn as x, y, z, w."""
    m = R
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2
        q = [0, 0, 0, (m[k, j] - m[j, k]) / s]
        q[i], q[j], q[k] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s
    return np.array(q)


def camera(per=60):
    """
    (A key for every picture, also of the way in, and one before it: the presses' blows shake the camera eight times a second,
    and with twenty keys a second read as cubics the page was up to 13 points of 1920 off in them. Six decimals of time.)
    """
    out, last = [], None
    for k in range(-4 * per - 1, round(END * per) + 1):
        t = k / per
        e, r, u, d, f = basis(t)
        q = quat(np.stack([r, u, -d], 1))
        if last is not None and q @ last < 0: q = -q
        last = q
        v = 2 * math.degrees(math.atan(math.tan(math.radians(f) / 2) * 9 / 16))
        out.append([round(t, 6), *[round(float(x), 7) for x in (*e, *q)], round(v, 4)])
    return out


# What a narrow window must keep: (from, to, the place or a function of t)
def nsam(t): return np.array(NL.sam_at(t)[0], float).ravel()[:3]
def osam(t): return np.array(SM.at(t)[0], float)
mid = lambda k: np.mean(NL.AREAS[k], 0)
def tray(t): return mid("shelf") - [0, 0, NL.tray(t)]
# The first machine's sign: its is the longest word of the three.
SIGN = (7.41, -0.9, 6.0)
# By night: the lights that think, then the answer with her card under it, then her card alone, down on the owner's tray.
NIGHT = [[113.5, 0.555, 0.40], [113.8, 0.53, 0.42], [114.1, 0.47, 0.45], [114.4, 0.435, 0.46], [114.7, 0.435, 0.46], [115.2, 0.435, 0.46], [115.9, 0.445, 0.46], [116.15, 0.47, 0.48], [116.5, 0.60, 0.55],
         [116.8, 0.595, 0.62], [117.05, 0.575, 0.65]]
# Lists instead of a place: [t, across, down] in the picture itself. A phone held upright sees two fifths of it, and there it must see
# - the page that won't load, and then whoever gives up, whole while it is their turn: Sione, Simon (the stop, with Oscar's name beside), Isla and Matiu, Kiri and Blake;
#   Sam's tile comes into it by itself (python tools/phonenames.py 20 26 0.1 prints who stands where across the picture);
GATE = [[20.5, 0.672, 0.366], [20.8, 0.662, 0.255], [21.1, 0.645, 0.225], [21.4, 0.636, 0.296], [21.78, 0.655, 0.377], [22.0, 0.642, 0.409], [22.25, 0.607, 0.433], [22.5, 0.579, 0.45],
        [22.8, 0.57, 0.463], [23.05, 0.563, 0.471], [23.4, 0.53, 0.48], [23.7, 0.515, 0.479], [24.0, 0.52, 0.477], [24.3, 0.54, 0.476], [24.6, 0.555, 0.485], [24.9, 0.547, 0.513]]
# - the pile with its badge, the time on the board and the clock;
PILE = [[33.4, 0.66, 0.5], [34.0, 0.66, 0.6], [34.5, 0.652, 0.6], [35.0, 0.628, 0.55], [36.0, 0.628, 0.5], [36.6, 0.612, 0.45], [37.3, 0.597, 0.42], [38.2, 0.587, 0.4], [39.4, 0.585, 0.4],
        [40.9, 0.583, 0.42], [41.5, 0.572, 0.5], [42.0, 0.565, 0.55], [42.5, 0.555, 0.56], [43.0, 0.525, 0.56], [43.5, 0.44, 0.54], [44.0, 0.385, 0.52], [44.5, 0.455, 0.53], [45.0, 0.62, 0.6],
        [45.5, 0.765, 0.6], [45.8, 0.775, 0.52]]
# - the owner with the whole of the question they answer ("Answered 8:05am");
ANSWERED = [[117.4, 0.5, 0.62], [117.8, 0.475, 0.62], [118.3, 0.475, 0.62], [118.6, 0.4, 0.6], [118.9, 0.36, 0.56], [119.3, 0.4, 0.48], [119.8, 0.5, 0.43], [120.4, 0.6, 0.41]]
# - the invoice, paid, beside the quote, and then over to the tree;
PAID = [[127.4, 0.74, 0.3], [127.9, 0.774, 0.312], [128.7, 0.77, 0.346], [129.3, 0.745, 0.366], [129.8, 0.726, 0.37], [130.3, 0.62, 0.36], [131.0, 0.605, 0.34], [131.7, 0.605, 0.33]]
# - and the deck under the tree, while the year goes by.
YEAR = [[135.4, 0.585, 0.33], [136.0, 0.57, 0.45], [136.6, 0.525, 0.56], [137.2, 0.5, 0.58], [138.4, 0.495, 0.58], [139.0, 0.53, 0.48], [139.5, 0.545, 0.38], [140.0, 0.55, 0.32]]
FOCUS = [
    (0, 9.4, (0, 6, 7)), (11.4, 14.8, osam), (16, 20.1, (-20.5, 0.75, 4.5)), GATE, (25.4, 26.6, osam), (29.4, 32.4, osam), PILE, (46, 47.9, SIGN), (48.5, 64, osam), (65.5, 68, osam),
    (72, 95, (0, -1.6, 3)), (95.6, 98.6, (0, 6, 5)), (100, 106, nsam), (108.4, 112.6, tuple(mid("reply"))), NIGHT, ANSWERED,
    (121.1, 122.6, tuple(mid("booking"))), (124.4, 125.8, tuple(mid("quote"))), PAID, (132.4, 134.9, tuple(mid("followup"))), YEAR, (140.4, 141, tuple(mid("followup"))), (145.4, 150.8, (0.45, -2.2, 2.1)), (153.6, 156.5, (0, 13, 5)), (157.2, 160, (0, 13, 3.4)),
]


def focus():
    out = []
    for one in FOCUS:
        if isinstance(one, list):
            out += one
            continue
        a, b, p = one
        for t in np.arange(a, b + 0.01, 0.5):
            s = see(p(t) if callable(p) else p, t)[0]
            if s[2] > 0.2: out.append([round(float(t), 2), round(float(np.clip(s[0], 0.12, 0.88)), 4), round(float(np.clip(s[1], 0.15, 0.85)), 4)])
    assert all(a[0] < b[0] for a, b in zip(out, out[1:])), "what a narrow window must keep: not in order"
    return out


PARTS = [
    ("site", "site", 99.6, 102.2), ("reply", "reply", 107.4, 113.4), ("shelf", lambda t: np.array(NL.AREAS["shelf"]) - [0, 0, NL.tray(t)], 114.4, 117.0), ("booking", "booking", 119.4, 130.4), ("quote", "quote", 121.4, 130.8),
    ("invoice", "invoice", 124.6, 131.0), ("followup", "followup", 131.6, 141.2),
]


def box(x0, x1, y, z0, z1):
    return np.array([(x, y, z) for x in (x0, x1) for z in (z0, z1)], float)


# The old works, as boxes in the hall (a function of t where it moves).
_land = np.sort(FL.Night(*[np.zeros(FL.N)] * 3).land)
def tower(t):
    """The pile in the in-tray, as high as it is at t."""
    n = float(np.interp(t, _land, np.arange(len(_land)))) - FL.SLIDERS * float(TM._s5((t - TM.SLIDE - 0.3) / 0.9))
    return box(-9.6, -7.7, 0.35, 1.0, FL.TRAY + FL.DZ * n + 0.25)
OLD = [
    ("phone", box(-22.9, -17.6, 0.0, 0.9, 11.2), 16.4, 26.4), ("inbox", tower, 33.2, 42.6),
    ("admin", box(5.9, 9.1, -0.4, 0.9, 8.4), 45.0, 48.0), ("admin", box(11.4, 14.6, -0.4, 0.9, 8.4), 48.9, 51.6), ("admin", box(16.9, 20.1, -0.4, 0.9, 8.4), 52.4, 56.6),
    ("ending", box(24.4, 28.6, 0.75, 3.4, 5.9), 58.8, 63.6), ("owner", box(-0.75, 0.75, -2.0, 0.9, 2.75), 72.6, 81.0),
    ("you", box(-0.7, 0.75, -2.3, 0.9, 2.7), 96.8, 99.0), ("you", box(-0.7, 0.75, -2.3, 0.9, 2.7), 145.0, 151.0),
]


def spots():
    out = []
    for part, area, a, b in OLD + PARTS:
        keys = []
        for t in np.arange(a, b + 0.01, 0.25):
            s = see(NL.AREAS[area] if isinstance(area, str) else area(t) if callable(area) else area, t)
            if (s[:, 2] < 0.1).any(): continue
            x0, y0, x1, y1 = *np.clip(s[:, :2].min(0), -0.2, 1.2), *np.clip(s[:, :2].max(0), -0.2, 1.2)
            if x1 - x0 > 0.02 and y1 - y0 > 0.02: keys.append([round(float(t), 2), *r4((x0, y0, x1, y1))])
        if keys: out.append(dict(part=part, keys=keys))
    return out


def counts():
    """When each of a thing happens, for the sound and the numbers on the page."""
    r = lambda v: [round(float(x), 2) for x in sorted(v)]
    c = CR.Crowd()
    return dict(page=[round(16.2 + i, 2) for i in range(10)], website=r(c.off[c.go]), mail=r(_land[1:]), followup=r([*FL.ends().when, SM.DROP]), undo=[89.72, 90.20, 90.68, 91.16])


def main():
    out = sys.argv[1]
    m = dict(
        map=[[K.SPANS[c][0], TM.CH[c][0]] for c in TM.CH] + [[29.6, END]],
        focus=focus(),
        lamp=[[0, 1], [82, 1], [86, 0.7], [90, 0.2], [93, 0], [160, 0]],            # (none by day, nor at twelve past three)
        dust=[[0, 1], [88, 1], [92, 0.5], [98, 0.35], [150, 0.35], [153, 0.8], [160, 0.6]],
        parallax=[[0, 1], [160, 1]],
        creep=[[0, 1], [160, 1]],
        spots=spots(),
        paper=[29.15, 29.6],
        depth=dict(near=0.7, far=90.0, curve="log"),
        counts=counts(),
        # The start screen: how far the lamp swings (degrees), where its light falls in the picture, what it hangs from, the camera.
        door=dict(reach=16, focus=[0.6, 0.42], lamp=dict(pivot=[0, -2.3, 19.0], hang=11.5), camera=dict(eye=[5.4, -15.6, 2.1], at=[-3.6, 1.3, 4.75], across=53)),
        camera=camera(), up="z")
    json.dump(m, open(out, "w"), separators=(",", ":"))
    print(out, round(os.path.getsize(out) / 1024), "KB", {k: len(v) for k, v in m.items() if hasattr(v, "__len__")})


if __name__ == "__main__":
    main()
