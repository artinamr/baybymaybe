"""
Where the pelvis has to be on the way to the lamp so that the feet can carry the weight: a body on stiff legs falls away from
the point it pushes at, x'' = g/h (x - p). Told: when each foot is down (person.OVER_TO). Found: the way of the body's mass with
the least jerk for which p is always inside the feet that are down; and how high the hips can stay for legs so long. Puts OVER_X, OVER_Y
and OVER_LOW (at OVER_AT) into lab/person.py: step_plan.py [rounds] [dry]
"""
import sys
import weight as WT
from common import *
A0 = P.LAMP_AT - P.PRESS
H = 1 / 60
T = np.arange(0, round(P.LAMP_TIME / H) + 1) * H
sm = P.smooth
KNOT = np.array(P.OVER_AT)
SIDE = 0.040                    # how far to the side of the middle of a sole they push at most
ARRIVED = 0.528                 # where the pelvis is as the finger goes down (as it was)
BACK, FORE = 0.030, 0.140       # behind the ankle, in front of it


def feet_down():
    """The room the push has, moment by moment: lo, hi (x, y)."""
    R0, L0 = P.EASY["r"], P.EASY["l"]
    (R1, ra, rb, *_), (R2, rc, rd, *_) = P.OVER_TO["r"]
    (L1, la, lb, *_), = P.OVER_TO["l"]
    def box(f):
        k = np.sin(np.radians(-f[2])) * 0.055
        return np.array([f[0] + k - SIDE, f[1] - BACK]), np.array([f[0] + k + SIDE, f[1] + FORE])
    lo, hi = np.zeros((len(T), 2)), np.zeros((len(T), 2))
    for i, t in enumerate(T):
        on = []
        if t < ra: on.append(R0)
        if t < la: on.append(L0)
        if rb <= t < rc: on.append(R1)
        if t >= lb: on.append(L1)
        if t >= rd: on.append(R2)
        b = [box(f) for f in on]
        lo[i], hi[i] = np.min([q[0] for q in b], 0), np.max([q[1] for q in b], 0)
    # (the weight comes on to a foot and goes off it: not all at once)
    n = 3
    for _ in range(n):
        lo[1:-1] = np.maximum(lo[1:-1], (lo[:-2] + lo[1:-1] + lo[2:]) / 3); hi[1:-1] = np.minimum(hi[1:-1], (hi[:-2] + hi[1:-1] + hi[2:]) / 3)
    return lo, hi


def solve(lo, hi, x0, x1, v1, h, at=(), rounds=6000):
    """The mass's way along one axis; at: (moment, where) it has to be on the way."""
    n = len(T)
    D = np.zeros((n, n))
    for i in range(1, n - 1):
        D[i, i - 1:i + 2] = np.array([1, -2, 1]) / H ** 2
    D[0], D[-1] = D[1], D[-2]
    Z = np.eye(n) - h / 9.81 * D
    J = (D[1:] - D[:-1]) / H
    Q = J.T @ J * 1e-5 + D.T @ D * 2e-3
    B = np.zeros((4, n))
    B[0, 0] = 1; B[1, -1] = 1; B[2, 0], B[2, 1] = -1 / H, 1 / H; B[3, -2], B[3, -1] = -1 / H, 1 / H
    r = np.array([x0, x1, 0.0, v1])
    for t, x in at:
        e = np.zeros((1, n))
        e[0, int(round(t / H))] = 1
        B, r = np.concatenate([B, e]), np.r_[r, x]
    rho = 30.0
    K = np.block([[Q + rho * Z.T @ Z, B.T], [B, np.zeros((len(B), len(B)))]])
    K = np.linalg.inv(K)
    z, u = np.clip(np.linspace(x0, x1, n), lo, hi), np.zeros(n)
    for _ in range(rounds):
        x = (K @ np.concatenate([rho * Z.T @ (z - u), r]))[:n]
        q = Z @ x
        z = np.clip(q + u, lo, hi)
        u = u + q - z
    q = Z @ x
    return x, q, float(np.maximum(np.maximum(lo - q, q - hi), 0).max())


def height(want, rounds=8000, straight=0.985):
    """How much lower than standing the hips have to be (metres, 0 or minus) so that no leg is stretched, with the least jerk."""
    g = P.rig()
    top, own = np.zeros(len(T)), np.zeros(len(T))
    P.OVER_LOW = (0.0,) * len(P.OVER_AT)
    for i, t in enumerate(T):
        S = P._lamp_state(float(t))
        f = P.Fig()
        f.pelvis(S["p"][:3], *S["p"][3:])
        m = []
        for s in "lr":
            f.foot(s, S["f" + s])
            j, k, h = g.i[f"leg1_{s}"], g.i[f"shin1_{s}"], g.i[f"foot_{s}"]
            L = (np.linalg.norm(g.head[k] - g.head[j]) + np.linalg.norm(g.head[h] - g.head[k])) * straight
            d = f.pos(f"leg1_{s}") - f.ankle[s]
            m.append(S["p"][2] - d[2] + np.sqrt(max(L * L - d[0] ** 2 - d[1] ** 2, 1e-4)))
        top[i] = min(m)
        own[i] = P._to(P._to(P._stand_state(P.STAND_CYCLE / 2, 0.0, 1.0), P._stand_state(0.45), sm(t, 0.7, 1.8)), P._ready(P.ASIDE), sm(t, P.PRESS + 0.4, P.LAMP_TIME))["p"][2]
    room = top - own + 0.006 * (1 - np.array([sm(t, 0.25, 0.85) * sm(t, 2.7, 2.3) for t in T]))      # (standing they are as straight as that anyway)
    n = len(T)
    D = np.zeros((n, n))
    for i in range(1, n - 1):
        D[i, i - 1:i + 2] = np.array([1, -2, 1]) / H ** 2
    J = (D[2:-1] - D[1:-2]) / H
    Q = J.T @ J * 2e-4 + D.T @ D * 2e-2 + np.eye(n) * 6.0
    rho = 2000.0
    B = np.zeros((4, n)); B[0, 0] = B[1, -1] = B[2, 1] = B[3, -2] = 1
    K = np.linalg.inv(np.block([[Q + rho * np.eye(n), B.T], [B, np.zeros((4, 4))]]))
    z, u = np.minimum(0, room), np.zeros(n)
    for _ in range(rounds):
        x = (K @ np.concatenate([rho * (z - u), np.zeros(4)]))[:n]
        z = np.minimum(x + u, np.minimum(room, 0.004))
        u = u + x - z
    return x, room


def poses():
    C, R = [], []
    for t in T:
        p = P.act(A0 + float(t))
        C.append(WT.com(p)); R.append(p.root.copy())
    return np.array(C), np.array(R)


if __name__ == "__main__":
    lo, hi = feet_down()
    X, Y = np.array(P.OVER_X, float), np.array(P.OVER_Y, float)
    for r in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):
        P.OVER_X, P.OVER_Y = tuple(X), tuple(Y)
        C, R = poses()
        off = C[:, :2] - R[:, :2]
        h = float(np.mean(C[:, 2])) - P.FLOOR
        want = []
        for a in range(2):
            j = int(round(P.PRESS / H))
            c, q, bad = solve(lo[:, a], hi[:, a], C[0, a], C[-1, a], (C[-1, a] - C[-2, a]) / H, h, at=[(P.PRESS, ARRIVED + off[j, 0]), (P.PRESS + 0.4, 0.5455 + off[j + 24, 0])] if a == 0 else [])
            want.append(c - off[:, a])
            v = np.gradient(c, H)
            print("axis", "xy"[a], "outside by at most", round(bad * 100, 2), "cm; fastest", round(float(np.abs(v).max()), 2), "m/s at", round(float(T[np.abs(v).argmax()]), 2), "; backwards at most", round(float(v.min()), 2), flush=True)
        base = np.array([P._to(P._stand_state(P.STAND_CYCLE / 2, 0.0, 1.0), P._stand_state(0.45), sm(t, 0.7, 1.8))["p"][1] for t in T])
        X = np.interp(KNOT, T, want[0]); Y = np.interp(KNOT, T, want[1] - base)
        X[0] = P.OVER_X[0]; Y[0] = 0.0
        X[-1] = P.OVER_X[-1]; Y[-1] = 0.022
        P.OVER_X, P.OVER_Y = tuple(X), tuple(Y)
        z, room = height(want)
        P.OVER_LOW = tuple(np.interp(KNOT, T, z))
        print("OVER_X =", tuple(round(float(v), 4) for v in X)); print("OVER_Y =", tuple(round(float(v), 4) for v in Y)); print("OVER_LOW =", tuple(round(float(v), 4) for v in P.OVER_LOW), "; most room taken at", round(float(T[z.argmin()]), 2), round(float(z.min()) * 1000), "mm", flush=True)
    np.savez(WORK + "step_plan.npz", T=T, want=np.array(want), lo=lo, hi=hi, z=z, room=room)
    if "dry" not in sys.argv:
        import subprocess
        a = []
        for n in ("OVER_X", "OVER_Y", "OVER_LOW"):
            a += [n, "(" + ", ".join("%.4f" % v for v in getattr(P, n)) + ")"]
        subprocess.run([sys.executable, "set_over.py", *a], check=True, stdin=subprocess.DEVNULL)
    print("mass across, every 0.1 s:", np.round(want[0][::6], 3))
    print("room for the hips, mm, every 0.1 s:", np.round(room[::6] * 1000).astype(int))
    print("their height, mm:                  ", np.round(z[::6] * 1000).astype(int), "push up to", round(float(np.abs(np.gradient(np.gradient(z, H), H)).max()), 2), "m/s2")
