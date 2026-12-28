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

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "person")
FLOOR = 0.9

# --- the helm ----------------------------------------------------------------
HUB = np.array([0.0, -1.6, FLOOR + 1.25])
GRIP_R = 0.72          # the middles of the grips stand on this circle
GRIP_T = 0.019         # half a grip's thickness
ANKLE, HEEL, BALL = 0.073, -0.046, 0.128      # the ankle's height over the bare sole; the heel's and the ball's places from it
HAND_R = 0.688         # the hands hold them a little nearer the rim (a grip runs from 0.635 to 0.805)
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
        self.reach, self.bent, self.elbow, self.girdle, self.now = {}, {}, {}, {}, {}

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
        T0 = cross(n, V)
        N0 = cross(T0, V) if s == "r" else cross(V, T0)
        Q0 = np.stack([V, N0, T0], 1)
        c, d = r(a[7]), r(a[8])
        p = -r(a[6])
        X = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
        Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
        Y = np.array([[math.cos(d), 0, math.sin(d)], [0, 1, 0], [-math.sin(d), 0, math.cos(d)]])
        e = g.hand[s]
        self._arm(s, S, U * l1, V * l2, n, Q0 @ X @ Z @ Y @ np.stack([e["F"], e["N"], e["T"]], 1).T)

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
    def fingers(self, s, curl, thumb=(0, 0, 0, 0), spread=0.0):
        """curl: one row (knuckle, middle, end) of degrees for all four fingers, or four rows from the first finger to the little one."""
        h, g, r = self.g.hand[s], self.g, math.radians
        C = np.broadcast_to(np.asarray(curl, float), (4, 3))
        self.now["h" + s] = np.array([*C.reshape(-1), *thumb, spread], float)
        for k in range(4):
            f = k + 2
            j = [g.H(f"f{f}{m}_{s}") for m in (1, 2, 3)] + [g.tail[g.i[f"f{f}3_{s}"]]]
            ax = unit(cross(unit(j[2] - j[0]), h["N"]))
            sp = spread * (1.2 - k * 0.85) * (1 if s == "r" else -1)
            for m in range(3):
                R = about(ax, r(C[k, m]))
                if m == 0:
                    R = R @ about(h["N"], r(-sp))
                self.L[g.i[f"f{f}{m + 1}_{s}"]] = R
        j = [g.H(f"f1{m}_{s}") for m in (1, 2, 3)] + [g.tail[g.i[f"f13_{s}"]]]
        # The thumb: first swung in front of the palm (the fourth number), then bent across it.
        ax = unit(cross(unit(j[3] - j[0]), unit(h["N"] * 0.75 - h["T"] * 0.65)))
        self.L[g.i[f"f11_{s}"]] = about(cross(h["T"], h["N"]), r(thumb[3])) @ about(ax, r(thumb[0]))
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
        d = np.asarray(ankle, float) - S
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
        heel, - onto the ball) and how far the knee turns out from the foot (degrees).
        The point it rolls on stays where it is.
        """
        r = math.radians
        x, y, up, yaw, roll, out = a
        self.now["f" + s] = np.array(a, float)
        A = np.array([x, y, FLOOR + self.g.sole + ANKLE])
        Z = rz(r(yaw))
        R = Z @ rx(r(roll))
        # (on the ball the toes stay flat: the foot turns about the toe joint)
        p = np.array([0, HEEL, -ANKLE - self.g.sole]) if roll > 0 else np.array([0, BALL, -ANKLE + 0.024])
        w = 1.0 - soft(up, 0.0, 0.05)
        q = r(yaw + (out if s == "l" else -out))
        self.leg(s, A + Z @ p - R @ p + np.array([0, 0, up]), R, (-math.sin(q), math.cos(q), 0.0), toe=min(max(-roll, 0.0), 50.0) * w + 6 * (1 - w))

    def done(self, cloth=()):
        return Pose(self.root.copy(), quat(self.L), cloth)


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
GRIP = np.array([[21, 46, 30], [36, 50, 33], [41, 41, 27], [34, 28, 18]], float)
GRIP_THUMB = (1, 2, 0, 47)
OPEN = np.array([[4, 14, 8], [6, 16, 9], [8, 17, 10], [10, 16, 9]], float)
OPEN_THUMB = (-14, 2, 4, 14)
EASE = np.array([[14, 24, 12], [20, 28, 15], [25, 30, 17], [29, 30, 17]], float)      # hanging, at ease
EASE_THUMB = (2, 8, 10, 14)


def hold(f, s, k, spread=(3.0, -5.0)):
    """Fingers from open (0) to closed round a grip (1)."""
    f.fingers(s, OPEN * (1 - k) + GRIP * k, tuple(a * (1 - k) + b * k for a, b in zip(OPEN_THUMB, GRIP_THUMB)), spread[0] * (1 - k) + spread[1] * k)


def on_bar(s, middle, out, palm):
    """The wrist and the turn of a hand that holds a bar: its middle, its direction towards the thumb, and where the palm faces."""
    g = rig()
    b0, n0 = g.grip_b[s], g.hand[s]["N"]
    R = frame(out, palm) @ frame(b0, n0).T
    return middle - R @ g.grip_c[s], R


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


def wave(name, x):
    """A row of the acting's own channels, from its harmonics; x: 0..1 round the cycle."""
    if name not in _moves:
        with np.load(os.path.join(DATA, "moves.npz")) as d:
            for k in d.files:
                _moves[k] = d[k]
    A = _moves[name]
    n = (len(A) - 1) // 2
    k = np.arange(1, n + 1) * 2 * math.pi * x
    return A[0] + np.cos(k) @ A[1:n + 1] + np.sin(k) @ A[n + 1:]


def _hand_way(s, th):
    """One hand's work: (the clock angle its turn follows, where the middle of its grip is, how closed, how far through its way back; how far lifted off)."""
    (a0, a1), (t0, t1) = TAKE[s], ON[s]
    u = (th - t0) % 180.0
    w = t1 - t0
    ring = lambda a: np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))])
    if u <= w:
        # (the fingers go on closing a moment after the palm lands, and loosen just before it leaves)
        k = min(soft(u, -7, 6), soft(u, w + 6, w - 5))
        return a0 + u, HUB + ring(a0 + u) * HAND_R, k, 0.0, 0.0
    m = 180.0 - w
    v = (u - w) / m
    q, h = v * v, v * v * v
    b = (2 * h - 3 * q + 1, h - 2 * q + v, -2 * h + 3 * q, h - q)
    L = HAND_R * math.radians(m) * 0.92
    tan = lambda a: np.array([math.cos(math.radians(a)), 0, -math.sin(math.radians(a))])
    c = HUB + b[0] * HAND_R * ring(a1) + b[1] * L * tan(a1) + b[2] * HAND_R * ring(a0) + b[3] * L * tan(a0)
    c[1] -= 0.17 * soft(v, 0.02, 0.45) * soft(v, 0.98, 0.55)
    a = a1 + (a0 - a1) * smooth(v, 0.0, 1.0) + m * 0.35 * v * (1 - v) * (1 - 2 * v)
    k = max(soft(u, w + 6, w - 5), soft(u, 180 - 7, 180 + 6))
    lift = 0.05 * (soft(v, 0, 0.14) * soft(v, 0.5, 0.2) + soft(v, 1, 0.86) * soft(v, 0.5, 0.8))
    return a, c, k, v, lift


def _at_helm(th, c):
    """The whole body at the wheel, from its channels."""
    r = math.radians
    f = Fig()
    f.pelvis((c[0], -2.1 + c[1], FLOOR + rig().sole + 0.902 + c[2]), c[3], c[4], c[5])
    f.spine(c[6], c[7], c[8])
    hands = {}
    for i, s in enumerate("rl"):
        k = 1 if s == "r" else -1
        a, mid, grip, v, lift = _hand_way(s, th)
        out = np.array([math.sin(r(a)), 0, math.cos(r(a))])
        tan = np.array([math.cos(r(a)), 0, -math.sin(r(a))])
        psi = r(c[9 + i])
        palm = math.cos(psi) * np.array([0, 1.0, 0]) - k * math.sin(psi) * tan
        W, R = on_bar(s, mid - palm * lift, out, palm)
        f.arm(s, W, R, np.array([k * c[11 + i], -c[13 + i], -0.7]), up=c[15 + i], fwd=c[17 + i])
        hold(f, s, grip)
        hands[s] = mid
    # the feet stay where they are
    for s, (x, y, yaw) in FEET.items():
        f.foot(s, (x, y, 0, yaw, 0, 0))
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


def _build(S):
    f = Fig()
    f.pelvis(S["p"][:3], *S["p"][3:])
    f.spine(*S["sp"])
    f.neck(*S["nk"])
    for s in "rl":
        h = S["h" + s]
        f.arm_by(s, S["a" + s])
        f.fingers(s, h[:12].reshape(4, 3), h[12:16], h[16])
        f.foot(s, S["f" + s])
    return f


def _to(a, b, w):
    """From state a towards b; w is one number, or one for each part ("" for the rest)."""
    g = (lambda k: w) if not isinstance(w, dict) else (lambda k: w.get(k, w.get("", 0.0)))
    return {k: a[k] * (1 - g(k)) + b[k] * g(k) for k in a}


def _path(t, T, V):
    """Through the values V at the times T, smoothly, never past them."""
    T, V = np.asarray(T, float), np.asarray(V, float)
    if t <= T[0]:
        return V[0]
    if t >= T[-1]:
        return V[-1]
    h = np.diff(T)
    sh = (-1,) + (1,) * (V.ndim - 1)
    d = np.diff(V, axis=0) / h.reshape(sh)
    m = np.zeros_like(V)
    w1, w2 = (2 * h[1:] + h[:-1]).reshape(sh), (h[1:] + 2 * h[:-1]).reshape(sh)
    a, b = d[:-1], d[1:]
    with np.errstate(divide="ignore", invalid="ignore"):
        q = (w1 + w2) / (w1 / a + w2 / b)
    m[1:-1] = np.where(a * b > 0, q, 0)
    i = int(np.searchsorted(T, t, side="right") - 1)
    u = (t - T[i]) / h[i]
    return (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h[i] * m[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h[i] * m[i + 1]


def _hand(curl, thumb, spread=0.0):
    return np.array([*np.broadcast_to(np.asarray(curl, float), (4, 3)).reshape(-1), *thumb, spread], float)


STAND_Z = FLOOR + 0.028 + 0.902      # the pelvis over two nearly straight legs
