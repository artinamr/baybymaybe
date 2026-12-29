"""
Whether the body's weight is where its feet can carry it: weight.py t0 t1 [out.png]
The middle of the body's mass (parts of the body by the usual table) and the point on the floor that has to push for it to
move as it does (minus: outside the feet that are down, in cm).
"""
import sys
from common import *
MASS = [("pelvis", 0, 12.0), ("spine2", 0, 15.5), ("spine5", 0, 16.0), ("head", 0.5, 6.9)]
for s in "rl":
    MASS += [("arm1_" + s, "fore1_" + s, 0.55, 2.6), ("fore1_" + s, "hand_" + s, 0.45, 1.5), ("hand_" + s, 0, 0.6), ("leg1_" + s, "shin1_" + s, 0.42, 14.3), ("shin1_" + s, "foot_" + s, 0.44, 4.5), ("foot_" + s, 0, 2.1)]


def com(p):
    c, m = np.zeros(3), 0.0
    for q in MASS:
        if len(q) == 4:
            a, b, u, w = q
            x = P.joint(p, a, False) * (1 - u) + P.joint(p, b, False) * u
        else:
            a, u, w = q
            x = P.joint(p, a, False) * (1 - u) + (P.joint(p, a, True) * u if u else 0)
        c += w * x
        m += w
    return c / m


g = P.rig()
_k = {s: np.where((BW[:, [g.i["foot_" + s], g.i["toe_" + s]]].sum(1) > 0.9))[0] for s in "rl"}
_boots = P.figure()["boots"]


def soles(p):
    """What of each boot touches the floor (less than 6 mm over it): points x, y."""
    v = P.shapes(p, _Still())["boots"]
    r = v[:, 0]
    out = {}
    for s in "rl":
        i = _side[s]
        q = v[i]
        q = q[q[:, 2] < P.FLOOR + 0.006]
        out[s] = q[:, :2]
    return out


class _Still:
    takes = {}

    def at(self, tags, v):
        return v


_side = {s: np.where(_boots["V"][:, 0] * (1 if s == "r" else -1) > 0)[0] for s in "rl"}


def hull(q):
    q = q[np.lexsort((q[:, 1], q[:, 0]))]
    def half(a):
        h = []
        for x in a:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (x[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (x[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(x)
        return h[:-1]
    return np.array(half(list(q)) + half(list(q[::-1])))


def within(h, x):
    """How far x is inside the hull h (minus: outside), metres."""
    d = 9.0
    n = len(h)
    ins = True
    near = 9.0
    for i in range(n):
        a, b = h[i], h[(i + 1) % n]
        e = b - a
        L = np.linalg.norm(e)
        if L < 1e-9:
            continue
        c = (e[0] * (x[1] - a[1]) - e[1] * (x[0] - a[0])) / L
        ins &= c >= 0
        u = np.clip(((x - a) @ e) / L ** 2, 0, 1)
        near = min(near, np.linalg.norm(x - a - u * e))
    return near if ins else -near


def run(t0, t1, act=None, H=1 / 60):
    act = act or P.act
    T = np.arange(round(t0 / H) - 3, round(t1 / H) + 4) * H
    C, F = [], []
    for t in T:
        p = act(float(t))
        C.append(com(p))
        F.append(soles(p))
    C = np.array(C)
    A = np.gradient(np.gradient(C, H, axis=0), H, axis=0)
    # (a little smoothed: the ground cannot be asked about single frames)
    k = np.array([1, 2, 3, 2, 1.0]) / 9
    A = np.stack([np.convolve(A[:, i], k, "same") for i in range(3)], 1)
    Z = C[:, :2] - A[:, :2] * ((C[:, 2] - P.FLOOR) / (9.81 + A[:, 2]))[:, None]
    M = []
    for z, f in zip(Z, F):
        q = [f[s] for s in "rl" if len(f[s]) > 2]
        M.append(within(hull(np.concatenate(q)), z) if q else np.nan)
    s = slice(3, -3)
    return T[s], C[s], Z[s], [F[i] for i in range(3, len(F) - 3)], np.array(M)[s]


if __name__ == "__main__":
    t0, t1 = float(sys.argv[1]), float(sys.argv[2])
    T, C, Z, F, M = run(t0, t1)
    for i in range(0, len(T), 3):
        on = "".join(s if len(F[i][s]) > 2 else "-" for s in "lr")
        print("%.2f  on the floor %s  mass x %.3f y %.3f z %.3f | pushes at x %.3f y %.3f | inside by %.1f cm" % (T[i], on, *C[i, :2], C[i, 2] - P.FLOOR, *Z[i], M[i] * 100))
    print("outside for", round(float((M < -0.005).mean() * (t1 - t0)), 2), "s of", round(t1 - t0, 2), "; worst", round(float(np.nanmin(M)) * 100, 1), "cm")
