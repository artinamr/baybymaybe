"""Shape the hands' ways back: clear of the wheel, never far from it, and no kick anywhere, least of all as a hand leaves or lands. way_fit2.py r|l [seconds]. Prints OUT, LIFT."""
import sys, time
from way_check import *
q = FG["hands"]
s = sys.argv[1]
LONG = float(sys.argv[2]) if len(sys.argv) > 2 else 300
rng = np.random.default_rng(5)
RATE = np.degrees(P.WHEEL_RATE)
t0, t1 = P.ON[s]
w = t1 - t0
b = [i for i, n in enumerate(g.names) if n.endswith("_" + s) and (n.startswith(("hand", "meta", "fore")) or (n[0] == "f" and n[1].isdigit()))]
me = np.where((np.isin(q["I"], b) * q["W"]).sum(1) > 0.5)[0][::3]
us = np.arange(w - 6, 180 + 8.1, 2.0)
dt = 2.0 / RATE


def cost(say=False):
    c, X, E, low = 0.0, [], [], []
    for u in us:
        th = (t0 + u) % 180
        f = P._at_helm(th, P.wave("helm", th / 180.0))
        a, mid, k, v, lift = P._hand_way(s, th)
        if v > 0 or k < 1:
            p = f.done()
            x = P.carry(P.blend(P.dual(*P.globals_of(p)), q["I"][me], q["W"][me]), q["V"][me])
            G = wheel_gap(x, th)
            rest, hd = min(G["rim"].min(), G["spoke"].min(), G["hub"].min()), G["handle"].min()
            # (a hand closed or closing on the wood touches it; the rest of the way a finger's breadth)
            want = -5.0 if v <= 0 else min(9.0 * (1 - k) - 4.6 * k, 3.0 + 36 * min(v, 1 - v))
            c += max(want - hd, 0) ** 2 + max(9.0 - rest, 0) ** 2
            low.append((round(float(v), 2), int(round(hd)) if hd < 900 else 99, int(round(rest)), round(f.reach[s], 3)))
        c += 4e5 * max(f.reach[s] - 0.984, 0) ** 2
        c += 0.012 * (100 * (P.HUB[1] - mid[1])) ** 2 + 0.01 * (100 * lift) ** 2
        X.append(f.pos("hand_" + s)); E.append(f.elbow[s].copy())
    acc = []
    for M in (X, E):
        M = np.array(M)
        A = np.linalg.norm(M[2:] - 2 * M[1:-1] + M[:-2], axis=1) / dt ** 2
        acc.append(A)
        c += 0.03 * float((A ** 2).sum()) + 0.6 * float((np.maximum(A - 9.0, 0) ** 2).sum())
    if say:
        print(s, "cost", round(c, 1), "hand's worst push", acc[0].max().round(1), "elbow's", acc[1].max().round(1), low, flush=True)
    return c


best = cost(True)
O, Lf = np.array(P.OUT[s], float), np.array(P.LIFT[s], float)
start, step, tries, won = time.time(), 1.0, 0, 0
T = np.array(P.WAY)
while time.time() - start < LONG:
    o, l_ = O.copy(), Lf.copy()
    at, wide = rng.random(), rng.choice([0.03, 0.06, 0.12, 0.25])
    bump = np.exp(-((T - at) / wide) ** 2)
    if rng.random() < 0.55:
        o += bump * rng.normal(0, 0.012) * step
    if rng.random() < 0.55:
        l_ += bump * rng.normal(0, 0.010) * step
    o[0] = o[-1] = l_[0] = l_[-1] = 0
    o, l_ = np.clip(o, 0, 0.22), np.clip(l_, 0, 0.09)
    P.OUT[s], P.LIFT[s] = tuple(float(x) for x in o), tuple(float(x) for x in l_)
    y = cost()
    tries += 1
    if y < best:
        best, O, Lf = y, o, l_
        won += 1
    step = max(0.25, 1.0 - tries / 1500)
P.OUT[s], P.LIFT[s] = tuple(round(float(x), 4) for x in O), tuple(round(float(x), 4) for x in Lf)
cost(True)
print(s, "tries", tries, "better", won)
print("OUT", s, P.OUT[s])
print("LIFT", s, P.LIFT[s], flush=True)
