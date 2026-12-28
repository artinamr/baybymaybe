"""Fit the grip: every part of every finger on the wood, joints bent as hands bend, neighbours together, the thumb over. grip_fit.py out [slant F N radius]"""
import sys
from gripper import *


def simplex(f, x0, step, n=220, tol=1e-5):
    """Nelder and Mead's downhill walk."""
    x0 = np.asarray(x0, float)
    X = [x0] + [x0 + np.eye(len(x0))[i] * step[i] for i in range(len(x0))]
    Y = [f(x) for x in X]
    for _ in range(n):
        o = np.argsort(Y)
        X, Y = [X[i] for i in o], [Y[i] for i in o]
        if Y[-1] - Y[0] < tol:
            break
        c = np.mean(X[:-1], 0)
        a = c + (c - X[-1])
        ya = f(a)
        if ya < Y[0]:
            b = c + 2 * (c - X[-1])
            yb = f(b)
            X[-1], Y[-1] = (b, yb) if yb < ya else (a, ya)
        elif ya < Y[-2]:
            X[-1], Y[-1] = a, ya
        else:
            b = c + 0.5 * (X[-1] - c)
            yb = f(b)
            if yb < Y[-1]:
                X[-1], Y[-1] = b, yb
            else:
                X = [X[0]] + [X[0] + 0.5 * (x - X[0]) for x in X[1:]]
                Y = [Y[0]] + [f(x) for x in X[1:]]
    i = int(np.argmin(Y))
    return X[i], Y[i]


PRIOR = np.array([[48, 58, 34], [58, 62, 38], [64, 62, 38], [68, 55, 32]], float)
SWING = np.array([-20.0, -13, -8, -6])
APART = {(2, 3): 18.0, (3, 4): 17.5, (4, 5): 15.5}        # mm, between the bones of fingers that touch
PRESS = 1.2


def wood(H, K, n):
    """Millimetres off the wood of each part of a finger."""
    keys = [FL_[(n, m)] for m in (1, 2, 3)]
    x = H.skin(np.concatenate(keys))
    G = 1000 * K.gap(x)
    a, b = len(keys[0]), len(keys[0]) + len(keys[1])
    return np.array([G[:a].min(), G[a:b].min(), G[b:].min()])


def touch(G, w=(0.35, 1.0, 1.2), press=PRESS):
    G = np.asarray(G) + press * 0.6
    return float((np.where(G < 0, 6.0 * G * G, np.asarray(w) * np.minimum(G * G, 60 + G))).sum())


def bones(H, K, n):
    """Millimetres off the wood along a finger's bones: they may never come near it, or the finger is through the handle."""
    J = H.joints(n)
    x = np.concatenate([J[m] + (J[m + 1] - J[m]) * np.linspace(0, 1, 6)[:, None] for m in range(3)])
    return 1000 * K.gap(x)


def ease_in(H, K, i, middle):
    """From an open hand: the knuckle bends until the finger meets the wood, then its end joint does."""
    n = i + 2
    H.curl[i] = (0, middle, 0)
    for m, most, key in ((0, 98, (0, 1)), (2, 72, (2,))):
        a = 0.0
        while a < most:
            H.curl[i, m] = a
            if wood(H, K, n)[list(key)].min() < -0.6:
                break
            a += 2.0
        H.curl[i, m] = max(a - 1.0, 0)
    return H.curl[i].copy()


def fit_finger(H, K, i, near):
    """i: 0 the first finger ... 3 the little one; near: the fingers beside it that are placed already."""
    n = i + 2

    def cost(x):
        H.curl[i], H.swing[i] = x[:3], x[3]
        G = wood(H, K, n)
        c = touch(G)
        p = (x[:3] - PRIOR[i]) / np.array([26.0, 22, 18])
        c += 1.5 * float(p @ p) + ((x[3] - SWING[i]) / 7.0) ** 2
        c += 4 * float((np.maximum(x[:3] - np.array([94, 108, 72]), 0) ** 2).sum()) + 4 * float((np.minimum(x[:3], 0) ** 2).sum())
        J = H.joints(n)
        c += 3 * float((np.maximum(5.0 - bones(H, K, n), 0) ** 2).sum())
        for q in near:
            d = 1000 * chain_dist(J, H.joints(q))
            c += 0.5 * (d - APART[(min(n, q), max(n, q))]) ** 2
        return c

    best = None
    s0 = H.swing[i]
    for m in (35, 50, 65):
        H.swing[i] = s0
        c = ease_in(H, K, i, m)
        y = cost([*c, s0])
        if best is None or y < best[1]:
            best = ([*c, s0], y)
    x, y = simplex(cost, best[0], (6, 6, 6, 4), 160)
    cost(x)
    return y


def fit_thumb(H, K, goal=(3, 0.55), prior=(5, 25, 30, 48, 0), wide=(18, 18, 20, 18, 14)):
    J = {n: H.joints(n) for n in (2, 3, 4)}
    a = J[goal[0]]
    aim = a[2] + (a[3] - a[2]) * goal[1]          # the thumb's end comes to this place on that finger
    prior, wide = np.array(prior, float), np.array(wide, float)

    def cost(x):
        H.thumb = np.array(x, float)
        G = wood(H, K, 1)
        T = H.joints(1)
        c = touch(G, (0.1, 0.5, 1.2))
        p = (x - prior) / wide
        c += 1.2 * float(p @ p) + 4 * float((np.maximum(x[:3] - np.array([35, 55, 70]), 0) ** 2).sum()) + 4 * float((np.minimum(x[1:3], 0) ** 2).sum())
        c += 3 * float((np.maximum(5.0 - bones(H, K, 1), 0) ** 2).sum())
        for n in J:
            d = 1000 * chain_dist(T, J[n])
            c += 5 * max(18.5 - d, 0) ** 2
        c += 0.02 * (1000 * np.linalg.norm(T[3] - aim)) ** 2
        return c

    best = None
    for s in ((10, 20, 25, 45, 0), (0, 35, 35, 60, 10), (15, 10, 30, 30, -10)):
        q = simplex(cost, s, (10, 12, 12, 12, 10), 320)
        if best is None or q[1] < best[1]:
            best = q
    cost(best[0])
    return best[1]


def fit(slant=62, at=(77, 38.5), tip=0.0, radius=0.692, cup=8.0, rounds=2, say=True):
    K, H = Hold(slant, at, tip, radius), Hand()
    H.curl, H.swing, H.cup = PRIOR.copy(), SWING.copy(), cup
    y = {}
    for q in range(rounds):
        y[3] = fit_finger(H, K, 1, [] if q == 0 else [2, 4])
        y[2] = fit_finger(H, K, 0, [3])
        y[4] = fit_finger(H, K, 2, [3])
        y[5] = fit_finger(H, K, 3, [4])
    y[1] = fit_thumb(H, K)
    if say:
        report(H, K)
        print("cost", {k: round(v, 1) for k, v in y.items()}, "all", round(sum(y.values()), 1))
    return H, K, y


if __name__ == "__main__":
    a = [float(v) for v in sys.argv[2:]]
    ims = []
    tries = [dict(slant=62, at=(77, 38.5)), dict(slant=62, at=(82, 39)), dict(slant=66, at=(80, 38.5))] if not a else [dict(slant=a[0], at=(a[1], a[2]), radius=a[3])]
    for kw in tries:
        H, K, y = fit(**kw)
        ims += views(H, K, "a")
    print(vw.sheet(ims, 6, vw.OUT + sys.argv[1]))
