"""
The arms' fall after letting go, worked out with their own weight: two links and
a hand on a living chest, joints with a little friction, and muscles that hold
at first and then give up. Writes fall_r and fall_l into the lab's moves.npz:
    NEW=.../lab python fall.py [save]
"""
import sys
import time
from common import *
import timeline as TM

DATA = os.environ["NEW"] + "/data/person/moves.npz"
TH = float(TM.wheel(TM.LET_GO))
P.wave("helm", 0.0)
for s in "rl":
    P._moves["fall_" + s] = np.zeros((4, 9))
G = 9.81
g = P.rig()
r = np.radians
LAST = 5.2                      # seconds after letting go: by then it is all over
HZ, SUB = P.FALL_RATE, 4
H = 1 / (HZ * SUB)

# --- what is told ------------------------------------------------------------
# when the muscles begin to give up (seconds after letting go), and how long that takes
GIVE = {"r": (0.40, 0.42), "l": (0.52, 0.54)}
LEAD = {"r": (0.46, 0.76), "l": (0.46, 0.80)}      # until when the hand still goes where it is taken: back off its handle
HOLD_LEFT = 0.42                # how much of the weight they still carry in the end, while it moves
# the shoulder gives first and the elbow sinks; the forearm stays up behind it, bent so far, and goes later
BENT = {"r": (92.0, 0.00, 0.34, 0.27, 0.30), "l": (104.0, 0.00, 0.44, 0.44, 0.32)}      # degrees; from .. to it has it; gives up from .. for (after GIVE)
K_BENT = 7.0
#              fwd   out   rot   elbow palm  flex  dev
D_HOLD = np.array([4.2, 4.5, 0.9, 1.5, 0.14, 0.060, 0.060])
D_END = np.array([2.1, 2.0, 0.40, 0.50, 0.14, 0.055, 0.055])
K_REST = np.array([1.0, 5.0, 1.8, 0.9, 0.30, 0.62, 0.75])        # towards hanging (Nm a radian)
KEEP = -1.725                   # the finger tips stay this side of the wheel (its rim's face is at -1.652)
ARM = np.array([0.010, 0.010, 0.020, 0.004, 0.006, 0.0020, 0.0020])
MASS = [(0.98, 0.20, 0), (0.97, 0.70, 0), (0.60, 0.15, 1), (0.55, 0.72, 1), (0.47, 0.085, 2)]      # kilograms, where along (share of the bone, metres for the hand), which link


def body(T):
    """The chest T seconds after letting go: its turn and where its bone starts."""
    S = P._letting(TH, T)[0] if T < P.LETGO_TIME else P._watch_state(T - P.LETGO_TIME)
    f = P.Fig()
    f.pelvis(S["p"][:3], *S["p"][3:])
    f.spine(*S["sp"])
    return f.at("spine5")


t0 = time.time()
TT = np.arange(0.0, LAST + 0.05, 1 / 60)
_b = [body(float(T)) for T in TT]
CR, Ct = np.array([b[0] for b in _b]), np.array([b[1] for b in _b])


def chest(T):
    x = min(max(T, 0.0), TT[-2]) * 60
    i = int(x)
    u = x - i
    p, q, a, b = max(i - 1, 0), i, i + 1, min(i + 2, len(TT) - 1)
    w = np.array([-0.5 * u + u * u - 0.5 * u ** 3, 1 - 2.5 * u * u + 1.5 * u ** 3, 0.5 * u + 2 * u * u - 1.5 * u ** 3, -0.5 * u * u + 0.5 * u ** 3])
    return np.tensordot(w, CR[[p, q, a, b]], 1), w @ Ct[[p, q, a, b]]


def rest(s, T):
    """How the arm hangs at that moment, breath and all."""
    b = P._watch_state(T - P.LETGO_TIME)
    return b["a" + s] - P._fallen(s, T)


def shoulder(s, u, w):
    """Where the arm starts, in the chest's rest axes."""
    k = 1 if s == "r" else -1
    hc, hs, ha = g.H(f"clav_{s}"), g.H(f"scap_{s}"), g.H(f"arm1_{s}")
    Lc = P.rz(r(k * w * 0.62)) @ P.ry(r(-k * u * 0.62))
    Ls = P.rz(r(k * w * 0.38)) @ P.ry(r(-k * u * 0.38))
    return hc + Lc @ (hs + Ls @ (ha - hs) - hc)


def points(s, q, blade, T):
    """The five weights, for the seven angles q (radians)."""
    k = 1 if s == "r" else -1
    C, t = chest(T)
    S = C @ shoulder(s, *blade) + t
    M = C @ P.rx(q[0]) @ P.ry(-k * q[1])
    U = -M[:, 2]
    n = P.about(U, -k * q[2]) @ M[:, 0]
    V = P.about(n, q[3]) @ U
    T0 = P.cross(n, V)
    N0 = P.cross(T0, V) if s == "r" else P.cross(V, T0)
    p, c, d = -q[4], q[5], q[6]
    F = V * math.cos(c) * math.cos(d) + N0 * (math.cos(p) * math.sin(c) * math.cos(d) + math.sin(p) * math.sin(d)) + T0 * (math.sin(p) * math.sin(c) * math.cos(d) - math.cos(p) * math.sin(d))
    E = S + U * L1
    W = E + V * L2
    at = (lambda x: S + U * L1 * x, lambda x: E + V * L2 * x, lambda x: W + F * x)
    return np.array([at[j](x) for _, x, j in MASS]), S, E, W, C


import math
L1 = np.linalg.norm(g.H("fore1_r") - g.H("arm1_r"))
L2 = np.linalg.norm(g.H("hand_r") - g.H("fore1_r"))
Mk = np.array([m for m, _, _ in MASS])


def jac(s, q, blade, T, e=1e-4):
    return np.stack([(points(s, q + d, blade, T)[0] - points(s, q - d, blade, T)[0]) / (2 * e) for d in np.eye(7) * e], 2)      # weights x 3 x 7


def rhythm(s, q, blade, T):
    """What the shoulder blade adds as the arm is lifted (Fig.arm)."""
    _, S, _, W, C = points(s, q, blade, T)
    k = 1 if s == "r" else -1
    d = W - S
    D = np.linalg.norm(d)
    v = C.T @ (d / D)
    lift = math.degrees(math.acos(np.clip(-v[2], -1, 1)))
    far = P.soft(D / (L1 + L2), 0.70, 1.0)
    return np.array([26 * P.soft(lift, 35, 165) * (0.55 + 0.45 * far) - 3 * P.soft(lift, 40, 0) * far, 20 * max(v[1], 0) * (0.35 + 0.65 * far) + 14 * max(-k * v[0], 0) - 12 * max(-v[1], 0)])


def held(s, T):
    S = P._letting(TH, T)[0]
    return P._off_the_wheel(S, TH, T, s)[s]


def target(s, T):
    """Where the wrist is taken while it still leaves the handle."""
    a = held(s, T)
    return points(s, r(a[2:]), a[:2], T)[3]


def ends(s, q, blade, T):
    """The wrist and the finger tips."""
    p, S, E, W, C = points(s, q, blade, T)
    return np.array([W, W + (p[4] - W) / MASS[4][1] * 0.185])


def run(s, say=True):
    T = P.GONE[s]
    e = 1 / 240
    a0, a1, a2 = held(s, T - e), held(s, T), held(s, T + e)
    q, v = r(a1[2:]), r((a2 - a0)[2:]) / (2 * e)
    blade, vb = a1[:2].copy(), (a2 - a0)[:2] / (2 * e)
    own = a1[:2] - rhythm(s, q, blade, T)                      # what the blade has beyond the rhythm, at first
    A, B = GIVE[s]
    rows, seen = [], []
    n = int(round((LAST - T) * HZ))
    for i in range(n + 1):
        R = rest(s, T)
        rows.append(np.r_[blade, np.degrees(q)] - R)
        seen.append(np.r_[T, blade, np.degrees(q), points(s, q, blade, T)[3]])
        for _ in range(SUB):
            R = rest(s, T)
            qr = r(R[2:])
            hold = 1 - P.smooth(T, A, A + B)
            deg, b0, b1, b2, b3 = BENT[s]
            crook = P.smooth(T, A + b0, A + b1) * (1 - P.smooth(T, A + b2, A + b2 + b3))
            late = 1 - P.smooth(T, A + b2, A + b2 + b3)
            hold = np.array([hold, hold, hold, max(hold, late), hold, hold, hold])
            J = jac(s, q, blade, T)
            x0 = points(s, q, blade, T)[0]
            h = 1e-3
            bias = (points(s, q + v * h, blade + vb * h, T + h)[0] - 2 * x0 + points(s, q - v * h, blade - vb * h, T - h)[0]) / (h * h)
            M = np.einsum("a,aki,akj->ij", Mk, J, J) + np.diag(ARM)
            f = -np.einsum("a,aki,ak->i", Mk, J, bias)
            pull = -G * np.einsum("a,ai->i", Mk, J[:, 2, :])
            w = np.array([1.0] * 4 + [0.0] * 3)
            soft_ = P.smooth(T, P.GONE[s], P.GONE[s] + 0.12)            # (the wrist gives at once, but not in one step)
            carry = w * (HOLD_LEFT + (1 - HOLD_LEFT) * hold) + (1 - w) * (1 - soft_)
            f += pull * (1 - carry)
            # in the end it hangs as it hangs: the weight's pull there is what shoulder, sleeve and hip hold
            Jr = jac(s, qr, R[:2], T)
            f -= -G * np.einsum("a,ai->i", Mk, Jr[:, 2, :]) * (1 - carry) * np.where(w > 0, 1 - hold, soft_)
            K = K_REST * np.where(w > 0, 1 - hold, soft_)
            D = D_END + (D_HOLD - D_END) * hold
            f -= K * (q - qr)
            f[3] += K_BENT * crook * (r(deg) - q[3]) - 1.1 * crook * v[3]
            # an elbow does not bend the other way
            f[3] += 5.0 * math.exp(min(r(5.0) - q[3], 0.1) / r(4.0))
            e_ = 1e-4
            X = ends(s, q, blade, T)
            Je = np.stack([(ends(s, q + d, blade, T) - ends(s, q - d, blade, T)) / (2 * e_) for d in np.eye(7) * e_], 2)
            # the hand is still taken back off its handle
            lead = 1 - P.smooth(T, *LEAD[s])
            kw, cw = 24000 * lead ** 2, 380 * lead
            base = (ends(s, q, blade + vb * h, T + h) - ends(s, q, blade - vb * h, T - h)) / (2 * h)      # what the body's own way gives them
            if lead > 0:
                to, vt = target(s, T), (target(s, T + 1e-3) - target(s, T - 1e-3)) / 2e-3 - base[0]
            else:
                to, vt = X[0], np.zeros(3)
            Jw = Je[0]
            f += Jw.T @ (kw * (to - X[0]) + cw * vt)
            # and keeps clear of the wheel on its way down
            y = X[1, 1] - KEEP
            deep = 0.03 * math.log1p(math.exp(min(y / 0.03, 50.0))) * P.smooth(T, 0.60, 1.10)
            Jy = Je[0, 1]                                          # (the arm takes the hand away; the hand itself is not bent by it)
            f -= Jy * 260.0 * deep
            cy = 22.0 * P.soft(y, -0.08, 0.06) * P.smooth(T, 0.60, 1.10)
            f -= Jy * cy * base[0, 1]
            v = np.linalg.solve(M + H * (np.diag(D) + cw * Jw.T @ Jw + cy * np.outer(Jy, Jy)) + H * H * (np.diag(K) + kw * Jw.T @ Jw), M @ v + H * f)
            q = q + H * v
            # the blade goes with the arm, a little behind it, and its own part eases away
            goal = rhythm(s, q, blade, T) + own * (1 - P.smooth(T, A, A + 0.7)) + (R[:2] - rhythm(s, qr, R[:2], T)) * P.smooth(T, A, A + 0.7)
            vb = vb + H * (110.0 * (goal - blade) - 13.0 * vb)
            blade = blade + H * vb
            T += H
    rows, seen = np.array(rows), np.array(seen)
    # nothing left at the end
    k = np.array([1 - P.smooth(i / HZ + P.GONE[s], LAST - 1.4, LAST - 0.05) for i in range(len(rows))])
    rows *= k[:, None]
    return np.concatenate([rows, np.zeros((3, 9))]), seen


def beside(out):
    """Where a falling hand meets the trouser leg it is kept off it (_build), all at once; here the arm knows a little earlier and goes round."""
    for k, v in out.items():
        P._moves[k] = v.copy()
    n = min(len(v) for v in out.values())
    T = np.arange(int(LAST * 60)) / 60
    need = {s: np.zeros(len(T)) for s in "rl"}
    for i, t in enumerate(T):
        if t < 0.9:
            continue
        S = P._let_go_state(TH, t) if t < P.LETGO_TIME else P._watch_state(t - P.LETGO_TIME)
        f = P._build(S)
        for s in "rl":
            need[s][i] = f.arm_read(s)[3] - S["a" + s][3]
    for s in "rl":
        w = need[s]
        big = np.array([w[max(i - 3, 0):i + 4].max() for i in range(len(w))])
        x = np.arange(-24, 25) / 60
        g_ = np.exp(-x * x / (2 * 0.075 ** 2))
        soft_ = np.convolve(np.pad(big, 24, mode="edge"), g_ / g_.sum(), "valid")
        A = out["fall_" + s]
        t = P.GONE[s] + np.arange(len(A)) / HZ
        A[:, 3] += np.interp(t, T, soft_) * np.array([1 - P.smooth(q, LAST - 1.8, LAST - 0.05) for q in t])
        print(s, "kept off the leg by at most %.1f degrees; at rest %.1f" % (w.max(), w[-1]))


if __name__ == "__main__":
    out = {}
    np.set_printoptions(precision=0, suppress=True, linewidth=200)
    for s in "rl":
        out["fall_" + s], seen = run(s)
        print(s, "T | blade up fwd | fwd out in | elbow | palm flex dev | wrist x y z, its speed", round(time.time() - t0), "s")
        sp = np.gradient(seen[:, 10:13], 1 / HZ, axis=0)
        for i in range(0, len(seen), 8):
            print("%.2f" % seen[i, 0], seen[i, 1:10], np.round(seen[i, 10:13], 2), "%.2f" % np.linalg.norm(sp[i]))
            if seen[i, 0] > 3.2:
                break
    beside(out)
    if "save" in sys.argv:
        with np.load(DATA) as d:
            all_ = {k: d[k] for k in d.files}
        all_.update({k: v.astype(np.float32) for k, v in out.items()})
        np.savez_compressed(DATA, **all_)
        print("saved", {k: v.shape for k, v in out.items()})
