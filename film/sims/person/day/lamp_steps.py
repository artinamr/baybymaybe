"""
The step from picture to picture (60 a second, points of the 2880 picture) in the lamp scene, with the seat and the elbow drawn even and the
left arm held elsewhere, against the film before it.   lamp_steps.py a b [every]
For the places that were drawn even: how far they move from one picture to the next now and before, and how much of it comes from the evening
itself (its own step); how suddenly (the change of that step). For the left hand: metres a second and metres a second squared, now and before.
(The film before it: person_before2.py and byday_before2.py beside this file, which are film/person.py and film/byday.py of commit 3408359.)
"""
import sys
mine4 = sys.argv[1:]; sys.argv = sys.argv[:1]
import importlib.util
from lefthand import *


def before():
    """person.py and byday.py as they were."""
    H_ = "C:/Nerodyn/story-film/person/dev/day/"
    sp = importlib.util.spec_from_file_location("person_b", H_ + "person_before2.py"); O = importlib.util.module_from_spec(sp); sp.loader.exec_module(O); O.DATA = P.DATA
    keep = sys.modules["person"], sys.modules["byday"]
    sys.modules["person"] = O
    sp = importlib.util.spec_from_file_location("byday", H_ + "byday_before2.py"); B = importlib.util.module_from_spec(sp); sys.modules["byday"] = B; sp.loader.exec_module(B)
    sys.modules["person"], sys.modules["byday"] = keep
    return O, B


O, B = before()
fo_old = O.Folds()


def old_pose(t):
    keep = sys.modules["person"], sys.modules["byday"]
    sys.modules["person"], sys.modules["byday"] = O, B
    try: return O.act(t)
    finally: sys.modules["person"], sys.modules["byday"] = keep


CL = off["cloth"], off["cloth"] + len(fg["cloth"]["V"])


def at(t):
    t = float(t); c = np.asarray(cam_of(t), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620))
    a = P.shapes(P.act(t), fo); b = O.shapes(old_pose(t), fo_old)
    a, b = (np.concatenate([x[k] for k in names]) for x in (a, b))
    return t, a, b, q.px(a)[:, :2], q.px(b)[:, :2]


if __name__ == "__main__":
    a, b = (float(v) for v in mine4[:2]); every = int(mine4[2]) if len(mine4) > 2 else 6
    ts = np.round(np.arange(a, b + 1e-9, 1 / 60), 6)
    if not len(fo.sat or ()): fo.seat(P.shapes(P.act(148.2), fo)["cloth"])
    P.shapes(P.act(148.2), fo)
    seat, elb = fo.sat[0] + CL[0], fo.iron["crook"][0] + CL[0]
    hand = np.where(ishand)[0]
    rest = np.setdiff1d(np.arange(len(partv)), np.concatenate([seat, elb, np.where((side == LEFT) & (np.abs(rest_all[:, 0]) > 0.13) & (rest_all[:, 2] > 0.75) | ishand | isarm)[0]]))
    L = []
    with Pool(5) as pool:
        for r in pool.imap(at, ts, chunksize=4):
            L.append(r)
            if len(L) > 3: L.pop(0)
            if len(L) < 3: continue
            (t0, a0, b0, p0, q0), (t1, a1, b1, p1, q1), (t2, a2, b2, p2, q2) = L
            n = round((t1 - a) * 60)
            e0, e1, e2 = p0 - q0, p1 - q1, p2 - q2
            m = lambda d, k: np.linalg.norm(d[k], axis=1).max()
            R_ = [t1]
            for k in (seat, elb):
                R_ += [m(p2 - p1, k), m(q2 - q1, k), m(e2 - e1, k), m(e2 - 2 * e1 + e0, k)]
            va, vb = (np.linalg.norm((x2 - x1)[hand].mean(0)) * 60 for x2, x1 in ((a2, a1), (b2, b1)))
            ca, cb = (np.linalg.norm((x2 - 2 * x1 + x0)[hand].mean(0)) * 3600 for x2, x1, x0 in ((a2, a1, a0), (b2, b1, b0)))
            R_ += [va, vb, ca, cb, np.abs(a1 - b1)[rest].max() * 1000]
            globals().setdefault("ALL", []).append(R_)
            if n % every == 0:
                print("%7.3f  seat now %5.2f before %5.2f px, own step %5.3f change %6.4f   elbow now %5.2f before %5.2f, own %5.3f change %6.4f   left hand %4.2f (%4.2f) m/s %4.1f (%4.1f) m/s2   anything else moved %.6f mm" % tuple(R_), flush=True)
    M = np.array(ALL)
    print("\nmost of all: seat now %.2f before %.2f, own step %.3f, change %.4f; elbow now %.2f before %.2f, own %.3f, change %.4f; left hand %.2f (%.2f) m/s, %.1f (%.1f) m/s2; anything else %.6f mm" % tuple(M[:, 1:].max(0)))
