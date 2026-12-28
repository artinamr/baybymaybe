"""Solve the closed grip: where a 38 mm bar lies in the palm, and how far each finger bends to lie on it."""
import sys
import numpy as np
from common import *
g = P.rig()
s = "r"
h = g.hand[s]
F, N, T, K, W = h["F"], h["N"], h["T"], h["K"], h["W"]
own = np.array(g.names)[BI[:, 0]]
M = np.stack([F, N, T], 1)
r = 0.019
sub = np.where(np.char.endswith(own, "_r") & (np.char.startswith(own, "f") | np.char.startswith(own, "meta") | np.char.startswith(own, "hand")) & ~np.char.startswith(own, "fo"))[0]


def dist(v, Cw, Bw):
    q = v - Cw
    return np.linalg.norm(q - (q @ Bw)[:, None] * Bw, axis=1)


def posed(curl, thumb=(0, 0, 0, 0), spread=0.0):
    fig = P.Fig()
    fig.fingers(s, curl, thumb, spread)
    return fig.done()


SEG = {}
for f in range(4):
    for m in range(3):
        seg = sub[own[sub] == f"f{f + 2}{m + 1}_r"]
        j0, j1 = g.H(f"f{f + 2}{m + 1}_r"), (g.H(f"f{f + 2}{m + 2}_r") if m < 2 else g.tail[g.i[f"f{f + 2}3_r"]])
        u = ((BV[seg] - j0) @ (j1 - j0)) / ((j1 - j0) @ (j1 - j0))
        SEG[f, m] = seg[(u > (0.55 if m < 2 else 0.45)) & (u < 1.05)]


def close(c, beta, spread, press=0.0012):
    b = np.array([np.sin(beta), 0.0, np.cos(beta)])
    Cw, Bw = W + M @ c, M @ b
    C = np.zeros((4, 3))
    for f in range(4):
        for m in range(3):
            seg = SEG[f, m]
            best = 0
            for a in np.arange(0, 100, 1.5):
                C[f, m] = a
                v = skin(posed(C, spread=spread), BV[seg], BI[seg], BT[seg])
                if dist(v, Cw, Bw).min() < r - press:
                    break
                best = a
            C[f, m] = best
    return C, Cw, Bw




def close2(c, beta, spread, press=0.0014):
    """The two bends of each finger that lay all three of its bones on the bar."""
    b = np.array([np.sin(beta), 0.0, np.cos(beta)])
    Cw, Bw = W + M @ c, M @ b
    C = np.zeros((4, 3))
    out = []
    for f in range(4):
        best = None
        for a0 in range(0, 72, 4):
            for a1 in range(10, 100, 5):
                C[f] = a0, a1, a1 * 0.66
                p = posed(C, spread=spread)
                e = 0
                D = []
                for m in range(3):
                    seg = SEG[f, m]
                    d = dist(skin(p, BV[seg], BI[seg], BT[seg]), Cw, Bw).min() - (r - press)
                    D.append(d)
                    e += (d * 1000) ** 2 * (1.0 if d > 0 else 6.0) * (1.0, 1.0, 0.7)[m]
                e += 0.004 * (a0 - 34) ** 2 + 0.003 * (a1 - 58) ** 2
                if best is None or e < best[0]:
                    best = (e, a0, a1, D)
        C[f] = best[1], best[2], best[2] * 0.66
        out.append(np.round(np.array(best[3]) * 1000, 1).tolist())
    print("off the bar (mm)", out)
    return C, Cw, Bw


c, beta, spread = np.array([0.090, 0.0385, 0.0]), np.radians(11), -5
C, Cw, Bw = close2(c, beta, spread)
print("curl", C.round(1).tolist())
G = P.cross(Bw, M @ np.array([0, 1.0, 0]))
G = G if G @ F > 0 else -G                       # across the bar, away from the wrist
Np = P.unit(N - Bw * (N @ Bw))
# the thumb: over the bar and down onto the first two fingers
TH = {m: sub[own[sub] == f"f1{m}_r"] for m in (1, 2, 3)}
tipj = g.tail[g.i["f13_r"]]
near = np.concatenate([TH[2], TH[3]])
fing = np.concatenate([SEG[f, m] for f in (0, 1) for m in (1, 2)])


def judge(th, detail=False):
    p = posed(C, th, spread)
    R, t = P.globals_of(p)
    j = g.i["f13_r"]
    tip = R[j] @ tipj + t[j]
    q = tip - Cw
    along, up, out = q @ Bw, q @ Np, q @ G
    v = skin(p, BV[near], BI[near], BT[near])
    d = dist(v, Cw, Bw)
    fv = skin(p, BV[fing], BI[fing], BT[fing])
    dd = np.sqrt(((v[:, None] - fv[None]) ** 2).sum(2)).min()
    e = 60 * abs(along - 0.030) + 50 * abs(up - 0.031) + 40 * abs(out - 0.004) + 500 * max(0, r - 0.001 - d.min()) + 400 * max(0, 0.0035 - dd) + 60 * max(0, dd - 0.006)
    e += 0.004 * (max(0, th[1] - 45) + max(0, th[2] - 55) + max(0, -th[1]) + max(0, -th[2]) + max(0, abs(th[0]) - 25) + max(0, abs(th[3]) - 45))
    return (e, dict(along=along, up=up, out=out, bar=d.min(), fingers=dd)) if detail else e


rng = np.random.default_rng(1)
best, bt = 1e9, None
x = np.array([0.0, 20, 20, 25])
for k in range(900):
    st = 28 * (1 - k / 900) + 1.0
    y = (bt if bt is not None and k > 120 else x) + rng.normal(0, st, 4)
    e = judge(y)
    if e < best:
        best, bt = e, y
print("thumb", bt.round(1), judge(bt, True))
np.savez(WORK + "grip.npz", curl=C, thumb=bt, c=c, b=np.array([np.sin(beta), 0.0, np.cos(beta)]), spread=spread)


def pic(name, curl, thumb, spread=0, withbar=True):
    p = posed(curl, thumb, spread)
    v = skin(p)
    ims = []
    for d in (N, -N, -T, T * 0.8 - F * 0.2 + N * 0.5, F + 0.4 * N, -N * 0.6 - T * 0.5 + F * 0.4):
        e = Cw + P.unit(d) * 0.55
        cam = vw.Cam(e, Cw + F * 0.01, 26, (430, 430), up=tuple(-F if abs(P.unit(d) @ F) < 0.8 else T))
        parts = [(v, BF)]
        if withbar:
            bv, bf = bar(Cw, Bw)
            parts.append((bv, bf, (0.30, 0.18, 0.10)))
        lp = Cw + P.unit(d + 0.8 * T - 0.5 * F) * 1.6
        ims.append(vw.draw(cam, parts, lamp=lp, lampat=Cw, floor=None, key=0.5, amb=0.10, rimdir=tuple(P.unit(-T + 0.3 * d))))
    return vw.sheet(ims, 3, vw.OUT + name)


pic("grip.png", C, bt, spread)
pic("open.png", (14, 20, 12), (0, 4, 6, 6), 3)
