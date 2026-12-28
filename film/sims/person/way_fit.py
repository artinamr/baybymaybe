"""Shape the hands' ways back so that they clear the wheel by a finger's breadth and no more: way_fit.py [seconds for each hand]. Prints OUT, LIFT, CARRY."""
import sys, time
from way_check import *
q = FG["hands"]
rng = np.random.default_rng(3)
LONG = float(sys.argv[1]) if len(sys.argv) > 1 else 150
CV = {k: P.wave("helm", k / 180.0) for k in range(180)}


def pose_of(s, th):
    f = P._at_helm(th, P.wave("helm", th / 180.0))
    return f


for s in "rl":
    t0, t1 = P.ON[s]
    w = t1 - t0
    b = [i for i, n in enumerate(g.names) if n.endswith("_" + s) and (n.startswith(("hand", "meta", "fore")) or (n[0] == "f" and n[1].isdigit()))]
    me = np.where((np.isin(q["I"], b) * q["W"]).sum(1) > 0.5)[0][::2]
    us = np.concatenate([np.arange(w + 2, w + 18, 2.0), np.arange(w + 20, 180 - 18, 4.0), np.arange(180 - 16, 180.5, 2.0)])

    def cost(say=False):
        c, prev, mids, low = 0.0, None, [], []
        for u in us:
            th = (t0 + u) % 180
            f = pose_of(s, th)
            p = f.done()
            x = P.carry(P.blend(P.dual(*P.globals_of(p)), q["I"][me], q["W"][me]), q["V"][me])
            G = wheel_gap(x, th)
            a, mid, k, v, lift = P._hand_way(s, th)
            rest = min(G["rim"].min(), G["spoke"].min(), G["hub"].min())
            hd = G["handle"].min()
            want = 9.0 * (1 - k) - 4.6 * k if v > 0 else -5
            # (only just off the handle, or about to have it: a hair is enough)
            want = min(want, 3.0 + 400 * min(v, 1 - v) * 0.09) if v > 0 else want
            c += max(want - hd, 0) ** 2 + 1.0 * max(9.0 - rest, 0) ** 2
            c += 4e4 * max(f.reach[s] - 0.984, 0) ** 2 * 10
            c += 0.012 * (1000 * (P.HUB[1] - mid[1]) / 10) ** 2 + 0.01 * (100 * lift) ** 2
            mids.append(f.pos("hand_" + s))
            low.append((round(float(v), 2), int(round(hd)) if hd < 900 else 99, int(round(rest)), round(f.reach[s], 3)))
        M = np.array(mids)
        t = np.array(us)
        # (no jerks)
        d1 = np.diff(M, axis=0) / np.diff(t)[:, None]
        d2 = np.diff(d1, axis=0) / ((t[2:] - t[:-2]) / 2)[:, None]
        c += 6e5 * float((d2 ** 2).sum())
        if say:
            print(s, "cost", round(c, 1), low, flush=True)
        return c

    best = cost(True)
    O, Lf, Ca = np.array(P.OUT[s], float), np.array(P.LIFT[s], float), np.array(P.CARRY[s], float)
    start, step, tries, won = time.time(), 1.0, 0, 0
    while time.time() - start < LONG:
        o, l_, c_ = O.copy(), Lf.copy(), Ca.copy()
        what = rng.integers(0, 10)
        n = len(o)
        bump = np.exp(-((np.arange(n) - rng.integers(1, n - 1)) / rng.choice([0.6, 1.0, 1.8])) ** 2)
        if what < 5:
            o += bump * rng.normal(0, 0.016) * step
        elif what < 9:
            l_ += bump * rng.normal(0, 0.014) * step
        else:
            c_ += rng.normal(0, 0.10, 2) * step
        o[0] = o[-1] = l_[0] = l_[-1] = 0
        o, l_, c_ = np.clip(o, 0, 0.22), np.clip(l_, 0, 0.09), np.clip(c_, 0.35, 1.25)
        P.OUT[s], P.LIFT[s], P.CARRY[s] = tuple(o), tuple(l_), tuple(c_)
        y = cost()
        tries += 1
        if y < best:
            best, O, Lf, Ca = y, o, l_, c_
            won += 1
        step = 1.0 if tries < 60 else 0.6
    P.OUT[s], P.LIFT[s], P.CARRY[s] = tuple(O), tuple(Lf), tuple(Ca)
    cost(True)
    print(s, "tries", tries, "better", won)
    print("OUT", s, tuple(round(float(x), 3) for x in O))
    print("LIFT", s, tuple(round(float(x), 3) for x in Lf))
    print("CARRY", s, tuple(round(float(x), 2) for x in Ca), flush=True)
