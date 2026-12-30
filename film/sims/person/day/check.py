"""
Numbers for the day's acting: does anything jump, do the feet stay where they are put, does the hand meet what it touches, how far the arm
and the legs are stretched.   check.py a b [step]
"""
import sys
from base import *

a, b = float(sys.argv[1]), float(sys.argv[2])
st = float(sys.argv[3]) if len(sys.argv) > 3 else 1 / 60
ts = np.arange(a, b + 1e-9, st)
g = P.rig()
names = ["pelvis", "head", "hand_r", "f23_r", "hand_l", "foot_l", "foot_r", "toe_l", "toe_r"]
X, Q, C, LEG = [], [], [], []
import byday as D
for t in ts:
    p = P.act(float(t))
    R, tt = P.globals_of(p)
    X.append([R[g.i[n]] @ (g.tail if n == "f23_r" else g.head)[g.i[n]] + tt[g.i[n]] for n in names])
    Q.append(p.q)
    C.append(p.cloth)
    f = D.card.last if t < 120.3 and t >= 115 and hasattr(D.card, "last") else D.send.last if 120.3 <= t < 134 else D.six.last if 134 <= t < 149.97 else None
    LEG.append([f.reach.get("r", 0), f.reach["leg_l"], f.reach["leg_r"]] if f is not None else [0, 0, 0])
X, Q, LEG = np.array(X), np.array(Q), np.array(LEG)
dt = st
v = np.linalg.norm(np.diff(X, axis=0), axis=2) / dt
ac = np.linalg.norm(np.diff(X, 2, axis=0), axis=2) / dt ** 2
dot = np.abs((Q[1:] * Q[:-1]).sum(2)).clip(0, 1)
w = np.degrees(2 * np.arccos(dot)) / dt
dw = np.abs(np.diff(w, axis=0)) / dt
print("fastest (m/s) and when; hardest (m/s2) and when")
for i, n in enumerate(names):
    j, k = v[:, i].argmax(), ac[:, i].argmax()
    print(f"  {n:7s} {v[j, i]:6.2f} at {ts[j]:7.2f}   {ac[k, i]:7.1f} at {ts[k + 1]:7.2f}")
j = np.unravel_index(w.argmax(), w.shape)
print("fastest turn", g.names[j[1]], round(w[j], 1), "deg/s at", round(ts[j[0]], 2))
bad = [(dw[:, i].max(), g.names[i], ts[dw[:, i].argmax() + 1]) for i in range(g.n)]
bad.sort(reverse=True)
print("hardest turns (deg/s2):", ", ".join(f"{n} {x:.0f} at {t:.2f}" for x, n, t in bad[:8]))
print("arm stretched at most", LEG[:, 0].max().round(3), "at", ts[LEG[:, 0].argmax()].round(2), " legs", LEG[:, 1].max().round(3), ts[LEG[:, 1].argmax()].round(2), LEG[:, 2].max().round(3), ts[LEG[:, 2].argmax()].round(2))
# the feet: while a sole is down (toe joint low) it does not move
for s in "lr":
    z, y = X[:, names.index("toe_" + s)], X[:, names.index("foot_" + s)]
    low = z[:, 2] < z[:, 2].min() + 0.0015
    q = low[1:] & low[:-1]
    d = np.linalg.norm(np.diff(z[:, :2], axis=0), axis=1)
    run, worst, at_, start = 0.0, 0.0, 0.0, None
    for i in range(len(q)):
        if q[i]:
            if start is None:
                start = i
            e = np.linalg.norm(z[i + 1, :2] - z[start, :2])
            if e > worst:
                worst, at_ = e, ts[i + 1]
        else:
            start = None
    print("foot", s, "slides at most", round(worst * 1000, 1), "mm at", round(at_, 2))
