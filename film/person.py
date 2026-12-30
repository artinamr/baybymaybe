"""
THE PERSON: one white plaster figure in work clothes, and everything they do.

    p = person.Person()
    p.pose(person.helm(theta))

Poses are pure functions that return a Pose (joint turns, where the pelvis is,
and which folds the clothes are in). The body is MakeHuman's (CC0); the clothes
were cut from patterns and simulated on it, action by action, and what the film
loads is the result: data/person/*.npz. Nothing here needs an add-on.

The skeleton's rest pose stands on z=0 at the origin, facing +Y; poses stand on
the film's floor (z=FLOOR). Every turn is told in the rest pose's own axes.
"""
import math
import os
from functools import lru_cache

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "person")
FLOOR = 0.9

# --- the helm ----------------------------------------------------------------
HUB = np.array([0.0, -1.6, FLOOR + 1.25])
GRIP_R = 0.72          # the middles of the grips stand on this circle
GRIP_T = 0.019         # half a grip's thickness
ANKLE = 0.073          # the ankle's height over the bare sole
HAND_R = 0.692         # the hands hold them a little nearer the rim (a grip runs from 0.635 to 0.805)
CYCLE = math.pi        # the two hands' work repeats every half turn of the wheel


# --------------------------------------------------------------------------
# turns
# --------------------------------------------------------------------------
def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def unit(v):
    v = np.asarray(v, float)
    return v / max(math.sqrt(float(v @ v)), 1e-12)


def cross(a, b):
    return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])


def about(v, a):
    """A turn by a radians about v."""
    x, y, z = unit(v)
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def frame(a, n):
    """Columns: a, n made square to it, and the third."""
    a = unit(a)
    n = unit(n - a * float(a @ n))
    return np.stack([a, n, cross(a, n)], 1)


def quat(R):
    """Matrices (...,3,3) to quaternions (...,4), w first and never negative."""
    R = np.asarray(R, float)
    m = R.reshape(-1, 3, 3)
    q = np.empty((len(m), 4))
    t = m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]
    c = np.stack([t, m[:, 0, 0], m[:, 1, 1], m[:, 2, 2]], 1).argmax(1)
    for k in range(4):
        i = np.where(c == k)[0]
        if not len(i):
            continue
        a = m[i]
        if k == 0:
            s = np.sqrt(np.maximum(1 + t[i], 1e-12)) * 2
            q[i] = np.stack([s / 4, (a[:, 2, 1] - a[:, 1, 2]) / s, (a[:, 0, 2] - a[:, 2, 0]) / s, (a[:, 1, 0] - a[:, 0, 1]) / s], 1)
        else:
            x = k - 1
            y, z = (x + 1) % 3, (x + 2) % 3
            s = np.sqrt(np.maximum(1 + a[:, x, x] - a[:, y, y] - a[:, z, z], 1e-12)) * 2
            q[i, 0] = (a[:, z, y] - a[:, y, z]) / s
            q[i, 1 + x] = s / 4
            q[i, 1 + y] = (a[:, y, x] + a[:, x, y]) / s
            q[i, 1 + z] = (a[:, z, x] + a[:, x, z]) / s
    q *= np.where(q[:, :1] < 0, -1, 1)
    return (q / np.linalg.norm(q, axis=1, keepdims=True)).reshape(R.shape[:-2] + (4,))


def mat(q):
    q = np.asarray(q, float)
    w, x, y, z = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1), np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def slerp(a, b, k):
    """Between two sets of quaternions."""
    d = (a * b).sum(-1, keepdims=True)
    b = np.where(d < 0, -b, b)
    d = np.clip(np.abs(d), 0, 1)
    th = np.arccos(d)
    s = np.sin(th)
    small = s < 1e-5
    s = np.where(small, 1, s)
    q = np.where(small, 1 - k, np.sin((1 - k) * th) / s) * a + np.where(small, k, np.sin(k * th) / s) * b
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def twist_about(R, a):
    """How far R turns about the axis a (radians)."""
    q = quat(R)
    return 2 * math.atan2(float(q[1:] @ a), float(q[0]))


def smooth(x, a=0.0, b=1.0):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * t * (t * (t * 6 - 15) + 10)


def soft(x, a=0.0, b=1.0):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------
# the skeleton
# --------------------------------------------------------------------------
class Rig:
    """Bones from the body's own rig: where each joint is in the rest pose, and what hangs from what."""

    def __init__(self, path=None):
        d = np.load(path or os.path.join(DATA, "rig.npz"))
        self.names = [str(b) for b in d["bones"]]
        self.i = {b: k for k, b in enumerate(self.names)}
        self.parent = d["parent"].astype(int)
        self.head = d["head"].astype(float)
        self.tail = d["tail"].astype(float)
        self.n = len(self.names)
        self.hand = {}
        for s in "lr":
            W, K = self.H(f"hand_{s}"), [self.H(f"f{f}1_{s}") for f in (2, 3, 4, 5)]
            F = unit(np.mean(K, 0) - W)
            A = K[0] - K[3]
            N = unit(cross(A, F) if s == "r" else cross(F, A))
            T = cross(F, N) if s == "r" else cross(N, F)
            # F along the hand, N out of the palm, T towards the thumb
            self.hand[s] = dict(W=W, K=np.array(K), F=F, N=N, T=T)
        if "grip_c" in d:
            self.grip_c = {s: d["grip_c"][k] for k, s in enumerate("lr")}
            self.grip_b = {s: d["grip_b"][k] for k, s in enumerate("lr")}
        self.sole = float(d["sole"]) if "sole" in d else 0.0

    def H(self, b):
        return self.head[self.i[b]]


_rig = None


def rig():
    global _rig
    if _rig is None:
        _rig = Rig()
    return _rig


class Pose:
    """root: where the pelvis joint is; q: each bone's own turn; cloth: which folds, [(set, where in it, how much)]."""

    __slots__ = ("root", "q", "cloth")

    def __init__(self, root, q, cloth=()):
        self.root, self.q, self.cloth = np.asarray(root, float), q, list(cloth)


def globals_of(P):
    """Each bone's turn and shift: x -> R x + t, from the rest pose to the film."""
    g = rig()
    L = mat(P.q)
    R, t = np.empty((g.n, 3, 3)), np.empty((g.n, 3))
    for j in range(g.n):
        p = g.parent[j]
        h = g.head[j]
        if p < 0:
            R[j] = L[j]
            t[j] = P.root - R[j] @ h
        else:
            R[j] = R[p] @ L[j]
            t[j] = t[p] + R[p] @ h - R[j] @ h
    return R, t


def joint(P, name, end=False):
    g = rig()
    R, t = globals_of(P)
    j = g.i[name]
    return R[j] @ (g.tail if end else g.head)[j] + t[j]


SPINE = ("spine1", "spine2", "spine3", "spine4", "spine5")
NECK = ("neck1", "neck2", "neck3", "head")
FLEX = (0.16, 0.24, 0.25, 0.21, 0.14)
SIDE = (0.15, 0.22, 0.25, 0.22, 0.16)
TURN = (0.05, 0.11, 0.20, 0.33, 0.31)
NFLEX = (0.22, 0.20, 0.18, 0.40)
NTURN = (0.12, 0.18, 0.22, 0.48)


class Fig:
    """Builds a pose: set the trunk, then ask for hands and feet to be somewhere."""

    def __init__(self):
        g = self.g = rig()
        self.L = np.tile(np.eye(3), (g.n, 1, 1))
        self.root = g.head[0].copy()
        self.reach, self.bent, self.elbow, self.girdle, self.now, self.ankle = {}, {}, {}, {}, {}, {}

    # --- where a bone is now
    def at(self, name):
        g = self.g
        chain = []
        j = g.i[name] if isinstance(name, str) else name
        while j >= 0:
            chain.append(j)
            j = g.parent[j]
        R, t = None, None
        for j in reversed(chain):
            h = g.head[j]
            if R is None:
                R = self.L[j].copy()
                t = self.root - R @ h
            else:
                N = R @ self.L[j]
                t = t + R @ h - N @ h
                R = N
        return R, t

    def pos(self, name):
        R, t = self.at(name)
        return R @ self.g.head[self.g.i[name]] + t

    def set_global(self, name, R):
        """Give a bone this turn in the film's axes."""
        p = self.g.parent[self.g.i[name]]
        Rp = self.at(p)[0] if p >= 0 else np.eye(3)
        self.L[self.g.i[name]] = Rp.T @ R

    # --- the trunk (degrees)
    def pelvis(self, pos, yaw=0.0, tilt=0.0, roll=0.0):
        """tilt: forward; roll: right hip down; yaw: to the left."""
        r = math.radians
        self.root = np.asarray(pos, float)
        self.now["p"] = np.array([*pos, yaw, tilt, roll], float)
        self.L[0] = rz(r(yaw)) @ ry(r(roll)) @ rx(-r(tilt))

    def spine(self, flex=0.0, side=0.0, turn=0.0):
        """flex: forward; side: towards the right; turn: to the left."""
        r = math.radians
        self.now["sp"] = np.array([flex, side, turn], float)
        for b, f, s, t in zip(SPINE, FLEX, SIDE, TURN):
            self.L[self.g.i[b]] = rz(r(turn * t)) @ ry(r(side * s)) @ rx(-r(flex * f))

    def neck(self, flex=0.0, side=0.0, turn=0.0):
        r = math.radians
        self.now["nk"] = np.array([flex, side, turn], float)
        for b, f, t in zip(NECK, NFLEX, NTURN):
            self.L[self.g.i[b]] = rz(r(turn * t)) @ ry(r(side * t)) @ rx(-r(flex * f))

    def gaze(self, d, k=1.0, side=0.0, flex=0.0, limit=(62, 48, 55)):
        """Turn the neck so the face looks along d (film axes); k: how far it goes there. limit: down, up, across (degrees)."""
        R = self.at("spine5")[0]
        v = R.T @ unit(d)
        turn = -math.degrees(math.atan2(v[0], max(v[1], 1e-3) if abs(v[0]) < 1e-6 else v[1]))
        flex_ = -math.degrees(math.asin(np.clip(v[2], -1, 1)))
        turn = np.clip(turn, -limit[2], limit[2])
        flex_ = np.clip(flex_, -limit[1], limit[0])
        self.neck(flex + flex_ * k, side, turn * k)

    # --- the shoulder girdle
    def shoulder(self, s, up=0.0, fwd=0.0):
        r, k = math.radians, (1 if s == "r" else -1)
        self.L[self.g.i[f"clav_{s}"]] = rz(r(k * fwd * 0.62)) @ ry(r(-k * up * 0.62))
        self.L[self.g.i[f"scap_{s}"]] = rz(r(k * fwd * 0.38)) @ ry(r(-k * up * 0.38))

    def arm(self, s, wrist, handR, elbow, up=None, fwd=None, rhythm=1.0, most=0.992):
        """
        Put the wrist joint at `wrist` with the hand turned `handR`; the elbow
        points towards `elbow` (a direction). The shoulder blade follows the arm.
        """
        g, r = self.g, math.radians
        a1, a2, f1, f2, h = (g.i[f"{b}_{s}"] for b in ("arm1", "arm2", "fore1", "fore2", "hand"))
        s0, e0, w0 = g.head[a1], g.head[f1], g.head[h]
        u0, v0 = e0 - s0, w0 - e0
        l1, l2 = np.linalg.norm(u0), np.linalg.norm(v0)
        n0 = unit(cross(u0, v0))
        wrist = np.asarray(wrist, float)
        k = 1 if s == "r" else -1
        chest = self.at("spine5")[0]
        u, w = up or 0.0, fwd or 0.0
        for it in range(3 if rhythm else 1):
            self.shoulder(s, u, w)
            S = self.pos(f"arm1_{s}")
            d = wrist - S
            D = float(np.linalg.norm(d))
            if rhythm and it < 2:
                q = chest.T @ (d / D)
                lift = math.degrees(math.acos(np.clip(-q[2], -1, 1)))
                far = soft(D / (l1 + l2), 0.70, 1.0)
                u = (up or 0.0) + rhythm * (26 * soft(lift, 35, 165) * (0.55 + 0.45 * far) - 3 * soft(lift, 40, 0) * far)
                w = (fwd or 0.0) + rhythm * (20 * max(q[1], 0) * (0.35 + 0.65 * far) + 14 * max(-k * q[0], 0) - 12 * max(-q[1], 0))
        self.girdle[s] = (u, w)
        self.reach[s] = D / (l1 + l2)
        D2 = min(D, (l1 + l2) * most)
        a = d / D
        hint = np.asarray(elbow, float)
        o = unit(hint - a * float(a @ hint))
        x = (D2 * D2 + l1 * l1 - l2 * l2) / (2 * D2)
        y = math.sqrt(max(l1 * l1 - x * x, 0.0))
        self._arm(s, S, a * x + o * y, a * (D2 - x) - o * y, cross(o, a), np.asarray(handR, float))

    def _arm(self, s, S, U, F, n, handR):
        """Turn the arm's bones so the upper arm lies along U, the forearm along F, the elbow's hinge along n and the hand is turned handR."""
        g = self.g
        a1, a2, f1, f2, h = (g.i[f"{b}_{s}"] for b in ("arm1", "arm2", "fore1", "fore2", "hand"))
        u0, v0 = g.head[f1] - g.head[a1], g.head[h] - g.head[f1]
        n0 = unit(cross(u0, v0))
        Ru = frame(U, n) @ frame(u0, n0).T
        Rf = frame(F, n) @ frame(v0, n0).T
        # the upper arm: swing at the shoulder, its turn spread along it
        Rs = self.at(f"scap_{s}")[0]
        ax = unit(u0)
        Q = Rs.T @ Ru
        t = twist_about(Q, ax)
        self.L[a1] = Q @ about(ax, -t * 0.62)
        self.L[a2] = about(ax, t * 0.62)
        # the forearm: hinge, then the turn of the hand carried down it
        Re = Ru.T @ Rf
        fx = unit(v0)
        H = Rf.T @ handR
        t = twist_about(H, fx)
        self.L[f1] = Re @ about(fx, t * 0.30)
        self.L[f2] = about(fx, t * 0.58)
        self.L[h] = about(fx, -t * 0.88) @ H
        self.bent[s] = (U, F, H, t, n, handR)
        self.elbow[s] = S + U

    def turned(self, s, F, n, palm, flex, dev):
        """The turn of a hand on a forearm that lies along F, its elbow's hinge along n: palm turned down, wrist towards the palm, wrist towards the little finger (degrees)."""
        r = math.radians
        V = unit(F)
        T0 = cross(n, V)
        N0 = cross(T0, V) if s == "r" else cross(V, T0)
        c, d, p = r(flex), r(dev), -r(palm)
        X = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
        Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
        Y = np.array([[math.cos(d), 0, math.sin(d)], [0, 1, 0], [-math.sin(d), 0, math.cos(d)]])
        e = self.g.hand[s]
        return np.stack([V, N0, T0], 1) @ X @ Z @ Y @ np.stack([e["F"], e["N"], e["T"]], 1).T

    def arm_by(self, s, a):
        """The arm by its joints (degrees): blade up, blade forward; arm forward, arm out, arm turned in; elbow; palm turned down; wrist towards the palm, wrist towards the little finger."""
        g, r, k = self.g, math.radians, (1 if s == "r" else -1)
        self.shoulder(s, a[0], a[1])
        self.girdle[s] = (a[0], a[1])
        S = self.pos(f"arm1_{s}")
        a1, f1, h = (g.i[f"{b}_{s}"] for b in ("arm1", "fore1", "hand"))
        l1, l2 = np.linalg.norm(g.head[f1] - g.head[a1]), np.linalg.norm(g.head[h] - g.head[f1])
        M = self.at("spine5")[0] @ rx(r(a[2])) @ ry(-k * r(a[3]))
        U = M @ np.array([0, 0, -1.0])
        n = about(U, -k * r(a[4])) @ M[:, 0]
        V = about(n, r(max(a[5], 1.0))) @ U
        self._arm(s, S, U * l1, V * l2, n, self.turned(s, V, n, a[6], a[7], a[8]))

    def arm_read(self, s):
        """The same nine numbers, read back from an arm that was told where to put its hand."""
        g, k = self.g, (1 if s == "r" else -1)
        U, F, _, _, n, handR = self.bent[s]
        C = self.at("spine5")[0]
        u = C.T @ unit(U)
        V, n = unit(F), unit(n)
        out = math.asin(np.clip(k * u[0], -1, 1))
        fwd = math.atan2(u[1], -u[2])
        M = C @ rx(fwd) @ ry(-k * out)
        rot = -k * math.atan2(float(cross(M[:, 0], n) @ unit(U)), float(M[:, 0] @ n))
        T0 = cross(n, V)
        N0 = cross(T0, V) if s == "r" else cross(V, T0)
        e = g.hand[s]
        W = np.stack([V, N0, T0], 1).T @ handR @ np.stack([e["F"], e["N"], e["T"]], 1)
        return np.array([*self.girdle[s], *np.degrees([fwd, out, rot, math.acos(np.clip(unit(U) @ V, -1, 1)), -math.atan2(W[2, 1], W[1, 1]), -math.asin(np.clip(W[0, 1], -1, 1)), math.atan2(W[0, 2], W[0, 0])])])

    def ease(self, s):
        """How the arm is bent, in degrees: elbow, forearm (+ palm down, - palm up, 0 a handshake), wrist towards the palm, wrist towards the little finger."""
        g, k = self.g, (1 if s == "r" else -1)
        a1, f1, h = (g.i[f"{b}_{s}"] for b in ("arm1", "fore1", "hand"))
        u0, v0 = g.head[f1] - g.head[a1], g.head[h] - g.head[f1]
        n0, v = unit(cross(u0, v0)), unit(v0)
        U, F, H, t = self.bent[s][:4]
        up, T = cross(n0, v), g.hand[s]["T"]
        at0 = math.atan2(float(v @ cross(up, T)), float(up @ T))
        pro = -k * (at0 + t)
        pro = (pro + math.pi) % (2 * math.pi) - math.pi
        W = about(v, -t) @ H                       # (the hand on the forearm, the forearm's own turn taken out)
        f = W @ g.hand[s]["F"]
        N, T = g.hand[s]["N"], g.hand[s]["T"]
        elbow = math.acos(np.clip(unit(U) @ unit(F), -1, 1))
        # (the bones' own rest directions are not quite in line: measured from the forearm's axis)
        return np.degrees([elbow, pro, math.asin(np.clip(f @ N, -1, 1)) - math.asin(np.clip(v @ N, -1, 1)) * 0, -math.atan2(f @ T, f @ v)])

    # --- hands
    def fingers(self, s, curl, thumb=(0, 0, 0, 0), spread=0.0, lay=0.0, near=0.0, swing=(0, 0, 0, 0), cup=0.0):
        """
        curl: one row (knuckle, middle, end) of degrees for all four fingers, or
        four rows from the first finger to the little one. lay: the thumb laid in
        beside the hand. near: 0 as the hand was modelled, fanned; 1 the fingers together.
        swing: each finger to the thumb's side (+) or away from it; cup: the palm's
        outer edge folded in towards the thumb.
        """
        h, g, r = self.g.hand[s], self.g, math.radians
        C = np.broadcast_to(np.asarray(curl, float), (4, 3))
        self.now["h" + s] = np.array([*C.reshape(-1), *thumb, spread, lay, near, *swing, cup], float)
        for b, q in ((f"meta3_{s}", 0.45), (f"meta4_{s}", 1.0)):
            self.L[g.i[b]] = about(unit(cross(unit(g.tail[g.i[b]] - g.H(b)), h["N"])), r(cup * q))
        for k in range(4):
            f = k + 2
            j = [g.H(f"f{f}{m}_{s}") for m in (1, 2, 3)] + [g.tail[g.i[f"f{f}3_{s}"]]]
            ax = unit(cross(unit(j[2] - j[0]), h["N"]))
            sp = spread * (1.2 - k * 0.85) * (1 if s == "r" else -1)
            for m in range(3):
                R = about(ax, r(C[k, m]))
                if m == 0:
                    R = R @ about(h["N"], r(-sp))
                    if near or swing[k]:
                        R = about(h["N"], r(near * NEAR[k] - swing[k]) * (1 if s == "r" else -1)) @ R
                self.L[g.i[f"f{f}{m + 1}_{s}"]] = R
        j = [g.H(f"f1{m}_{s}") for m in (1, 2, 3)] + [g.tail[g.i[f"f13_{s}"]]]
        # The thumb: first swung in front of the palm (the fourth number), then bent across it.
        ax = unit(cross(unit(j[3] - j[0]), unit(h["N"] * 0.75 - h["T"] * 0.65)))
        along = unit(g.H(f"f31_{s}") - g.H(f"hand_{s}"))
        self.L[g.i[f"f11_{s}"]] = about(unit(cross(unit(j[3] - j[0]), along)), r(lay)) @ about(cross(h["T"], h["N"]), r(thumb[3])) @ about(ax, r(thumb[0]))
        self.L[g.i[f"f12_{s}"]] = about(ax, r(thumb[1]))
        self.L[g.i[f"f13_{s}"]] = about(ax, r(thumb[2]))

    # --- legs
    def leg(self, s, ankle, footR, knee, toe=0.0, most=0.997):
        """Put the ankle joint at `ankle` with the foot turned `footR`; the knee points towards `knee`. toe: the toes bent up (degrees)."""
        g = self.g
        a1, a2, f1, f2, h, tb = (g.i[f"{b}_{s}"] for b in ("leg1", "leg2", "shin1", "shin2", "foot", "toe"))
        s0, e0, w0 = g.head[a1], g.head[f1], g.head[h]
        u0, v0 = e0 - s0, w0 - e0
        l1, l2 = np.linalg.norm(u0), np.linalg.norm(v0)
        # (the leg stands almost straight at rest, so its hinge is told: the knee bends about X)
        n0 = unit(np.array([-1.0, 0, 0]) - unit(u0) * float(unit(u0) @ np.array([-1.0, 0, 0])))
        S = self.pos(f"leg1_{s}")
        self.ankle[s] = np.asarray(ankle, float)
        d = self.ankle[s] - S
        D = float(np.linalg.norm(d))
        self.reach["leg_" + s] = D / (l1 + l2)
        D2 = min(D, (l1 + l2) * most)
        a = d / D
        hint = np.asarray(knee, float)
        o = unit(hint - a * float(a @ hint))
        x = (D2 * D2 + l1 * l1 - l2 * l2) / (2 * D2)
        y = math.sqrt(max(l1 * l1 - x * x, 0.0))
        U, F = a * x + o * y, a * (D2 - x) - o * y
        n = cross(o, a)
        Ru = frame(U, n) @ frame(u0, n0).T
        Rf = frame(F, n) @ frame(v0, n0).T
        Rs = self.at("pelvis")[0]
        ax = unit(u0)
        Q = Rs.T @ Ru
        t = twist_about(Q, ax)
        self.L[a1] = Q @ about(ax, -t * 0.55)
        self.L[a2] = about(ax, t * 0.55)
        fx = unit(v0)
        H = Rf.T @ np.asarray(footR, float)
        t = twist_about(H, fx)
        self.L[f1] = Ru.T @ Rf @ about(fx, t * 0.25)
        self.L[f2] = about(fx, t * 0.45)
        self.L[h] = about(fx, -t * 0.70) @ H
        self.L[tb] = rx(math.radians(toe))
        self.knee_now = getattr(self, "knee_now", {})
        self.knee_now[s] = S + U

    def foot(self, s, a):
        """
        A foot on the floor: where the ankle stands over it when it is flat (x, y),
        how far the whole foot is lifted, its yaw, how far it is rolled (+ onto the
        heel, - onto the toes) and how far the knee turns out from the foot (degrees);
        and, if told, how far the toes are let go (0: as the floor bends them, 1: at ease).
        What is on the floor stays where it is (_rolled).
        """
        r = math.radians
        x, y, up, yaw, roll, out = a[:6]
        ease = a[6] if len(a) > 6 else soft(up, 0.0, 0.05)
        self.now["f" + s] = np.array(a, float)
        Z = rz(r(yaw))
        fwd, high, bend = _rolled(roll)
        q = r(yaw + (out if s == "l" else -out))
        self.leg(s, np.array([x, y, FLOOR + self.g.sole + ANKLE + high + up]) + Z @ np.array([0.0, fwd, 0.0]), Z @ rx(r(roll)),
                 (-math.sin(q), math.cos(q), 0.0), toe=bend * (1 - ease) + 6 * ease)

    def done(self, cloth=()):
        return Pose(self.root.copy(), quat(self.L), cloth)


@lru_cache(None)
def _rolls():
    """
    How a boot rolls on the floor, from its own sole. For every half degree, from
    85 up on the toes to 30 on the heel: how far forward and how far up the ankle
    has gone from where it stands over the flat foot, and how far the toes bend
    (they stay flat on the floor as long as they can). The point it stands on at
    each moment does not move, and nothing goes into the floor.
    """
    g, b = rig(), figure()["boots"]
    h, tb = g.i["foot_l"], g.i["toe_l"]
    on = (((b["I"] == h) | (b["I"] == tb)) * b["W"]).sum(1) > 0.99
    i = np.where(on & (b["V"][:, 2] < b["V"][:, 2].min() + 0.035))[0][::3]
    V, I, W = b["V"][i], b["I"][i], b["W"][i]
    r = math.radians
    toes = lambda q: q - 6 * (math.log1p(math.exp((q - 50) / 6)) - math.log1p(math.exp(-50 / 6)))

    def sole(a):
        R = rx(r(a))
        T = R @ rx(r(toes(max(-a, 0.0))))
        Rs, ts = np.tile(R, (g.n, 1, 1)), np.tile(-R @ g.head[h], (g.n, 1))
        Rs[tb], ts[tb] = T, R @ (g.head[tb] - g.head[h]) - T @ g.head[tb]
        return carry(blend(dual(Rs, ts), I, W), V)
    flat = sole(0.0)
    z = flat[:, 2].min()
    rows = [(0.0, 0.0, 0.0, 0.0)]
    for way, n in ((-1, 170), (1, 60)):
        y, last = 0.0, flat
        for k in range(1, n + 1):
            X = sole(way * k * 0.5)
            i = np.argmin(X[:, 2] - X[:, 2].min() + last[:, 2] - last[:, 2].min())
            y -= X[i, 1] - last[i, 1]
            rows.append((way * k * 0.5, y, z - X[:, 2].min(), toes(k * 0.5) if way < 0 else 0.0))
            last = X
    return np.array(sorted(rows)).T


def _rolled(roll):
    """A boot rolled so far (degrees, + onto the heel): the ankle's way forward and up, and the toes' bend."""
    a, *q = _rolls()
    return tuple(float(np.interp(roll, a, v)) for v in q)


def mix(a, b, k):
    """Between two poses."""
    k = float(k)
    if k <= 0:
        return a
    if k >= 1:
        return b
    c = {}
    for P, w in ((a, 1 - k), (b, k)):
        for n, x, v in P.cloth:
            c[(n, round(float(x), 6))] = c.get((n, round(float(x), 6)), 0) + v * w
    return Pose(a.root * (1 - k) + b.root * k, slerp(a.q, b.q, k), [(n, x, v) for (n, x), v in c.items()])


# --------------------------------------------------------------------------
# skin
# --------------------------------------------------------------------------
def dual(R, t):
    """Turns and shifts as dual quaternions (n,8)."""
    q = quat(R)
    w, x, y, z = q.T
    tx, ty, tz = t.T
    e = 0.5 * np.stack([-tx * x - ty * y - tz * z, tx * w + ty * z - tz * y, -tx * z + ty * w + tz * x, tx * y - ty * x + tz * w], 1)
    return np.concatenate([q, e], 1)


def blend(D, idx, wt):
    """Each vertex's own rigid move, from its bones: (turn quaternion, shift)."""
    q = D[idx]
    s = np.where((q[:, :, :4] * q[:, :1, :4]).sum(2) < 0, -1.0, 1.0) * wt
    b = (q * s[:, :, None]).sum(1)
    n = np.linalg.norm(b[:, :4], axis=1, keepdims=True)
    b = b / n
    w, r, ew, ev = b[:, :1], b[:, 1:4], b[:, 4:5], b[:, 5:8]
    return w, r, 2 * (w * ev - ew * r + np.cross(r, ev))


def carry(m, v):
    w, r, t = m
    c = np.cross(r, v) + w * v
    return v + 2 * np.cross(r, c) + t


def uncarry(m, v):
    w, r, t = m
    v = v - t
    c = np.cross(-r, v) + w * v
    return v + 2 * np.cross(-r, c)


# --------------------------------------------------------------------------
# hands: what they do
# --------------------------------------------------------------------------
EASE = np.array([[3, 20, 10], [5, 23, 12], [10.7, 23.8, 13], [3.9, 13.2, 14]], float)      # hanging, at ease; each finger lies against the next (dev/together.py)
EASE_THUMB = (0, 10, 14, -6)
LAY = 33.0             # the thumb beside the first finger, not out in front of the palm
CLOSE = 1.1            # the fingers of a hand at ease lie together
NEAR = (22.4, 2.1, -9.7, -23.2)      # how far each finger swings to lie beside the next (degrees)


def _hand(curl, thumb, spread=0.0, lay=0.0, near=0.0, swing=(0, 0, 0, 0), cup=0.0):
    """A hand's posture as one row of numbers, so that one can become another."""
    return np.array([*np.broadcast_to(np.asarray(curl, float), (4, 3)).reshape(-1), *thumb, spread, lay, near, *swing, cup], float)


def _told(h):
    """The same row, as Fig.fingers takes it."""
    return h[:12].reshape(4, 3), h[12:16], h[16], h[17], h[18], h[19:23], h[23]


# Closed round a handle of the wheel. Worked out from the hand's own skin and
# the handle's own turning (dev/grip_fit.py): each part of each finger bent
# until its flesh meets the wood, neighbours side by side, the thumb over the
# other way with its end against the middle finger's.
GRIP = _hand([[18.7, 39.9, 33.3], [47.5, 37.8, 41.8], [60.9, 22.2, 42.8], [60.5, 10.2, 27.3]], (-16.4, 13.9, 25.1, 46.9), 0, -2.2, 0, (-39.6, -4.3, -12.9, -16.8), 14)
SLANT = 60.0           # the handle lies across the palm at this angle from the fingers' own direction (degrees)
AXIS = (0.0760, 0.0395)     # and its middle is here: so far along the hand from the wrist, so far out of the palm (metres)
OPEN = _hand([[3, 15, 7], [6, 18, 8], [12.6, 13.6, 9], [10.6, 3.8, 9]], (-22, 14, 20, 36), 0, 0, 0, (-25.5, -3.3, 8.9, 26.5))          # about to take hold
HALF = _hand([[24, 43, 20], [28, 46, 22], [30.1, 43.8, 23], [26.6, 24.8, 24]], (2, 12, 14, 0), 0, 28, 0, (-28.4, -1.5, 11.5, 31.2))         # on its way through the air: half closed, the fingers together, the thumb beside them


def on_bar(s, middle, out, palm):
    """The wrist and the turn of a hand that holds a bar: its middle, its direction towards the thumb, and where the palm faces."""
    h, a = rig().hand[s], math.radians(SLANT)
    R = frame(out, palm) @ frame(math.cos(a) * h["F"] + math.sin(a) * h["T"], h["N"]).T
    return middle - R @ _axis(s), R


def _axis(s):
    """The middle of a held handle, from the wrist, in a hand at rest."""
    h = rig().hand[s]
    return AXIS[0] * h["F"] + AXIS[1] * h["N"]


# --------------------------------------------------------------------------
# at the helm
# --------------------------------------------------------------------------
# Angles on the wheel are clockwise from the top, as we see it (degrees). The
# right hand takes a grip at one o'clock and hauls it down; the left takes one
# at half past seven and heaves it up. TAKE: where on the clock; ON: when in the
# half turn. In between a hand comes back across the body, never both at once.
TAKE = {"r": (32.0, 138.0), "l": (221.0, 323.0)}
ON = {"r": (32.0, 138.0), "l": (131.0, 233.0)}
FEET = {"l": (-0.205, -1.99, 8.0), "r": (0.225, -2.25, -20.0)}
_moves = {}


def _move(name):
    if name not in _moves:
        with np.load(os.path.join(DATA, "moves.npz")) as d:
            for k in d.files:
                _moves[k] = d[k]
    return _moves[name]


def wave(name, x):
    """A row of the acting's own channels, from its harmonics; x: 0..1 round the cycle."""
    A = _move(name)
    n = (len(A) - 1) // 2
    k = np.arange(1, n + 1) * 2 * math.pi * x
    return A[0] + np.cos(k) @ A[1:n + 1] + np.sin(k) @ A[n + 1:]


ROUND = {"r": 80.0, "l": 80.0}      # how far round the handle the palm is (degrees); the same all through a hold: the hand is one with the wheel
LOOSE = (-46.0, 9.0, 5.0)          # a hand on its way: palm, wrist to the palm, wrist to the little finger, from its own forearm
WAY = (0.0, 0.05, 0.10, 0.15, 0.20, 0.27, 0.35, 0.45, 0.55, 0.65, 0.73, 0.80, 0.85, 0.90, 0.95, 1.0)      # moments of a hand's way back, from letting go to taking hold
OUT = {"r": (0, 0.0255, 0.0696, 0.1064, 0.1159, 0.1012, 0.0811, 0.0816, 0.0924, 0.1037, 0.1228, 0.1274, 0.1049, 0.0615, 0.0255, 0), "l": (0, 0.0229, 0.0548, 0.0958, 0.1161, 0.1195, 0.1001, 0.0849, 0.0948, 0.0883, 0.1, 0.1201, 0.1121, 0.0736, 0.0287, 0)}      # how far in front of the wheel it is then (metres)
LIFT = {"r": (0, 0.0286, 0.0664, 0.0781, 0.0715, 0.06, 0.0509, 0.025, 0.0094, 0.0155, 0.0179, 0.0161, 0.0145, 0.0082, 0.0018, 0), "l": (0, 0.0028, 0.013, 0.0277, 0.0326, 0.0256, 0.0159, 0.0036, 0.0058, 0.0425, 0.0681, 0.0827, 0.0857, 0.0682, 0.0244, 0)}     # and how far back from the handle its palm is
CARRY = {"r": (1.0, 1.0), "l": (1.0, 1.0)}       # how much of the wheel's own speed it leaves with, and arrives with


@lru_cache(None)
def _bend(T, V):
    """Second slopes of the smooth curve through the values V at T that starts and ends level."""
    h = np.diff(T)
    n = len(T)
    A, b = np.zeros((n, n)), np.zeros(n)
    A[0, :2], A[-1, -2:] = (2 * h[0], h[0]), (h[-1], 2 * h[-1])
    b[0], b[-1] = 6 * (V[1] - V[0]) / h[0], -6 * (V[-1] - V[-2]) / h[-1]
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        b[i] = 6 * ((V[i + 1] - V[i]) / h[i] - (V[i] - V[i - 1]) / h[i - 1])
    return np.linalg.solve(A, b)


def _curve(t, T, V):
    """Through the values V at the times T without a kick anywhere, level at both ends."""
    M = _bend(T, V)
    i = min(max(int(np.searchsorted(T, t, side="right")) - 1, 0), len(T) - 2)
    h = T[i + 1] - T[i]
    a, b = (T[i + 1] - t) / h, (t - T[i]) / h
    return a * V[i] + b * V[i + 1] + ((a ** 3 - a) * M[i] + (b ** 3 - b) * M[i + 1]) * h * h / 6


def _hand_way(s, th):
    """One hand's work: (the clock angle its turn follows, where the middle of its grip is, how closed, how far through its way back; how far lifted off)."""
    (a0, a1), (t0, t1) = TAKE[s], ON[s]
    u = (th - t0) % 180.0
    w = t1 - t0
    ring = lambda a: np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))])
    if u <= w:
        # (the fingers go on closing a moment after the palm lands, and loosen just before it leaves)
        k = min(soft(u, -5, 7), soft(u, w + 5, w - 6))
        return a0 + u, HUB + ring(a0 + u) * HAND_R, k, 0.0, 0.0
    m = 180.0 - w
    v = (u - w) / m
    q, h = v * v, v * v * v
    b = (2 * h - 3 * q + 1, h - 2 * q + v, -2 * h + 3 * q, h - q)
    L0, L1 = (HAND_R * math.radians(m) * x for x in CARRY[s])
    tan = lambda a: np.array([math.cos(math.radians(a)), 0, -math.sin(math.radians(a))])
    c = HUB + b[0] * HAND_R * ring(a1) + b[1] * L0 * tan(a1) + b[2] * HAND_R * ring(a0) + b[3] * L1 * tan(a0)
    c[1] -= _curve(v, WAY, OUT[s])
    a = a1 + (a0 - a1) * smooth(v, 0.0, 1.0) + m * v * (1 - v) * (1 - 2 * v)
    k = max(soft(u, w + 5, w - 6), soft(u, 180 - 5, 180 + 7))
    lift = _curve(v, WAY, LIFT[s])
    return a, c, k, v, lift


def _at_helm(th, c, feet=None):
    """
    The whole body at the wheel, from its channels; `feet` where they stand if
    not in the stroke's own places.
    """
    r = math.radians
    f = Fig()
    # the feet stay where they are; and the hips only as high as a knee that is not locked lets them
    feet = {s: np.array((x, y, 0, yaw, 0, 0) if feet is None else feet[s], float) for s, (x, y, yaw) in FEET.items()}
    p = np.array([c[0], -2.1 + c[1], FLOOR + rig().sole + 0.902 + c[2], c[3], c[4], c[5]])
    p = _rise({"p": p, "fl": feet["l"], "fr": feet["r"]}, 0.995, p[2], 0.005)["p"]
    f.pelvis(p[:3], *p[3:])
    f.spine(c[6], c[7], c[8])
    hands = {}
    for i, s in enumerate("rl"):
        k = 1 if s == "r" else -1
        a, mid, grip, v, lift = _hand_way(s, th)
        out = np.array([math.sin(r(a)), 0, math.cos(r(a))])
        tan = np.array([math.cos(r(a)), 0, -math.sin(r(a))])
        psi = r(ROUND[s])
        palm = math.cos(psi) * np.array([0, 1.0, 0]) - k * math.sin(psi) * tan
        W, R = on_bar(s, mid - palm * lift, out, palm)
        reach = dict(elbow=np.array([k * c[11 + i], -c[13 + i], -0.7]), up=c[15 + i], fwd=c[17 + i])
        f.arm(s, W, R, **reach)
        q = soft(v, 0.08, 0.42) * soft(v, 0.92, 0.56)
        for _ in range(2 if q > 0 else 0):
            # (between two holds the hand is its forearm's, not the wheel's)
            _, F, _, _, n, _ = f.bent[s]
            H = mat(slerp(quat(R), quat(f.turned(s, F, unit(n), *LOOSE)), q))
            f.arm(s, mid - H @ (_axis(s) + rig().hand[s]["N"] * lift), H, **reach)
        o = max(soft(v, 0.18, 0.05), soft(v, 0.80, 0.93))
        f.fingers(s, *_told((HALF * (1 - o) + OPEN * o) * (1 - grip) + GRIP * grip))
        hands[s] = mid
    for s in FEET:
        f.foot(s, feet[s])
    # the head follows the work, a little behind it
    w = 0.5 + 0.5 * math.sin(r(2 * (th - 52)))
    eye = f.pos("head") + np.array([0, 0.06, 0.08])
    f.gaze((hands["r"] * w + hands["l"] * (1 - w)) * 0.75 + HUB * 0.25 - eye, 0.62, limit=(40, 30, 45))
    return f


def helm(theta):
    """At the wheel, turning it: theta radians, clockwise as we see it. Repeats every half turn."""
    th = math.degrees(theta) % 180.0
    f = _at_helm(th, wave("helm", th / 180.0))
    helm.last = f
    return f.done([("helm", th / 180.0, 1.0)])


START_AT, START_TH = -4.0, 45.0      # when we first see them, and where in their pull they are then (degrees)
START_ROWS = 3.2                     # seconds: how long the start's own channels run
LUNGE = {"r": (0.24, -2.05, 0, -30, 0, 12), "l": (-0.4806, -2.32, 0, 30, -22, 3)}      # their feet then


def _hop(T, a, b):
    """How high a foot is that goes somewhere between a and b: off the floor just before it sets out, down when it is there."""
    return math.sin(math.pi * soft(T, a - 0.05, b + 0.04))


def start(t):
    """
    The first seconds, t = -4.0 to 0: both hands on the wheel, the whole body in
    it, and nothing moves yet; it gives, and from there on it is the stroke.
    Follows the timeline's own wheel, which has to start from rest (starts()).
    """
    T = min(max(t - START_AT, 0.0), -START_AT)
    th = math.degrees(stroke(t)) % 180.0
    if "start" not in _moves:
        wave("helm", 0.0)
    K = _moves["start"]
    c = _path(T, np.linspace(0, START_ROWS, len(K)), K)
    # the long leg pushes until the weight is off it, then comes in; the other goes back to where the stroke has it
    feet = {}
    for s, (a, b, up), heel in (("l", (1.18, 1.72, 0.055), -40), ("r", (2.42, 2.84, 0.045), -24)):
        v = smooth(T, a - 0.04, b + 0.04)
        x, y, yaw = FEET[s]
        p = np.array(LUNGE[s], float)
        p, h = p * (1 - v) + np.array([x, y, 0, yaw, 0, 0]) * v, p[4]
        p[2] = up * _hop(T, a - 0.04, b + 0.04)
        p[4] = h * (1 - v) + (heel - h) * soft(T, a - 1.05, a) * soft(T, b, a + 0.05)
        feet[s] = p
    f = _at_helm(th, wave("helm", th / 180.0) + c[:19], feet)
    f.neck(*(f.now["nk"] + c[19:22]))
    start.last = f
    return f.done([("start", T, 1.0)])


HAUL = 135.0                    # degrees: three handles
HAUL_FOR = (22.0, 43.0, 57.5, 69.0)


def stroke(t):
    """
    Where in their pull they are at t (radians, as helm() takes it): the wheel's
    own turn, but at the start as many handles ahead of it as put both hands up
    at START_AT, and at the presses three handles ahead: so that every stamp
    comes down at the bottom of a pull, with all their weight on the wheel. They
    change from the one to the other, and back to none, while nobody can see them.
    """
    import timeline as TM

    a, b, c, d = HAUL_FOR
    k, off = soft(t, a, b), soft(t, c, d)
    ahead = (_ahead() * (1 - k) + (HAUL if starts() else 0.0) * k) * (1 - off)
    return float(TM.wheel(t)) + math.radians(ahead)


@lru_cache(None)
def _ahead():
    import timeline as TM

    a = (START_TH - math.degrees(float(TM.wheel(START_AT))) + 90) % 180 - 90
    return 45.0 * round(a / 45.0) if starts() else 0.0


@lru_cache(None)
def starts():
    """Whether the timeline's wheel starts from rest at START_AT with two handles where the hands are."""
    import timeline as TM

    a = math.degrees(float(TM.wheel(START_AT)))
    return abs((a - START_TH + 22.5) % 45 - 22.5) < 0.5 and abs(math.degrees(float(TM.wheel(START_AT + 0.05))) - a) < 0.5


# --------------------------------------------------------------------------
# a body told by its joints, so that one posture can become another
# --------------------------------------------------------------------------
# p: pelvis (x y z, yaw tilt roll); sp, nk: spine and neck (flex side turn);
# ar al: the arms' nine angles; hr hl: the hands; fr fl: the feet.
def _state(f):
    S = dict(f.now)
    for s in "rl":
        S["a" + s] = f.arm_read(s)
    return S


CLEAR = 0.007          # metres of air between a hanging hand and the trousers
_beside = {}


def _hand_and_leg(s):
    """A hundred points of a hand, and the outside of the trouser leg beside it, as it hangs on the average (points at rest, bones, weights)."""
    if s not in _beside:
        fg, g, k = figure(), rig(), (1 if s == "r" else -1)
        q = fg["hands"]
        b = [i for i, n in enumerate(g.names) if n.endswith("_" + s) and (n.startswith(("hand", "meta", "fore2")) or (n[0] == "f" and n[1].isdigit()))]
        j = np.where((np.isin(q["I"], b) * q["W"]).sum(1) > 0.7)[0]
        # (spread evenly: each next one is the furthest from those there are)
        v = q["V"][j]
        pick, d = [0], np.linalg.norm(v - v[0], axis=1)
        for _ in range(99):
            pick.append(int(d.argmax()))
            d = np.minimum(d, np.linalg.norm(v - v[pick[-1]], axis=1))
        j = j[pick]
        hand = q["V"][j], q["I"][j], q["W"][j]
        q = fg["cloth"]
        f = os.path.join(DATA, "folds.npz")
        V = np.load(f)["mean"].reshape(-1, 3).astype(float) if os.path.exists(f) else q["V"]
        n = np.zeros_like(V)
        A = q["F"]
        c = np.cross(V[A[:, 2]] - V[A[:, 0]], V[A[:, 3]] - V[A[:, 1]])
        for i in range(4):
            np.add.at(n, A[:, i], c)
        j = np.where((V[:, 0] * k > 0.03) & (V[:, 2] > 0.45) & (V[:, 2] < 0.985) & (n[:, 0] * k > 0.12 * np.linalg.norm(n, axis=1)))[0][::4]
        _beside[s] = hand, (V[j], q["I"][j], q["W"][j])
    return _beside[s]


def _into(f, s):
    """How far a hanging hand is into the trouser leg beside it, straight sideways, in metres (minus: clear of it by so much; well clear is -1)."""
    k = 1 if s == "r" else -1
    R, t = globals_of(f.done())
    D = dual(R, t)
    (hv, hi, hw), (cv, ci, cw) = _hand_and_leg(s)
    h = carry(blend(D, hi, hw), hv)
    a = R[rig().i["pelvis"]][:, 0].copy()
    a[2] = 0
    a = unit(a)
    b = np.array([-a[1], a[0], 0.0])
    c = carry(blend(D, ci, cw), cv)
    hx, hy, cx, cy = k * (h @ a), h @ b, k * (c @ a), c @ b
    o = cx.mean()                 # (from the leg itself: they do not always stand in the middle of the hall)
    hx, cx = hx - o, cx - o
    if hx.min() > cx.max() + 0.10 or h[:, 2].min() > c[:, 2].max() + 0.05:
        return -1.0
    w = np.exp(-((hy[:, None] - cy) ** 2 + (h[:, 2, None] - c[:, 2]) ** 2) / (2 * 0.013 ** 2))
    much = w.sum(1)
    n = (w @ cx) / np.maximum(much, 1e-9) - hx - 0.02 * np.minimum(0.35 / np.maximum(much, 1e-6), 50)
    m = n.max()
    return max(-1.0, float(m + 0.003 * math.log(np.exp((n - m) / 0.003).sum() / 6)))


def _give(n, w=0.010):
    """The way to go for so much too near: none while it is clear, all of it when it is not, eased between."""
    y = n + CLEAR
    return 0.0 if y <= -w else y if y >= w else (y + w) ** 2 / (4 * w)


def _build(S):
    f = Fig()
    f.pelvis(S["p"][:3], *S["p"][3:])
    f.spine(*S["sp"])
    f.neck(*S["nk"])
    for s in "rl":
        h = S["h" + s]
        f.arm_by(s, S["a" + s])
        f.fingers(s, *_told(h))
        f.foot(s, S["f" + s])
    # a hanging arm gives way to the leg beside it
    for s in "rl":
        a = S["a" + s].copy()
        for _ in range(3):
            d = _give(_into(f, s))
            if d <= 0:
                break
            a[3] += math.degrees(d / 0.66)
            f.arm_by(s, a)
    return f


def _rise(S, most=0.988, want=None, ease=0.006):
    """
    The pelvis as high as its legs let it stand (or as high as `want`, where
    that is lower), eased between the two so it never jumps from one to the other.
    """
    g, f = rig(), Fig()
    f.pelvis(S["p"][:3], *S["p"][3:])
    top = []
    for s in "lr":
        f.foot(s, S["f" + s])
        j, k, h = g.i[f"leg1_{s}"], g.i[f"shin1_{s}"], g.i[f"foot_{s}"]
        L = (np.linalg.norm(g.head[k] - g.head[j]) + np.linalg.norm(g.head[h] - g.head[k])) * most
        d = f.pos(f"leg1_{s}") - f.ankle[s]
        top.append(S["p"][2] - d[2] + math.sqrt(max(L * L - d[0] ** 2 - d[1] ** 2, 1e-4)))
    if want is not None:
        top.append(want)
    t = min(top)
    S["p"] = S["p"].copy()
    S["p"][2] = t - ease * math.log(sum(math.exp(-(x - t) / ease) for x in top))
    return S


def _down_to(S, most, how=1.0):
    """The pelvis no higher than its legs let it stand; `how` much of that (0: just as it is)."""
    z = S["p"][2]
    S = _rise(S, most, z, 0.004)
    S["p"][2] = z + (S["p"][2] - z) * how
    return S


def _to(a, b, w):
    """From state a towards b; w is one number, or one for each part ("" for the rest)."""
    g = (lambda k: w) if not isinstance(w, dict) else (lambda k: w.get(k, w.get("", 0.0)))
    return {k: a[k] * (1 - g(k)) + b[k] * g(k) for k in a}


def _path(t, T, V, a=0.0, b=0.0):
    """Through the values V at the times T, smoothly, never past them; a and b: how fast it comes in and goes out."""
    T, V = np.asarray(T, float), np.asarray(V, float)
    if t <= T[0]:
        return V[0]
    if t >= T[-1]:
        return V[-1]
    h = np.diff(T)
    sh = (-1,) + (1,) * (V.ndim - 1)
    d = np.diff(V, axis=0) / h.reshape(sh)
    m = np.zeros_like(V)
    m[0], m[-1] = a, b
    w1, w2 = (2 * h[1:] + h[:-1]).reshape(sh), (h[1:] + 2 * h[:-1]).reshape(sh)
    p, q = d[:-1], d[1:]
    with np.errstate(divide="ignore", invalid="ignore"):
        m[1:-1] = np.where(p * q > 0, (w1 + w2) / (w1 / p + w2 / q), 0)
    i = int(np.searchsorted(T, t, side="right") - 1)
    u = (t - T[i]) / h[i]
    return (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h[i] * m[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h[i] * m[i + 1]


def _bow(t, T, V, a, b):
    """The smooth curve through the values V at the times T that comes in with the slope a and goes out with b."""
    T, V = np.asarray(T, float), np.asarray(V, float)
    h, d = np.diff(T), np.diff(V) / np.diff(T)
    n = len(T)
    M, q = np.eye(n), np.zeros(n)
    q[0], q[-1] = a, b
    for i in range(1, n - 1):
        M[i, i - 1:i + 2] = h[i], 2 * (h[i - 1] + h[i]), h[i - 1]
        q[i] = 3 * (h[i] * d[i - 1] + h[i - 1] * d[i])
    m = np.linalg.solve(M, q)
    i = min(max(int(np.searchsorted(T, t, side="right") - 1), 0), n - 2)
    u = (t - T[i]) / h[i]
    return (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h[i] * m[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h[i] * m[i + 1]


@lru_cache(64)
def _knots(T, lead):
    """The moments of _flow (one more just inside each end, so that it can start and stop gently), and what turns values into bends."""
    K = np.array([T[0], T[0] + lead, *T[1:-1], T[-1] - lead, T[-1]], float)
    h, m = np.diff(K), len(K)
    # the values at the two extra moments follow from standing still at the ends: y1 = y0 + h0^2/6 M1, and the same at the far end
    A, B = np.zeros((m, m)), np.zeros((m, len(T)))
    row = np.zeros((m, len(T)))                      # y as told values ...
    bend = np.zeros((m, m))                          # ... and what the bends add to it
    row[0, 0] = row[1, 0] = row[-1, -1] = row[-2, -1] = 1
    for i in range(1, len(T) - 1):
        row[i + 1, i] = 1
    bend[1, 1], bend[-2, -2] = h[0] ** 2 / 6, h[-1] ** 2 / 6
    A[0, 0] = A[-1, -1] = 1
    for j in range(1, m - 1):
        A[j, j - 1], A[j, j], A[j, j + 1] = h[j - 1], 2 * (h[j - 1] + h[j]), h[j]
        d = lambda q: 6 * ((q[j + 1] - q[j]) / h[j] - (q[j] - q[j - 1]) / h[j - 1])
        B[j] = d(row)
        A[j] -= d(bend)
    M = np.linalg.solve(A, B)
    return K, M, row + bend @ M


def _flow(t, T, V, lead=0.10):
    """
    Through the values V at the times T in one movement: neither the speed nor
    the acceleration ever jumps, and it starts and ends at rest. (Where _path
    stops at every turning point, this one swings through it.)
    """
    V = np.asarray(V, float)
    if t <= T[0]:
        return V[0]
    if t >= T[-1]:
        return V[-1]
    K, M, Y = _knots(tuple(float(x) for x in T), lead)
    i = int(np.searchsorted(K, t, side="right") - 1)
    h, a, b = K[i + 1] - K[i], K[i + 1] - t, t - K[i]
    w = (M[i] * a ** 3 + M[i + 1] * b ** 3) / (6 * h) + (Y[i] / h - M[i] * h / 6) * a + (Y[i + 1] / h - M[i + 1] * h / 6) * b
    return w @ V


STAND_Z = FLOOR + 0.028 + 0.902      # the pelvis over two nearly straight legs


# --------------------------------------------------------------------------
# hands off, and what comes after it
# --------------------------------------------------------------------------
LETGO_TIME = 2.4       # seconds that let_go is made for
WHEEL_RATE = 0.94      # the wheel's own pace before it
AWAY = {"r": (0.225, -2.25, -20.0), "l": (-0.085, -2.415, 11.0)}     # where the feet are after the half step back: hip width
MIDDLE = 0.0635        # where the pelvis is when both feet carry the same
TAU = 2 * math.pi


def _feet(at, dx=0.0, out=3.0):
    return {"f" + s: np.array([x + dx, y, 0, a, 0, out]) for s, (x, y, a) in at.items()}


HANG = {"r": np.array([-1.5, 5.0, 4.0, 14.6, 8.0, 17.0, 24.0, 5.0, 3.0]), "l": np.array([-2.5, 6.5, 0.5, 12.2, 5.0, 21.0, 22.0, 7.0, 2.0])}      # how the arms hang then


FALL_RATE = 120        # rows a second


def _fallen(s, T):
    """
    How far an arm still is from hanging (its nine angles), T seconds after they
    let go: from the moment the hand is its own (GONE) it comes down by its own
    weight, swings and comes to rest. Worked out once, with the arm's own masses,
    while the muscles give up (dev/fall.py).
    """
    A = _move("fall_" + s)
    x = max((T - GONE[s]) * FALL_RATE, 0.0)
    i = int(x)
    if i >= len(A) - 2:
        return np.zeros(9)
    u = x - i
    p, q, r, w = A[max(i - 1, 0)], A[i], A[i + 1], A[i + 2]
    return q + 0.5 * u * (r - p + u * (2 * p - 5 * q + 4 * r - w + u * (3 * (q - r) + w - p)))


def _watch_state(t):
    """Stands where the wheel left them, getting their breath; the head a little bowed."""
    deep = 0.75 + 0.9 * math.exp(-max(t, 0) / 2.6)
    b = math.sin(TAU * t / 3.7 - 0.9) * deep
    sway = math.sin(TAU * t / 8.3)
    return dict(
        p=np.array([0.054 + 0.015 * sway, -2.338, STAND_Z - 0.015 + 0.001 * b, -2.0, -0.5, -1.6 - 1.0 * sway]),
        sp=np.array([12.5 - 1.3 * b, 1.6 + 1.1 * sway, 2.0]),
        nk=np.array([16.0 + 0.7 * b, 1.0, 1.5 + 2.2 * sway]),
        ar=HANG["r"] + np.array([1.5 * b, 0, -0.6 * b, 0.7 * b + 0.9 * sway, 0, 1.2 * b, 0, 0, 0]) + _fallen("r", t + LETGO_TIME),
        al=HANG["l"] + np.array([1.5 * b, 0, -0.6 * b, 0.7 * b, 0, 1.2 * b, 0, 0, 0]) + _fallen("l", t + LETGO_TIME),
        hr=_hand(EASE, EASE_THUMB, 0, LAY, CLOSE), hl=_hand(EASE + [1.5, 2, 1], EASE_THUMB, 0, LAY + 2, CLOSE), **_feet(AWAY))


def _sky_state(t):
    """Head back, chest open, the weight on the heels: what they see goes round and round."""
    k = 1 - math.exp(-max(t, 0) / 1.6)
    b = math.sin(TAU * t / 4.4) * k
    turn = k * (17 * math.sin(TAU * t / 8.6) + 5 * math.sin(TAU * t / 4.7 + 0.6) - 5 * math.sin(0.6))
    nod = k * (4 * math.sin(TAU * t / 6.1 + 1.9) - 4 * math.sin(1.9))
    sway = k * math.sin(TAU * t / 7.3)
    return dict(
        p=np.array([0.050 + 0.010 * sway, -2.372 + 0.006 * math.sin(TAU * t / 5.9) * k, STAND_Z - 0.013, -2 + 0.10 * turn, -4.5, -1.6 - 0.8 * sway]),
        sp=np.array([-10.0 - 1.1 * b, 1.4 + 0.8 * sway, 2 + 0.22 * turn]),
        nk=np.array([-37.0 + nod, 1.0 + 0.10 * turn, 2 + 0.55 * turn]),
        ar=np.array([1.0 + 1.3 * b, -4.0, -7.0 + 1.5 * sway, 19.0 + 0.8 * b, -4.0, 20.0 + 1.5 * b, -44.0 - 3 * sway, -7.0, 4.0]),
        al=np.array([0.5 + 1.3 * b, -5.0, -10.0 - 1.5 * sway, 17.5 + 0.8 * b, -3.0, 24.0 + 1.5 * b, -36.0 + 3 * sway, -5.0, 3.0]),
        hr=_hand(EASE + [-5, -4, -2], (-3, 6, 8, 0), 0, LAY - 12, CLOSE * 0.6), hl=_hand(EASE + [-3, -2, -1], (-2, 7, 9, 0), 0, LAY - 9, CLOSE * 0.7), **_feet(AWAY))


STAND_CYCLE = 12.4     # the weight goes from one leg to the other and back
EASY = {"r": (0.250, -2.250, -20.0), "l": (-0.005, -2.415, 11.0)}     # where their feet are when we come back to them in the evening: a little closer together
EASY_AT = 121.0        # when they move them (in seconds of the film: nobody sees them then, from 107 to 143)


def _stand_state(t, dx=0.0, easy=0.0):
    """Easy, the weight on one leg and then the other, watching the line overhead; easy: 1 with the feet as in EASY."""
    w = math.sin(TAU * t / STAND_CYCLE + 0.9)
    w = math.tanh(2.3 * w) / math.tanh(2.3)
    b = math.sin(TAU * t / (STAND_CYCLE / 3))
    look = 13 * math.sin(TAU * t / STAND_CYCLE + 2.4) + 5 * math.sin(2 * TAU * t / STAND_CYCLE + 0.4)
    z = STAND_Z
    feet = _feet(AWAY, dx)
    if easy > 0:
        for s, k in (("l", soft(easy, 0.0, 0.45)), ("r", soft(easy, 0.55, 1.0))):
            feet["f" + s][:4] += (np.array([*EASY[s][:2], 0, EASY[s][2]]) - np.array([*AWAY[s][:2], 0, AWAY[s][2]])) * k + np.array([0, 0, 0.02, 0]) * math.sin(math.pi * k)
    return _rise(dict(
        p=np.array([MIDDLE + dx + 0.0525 * easy + (0.078 - 0.014 * easy) * w, -2.345, z, -2 + 1.5 * w, 0.5, -3.6 * w]),
        sp=np.array([4.0 - 1.0 * b, 4.6 * w, 1.5 - 1.5 * w + 0.08 * look]),
        nk=np.array([-13.0 + 2.0 * math.sin(TAU * t / STAND_CYCLE + 4.0), -1.6 * w + 0.12 * look, 1 + 0.75 * look]),
        ar=np.array([-1.0 + 1.1 * b - 0.8 * w, 3.0, 3.0 + 1.5 * w, 11.2 + 0.5 * b - 1.0 * w, 6.0, 15.0 + 0.8 * b + 2 * w, 26.0, 3.0, 3.0]),
        al=np.array([-1.0 + 1.1 * b + 0.8 * w, 4.0, 1.0 + 1.5 * w, 10.3 + 0.5 * b + 1.0 * w, 4.0, 18.0 + 0.8 * b - 2 * w, 22.0, 5.0, 2.0]),
        hr=_hand(EASE, EASE_THUMB, 0, LAY, CLOSE), hl=_hand(EASE + [1.5, 1.5, 1], EASE_THUMB, 0, LAY + 2, CLOSE), **feet))


# Each hand has its own moment. RIDE: how long it goes along with its handle
# (all the way until, not at all from); BACK: when it slides back off it; GONE:
# from when on the arm falls. PEEL: when its fingers open, from the first finger
# to the little one, then the thumb: the little finger lets go first.
RUN_DOWN = 3.6         # seconds until the wheel, left to itself, stands still
RIDE = {"r": (0.36, 0.90), "l": (0.10, 0.54)}      # (the left arm is stretched already: it cannot follow far)
BACK = {"r": (0.17, 0.24, 0.72), "l": (0.06, 0.19, 0.60)}
GONE = {"r": 0.38, "l": 0.40}
PEEL = {"r": (0.15, 0.10, 0.05, 0.0, 0.03), "l": (0.16, 0.12, 0.08, 0.03, 0.05)}
PEELS = 0.24           # how long one finger takes
FLAT = _hand([[0, 6, 3], [2, 8, 4], [5, 7, 4], [4, 2, 4]], (-20, 8, 10, 24), 0, 0, 0, (-25.5, -3.3, 8.9, 26.5))      # flat, to slide off
SOFT = _hand([[11, 21, 10], [16, 26, 13], [21, 27, 14], [21, 21, 14]], (-9, 11, 13, 16), 0, 8, 0, (-22.0, -2.6, 6.6, 21.0))      # open, and nothing in it
_ROW = [[0, 1, 2, 19], [3, 4, 5, 20], [6, 7, 8, 21], [9, 10, 11, 22], [12, 13, 14, 15]]      # whose numbers they are in a hand's row


def _spun(T):
    """How far the wheel has gone on by itself, T seconds after they let go (degrees)."""
    w = min(max(T, 0.0), RUN_DOWN)
    return math.degrees(WHEEL_RATE * (w - w * w / RUN_DOWN + w ** 3 / (3 * RUN_DOWN ** 2)))


def _leaving(s, th, T):
    """A hand that leaves its handle: where on the clock it is, how far back towards them, how far its palm is off the wood."""
    a, b = RIDE[s]
    d = b - a
    w = min(max((T - a) / d, 0.0), 1.0)
    pace = math.degrees(WHEEL_RATE) * (1 - a / RUN_DOWN) ** 2
    far, t0, t1 = BACK[s]
    return _hand_way(s, th)[0] + _spun(min(T, a)) + pace * d * (w - w ** 4 * (2.5 - 3 * w + w * w)), far * smooth(T, t0, t1), 0.014 * soft(T, t0 - 0.06, t0 + 0.10)


def _peeling(s, T, last):
    """Its fingers: round the wood, then open one after another, soft, and at ease (`last`) when the arm hangs."""
    g = GONE[s]
    fall = _hand(EASE + [-4, -5, -2], (-4, 10, 13, 4), 0, LAY - 8, CLOSE * 0.7)
    out = np.empty(24)
    rows = np.array([GRIP, FLAT, SOFT, SOFT * 0.35 + fall * 0.65, last])
    for k, t0 in enumerate(PEEL[s]):
        out[_ROW[k]] = _flow(T, [t0, t0 + PEELS, t0 + PEELS + 0.34, max(g, t0 + PEELS) + 0.80, LETGO_TIME], rows[:, _ROW[k]], 0.06)
    t0 = PEEL[s][3]
    j = [16, 17, 18, 23]
    out[j] = _flow(T, [t0, t0 + PEELS + 0.10, t0 + PEELS + 0.40, g + 0.95, LETGO_TIME], rows[:, j], 0.06)
    return out


def _letting(theta, T):
    """Everything but the arms, T seconds after they let go: (the state, where the stroke is)."""
    # the stroke runs on for a moment and dies away
    a, d = 0.14, 0.56
    w = min(max((T - a) / d, 0.0), 1.0)
    th = math.degrees(theta + WHEEL_RATE * (min(T, a) + d * (w - w ** 4 * (2.5 - 3 * w + w * w)))) % 180.0
    A, B = _state(_at_helm(th, wave("helm", th / 180.0))), _watch_state(T - LETGO_TIME)
    S = _to(A, B, {"": 0.0, "p": smooth(T, 0.10, 1.95), "sp": smooth(T, 0.30, 2.3), "fr": 1.0})
    # over the right foot, then onto both
    S["p"] = S["p"] + np.array([0.100 * smooth(T, 0.25, 1.0) * smooth(T, 1.95, 1.12), 0, -0.016 * smooth(T, 0.85, 1.5) * smooth(T, 2.35, 1.55), 0, 0, -3.0 * smooth(T, 0.4, 1.0) * smooth(T, 1.85, 1.25)])
    # a breath in while the hands are still up there; it goes out as the arms come down, and the head goes with it
    S["sp"] = S["sp"] + np.array([-3.4 * smooth(T, 0.20, 0.80) * smooth(T, 1.55, 0.85) + 2.0 * smooth(T, 0.95, 1.65) * smooth(T, 2.38, 1.60), 0, 0])
    S["nk"] = B["nk"] + _flow(T, [0, 0.42, 0.88, 1.34, 1.86, LETGO_TIME], [A["nk"] - B["nk"], A["nk"] * 0.45 + [0, 0, -1] - B["nk"], np.array([0, 0.5, -3]) - B["nk"], np.array([9, 1, -4]) - B["nk"], np.array([17.5, 1, 0.4]) - B["nk"], [0, 0, 0]])
    # half a step back
    a, b = A["fl"], B["fl"]
    S["fl"] = a + (b - a) * smooth(T, 0.88, 1.52)
    S["fl"][2] = 0.045 * _hop(T, 0.88, 1.52)
    S["fl"][4] = -22 * smooth(T, 0.34, 1.06) * smooth(T, 1.52, 1.06) - 8 * smooth(T, 1.28, 1.50) * smooth(T, 1.82, 1.50)
    S["fr"][5] = 3.0 * smooth(T, 0.1, 1.3)
    return S, B, th


def _off_the_wheel(S, theta, T, only="rl"):
    """The arms' nine angles while the hands are still where their handles leave them, for the body as it stands in S."""
    th = math.degrees(theta) % 180.0
    c = wave("helm", th / 180.0)
    f, r, out = Fig(), math.radians, {}
    f.pelvis(S["p"][:3], *S["p"][3:])
    f.spine(*S["sp"])
    for i, s in enumerate("rl"):
        if s not in only:
            continue
        k = 1 if s == "r" else -1
        a, back, lift = _leaving(s, th, T)
        away, tan = np.array([math.sin(r(a)), 0, math.cos(r(a))]), np.array([math.cos(r(a)), 0, -math.sin(r(a))])
        palm = math.cos(r(ROUND[s])) * np.array([0, 1.0, 0]) - k * math.sin(r(ROUND[s])) * tan
        W, R = on_bar(s, HUB + away * HAND_R - np.array([0, back, 0]) - palm * lift, away, palm)
        f.arm(s, W, R, elbow=np.array([k * c[11 + i], -c[13 + i], -0.7]), up=c[15 + i] + 13 * i * smooth(T, 0.0, 0.42), fwd=c[17 + i] + 11 * i * smooth(T, 0.0, 0.42))      # (the wheel draws the left shoulder up with it)
        out[s] = f.arm_read(s)
    return out


def _let_go_state(theta, T):
    """The whole state T seconds after they let go."""
    S, B, _ = _letting(theta, T)
    up = [s for s in "rl" if T < GONE[s]]
    held = _off_the_wheel(S, theta, T, up) if up else {}
    for s in "rl":
        S["a" + s] = held.get(s, B["a" + s])
        S["h" + s] = _peeling(s, T, B["h" + s])
    return S


def let_go(theta, u):
    """Hands off the wheel: from helm(theta) at u=0 to watch(0) at u=1. Made to last LETGO_TIME seconds, from a wheel angle of 42.5 degrees (both hands up)."""
    T = min(max(u, 0.0), 1.0) * LETGO_TIME
    f = let_go.last = _build(_let_go_state(theta, T))
    return f.done([("off", T, 1.0)])


def watch(t):
    """After it: stands still, arms down, breathing, the head a little bowed; t in seconds from the end of let_go."""
    f = watch.last = _build(_watch_state(t))
    return f.done([("off", LETGO_TIME + min(max(t, 0.0), OFF["look"] - LETGO_TIME), 1.0)])


OFF = {"look": 5.8, "down": 12.2, "stand": 16.8}       # seconds after LET_GO: when they look up, look down, and are easy again


def look_up(t):
    """The head comes up, the chest opens, the arms drift out a little; then they go on looking. t in seconds; look_up(0) is watch(3.4)."""
    A, B = _watch_state(OFF["look"] - LETGO_TIME + t), _sky_state(t - 2.0)
    S = _to(A, B, {"": smooth(t, 0.5, 2.6), "nk": smooth(t, 0.0, 2.1), "sp": smooth(t, 0.35, 2.4), "p": smooth(t, 0.5, 2.5), "ar": smooth(t, 0.75, 2.9), "al": smooth(t, 0.9, 3.15)})
    f = look_up.last = _build(S)
    return f.done([("off", OFF["look"] + min(max(t, 0.0), OFF["down"] - OFF["look"]), 1.0)])


def look_down(t):
    """From looking up: down at the floor that has closed round their feet, then at their own hands, then easy. t in seconds, about 4.6 of them; look_down(0) is look_up(6.4)."""
    U = OFF["down"] - OFF["look"]
    A, D = _sky_state(U + t - 2.0), _stand_state(t - (OFF["stand"] - OFF["down"]))
    b = math.sin(TAU * t / 4.1)
    floor = dict(A, p=np.array([0.056, -2.335, STAND_Z - 0.020, -2, 3.0, -1.0]), sp=np.array([13.0 - b, 0.6, 1.0]), nk=np.array([33.0, 0, 3.0]),
                 ar=np.array([-1, 5, 9, 13, 6, 24, 4, 2, 3.0]), al=np.array([-1.5, 6, 5, 14, 5, 28, 6, 3, 2.0]), hr=_hand(EASE + [-1, -2, -1], EASE_THUMB, 0, LAY - 2, CLOSE), hl=_hand(EASE + [-0.5, -1, 0], EASE_THUMB, 0, LAY - 1, CLOSE))
    turn = 26 * soft(t, 2.75, 3.5)
    hands = dict(floor, sp=np.array([9.5 - b, 0.4, 0.5]), nk=np.array([30.0, 0, -1.0]),
                 ar=np.array([0, 5, 15, 5, 24, 82, -76 + turn, 10, -2.0]), al=np.array([-0.5, 6, 11, 6, 22, 88, -70 + turn * 0.8, 12, -2.0]),
                 hr=_hand(EASE + [-5, -3, 0], (-4, 8, 10, -3), 0, LAY - 10, CLOSE * 0.65), hl=_hand(EASE + [-3, 0, 0], (-3, 8, 10, -3), 0, LAY - 8, CLOSE * 0.75))
    S = _to(A, floor, {"": smooth(t, 0.1, 1.25), "nk": smooth(t, 0.0, 1.05), "fr": 0.0, "fl": 0.0})
    S["nk"] = S["nk"] + np.array([0, 0, 1.0]) * (9 * math.sin(TAU * (t - 0.9) / 2.2)) * soft(t, 0.9, 1.2) * soft(t, 2.1, 1.7)
    S = _to(S, hands, {"": smooth(t, 1.55, 2.6), "ar": smooth(t, 1.45, 2.55), "al": smooth(t, 1.65, 2.75), "fr": 0.0, "fl": 0.0})
    S = _to(S, D, {"": smooth(t, 3.35, 4.6), "ar": smooth(t, 3.25, 4.35), "al": smooth(t, 3.4, 4.55), "nk": smooth(t, 3.5, 4.6), "fr": 0.0, "fl": 0.0})
    f = look_down.last = _build(S)
    return f.done([("off", OFF["down"] + min(max(t, 0.0), OFF["stand"] - OFF["down"]), 1.0)])


def stand(t, easy=0.0):
    """Easy, the weight on one leg, watching the line overhead; every six seconds or so it goes over to the other. t in seconds; easy: 1 with the feet a little closer together."""
    f = stand.last = _build(_stand_state(t, 0.0, easy))
    return f.done([("stand", (t / STAND_CYCLE) % 1.0, 1.0)])


# --------------------------------------------------------------------------
# the lamp
# --------------------------------------------------------------------------
LAMP_TIME = 3.9        # seconds that lamp_off is made for
PRESS = 2.7            # when the finger goes down
SWITCH = np.array([1.075, -2.095, FLOOR + 1.0875])    # the knob on top of the lamp's dome
TOUCH = [np.array([0.62, 0.689, -0.375]), np.array([-0.145, -0.369, -0.918])]      # which way the hand points as it presses, and the palm faces
ASIDE = 0.40           # how far to the right it takes them
THERE = {s: (x + ASIDE, y, a) for s, (x, y, a) in AWAY.items()}      # the feet beside the table
# How they get there: the right foot a hip's width out, the left one up beside it, the right one a little further. Each time: where to,
# when it leaves the floor and when it is there, how high the sole goes, how far the heel comes up first and how far it is still up as the
# foot lands (degrees), how far the way bends forward.
OVER_TO = {"r": (((EASY["r"][0] + 0.205, -2.270, -22.0), 0.60, 1.08, 0.022, 9.0, 8.0, 0.010), (THERE["r"], 1.96, 2.30, 0.015, 7.0, 3.0, 0.006)),
           "l": ((THERE["l"], 1.46, 1.89, 0.022, 15.0, 6.0, 0.022),)}
# where the pelvis is meanwhile: the moments, then across, towards the door, and how much lower than standing. Worked out so that the
# weight is always over the foot that has to carry it (dev/step_plan.py): it falls towards the lamp off the left foot, and the right one catches it
OVER_AT = (0.0, 0.25, 0.50, 0.70, 0.90, 1.10, 1.30, 1.50, 1.70, 1.90, 2.10, 2.30, 2.50, 2.70, 3.10, 3.50)
OVER_X = (0.0540, 0.0492, 0.0426, 0.0529, 0.0775, 0.1392, 0.2411, 0.3390, 0.3752, 0.3790, 0.3804, 0.4102, 0.4771, 0.5280, 0.5455, 0.5450)
OVER_Y = (0.0000, -0.0013, -0.0025, -0.0023, 0.0080, 0.0152, 0.0231, 0.0244, 0.0253, 0.0285, 0.0281, 0.0249, 0.0211, 0.0201, 0.0182, 0.0220)
OVER_LOW = (0.0000, -0.0008, -0.0036, -0.0072, -0.0101, -0.0094, -0.0060, -0.0026, -0.0005, 0.0004, 0.0005, 0.0004, 0.0002, 0.0000, -0.0000, -0.0000)
OVER_TILT = (0, 0.55, 0.85, 1.25, 1.65, 2.10, 2.60, 3.3, LAMP_TIME), (3.7, 1.2, 0.4, -1.6, -0.6, -2.4, -3.3)      # and how it tilts: moments, degrees (+ the left side higher)


def _ready(dx=0.0):
    """As stand(0), but about to go: leaning into it."""
    S = _stand_state(0.0, dx)
    S["p"] = S["p"] + np.array([0.008, 0.014, -0.002, 0, 1.2, 0])
    S["sp"] = S["sp"] + np.array([4.0, 0, 0])
    S["nk"] = S["nk"] + np.array([3.0, 0, 0])
    return S


def _point(s, tip, along, palm):
    """The wrist and turn of a hand whose first fingertip is at `tip`, pointing `along`, with its palm facing `palm`."""
    g = rig()
    h = g.hand[s]
    R = np.stack([unit(along), unit(palm - unit(along) * (palm @ unit(along))), np.zeros(3)], 1)
    R[:, 2] = cross(R[:, 0], R[:, 1]) if s == "r" else cross(R[:, 1], R[:, 0])
    R = R @ np.stack([h["F"], h["N"], h["T"]], 1).T
    f = Fig()
    f.fingers(s, POINT, POINT_THUMB, 0.0, POINT_LAY, POINT_NEAR)
    M, t = f.at(f"f23_{s}")
    end = M @ g.tail[g.i[f"f23_{s}"]] + t - g.H(f"hand_{s}")
    return tip - R @ end, R


# the hand on the lamp: the first finger on the knob, the others beside it, laid over the shade
POINT = np.array([[26, 16, 8], [36, 26, 14], [42, 32, 18], [46, 36, 20]], float)
POINT_THUMB = (2, 10, 12, 6)
POINT_LAY, POINT_NEAR = 22.0, 0.7
TIP = 0.0012           # from the end of the finger's last bone to the skin that touches


def _over(s, T):
    """A foot on its way to the lamp: each step of it (OVER_TO), low, the heel up first."""
    at, high, roll, fwd = np.array(EASY[s], float), 0.0, 0.0, 0.0
    for to, a, b, up, heel, land, bow in OVER_TO[s]:
        v = smooth(T, a, b)
        at = at + (np.array(to) - at) * v
        fwd += bow * math.sin(math.pi * v)
        high += up * _hop(T, a, b)
        roll -= heel * soft(T, a - 0.24, a + 0.05) * soft(T, a + 0.62 * (b - a), a + 0.05) + land * soft(T, b - 0.18, b - 0.02) * soft(T, b + 0.18, b)
    return np.array([at[0], at[1] + fwd, high, at[2], roll, 3.0])


def _lamp_state(T):
    """The body T seconds into the lamp, its right arm still hanging."""
    # (the sway and the breath of standing run on for a moment under the first of it)
    x = min(T / 0.9, 1.0)
    q = T - PRESS                                          # (seconds since the finger went down; before it: minus)
    reach = smooth(q, -1.10, 0.02) * smooth(q, 1.15, 0.28)
    over, ready = smooth(T, 0.70, 1.80), smooth(q, 0.40, LAMP_TIME - PRESS)
    turn = smooth(T, 0.45, 1.25) * smooth(q, -0.10, -0.90)      # (they turn a little towards it on the way)
    # standing on the left leg, then on the right one beside the table, then about to go
    A, Z = _stand_state(STAND_CYCLE / 2 + 0.9 * (x - x ** 4 * (2.5 - 3 * x + x * x)), 0.0, 1.0), _ready(ASIDE)
    S = _to(_to(A, _stand_state(0.45), over), Z, ready)
    p, z = S["p"], Z["p"]
    b = math.sin(TAU * (q + 0.2) / 3.4) * smooth(q, -0.8, -0.1) * smooth(q, LAMP_TIME - PRESS, 0.8)      # (they breathe while the hand rests)
    end = (*OVER_AT, LAMP_TIME)
    S["p"] = np.array([_flow(T, end, (A["p"][0], *OVER_X[1:], z[0]), 0.16), p[1] + _flow(T, end, (*OVER_Y, OVER_Y[-1]), 0.16) * smooth(q, 1.15, 0.28), p[2] + _flow(T, end, (*OVER_LOW, 0.0), 0.16) + 0.0012 * b,
                       p[3] - 4.0 * turn - 9.0 * reach, p[4] + 1.0 * reach, _flow(T, OVER_TILT[0], (A["p"][5], *OVER_TILT[1], z[5]), 0.16)])
    S["sp"] = S["sp"] + np.array([5.0 - 0.9 * b, 0.5, -13.0]) * reach + np.array([1.0, 0, -4.0]) * turn
    # the eyes: to the lamp before anything else moves; then up, to the door
    look, up = smooth(T, 0.0, 0.62) * smooth(q, 1.0, 0.20), smooth(q, 0.25, 1.0) * smooth(q, LAMP_TIME - PRESS, 0.80)
    S["nk"] = S["nk"] * (1 - look) + np.array([18, 5, -34.0 + 12 * reach]) * look + np.array([3.0, 0, -1.0]) * up
    S["fr"], S["fl"] = _over("r", T), _over("l", T)
    # the other arm hangs, and swings out a little as they stop
    x = max(q + 0.80, 0.0)
    swing = 2.4 * math.exp(-2.6 * x) * math.sin(5.2 * x) * smooth(x, 0.0, 0.45) * smooth(q, LAMP_TIME - PRESS, 0.8)
    S["al"] = S["al"] + np.array([0, 0, -2.0, 3.0, 0, 5.0, 0, 0, 0]) * reach + np.array([0, 0, 0, -1.5, 0, 0, 0, 0, 0]) * swing
    return _down_to(S, 0.996, smooth(T, 0.0, 0.5) * smooth(T, LAMP_TIME, LAMP_TIME - 0.4))


def _on_lamp(T):
    """The wrist and the turn of the hand whose finger is on the switch, or as good as."""
    down = 0.004 * math.exp(-((T - PRESS) / 0.10) ** 2)
    over = 0.026 * (1 - soft(T, PRESS - 0.26, PRESS - 0.04) * soft(T, PRESS + 0.54, PRESS + 0.28))
    return _point("r", SWITCH + np.array([0, 0, TIP + over - down]), *TOUCH)


LANDED = PRESS - 0.08  # from here on the arm reaches the lamp with ease


def _landing():
    """How the wrist is bent as the hand comes to rest there."""
    if not _landing.known:
        f = _build(_lamp_state(LANDED))
        f.arm("r", *_on_lamp(LANDED), ELBOW)
        _landing.known.append(f.arm_read("r")[6:])
    return _landing.known[0]


_landing.known = []


def lamp_off(u):
    """
    To the lamp on the table at their right: from the left leg the right foot
    goes out a little, the left one comes up beside it, the right one makes a
    little room, and the hand comes to rest on top of the shade, a finger on its
    switch (at u = PRESS / LAMP_TIME); a beat, and it comes down as they turn to
    the door. Starts as stand(STAND_CYCLE / 2, 1), the weight on the left leg,
    and ends where walk(0) starts.
    """
    T = min(max(u, 0.0), 1.0) * LAMP_TIME
    S = _lamp_state(T)
    f = _build(S)
    k = smooth(T, PRESS - 1.12, PRESS - 0.05) * smooth(T, PRESS + 1.20, PRESS + 0.28)
    if k > 0:
        W, R = _on_lamp(T)
        q = soft(k, 0.10, 0.85)
        S["hr"] = S["hr"] * (1 - q) + _hand(POINT, POINT_THUMB, 0, POINT_LAY, POINT_NEAR) * q
        # from where the hanging arm has the hand to the switch, over an arc, the elbow leading;
        # the wrist goes from how it hangs to how it rests, in its own terms
        f = _build(S)
        W0, mid = f.pos("hand_r"), f.elbow["r"] - 0.5 * (f.pos("arm1_r") + f.pos("hand_r"))
        f.arm("r", W, R, ELBOW)
        # (while the lamp is still out of reach: how it will be bent there)
        w = _landing() + (f.arm_read("r")[6:] - _landing()) * smooth(T, PRESS - 0.43, LANDED)
        w = S["ar"][6:] + (w - S["ar"][6:]) * smooth(k, 0.12, 1.0)
        way = W0 * (1 - k) + W * k + np.array(ARC) * math.sin(math.pi * k)
        H = R
        for _ in range(3):
            f.arm("r", way, H, unit(mid) * (1 - k) + unit(ELBOW) * k, S["ar"][0] * (1 - k), S["ar"][1] * (1 - k), rhythm=k)
            _, F, _, _, n, _ = f.bent["r"]
            H = f.turned("r", F, unit(n), *w)
        f.arm("r", way, H, unit(mid) * (1 - k) + unit(ELBOW) * k, S["ar"][0] * (1 - k), S["ar"][1] * (1 - k), rhythm=k)
    lamp_off.last = f
    return f.done([("lamp", T / LAMP_TIME, 1.0)])


ELBOW = np.array([0.45, -0.55, -0.55])      # where the elbow points as the hand rests on the lamp
ARC = (-0.05, 0.0, 0.105)                   # how far the hand's way there bends off the straight line


# --------------------------------------------------------------------------
# the walk
# --------------------------------------------------------------------------
STEP = 0.64            # from one foot to the other
FIRST, SECOND = 0.42, 0.60      # the first two are shorter
AHEAD = 0.28           # how far the body is behind a foot as it lands
START = np.array([MIDDLE + ASIDE, -2.345])      # where the pelvis is at walk(0)


def _way(d):
    """The line they walk: from where they stand, gently over to x = 0, on towards the door."""
    k = smooth(d, 0.2, 7.0)
    e = 1e-3
    x = lambda q: START[0] * (1 - smooth(q, 0.2, 7.0))
    return x(d), START[1] + d, math.degrees(math.atan2(-(x(d + e) - x(d - e)), 2 * e))


def _steps(stop, far):
    """Every footfall: (side, how far along, how far out from the line, yaw, lands at, lifts at), in metres walked."""
    # (a foot lands while the body is still a step's half behind it, and leaves as the other has taken the weight)
    F = [["l", THERE["l"][1] - START[1], THERE["l"][0] - START[0], THERE["l"][2], -9.0, 0.032], ["r", THERE["r"][1] - START[1], THERE["r"][0] - START[0], THERE["r"][2], -9.0, 0.30]]
    y, s, n = FIRST, "l", 0
    while y < far + 2 * STEP and (stop is None or y < stop - 0.12):
        F.append([s, y, (-1 if s == "l" else 1) * (0.056 + 0.03 * (n == 0)), (7 if s == "l" else -8), y - AHEAD + 0.055 * (n == 0), y + STEP - AHEAD + 0.13])
        y += STEP if n else SECOND
        s = "r" if s == "l" else "l"
        n += 1
    if stop is not None:
        a, b = s, ("r" if s == "l" else "l")
        F[-1][5] = stop - 0.045
        F.append([a, stop + 0.075, (-1 if a == "l" else 1) * 0.125, (12 if a == "l" else -14), stop - 0.225, 99.0])
        F.append([b, stop - 0.05, (-1 if b == "l" else 1) * 0.125, (12 if b == "l" else -14), stop - 0.001, 99.0])
    return F


def walk(s, stop=None):
    """
    Walks away from us (+Y), s metres so far; from where lamp_off ends, over to
    x = 0 and on towards the door. An easy pace is 1.1 to 1.25 m/s. walk(0)
    stands; with `stop` they come to stand again after that many metres.
    """
    s = max(float(s), 0.0) if stop is None else min(max(float(s), 0.0), stop)
    go = smooth(s, 0.0, 0.95) * (1.0 if stop is None else smooth(stop - s, 0.0, 0.85))
    A = _ready()
    x, y, yaw = _way(s)
    F = _steps(stop, s)
    # how far through the steps: 0 over the left foot, 1 over the right, 2 over the left again
    e, u = FIRST + SECOND, min(s / (FIRST + SECOND), 1.0)
    n = -0.75 * (2 * u ** 3 - 3 * u * u + 1) + (u ** 3 - 2 * u * u + u) * e * 1.85 - 2 * u ** 3 + 3 * u * u + (u ** 3 - u * u) * e / STEP if u < 1 else 1.0 + (s - e) / STEP
    ph = math.pi * n
    left, right = math.cos(ph), -math.cos(ph)
    lead = lambda lag: math.cos(math.pi * (n - 1.0 + (AHEAD - lag) / STEP))      # 1 as the right heel lands ahead, -1 the left
    rest = 1 - go
    S = {}
    bob = math.cos(2 * math.pi * (n - 0.13))      # highest over a straight leg, lowest between two
    S["p"] = np.array([x + 0.021 * right * go + (A["p"][0] - MIDDLE) * rest, y + (A["p"][1] - START[1]) * rest, A["p"][2] * rest + go * (STAND_Z - 0.0125 + 0.0165 * bob) - 0.030 * soft(s, 0.0, 0.15) * soft(s, 0.46, 0.18), yaw + 5.0 * lead(0) * go + A["p"][3] * rest, 2.5 * go + A["p"][4] * rest,
                       go * 3.2 * math.cos(ph - 0.45) + A["p"][5] * rest])
    S["sp"] = go * np.array([8.0 + 0.8 * bob, -2.6 * math.cos(ph - 0.45), -9.5 * lead(0)]) + A["sp"] * rest
    S["nk"] = go * np.array([5.0 - 1.0 * bob, -0.6 * math.cos(ph - 0.45), 4.0 * lead(0)]) + A["nk"] * rest * np.array([1, 1, 1 - 0.4 * smooth(s, 0, 0.35)])
    trail = smooth(s, 0.0, 0.10) * smooth(s, 0.60, 0.12)
    wide = {"r": PAST[2] * smooth(s, 0.05, 0.34) * smooth(s, 0.70, 0.40), "l": 0.9 * smooth(s, 0.80, 1.06) * smooth(s, 1.45, 1.15)}       # (clear of the leg as the first step comes through)
    past = smooth(s, PAST[3], PAST[4]) * smooth(s, PAST[6], PAST[5])          # (the table is close on their right: that hand stays back until it is past the edge)
    for k, q, swing in (("r", -1, 1.0), ("l", 1, 0.92)):
        w = q * lead(0.03) * swing         # 1 all the way forward
        late = q * lead(0.09) * swing
        S["a" + k] = go * np.array([-1.0, 3.0 + 3.0 * w, 2.0 + 17.0 * w, 8.3 + 0.8 * w, 7 + 5 * w, 21.0 + 9.0 * late, 24, 5 - 5 * late, 3.0]) + A["a" + k] * rest
        S["a" + k] = S["a" + k] + np.array([0, 0, -5.0, 0, 0, 3.0, 0, 0, 0]) * trail + np.array([0, 0, 0, 1.0, 0, 0, 0, 0, 0]) * wide[k]
        if k == "r":
            S["ar"] = S["ar"] + np.array([0, 0, PAST[0], 0, 0, PAST[1], 0, 0, 0]) * past
        S["h" + k] = A["h" + k]
        S["f" + k] = _footfall(k, s, F)
        S["f" + k][5] = 3.0 - smooth(s, 0.0, 0.8)
    f = _build(_down_to(S, 0.996, smooth(s, 0.0, 0.12)))
    walk.last = f
    c = [("walk0", s / WALK0, 1.0)] if s < WALK0 else [("walk", ((s - WALK0) / (2 * STEP)) % 1.0, 1.0)]
    return f.done(c)


PAST = (-16.7, -3.3, 0.0, 0.008, 0.334, 0.364, 1.017)      # how far that arm stays back, how much more it bends, how far out it goes (degrees); from .. to, all of it until .., gone at (metres walked)
WALK0 = FIRST + SECOND + 2 * STEP         # after this many metres every stride is the same


def _footfall(k, s, F):
    """Where a foot is: on its heel, flat, on its ball, or on its way to the next place."""
    M = [q for q in F if q[0] == k]
    i = max(j for j, q in enumerate(M) if s >= q[4])
    _, d, lat, yaw, land, lift = M[i]
    r = math.radians

    def spot(d, lat, yaw):
        x, y, a = _way(d) if d > 0.15 else (START[0], START[1] + d, 0.0)
        return np.array([x + lat * math.cos(r(a)), y + lat * math.sin(r(a)), yaw + a])
    here = spot(d, lat, yaw)
    # how far over it has rolled as it leaves, and how fast (degrees a metre): the heel goes on rising as the toe comes off
    full = soft(lift, 0.0, 0.5)
    over = 66 * full + 30 * (1 - full)
    fast = 0.75 * 30 / lift if lift < 0.1 else PUSH * full + 250 * (1 - full)
    if s <= lift:
        q = s - land
        whole = lift - land
        roll = 0.0
        if land > -1:
            roll = 17.0 * (1 - soft(q, 0.0, 0.115)) * soft(land, -0.1, 0.5)
        if land < -1:
            # (from standing: the heel comes up as soon as they set off)
            if lift < 0.1:
                # (the first one to go: evenly in time, not in metres, or it jumps up)
                u = math.sqrt(max(s, 0.0) / lift)
                roll = -30 * u * u * (1.5 - 0.5 * u)
            else:
                u = max(s / lift - 0.1, 0.0) / 0.9
                k = min(fast * 0.9 * lift / over, 3.0)
                roll = -over * u * u * ((3 - k) + (k - 2) * u)
        elif lift < 90:
            n = min(whole, 0.77)
            m = q - (whole - n)
            roll -= _path(m, [0.35 * n / 0.77, *(x * n / 0.77 for x in HEEL_AT), n], [0, *HEEL_UP, 66], 0.0, fast)
        return np.array([here[0], here[1], 0, here[2], roll, 2.0])
    n = M[i + 1]
    there = spot(n[1], n[2], n[3])
    far = max(n[4] - lift, 1e-6)
    v = (s - lift) / far
    m = v * v * (3 - 2 * v)
    end = 17.0 * soft(n[4], -0.1, 0.5) if n[5] < 90 else 3.0
    most = over + 9.0 * min(fast * far / 150, 1.0)
    first = lift < 0.1             # (from standing: a short, low one)
    roll = _path(v, [0, 0.12, 0.45, 0.72, 1.0], [-30, -35, -11, 4, end], -fast * far) if first else _path(v, [0, 0.10, 0.42, 0.72, 1.0], [-over, -most, -30 * full - 8 * (1 - full), 5, end], -fast * far)

    # the ankle's own way, in one swing: off with the speed the toes give it, over, and down onto the heel
    def ankle(p, a):
        fwd, high, _ = _rolled(a)
        return np.array([p[0] - math.sin(r(p[2])) * fwd, p[1] + math.cos(r(p[2])) * fwd, high])
    A, B = ankle(here, -over), ankle(there, end)
    da, db = (ankle(here, -over - 1) - ankle(here, -over + 1)) / 2 * fast * far, np.array([0.0, 0.30, -0.18]) * far
    way = (1 - m) * A + m * B + (v - 2 * v * v + v ** 3) * da + (v ** 3 - v * v) * db
    up = np.array(OVER[1]) * (1 - full) + np.array(OVER[2]) * full
    up[0] += A[2] + 0.046 * full * (1 - full)      # (between the two the toes are still bent, and need more room)
    way[2] = _bow(v, OVER[0], (A[2], *up, B[2]), da[2], db[2])
    yaw = here[2] * (1 - m) + there[2] * m
    fwd, high, _ = _rolled(roll)
    return np.array([way[0] + math.sin(r(yaw)) * fwd, way[1] - math.cos(r(yaw)) * fwd, way[2] - high, yaw, roll, 2.0, smooth(v, 0.02, 0.36) * smooth(v, 1.0, 0.80)])


# how high the ankle goes on the way: the moments; then for the very first step and for a full one: at the first moment
# over where the toes left the floor, at the others over where it stands on the flat foot
OVER = (0, 0.23, 0.50, 0.74, 1.0), (0.0255, 0.044, 0.0200), (0.0345, 0.078, 0.0295)


PUSH = 420.0                   # how fast the heel comes up as the toe leaves, in degrees a metre
HEEL_AT, HEEL_UP = (0.52, 0.64), (9.0, 23.0)       # on the way there: this far over the foot, so far up (degrees)


def at(P, dx=0.0, dy=0.0, yaw=0.0, about_=None):
    """A pose somewhere else on the floor: moved by dx, dy and turned by yaw degrees about a point (its own pelvis if none)."""
    Z = rz(math.radians(yaw))
    c = np.array([*(P.root[:2] if about_ is None else about_), 0.0])
    q = P.q.copy()
    q[0] = quat(Z @ mat(P.q[0]))
    return Pose(Z @ (P.root - c) + c + np.array([dx, dy, 0.0]), q, P.cloth)


# --------------------------------------------------------------------------
# the whole part, by the film's own clock
# --------------------------------------------------------------------------
LAMP_AT = 150.0        # the finger goes down on the switch
WALK_AT = 151.2        # and they go: the body first, then the foot (at 151.65)
PACE = 1.2             # metres a second
GATHER = 1.75          # seconds until they have it


def walked(t):
    """How far they have walked by film time t; the pace comes evenly, over the first GATHER seconds."""
    x = max(t - WALK_AT, 0.0) / GATHER
    return PACE * GATHER * (x ** 3 - x ** 4 / 2 if x < 1 else x - 0.5)


UNDER = {"hands": 88.9, "head": 80.5}      # from here on (film time) the skin under the clothes is drawn in a little (slim): forearm, neck (it came through beside the collar as they let go); before, nothing of it is ever seen


def act(t):
    """Everything the person does, from the first frame to the last; t is the film's time in seconds."""
    p = _act(t)
    p.cloth = [*p.cloth, *(("under " + n, 1.0, 0.0) for n, a in UNDER.items() if t >= a)]
    return p


def _act(t):
    import byday
    import timeline as TM

    p = byday.act(t)          # (by day, from the night to the lamp: one hand, one touch)
    if p is not None:
        return p
    T = t - TM.LET_GO
    a, b = LAMP_AT - PRESS, LAMP_AT - PRESS + LAMP_TIME
    if t < 0 and starts():
        p = start(t)
        k = soft(t, -0.9, 0.0)
        if k > 0:
            p.cloth = [("start", t - START_AT, 1 - k), ("helm", (stroke(t) / math.pi) % 1.0, k)]
    elif T < 0:
        p = helm(stroke(t))
    elif T < LETGO_TIME:
        p = let_go(float(TM.wheel(TM.LET_GO)), T / LETGO_TIME)
    elif T < OFF["look"]:
        p = watch(T - LETGO_TIME)
    elif T < OFF["down"]:
        p = look_up(T - OFF["look"])
    elif T < OFF["stand"]:
        p = look_down(T - OFF["down"])
    elif t < a:
        p = stand(_sway(t), soft(t, EASY_AT, EASY_AT + 1.4))
    elif t < WALK_AT:
        p = lamp_off((t - a) / LAMP_TIME)
    else:
        p = walk(walked(t))
    # the folds: simulated in one piece from the wheel to standing, and in one piece from the lamp to the way out
    if 0 <= T < 0.7:
        k = soft(T, 0.0, 0.7)
        p.cloth = [("helm", (float(TM.wheel(TM.LET_GO)) / math.pi) % 1.0, 1 - k), ("off", T, k)]
    elif 0.7 <= T < OFF["stand"]:
        p.cloth = [("off", T, 1.0)]
    elif OFF["stand"] <= T and t < END_AT:
        k = soft(T, OFF["stand"], OFF["stand"] + 0.95)
        p.cloth = [("off", T, 1 - k), ("stand", (_sway(t) / STAND_CYCLE) % 1.0, k)]
    elif t >= END_AT:
        k = soft(t, END_AT, END_AT + 1.8)
        p.cloth = [("stand", (_sway(t) / STAND_CYCLE) % 1.0, 1 - k), ("end", t, k), *evened(t)]
    return p


END_AT = 145.0         # the last piece takes over while they still stand easy
EVEN_TO = 150.9, 151.6      # so long the seat and the elbow are drawn even; the walk has its own folds before the first foot lifts


def evened(t):
    """At the lamp the seat of the trousers and the fold at the right elbow are drawn even (Folds.seat, Folds._ironed); how far, at film time t."""
    k = smooth(t, *EVEN_TO[::-1])
    return [("seat", k, 0.0), ("crook", k, 0.0)] if k > 0 else []


def _sway(t):
    """Where they are in standing (see stand) at film time t: it goes a little slower than told there, so that the way to the lamp finds the weight on the left leg."""
    import timeline as TM

    a, b = TM.LET_GO + OFF["stand"], LAMP_AT - PRESS
    slip = (b - a) % STAND_CYCLE - STAND_CYCLE / 2
    return t - a - slip * soft(t, a + 1.0, b)


def _when(s):
    """The film time at which they have walked s metres."""
    if s >= PACE * GATHER / 2:
        return WALK_AT + s / PACE + GATHER / 2
    a, b = 0.0, 1.0
    for _ in range(40):
        x = (a + b) / 2
        a, b = (x, b) if PACE * GATHER * (x ** 3 - x ** 4 / 2) < s else (a, x)
    return WALK_AT + a * GATHER


# --------------------------------------------------------------------------
# the figure itself (Blender only from here on)
# --------------------------------------------------------------------------
_figure = {}


def figure():
    """The parts at rest: name -> dict of V (points), F (faces), I and W (which bones, how much), and what else a part has."""
    if not _figure:
        z = np.load(os.path.join(DATA, "figure.npz"))
        for k in z.files:
            a, b = k.rsplit("_", 1)
            _figure.setdefault(a, {})[b] = z[k]
        for q in _figure.values():
            for k, t in (("V", float), ("I", int), ("W", float), ("J", int), ("N", int), ("O", float), ("V2", float), ("I2", int), ("W2", float)):
                if k in q:
                    q[k] = q[k].astype(t)
    return _figure


def shapes(P, folds):
    """Where every part is in this pose: name -> (n,3)."""
    d = dual(*globals_of(P))
    out = {}
    for name, q in figure().items():
        if "J" in q:
            # (sewn on: rides on points of the clothes, O metres out)
            x, n = out["cloth"], q["N"]
            u = np.cross(x[n[:, 0]] - x[n[:, 1]], x[n[:, 2]] - x[n[:, 3]])
            out[name] = x[q["J"]] + u / np.linalg.norm(u, axis=1, keepdims=True) * q["O"][:, None]
        else:
            v = folds.at(P.cloth, q["V"]) if name == "cloth" else slim(name, q["V"], P.cloth)
            out[name] = carry(blend(d, q["I"], q["W"]), v)
        if name == "cloth":
            k = sum(x for n, x, _ in P.cloth if n == "seat")
            out[name] = folds.seat(out[name], k) if k > 1e-4 else out[name]
        if "V2" in q:
            down = np.repeat(cuffs_down(P.cloth), len(q["V"]) // 2)[:, None]
            out[name] += (carry(blend(d, q["I2"], q["W2"]), q["V2"]) - out[name]) * down
    return out


_slim = {}


def slim(name, V, cloth):
    """
    The skin that is under the clothes, drawn in a little, so that it never comes through them: the right forearm under sleeve and
    cuff (an elbow that is ironed lies nearer to the arm than its folds did), and the foot of the neck under collar and jumper.
    (For poses whose folds have ("under hands", k, 0) or ("under head", k, 0) in them; V: that part at rest.)
    """
    k = sum(x for n, x, _ in cloth if n == "under " + name)
    if k <= 1e-4 or name not in SLIM:
        return V
    if name not in _slim:
        by, none, all_ = SLIM[name]
        if name == "hands":
            g = rig()
            a, e = g.H("fore1_r"), g.H("hand_r") - g.H("fore1_r")
            at = np.where(V[:, 0] > 0, (V - a) @ e / (e @ e), 9.0)          # (how far down the forearm)
            out = V - a - at[:, None] * e
        else:
            c, F = figure()["collar"]["V"], figure()["head"]["F"]
            turn = lambda v: np.arctan2(v[:, 0] - c[:, 0].mean(), v[:, 1] - c[:, 1].mean())
            x = np.linspace(-math.pi, math.pi, 49)
            edge = [c[np.cos(turn(c) - r) > 0.99][:, 2].max() for r in x]
            at = V[:, 2] - np.interp(turn(V), x, edge)                       # (how far above the collar's upper edge)
            out = np.zeros_like(V)
            for j in range(4):
                np.add.at(out, F[:, j], np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]))
        u = np.clip((none - at) / (none - all_), 0, 1)
        _slim[name] = out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None] * (by * u * u * (3 - 2 * u))[:, None]
    return V - k * _slim[name]


def cuffs_down(cloth):
    """How far the knitted cuffs have come down the forearms, right and left (0 to 1): pushed up at the wheel, down with the sleeves once each arm hangs."""
    k, whole = np.zeros(2), sum(w for _, _, w in cloth) or 1.0
    for n, x, w in cloth:
        k += w / whole * (np.zeros(2) if n in ("helm", "start") else np.array([smooth(x, 1.35, 2.25), smooth(x, 1.75, 2.65)]) if n == "off" else np.ones(2))
    return k


class Folds:
    """How the clothes hang, simulated beforehand: a mean, a set of shapes, and how much of each at every moment of every piece."""

    def __init__(self):
        f = os.path.join(DATA, "folds.npz")
        self.takes, self.span, self.iron, self.sat = {}, {}, {}, None
        if not os.path.exists(f):
            return
        z = np.load(f)
        self.B = [(z[k], z["s" + k[1:]].astype(np.float32)) for k in ("B0", "B1", "B2") if k in z.files]        # (B2: shapes of the left sleeve alone, for the letting go)
        self.mean = z["mean"].astype(np.float32)
        for k in z.files:
            if k.startswith("c_"):
                self.takes[k[2:]] = z[k].astype(float)
                self.span[k[2:]] = tuple(z["t_" + k[2:]].tolist())

    def _at(self, name, x):
        """The weights of the shapes at x: a piece runs from its first to its last moment, a cycle goes round."""
        C = self.takes[name]
        n = len(C)
        a, b = self.span[name]
        turn = name in ("helm", "stand")
        if turn:
            y = ((x - a) / (b - a)) % 1.0 * n
            i = int(y) % n
            q = [C[(i + o) % n] for o in (-1, 0, 1, 2)]
            u = y - int(y)
        else:
            y = min(max((x - a) / (b - a), 0.0), 1.0) * (n - 1)
            i = min(int(y), n - 2)
            q = [C[min(max(i + o, 0), n - 1)] for o in (-1, 0, 1, 2)]
            u = y - i
        a, b, c, d = q
        return b + 0.5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))

    def at(self, cloth, hung):
        """The clothes' points at rest, for a pose's folds [(piece, where in it, how much)]; `hung` stands in where nothing was simulated."""
        whole = sum(w for _, _, w in cloth) or 1.0
        c, s = 0.0, 0.0
        for n, x, w in cloth:
            n, x = FOLD[n](x) if n in FOLD else (n, x)
            if n in self.takes and w > 1e-4:
                c = c + self._at(n, x) * (w / whole)
                s += w / whole
        if s < 1e-4:
            return hung
        c = c.astype(np.float32)
        v, i = self.mean * np.float32(s), 0
        for B, k in self.B:
            for j in range(0, len(B), 32):
                m = len(B[j:j + 32])
                v = v + (c[i:i + m] * k[j:j + 32]) @ B[j:j + 32].astype(np.float32)
                i += m
        v = v.reshape(-1, 3).astype(float)
        if s <= 1 - 1e-4:
            v = v + hung * (1 - s)
        k = sum(w / whole * smooth(x, *IRON[0]) * smooth(x, IRON[1][1], IRON[1][0]) for n, x, w in cloth if n == "off")
        v = self._ironed(v, hung, k) if k > 1e-4 else v
        for place in ELBOW_AT:
            k = sum(x for n, x, _ in cloth if n == place)
            v = self._ironed(v, hung, k, place) if k > 1e-4 else v
        return v

    def _ironed(self, v, hung, k, place="arm"):
        """
        Places of the right sleeve where the folds are drawn as even as they go (the least uneven ones that still meet the
        others all round); k says how far.
        arm      as the arm falls from the wheel the sleeve slides over itself: a step right across the upper arm, 1.5 m from
                 the lens. On its upper and outer side.
        elbow    a fold on its outer side lies closed at the lamp, but on an arm held out to the card, 2.9 m from the lens, it
                 stands up like a lip. (For poses whose folds have ("elbow", 1, 0) in them.)
        crook    the same fold while they lean to the laptop and to the lamp: a lip with a dark hollow on the outline. Less far
                 down the forearm than at the card, or a dent is left there. (With ("crook", k, 0) among the folds.)
        """
        if place not in self.iron:
            q, g = figure()["cloth"], rig()
            V, near = q["V"], lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
            a, d = g.H("arm1_r"), g.H("fore1_r") - g.H("arm1_r")
            along = (V - a) @ d / (d @ d)
            out, off = np.array([1.0, 0.0, 0.8]), V - a - along[:, None] * d
            out = unit(out - out @ d / (d @ d) * d)
            side = off @ out / np.maximum(np.linalg.norm(off, axis=1), 1e-6)
            if place == "arm":
                arm = sum((q["W"] * (q["I"] == g.i[b])).sum(1) for b in ("arm1_r", "arm2_r", "fore1_r"))
                m = near(along, -0.10, 0.12) * near(along, 0.98, 0.78) * near(arm, 0.15, 0.6) * near(side, -0.7, 0.0)
            else:
                b, e = g.H("fore1_r"), g.H("hand_r") - g.H("fore1_r")
                down = (V - b) @ e / (e @ e)
                m = near(along, *ELBOW_AT[place][0]) * near(down, *ELBOW_AT[place][1]) * near(side, *ELBOW_AT[place][2]) * near(V[:, 0], 0.24, 0.28)
            self.iron[place] = self._even(m if place == "arm" else np.where(m > 1e-3, m, 0), IRON_LEFT)
        i, u = self.iron[place][0], v - hung
        v[i] += k * (self._drawn(self.iron[place], u) - u[i])
        return v

    @staticmethod
    def _even(m, left):
        """What draws the cloth even where m is one: every point to the middle of its neighbours, held back by `left`, and held fast as m goes down to nought."""
        F = figure()["cloth"]["F"]
        i = np.where(m > 0)[0]
        at = np.full(len(m), -1)
        at[i] = np.arange(len(i))
        E = np.unique(np.sort(np.concatenate([F[:, [j, (j + 1) % 4]] for j in range(4)]), 1), axis=0)
        E = E[E[:, 0] != E[:, 1]]
        A, hold = np.zeros((len(i), len(i))), left + 6.0 * (1 - m[i]) ** 3
        np.fill_diagonal(A, hold)
        x, y = at[E[:, 0]], at[E[:, 1]]
        both = (x >= 0) & (y >= 0)
        for p, q in ((x, y), (y, x)):
            np.add.at(A, (p[p >= 0], p[p >= 0]), 1.0)
            np.add.at(A, (p[both], q[both]), -1.0)
        rim = np.concatenate([np.stack([x, E[:, 1]], 1)[(x >= 0) & (y < 0)], np.stack([y, E[:, 0]], 1)[(y >= 0) & (x < 0)]])
        return i, np.linalg.inv(A), hold[:, None], rim

    @staticmethod
    def _drawn(way, u):
        i, A, hold, rim = way
        r = u[i] * hold
        np.add.at(r, rim[:, 0], u[rim[:, 1]])
        return A @ r

    def seat(self, x, k=1.0):
        """
        By day the lens stands behind them, 2.9 m away at the card. Between the thighs the trousers hang as a pouch, with a deep
        crease on each side: there they are drawn even, in the finished pose. (For poses whose folds have ("seat", k, 0) in them;
        k says how far.)
        """
        if self.sat is None:
            V, near = figure()["cloth"]["V"], lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
            m = near(V[:, 2], 0.66, 0.78) * near(V[:, 2], 0.97, 0.89) * near(np.abs(V[:, 0]), 0.20, 0.10) * near(V[:, 1], 0.10, 0.0)
            self.sat = self._even(np.where(m > 1e-3, m, 0), SEAT_LEFT)
        x, i, even = x.copy(), self.sat[0], self._drawn(self.sat, x)
        x[i] = even if k >= 1 else x[i] + k * (even - x[i])
        return x


IRON = ((0.28, 0.50), (1.15, 1.45))      # the step across the right upper arm as they let go: when it is ironed out and when no more, in seconds from LET_GO
IRON_LEFT = 0.014      # how much the folds there keep of themselves (0.03: more, 0.005: a tube)
# where the elbow's fold is ironed: from here on down the upper arm, down to here on the forearm (parts of each), how far round it
ELBOW_AT = {"elbow": ((0.50, 0.80), (0.32, 0.07), (-0.7, 0.0)), "crook": ((0.50, 0.80), (0.22, -0.03), (-0.7, 0.0))}
SEAT_LEFT = 0.10            # how much of its own shape the seat keeps where it is drawn even (Folds.seat)
# how far the covered skin is drawn in (slim), in metres; where nothing of it, where all: of the forearm's length from the elbow (it is in sight from 0.55 on); metres above the collar's upper edge
SLIM = {"hands": (0.012, 0.54, 0.42), "head": (0.012, -0.012, -0.022)}

# the lamp and the walk on their own (not through act) borrow the folds of the film's own ending
FOLD = {"lamp": lambda x: ("end", LAMP_AT - PRESS + x * LAMP_TIME), "walk0": lambda x: ("end", _when(x * WALK0)), "walk": lambda x: ("end", _when(WALK0 + 2 * STEP * (1 + x)))}


CREASE = 0.0009        # metres: how deep the small creases in the cloth are
CREASE_WIDE = 0.14     # and how wide (0.10: sharp as in paper; 0.2: soft)
CREASE_LIE = (7, 7, 24)      # how many a metre, along x, y, z of the standing figure: they lie across the leg (the same every way, they looked like worms)
CREASE_TAUT = 0.15     # how much of them is left over the shoulders and the upper back, where the shirt is drawn smooth at the wheel
RIM = 0.8              # how strongly the fuzz of the cloth lights up with the low sun behind them (0: not at all)
RIM_WIDE = 0.005       # metres: how far in from every edge that goes, fading
RIM_ON = {"cloth": 1.0, "collar": 1.0, "head": 0.7, "belt": 0.6, "boots": 0.6}      # one part of each surface: cotton has more of it than plaster and leather


class Person:
    """The figure in the scene. pose() takes any Pose, in any order; no picture depends on the one before."""

    def __init__(self, coll=None):
        import bpy
        import lib as L

        self.bpy = bpy
        self.c = L.collection("person", coll)
        self.parts, self.folds = figure(), Folds()
        cloth, skin, knit = self._cloth(L), self._skin(L), self._knit(L)
        mats = {"cloth": cloth, "pockets": cloth, "belt": self._belt(L), "boots": self._boot(L), "hands": skin, "head": skin, "collar": knit, "cuffs": knit}
        mats["loops"] = mats["belt"]
        self.obs = {}
        for name, q in self.parts.items():
            me = L.mesh_from("person " + name, q["V"], q["F"], uvs=q["U"].reshape(-1, 2) if "U" in q else None, mats=[mats[name]])
            a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")          # the grain stays with the figure as it moves
            a.data.foreach_set("vector", q["V"].astype(np.float32).ravel())
            for k, n in (("S", "seam"), ("H", "hem")):
                if k in q:
                    me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", q[k].astype(np.float32))
            if "S" in q:
                # (half way between two seams the way to the nearest changes sides at once: no seam to be sewn there)
                u = np.clip((0.024 - np.abs(q["S"])) / 0.012, 0, 1)
                me.attributes.new("sewn", "FLOAT", "POINT").data.foreach_set("value", (u * u * (3 - 2 * u)).astype(np.float32))
            ob = L.obj("person " + name, me, self.c)
            if name in ("cloth", "hands", "pockets"):
                m = ob.modifiers.new("smooth", "SUBSURF")
                m.levels, m.render_levels = 1, 2 if name == "hands" else 1
            if name == "cloth":
                m = ob.modifiers.new("thickness", "SOLIDIFY")
                m.thickness, m.offset, m.use_rim = 0.0016, -1.0, True
            self.obs[name] = ob
        self.rim = RIM <= 0
        self.pose(helm(0.0))

    def show(self, on):
        """In the picture, or not."""
        self.c.hide_render = self.c.hide_viewport = not on

    def pose(self, P):
        """Put the figure in this pose."""
        if not self.rim and "ev.sun" in self.bpy.data.objects:      # (the evening is built after us)
            self._rim(self.bpy.data.objects["ev.sun"])
        for name, x in shapes(P, self.folds).items():
            me = self.obs[name].data
            me.vertices.foreach_set("co", x.astype(np.float32).ravel())
            me.update()

    # ---- white plaster, by what it was cast from
    @staticmethod
    def _at(m, name, vec=False):
        return m.node("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=name).outputs["Vector" if vec else "Fac"]

    @staticmethod
    def _line(m, x, at, wide):
        """1 on a line at x = at, 0 a little beside it."""
        return m.ramp(m.math("ABSOLUTE", m.sub(x, at)), 1.0, 0.0, 0.0, wide, smooth=True)

    def _cloth(self, L):
        """Matt, finely woven, sewn: laps and stitching along the seams, a turned-up hem, a little dust in the deep folds."""
        m = L.Mat("person cloth")
        v, s, h, at_seam = self._at(m, "rest", True), self._at(m, "seam"), self._at(m, "hem"), self._at(m, "sewn")
        uv = m.coord("UV")
        # threads of uneven thickness, both ways
        warp, weft = m.noise(1.0, 2, 0.5, vec=m.scaled(uv, (850, 42, 1))), m.noise(1.0, 2, 0.5, vec=m.scaled(uv, (42, 850, 1)))
        weave = m.add(m.mul(warp, 0.5), m.mul(weft, 0.5))
        rough_ = m.noise(34, 3, 0.55, vec=v)
        # slubs: here and there a thread twice as thick, a hand's length long, both ways. It is they that say "cotton" from six metres off,
        # where the weave itself is finer than the picture. (And between them the threads that took the bleach a little less.)
        import lib as LL

        yarn = lambda w, l, at, lo, hi: m.ramp(m.noise(1.0, 2, 0.5, vec=m.scaled(uv, (w, l, 1), at)), 0, 1, lo, hi, smooth=True)
        slub = m.mul(m.add(yarn(230, 9, (0.3, 1.7, 0), 0.56, 0.80), yarn(9, 230, (2.9, 0.4, 0), 0.56, 0.80)), 0.5)
        streak = m.mul(m.add(yarn(330, 13, (5.1, 3.3, 0), 0.25, 0.75), yarn(13, 330, (1.2, 7.7, 0), 0.25, 0.75)), 0.5)
        # the lap of a felled seam: one edge on the seam, the other 8 mm away, a row of stitches along each
        lap = m.mul(at_seam, m.mul(m.ramp(s, 0, 1, 0.0, 0.0009, smooth=True), m.ramp(s, 1, 0, 0.0076, 0.0088, smooth=True)))
        sew = m.mul(at_seam, m.add(self._line(m, s, 0.0018, 0.0011), self._line(m, s, 0.0066, 0.0011)))
        # the cloth is drawn up a little beside its seams
        near = m.mul(at_seam, m.ramp(m.math("ABSOLUTE", s), 1, 0, 0.002, 0.022, smooth=True))
        pucker = m.mul(near, m.sub(m.noise(115, 1, 0.4, vec=v), 0.5))
        turn = m.ramp(h, 1, 0, 0.0205, 0.0220, smooth=True)
        hemmed = self._line(m, h, 0.0190, 0.0012)
        hgt = m.add(m.add(m.mul(lap, 0.00075), m.mul(turn, 0.00065)), m.mul(m.add(sew, hemmed), -0.00050))
        hgt = m.add(hgt, m.add(m.mul(pucker, 0.0016), m.add(m.mul(weave, 0.00016), m.mul(rough_, 0.0011))))
        # the short creases that stay in worn cotton, more of them in some places than in others
        crease = lambda q: m.ramp(m.math("ABSOLUTE", m.sub(q, 0.5)), 1, 0, 0.0, CREASE_WIDE, smooth=True)
        where = m.ramp(m.noise(8.5, 2, 0.5, vec=v), 0.15, 1, 0.40, 0.62, smooth=True)
        worn = m.add(m.mul(crease(m.noise(1.0, 2, 0.5, vec=m.scaled(v, CREASE_LIE))), 0.7), m.mul(crease(m.noise(36, 1, 0.5, vec=m.scaled(v, 1.0, (3.1, 1.7, 0.4)))), 0.3))
        x, _, z = m.xyz(v)
        taut = m.mul(m.ramp(z, 0, 1, 1.05, 1.20, smooth=True), m.ramp(m.math("ABSOLUTE", x), 1, 0, 0.18, 0.26, smooth=True))
        hgt = m.add(hgt, m.mul(m.mul(m.mul(worn, where), m.mixf(taut, 1.0, CREASE_TAUT)), CREASE))
        hgt = m.add(hgt, m.add(m.mul(slub, LL.K("cloth.slub", 0.00022)), m.mul(streak, LL.K("cloth.thread", 0.00012))))
        n = m.bump(hgt, 1.0, 1.0)
        deep = m.ramp(m.ao(0.05, 5, only_local=True), 0.0, 1.0, 0.18, 0.80)
        tone = m.mul(deep, m.sub(1.0, m.mul(m.add(sew, hemmed), 0.10)))
        col = m.mix(tone, (0.47, 0.435, 0.385), m.mix(rough_, (0.785, 0.770, 0.738), (0.815, 0.800, 0.772)))
        col = m.mix(m.mul(m.sub(1.0, streak), LL.K("cloth.streak", 0.55)), col, (0.655, 0.635, 0.595))
        col = m.mix(m.mul(slub, LL.K("cloth.pale", 0.5)), col, (0.86, 0.85, 0.825))
        m.bsdf(col, m.ramp(weave, 0.70, 0.86, 0.3, 0.7), normal=n, spec=0.30, sheen=0.05, sheen_rough=0.5)
        return m.done()

    def _knit(self, L):
        """Ribbed bands at the neck and the wrists."""
        m = L.Mat("person knit")
        x, _, _ = m.xyz(m.coord("UV"))
        rib = m.math("SINE", m.mul(x, 2 * math.pi * 132))
        n = m.bump(m.add(m.mul(rib, 0.00042), m.mul(m.noise(420, 2, 0.5, vec=self._at(m, "rest", True)), 0.00022)), 1.0, 1.0)
        m.bsdf(m.mix(m.ramp(rib, 0, 1, -1.0, 0.4), (0.62, 0.595, 0.55), (0.80, 0.785, 0.755)), 0.80, normal=n, spec=0.28)
        return m.done()

    def _belt(self, L):
        m = L.Mat("person belt")
        v = self._at(m, "rest", True)
        g_ = m.noise(230, 4, 0.6, vec=v)
        m.bsdf(m.mix(m.ramp(m.ao(0.02, 4), 0, 1, 0.2, 0.85), (0.44, 0.41, 0.36), (0.775, 0.760, 0.728)), m.ramp(g_, 0.46, 0.60), normal=m.bump(m.mul(g_, 0.00025), 1.0, 1.0), spec=0.40)
        return m.done()

    def _skin(self, L):
        """Head and hands: plaster finished by hand. Not quite even, the marks of the sanding block, patches a little more matt, a few pinholes where air stayed in it."""
        m = L.Mat("person skin")
        v = self._at(m, "rest", True)
        broad, mid, grain = m.noise(13, 2, 0.45, vec=v), m.noise(46, 2, 0.5, vec=v), m.noise(420, 2, 0.5, vec=v)
        one, other = m.noise(1.0, 2, 0.5, vec=m.scaled(v, (60, 60, 420))), m.noise(1.0, 2, 0.5, vec=m.scaled(v, (420, 90, 90), (3.0, 1.0, 2.0)))
        strokes = m.mixf(m.ramp(m.noise(9, 1, 0.5, vec=v), 0, 1, 0.42, 0.58, smooth=True), one, other)
        pin = m.mul(m.ramp(m.voronoi(62, "F1", vec=v), 1, 0, 0.030, 0.055, smooth=True), m.ramp(m.noise(31, 1, 0.5, vec=v), 0, 1, 0.56, 0.62))
        hgt = m.add(m.add(m.mul(broad, 0.0015), m.mul(mid, 0.0004)), m.mul(m.add(strokes, grain), 0.00005))
        n = m.bump(m.sub(hgt, m.mul(pin, 0.00030)), 1.0, 1.0)
        patch = m.noise(17, 3, 0.6, vec=v)
        col = m.mix(patch, (0.765, 0.748, 0.714), (0.835, 0.822, 0.796))
        col = m.mix(m.mul(pin, 0.45), col, (0.50, 0.465, 0.42))
        col = m.mix(m.mul(m.ramp(m.ao(0.03, 4, only_local=True), 1, 0, 0.35, 0.95), 0.35), col, (0.56, 0.52, 0.47))
        m.bsdf(col, m.ramp(patch, 0.56, 0.40, 0.3, 0.7), normal=n, spec=0.40, sss=0.10, sss_radius=(1.0, 0.7, 0.5), sss_scale=0.004)
        return m.done()

    def _rim(self, sun):
        """
        With a low sun behind somebody it is the fuzz of the cloth that shines: a thin line round everything, as wide on a
        smooth shoulder as on the edge of a fold. It is added to whatever lies within RIM_WIDE of where the sun gets past:
        from three points a little beside the one that is seen (somewhere else for every sample) a ray goes to the sun.
        Its strength is that of the sun itself, read as the picture is drawn: before the great door opens there is none.
        """
        import lib as L

        self.rim = True
        s = np.array(sun.matrix_basis.to_3x3().col[2], float)
        a = unit(np.cross(s, (0.0, 0.0, 1.0)))
        s, a, b = (tuple(float(q) for q in v) for v in (s, a, np.cross(a, s)))
        for part, k in RIM_ON.items():
            mat = self.obs[part].data.materials[0]
            m = L.Mat.__new__(L.Mat)
            m.m, m.nt, m._co = mat, mat.node_tree, {}

            def v(op, x, y):
                n = m.node("ShaderNodeVectorMath", operation=op)
                m.put(n.inputs[0], x)
                m.put(n.inputs[3 if op == "SCALE" else 1], y)
                return n.outputs[1 if op == "DOT_PRODUCT" else 0]

            e = m.node("ShaderNodeValue", label="the evening sun").outputs[0]
            e.default_value = 0.0
            d = e.driver_add("default_value").driver
            d.type = "SUM"
            q = d.variables.new().targets[0]
            q.id_type, q.id, q.data_path = "OBJECT", sun, "data.energy"
            geo = m.node("ShaderNodeNewGeometry")
            # Only what the lens sees, only while there is a sun, and not where it shines on them anyway.
            away = m.ramp(v("DOT_PRODUCT", geo.outputs["Normal"], s), 1, 0, 0.0, 0.35, smooth=True)
            on = m.mul(m.mul(away, m.node("ShaderNodeLightPath").outputs["Is Camera Ray"]), m.math("GREATER_THAN", e, 0.01))
            reach = m.mul(m.math("GREATER_THAN", on, 0.0), 40.0)
            wn = m.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
            m.put(wn.inputs["Vector"], v("SCALE", geo.outputs["Position"], 977.0))
            turn, far, _ = m.rgb(wn.outputs["Color"])
            nearer = v("ADD", geo.outputs["Position"], tuple(-0.03 * q for q in s))      # (from in front of the cloth, or a ray would start behind a thin fold)
            free = 0.0
            for i in range(3):
                w = m.mul(m.add(turn, i / 3), TAU)
                r = m.mul(m.add(far, float(i)), RIM_WIDE / 3)
                beside = v("ADD", v("SCALE", m.vec(*a), m.mul(m.math("COSINE", w), r)), v("SCALE", m.vec(*b), m.mul(m.math("SINE", w), r)))
                ray = m.node("ShaderNodeRaycast")
                m.put(ray.inputs["Position"], v("ADD", nearer, beside))
                m.put(ray.inputs["Direction"], m.vec(*s))            # (it has to be linked: a value typed in is not read)
                m.put(ray.inputs["Length"], reach)
                free = m.add(free, m.mul(m.sub(1.0, ray.outputs["Is Hit"]), 2 / 3))
            p = next(n for n in m.nt.nodes if n.type == "BSDF_PRINCIPLED")
            m.put(p.inputs["Emission Color"], (1.0, 0.52, 0.17))
            m.put(p.inputs["Emission Strength"], m.mul(m.mul(e, 0.38 * RIM * k), m.mul(on, m.math("MINIMUM", free, 1.0))))
            mat.cycles.emission_sampling = "NONE"

    def _boot(self, L):
        m = L.Mat("person boots")
        v = self._at(m, "rest", True)
        soft_ = m.noise(28, 4, 0.55, vec=v)
        n = m.bump(m.add(m.mul(m.noise(480, 3, 0.6, vec=v), 0.00016), m.mul(soft_, 0.0012)), 1.0, 1.0)
        m.bsdf(m.mix(m.ramp(m.ao(0.03, 5), 0, 1, 0.2, 0.85), (0.43, 0.395, 0.345), (0.775, 0.76, 0.73)), m.ramp(soft_, 0.46, 0.60), normal=n, spec=0.40)
        return m.done()
