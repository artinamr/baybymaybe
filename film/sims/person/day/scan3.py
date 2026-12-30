"""Ways to the card, judged by the outline of the body: when anything is first seen, and how much of it is then there at once."""
import sys, itertools
from plan import *
import byday as BD
TO = BD.CARD
ts = np.arange(116.30, 118.45, 0.025)
views = [View(cam_of(float(t)), 1600, 900) for t in ts]
# points of an outline round the pelvis: how high, how far to the side, how far ahead
PTS = np.array([(z, s, f) for z, s, f in [(2.68, 0, .05), (2.60, .09, .05), (2.60, -.09, .05), (2.50, .09, .05), (2.50, -.09, .05), (2.32, .23, .02), (2.32, -.23, .02), (2.15, .24, .0), (2.15, -.24, .0), (2.0, .26, .08), (2.0, -.26, .08),
                                    (1.85, .27, .12), (1.85, -.27, .12), (1.75, .27, .2), (1.75, -.27, .2), (1.75, .27, -.2), (1.75, -.27, -.2), (1.5, .15, .1), (1.5, -.15, .1)]])
class W2(BD.Way):
    def __init__(self, pace, brake, end, turn, a, b):
        self.v, (self.t0, self.t1) = pace, brake
        d = np.arange(-0.8, 6.0, 0.005)
        u = np.clip((d - a) / (b - a), 0, 1)
        yaw = turn * u * u * (3 - 2 * u)
        go = np.stack([-np.sin(np.radians(yaw)), np.cos(np.radians(yaw))], 1)
        s = np.concatenate([[[0.0, 0.0]], np.cumsum((go[1:] + go[:-1]) / 2 * 0.005, 0)])
        s -= np.array([np.interp(0.0, d, s[:, i]) for i in (0, 1)])
        self.d, self.yaw, self.p = d, yaw, np.asarray(end, float) - s
R = []
for v, t0, w, turn, a, b in itertools.product((1.25, 1.3, 1.35), (2.20, 2.25, 2.30), (0.70, 0.80), (-80, -95, -110, -125, -140), (-0.25, -0.15, 0.0), (0.9, 1.1, 1.3, 1.6)):
    if t0 + w > 3.06:
        continue
    W = W2(v, (t0, t0 + w), (0.390, -2.325), float(turn), a, b)
    st = np.array([W.at(W.before(float(t) - 118 + BD.PRESS)) for t in ts])
    rate = np.abs(np.diff(st[:, 2])).max() / 0.025
    if rate > 150:
        continue
    first = None
    log = []
    for t, V, (x, y, yaw) in zip(ts, views, st):
        r = np.radians(yaw)
        p = np.stack([x + PTS[:, 1] * np.cos(r) - PTS[:, 2] * np.sin(r), y + PTS[:, 1] * np.sin(r) + PTS[:, 2] * np.cos(r), PTS[:, 0]], 1)
        p = (p - TO.c) @ TO.R.T + TO.c + TO.stand
        u = V.px(V.to(p)) / [1600, 900]
        low = u[:, 1] < 1
        inn = (u[:, 0] > 0) & (u[:, 0] < 1) & low
        if inn.any() and first is None:
            first = float(t)
            # how far down the body the lower edge is then (the lowest point that is above it)
            down = PTS[low, 0].min()
        log.append((inn.sum(), u[0, 0], u[0, 1]))
    h = np.array([q[1] for q in log]); y = np.array([q[2] for q in log])
    i = int(np.argmax(h > 0.02)) if (h > 0.02).any() else 0      # when the head comes over the edge, and how high in the picture
    R.append((first, down, float(ts[i]), float(y[i]), rate, (v, t0, w, turn, a, b)))
R.sort(key=lambda q: (round(q[3], 2), q[4]))
print(len(R))
for q in R[:26]:
    print("first anything %.2f (lower edge then at height %.2f)   head over the edge %.2f at y %.2f of the picture   turns %3.0f deg/s   " % q[:5], q[5])
