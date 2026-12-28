"""Finds the body's way through the helm stroke: my keys, bent as little as possible until every joint is somewhere a joint can be."""
import sys, time
from common import *

N = 36
TH = np.arange(N) * 180.0 / N


def keys(rows):
    """8 keys round the cycle, joined smoothly (periodic)."""
    K = np.array(rows, float)
    n = len(K)
    F = np.fft.rfft(K, axis=0)
    F[-1] *= 0.5
    x = TH / 180.0
    k = np.arange(F.shape[0])
    E = np.exp(2j * np.pi * np.outer(x, k))
    w = np.ones(len(k)) * 2
    w[0] = 1
    return (E * w) @ F / n if False else np.real((E * w) @ F) / n


#        0      22     45     67     90     112    135    157
STYLE = np.stack([keys(r) for r in (
    [-0.040, -0.020, 0.010, 0.050, 0.075, 0.070, 0.025, -0.030],      # px
    [0.050, 0.090, 0.100, 0.060, 0.000, -0.070, -0.100, -0.030],      # py (from -2.1)
    [-0.040, -0.010, 0.000, -0.025, -0.060, -0.105, -0.120, -0.085],  # pz
    [6, 8, 6, 0, -7, -10, -7, 1],                                     # yaw
    [8, 4, 3, 7, 13, 21, 24, 17],                                     # tilt
    [-3, -2, 1, 4, 5, 3, 0, -3],                                      # roll
    [4, 0, -2, 1, 7, 14, 17, 11],                                     # flex
    [-5, -3, 1, 7, 10, 7, 0, -6],                                     # side
    [9, 13, 10, 2, -9, -15, -11, 0],                                  # turn
)], 1)
SCALE = np.array([.03, .05, .025, 6, 8, 4, 9, 5, 7, 30, 30, .45, .45, .45, .45, 6, 6, 6, 6])


def psi0(a):
    return np.interp(a, [30, 60, 90, 115, 140], [95, 102, 95, 72, 48])


def start():
    X = np.zeros((N, 19))
    X[:, :9] = STYLE
    for i, th in enumerate(TH):
        ar = P._hand_way("r", th)[0]
        al = 360 - P._hand_way("l", th)[0]
        X[i, 9], X[i, 10] = psi0(ar), psi0(al)
    X[:, 11:13] = 0.35
    X[:, 13:15] = 0.35
    return X


X0 = start()


def wall(x, lo, hi, w):
    return w * (max(0.0, lo - x) + max(0.0, x - hi))


def cost(th, c, i):
    f = P._at_helm(th, c)
    e = list((c[:9] - STYLE[i]) / SCALE[:9])
    e += list((c[9:11] - X0[i, 9:11]) / 45.0)
    e += [(c[11] - .35) / .7, (c[12] - .35) / .7, (c[13] - .35) / .6, (c[14] - .35) / .6]
    e += list(c[15:19] / 7.0)
    for s in "rl":
        held = P._hand_way(s, th)[3] == 0
        w = 1.0 if held else 0.45
        el, pro, fl, dv = f.ease(s)
        r = f.reach[s]
        e += [wall(r, 0, 0.972, 120), wall(r, 0, 0.90, 8 * w)]
        a = P._hand_way(s, th)[0] if s == "r" else 360 - P._hand_way(s, th)[0]
        e.append((el - np.interp(a, [30, 60, 85, 110, 138], [30, 48, 60, 45, 25])) / 32 if held else (el - 60) / 90)
        e += [w * (fl + 12) / 30, w * (dv - 8) / 20, w * (pro - 0) / 65]
        e += [wall(fl, -52, 42, 0.25 * w), wall(dv, -12, 33, 0.30 * w), wall(pro, -80, 75, 0.2 * w)]
        k = 1 if s == "r" else -1
        ch, _ = f.at("spine4")
        q = ch.T @ (f.elbow[s] - f.pos("spine4"))
        e.append(wall(k * q[0], 0.205, 9, 60) if q[2] < 0.05 else 0.0)
        e.append(wall(f.reach["leg_" + s], 0.0, 0.988, 120))
    R, t = f.at("head")
    face = R @ (P.rig().H("head") + np.array([0, 0.10, 0.06])) + t
    e.append(wall(face[1], -9, -1.765, 60))
    return np.array(e)


def solve(X, its=14, lam=5.0):
    n, m = X.shape
    D = np.zeros((n, n))
    for i in range(n):
        D[i, i] -= 2
        D[i, (i + 1) % n] += 1
        D[i, (i - 1) % n] += 1
    S = D.T @ D * lam * lam
    mu = 0.02
    last = None
    h = np.array([1e-4] * 3 + [1e-2] * 6 + [1e-2] * 2 + [1e-4] * 4 + [1e-2] * 4)
    for it in range(its):
        E, G, H, tot = [], np.zeros(n * m), np.zeros((n * m, n * m)), 0
        for i in range(n):
            e = cost(TH[i], X[i], i)
            J = np.empty((len(e), m))
            for j in range(m):
                c = X[i].copy()
                c[j] += h[j]
                J[:, j] = (cost(TH[i], c, i) - e) / h[j] * SCALE[j]
            G[i * m:i * m + m] = J.T @ e
            H[i * m:i * m + m, i * m:i * m + m] = J.T @ J
            tot += float(e @ e)
        Y = X / SCALE
        G = G.reshape(n, m) + S @ Y
        sm = float((Y * (S @ Y)).sum())
        for j in range(m):
            H[j::m, j::m] += S
        H[np.arange(n * m), np.arange(n * m)] += mu * (1 + H.diagonal())
        d = np.linalg.solve(H, -G.reshape(-1)).reshape(n, m)
        d = np.clip(d, -1.2, 1.2)
        # (a step that helps)
        for a in (1.0, 0.5, 0.25, 0.1):
            Z = X + d * SCALE * a
            v = sum(float((q := cost(TH[i], Z[i], i)) @ q) for i in range(n))
            Yz = Z / SCALE
            v += float((Yz * (S @ Yz)).sum())
            if v < tot + sm:
                break
        print(it, round(tot, 1), "+", round(sm, 1), "->", round(v, 1), "step", a, flush=True)
        done = (tot + sm - v) < 0.002 * (tot + sm)
        X = Z
        if done:
            break
    return X


def harmonics(X, n=7):
    F = np.fft.rfft(X, axis=0) / len(X)
    A = np.zeros((2 * n + 1, X.shape[1]))
    A[0] = F[0].real
    A[1:n + 1] = 2 * F[1:n + 1].real
    A[n + 1:] = -2 * F[1:n + 1].imag
    return A


def report(X=None):
    for i in range(0, N, 3):
        c = X[i] if X is not None else P.wave("helm", TH[i] / 180)
        f = P._at_helm(TH[i], c)
        print(f"{TH[i]:5.0f}", " ".join(f"{s}: reach {f.reach[s]:.3f} el/pro/flex/dev " + "/".join(f"{x:4.0f}" for x in f.ease(s)) + ("" if P._hand_way(s, TH[i])[3] == 0 else " (back)") for s in "rl"),
              "legs", round(f.reach["leg_l"], 3), round(f.reach["leg_r"], 3), "|", np.round(c[:3], 3), np.round(c[3:], 1))


if __name__ == "__main__":
    t = time.time()
    e = cost(TH[3], X0[3], 3)
    t = time.time()
    for _ in range(20):
        cost(TH[3], X0[3], 3)
    print("one look", round((time.time() - t) / 20 * 1000, 2), "ms", len(e))
    X = solve(X0.copy())
    np.save(WORK + "helm_X.npy", X)
    A = harmonics(X)
    f = P.DATA + "/moves.npz"
    import os
    d = dict(np.load(f)) if os.path.exists(f) else {}
    d["helm"] = A
    np.savez(f, **d)
    report()
    print("time", round(time.time() - t, 1))
