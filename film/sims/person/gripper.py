"""
A hand closed round the wheel's handle, worked out from its own skin: each part
of each finger bends until its flesh meets the wood, neighbours lie side by
side, the thumb comes over the other way. Everything in the right hand's own
axes (F along the hand, N out of the palm, T to the thumb), metres.
"""
import sys
import numpy as np
from common import *
import fuller as FL

r = np.radians
g = P.rig()
S = "r"
h = g.hand[S]
M = np.stack([h["F"], h["N"], h["T"]], 1)
W0 = h["W"]
V = FL.fuller(BV)
NAMES = np.array(g.names)
HB = [i for i, n in enumerate(g.names) if n.endswith("_r") and (n.startswith(("hand", "meta", "fore")) or (n[0] == "f" and n[1].isdigit()))]
me = np.where(BW[:, HB].sum(1) > 0.4)[0]
mi, mw = BI[me], BT[me]
mv = V[me]
F_ = BF[np.isin(BF, me).all(1)]
back = np.full(len(V), -1)
back[me] = np.arange(len(me))
FH = back[F_]
part = lambda n: BW[me][:, g.i[n + "_r"]]
HA = np.array([(0.595, 0.030), (0.612, 0.030), (0.618, 0.034), (0.6355, 0.0365), (0.636, 0.022), (0.645, 0.0160), (0.672, 0.0172), (0.710, 0.0190), (0.738, 0.0190), (0.764, 0.0180), (0.780, 0.0160), (0.791, 0.0175), (0.800, 0.0195), (0.813, 0.0180), (0.822, 0.0120), (0.826, 0.001)])


class Hold:
    """Where the handle lies in the hand: slant (degrees from along the hand), its axis at T = 0 (F, N in mm), how it tips out of the palm (degrees), where along the wheel's radius the hand's middle is."""

    def __init__(self, slant=62, at=(74, 37), tip=0.0, radius=0.692):
        a, t = r(slant), r(tip)
        self.slant, self.tip = slant, tip
        self.c = np.array([at[0], at[1], 0.0]) / 1000
        self.b = np.array([np.cos(a) * np.cos(t), np.sin(t), np.sin(a) * np.cos(t)])
        self.R = radius

    def gap(self, x):
        """How far points (in the hand's axes) are off the wood; minus is inside it."""
        d = x - self.c
        u = d @ self.b
        rho = np.linalg.norm(d - u[:, None] * self.b, axis=1)
        q = self.R + u
        w = np.interp(q, HA[:, 0], HA[:, 1])
        return np.where((q > 0.826) | (q < 0.59), np.hypot(rho, np.maximum(q - 0.826, 0.59 - q)), rho - w)

    def mesh(self, n=40):
        d = self.b
        u = P.unit(np.cross(d, [0.3, 1, 0.2]))
        w = np.cross(d, u)
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        v = np.concatenate([self.c + d * (q - self.R) + ra * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) for q, ra in HA])
        f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(HA) - 1) for j in range(n)]
        return v, np.array(f)


def set_hand(f, s, curl, swing, thumb, cup=0.0):
    """curl 4x3 (knuckle, middle, end), swing: each finger about the palm's normal (+ to the thumb), thumb: base, middle, end, over, beside."""
    k = 1 if s == "r" else -1
    e = g.hand[s]
    C = np.asarray(curl, float)
    for i, q in ((3, 0.45), (4, 1.0)):
        b = f"meta{i}_{s}"
        f.L[g.i[b]] = P.about(P.unit(P.cross(P.unit(g.tail[g.i[b]] - g.H(b)), e["N"])), r(cup * q))
    for n in range(4):
        j = [g.H(f"f{n + 2}{m}_{s}") for m in (1, 2, 3)] + [g.tail[g.i[f"f{n + 2}3_{s}"]]]
        ax = P.unit(P.cross(P.unit(j[2] - j[0]), e["N"]))
        for m in range(3):
            R = P.about(ax, r(C[n, m]))
            if m == 0:
                R = P.about(e["N"], r(-k * swing[n])) @ R
            f.L[g.i[f"f{n + 2}{m + 1}_{s}"]] = R
    j = [g.H(f"f1{m}_{s}") for m in (1, 2, 3)] + [g.tail[g.i[f"f13_{s}"]]]
    ax = P.unit(P.cross(P.unit(j[3] - j[0]), P.unit(e["N"] * 0.75 - e["T"] * 0.65)))
    along = P.unit(g.H(f"f31_{s}") - g.H(f"hand_{s}"))
    f.L[g.i[f"f11_{s}"]] = P.about(P.unit(P.cross(P.unit(j[3] - j[0]), along)), r(thumb[4])) @ P.about(P.cross(e["T"], e["N"]), r(thumb[3])) @ P.about(ax, r(thumb[0]))
    f.L[g.i[f"f12_{s}"]] = P.about(ax, r(thumb[1]))
    f.L[g.i[f"f13_{s}"]] = P.about(ax, r(thumb[2]))


class Hand:
    def __init__(self):
        self.curl = np.array([[50, 45, 30], [60, 50, 33], [65, 50, 30], [70, 45, 25]], float)
        self.swing = np.array([-10.0, -10, -8, -6])
        self.thumb = np.array([10.0, 20, 25, 45, 0])
        self.cup = 8.0

    def pose(self):
        f = P.Fig()
        set_hand(f, S, self.curl, self.swing, self.thumb, self.cup)
        G = P.globals_of(f.done())
        self.G = G
        return G

    def skin(self, which=None):
        """Skin points in the hand's axes."""
        D = P.dual(*self.pose())
        k = slice(None) if which is None else which
        x = P.carry(P.blend(D, mi[k], mw[k]), mv[k])
        R, t = self.G
        i = g.i["hand_r"]
        # (the hand itself never moves here)
        return (x - W0) @ M

    def joints(self, n):
        R, t = self.G
        o = []
        for m in (1, 2, 3):
            i = g.i[f"f{n}{m}_r"]
            o.append(R[i] @ g.head[i] + t[i])
        o.append(R[i] @ g.tail[i] + t[i])
        return (np.array(o) - W0) @ M


def seg_dist(p0, p1, q0, q1, n=9):
    a = np.linspace(0, 1, n)[:, None]
    A, B = p0 + (p1 - p0) * a, q0 + (q1 - q0) * a
    return np.linalg.norm(A[:, None] - B[None], axis=2).min()


def chain_dist(A, B, first=0):
    return min(seg_dist(A[i], A[i + 1], B[j], B[j + 1]) for i in range(first, 3) for j in range(first, 3))


# the flesh of each part of each finger
FL_ = {(n, m): np.where(part(f"f{n}{m}") > 0.55)[0] for n in range(1, 6) for m in (1, 2, 3)}
PALM = np.where((BW[me][:, [g.i[b + "_r"] for b in ("hand", "meta1", "meta2", "meta3", "meta4")]].sum(1) > 0.6))[0]
WIDE = {n: 0.0 for n in range(1, 6)}


def close(H, K, press=0.0010, most=((92, 105, 72), (92, 108, 72), (94, 108, 70), (96, 105, 66)), only=range(4), least=(18, 22, 12)):
    """Bend every finger round the handle: knuckle, middle joint, end joint, each until its flesh meets the wood."""
    for n in only:
        H.curl[n] = (0, 0, 0)
        for m in range(3):
            lo, hi = 0.0, float(most[n][m])
            key = FL_[(n + 2, m + 1)]

            def off(a):
                H.curl[n, m] = a
                return K.gap(H.skin(key)).min() + press

            # (the first touch on the way in: walk, then halve)
            a, step = 0.0, 6.0
            while a < hi and off(a) > 0:
                a += step
            if a >= hi:
                H.curl[n, m] = hi
                continue
            if a == 0:
                H.curl[n, m] = 0
                continue
            lo, up = a - step, a
            for _ in range(9):
                q = (lo + up) / 2
                lo, up = (q, up) if off(q) > 0 else (lo, q)
            H.curl[n, m] = lo
    return H


def report(H, K):
    x = H.skin()
    G = K.gap(x)
    print("curl", np.round(H.curl).astype(int).tolist(), "swing", np.round(H.swing, 1).tolist(), "thumb", np.round(H.thumb, 1).tolist())
    print("off the wood (mm): palm", round(1000 * G[PALM].min(), 1), "area within 2 mm", int((G[PALM] < 0.002).sum()), "| fingers", {n: [round(1000 * float(G[FL_[(n, m)]].min()), 1) for m in (1, 2, 3)] for n in range(1, 6)})
    J = {n: H.joints(n) for n in range(1, 6)}
    print("between neighbours (mm)", [round(1000 * chain_dist(J[n], J[n + 1]), 1) for n in (2, 3, 4)], "thumb to fingers", [round(1000 * chain_dist(J[1], J[n], 0), 1) for n in (2, 3, 4)])


def views(H, K, name, size=430, fov=9.5):
    x = H.skin()
    v, f = K.mesh()
    ims = []
    mid = K.c + np.array([0.0, 0.0, 0.0])
    #            palm side, back, from the thumb's end, from the little finger's end, wrist, fingertips
    for e in [(0.35, 1.0, 0.15), (-0.2, -1.0, 0.25), (0.25, 0.35, 1.0), (0.1, 0.35, -1.0), (-1.0, 0.5, 0.3), (1.0, 0.35, 0.25)]:
        e = P.unit(np.array(e))
        up = (1.0, 0, 0) if abs(e[0]) < 0.8 else (0, 1.0, 0)
        c = vw.Cam(mid + e * 1.5, mid, fov, (size, size), up=up)
        ims.append(vw.draw(c, [(x, FH[:, ::1]), (v, f, (0.10, 0.06, 0.035))], lamp=tuple(mid + e * 1.2 + np.array([0.5, 0.35, 0.5])), lampat=tuple(mid), key=0.85, shadow=900, floor=None, amb=0.10))
    return ims


if __name__ == "__main__":
    ims = []
    for slant, at in ((62, (76, 37)), (66, (78, 37))):
        K, H = Hold(slant, at), Hand()
        close(H, K)
        report(H, K)
        ims += views(H, K, "a")
    print(vw.sheet(ims, 6, vw.OUT + sys.argv[1]))
