"""A work boot, built round the foot of the rest body (right foot; the left is its mirror). Writes work/boots.npz."""
import numpy as np
from common import *
from nets import blur, nets, relax
g = P.rig()
SOLE = 0.028


def closed(pts, n):
    """A smooth closed line through points, n points evenly along it."""
    p = np.asarray(pts, float)
    m = len(p)
    out = []
    for i in range(m):
        a, b, c, d = p[(i - 1) % m], p[i], p[(i + 1) % m], p[(i + 2) % m]
        # centripetal, so tight ends do not loop
        t0 = 0.0
        t1 = t0 + np.linalg.norm(b - a) ** 0.5
        t2 = t1 + np.linalg.norm(c - b) ** 0.5
        t3 = t2 + np.linalg.norm(d - c) ** 0.5
        t = np.linspace(t1, t2, 24, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
        A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
        A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
        B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    q = np.concatenate(out)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1))])
    u = np.linspace(0, s[-1], n, endpoint=False)
    q = np.vstack([q, q[:1]])
    return np.stack([np.interp(u, s, q[:, k]) for k in range(q.shape[1])], 1)


# the outline of the last (the upper where it meets the welt), from the heel round the outside to the toe and back
LINE = [(0.190, -0.0500), (0.2130, -0.0420), (0.2255, -0.0200), (0.2285, 0.0100), (0.2300, 0.0450), (0.2360, 0.0850), (0.2430, 0.1220), (0.2435, 0.1520), (0.2370, 0.1850), (0.2220, 0.2110), (0.1970, 0.2280),
        (0.1720, 0.2230), (0.1535, 0.2010), (0.1470, 0.1680), (0.1465, 0.1330), (0.1520, 0.0900), (0.1590, 0.0500), (0.1590, 0.0100), (0.1590, -0.0200), (0.1690, -0.0420)]
N = 128
L0 = closed(LINE, N)


def signed(poly, X, Y):
    """Distance to a closed line in the plane, negative inside."""
    p, q = poly, np.roll(poly, -1, 0)
    d = np.full(X.shape, 1e9)
    ins = np.zeros(X.shape, bool)
    for a, b in zip(p, q):
        e = b - a
        t = np.clip(((X - a[0]) * e[0] + (Y - a[1]) * e[1]) / (e @ e), 0, 1)
        d = np.minimum(d, (X - a[0] - t * e[0]) ** 2 + (Y - a[1] - t * e[1]) ** 2)
        c = (a[1] > Y) != (b[1] > Y)
        with np.errstate(divide="ignore", invalid="ignore"):
            ins ^= c & (X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1]) + a[0])
    return np.where(ins, -1, 1) * np.sqrt(d)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def upper(h=0.0026, grow=0.0, flat=True):
    """grow, flat: the plain shape that the trousers feel is a little larger and goes down to the floor."""

    lo = np.array([0.125, -0.075, -0.014 if flat else -0.044])
    n = np.ceil((np.array([0.265, 0.255, 0.196]) - lo) / h).astype(int)
    x, y, z = (lo[i] + h * np.arange(n[i]) for i in range(3))
    X, Y = np.meshgrid(x, y, indexing="ij")
    D = signed(L0, X, Y)
    X, Y, Z = np.meshgrid(x, y, z, indexing="ij")
    # the foot: the outline drawn in as it rises to the ridge line along the top (H), with a full, round toe
    ys = [-0.06, 0.00, 0.050, 0.075, 0.100, 0.130, 0.160, 0.185, 0.205, 0.220, 0.232]
    hs = [0.150, 0.150, 0.126, 0.104, 0.086, 0.0705, 0.0610, 0.0575, 0.0540, 0.0440, 0.0200]
    H = np.interp(y, ys, hs)
    H = blur(H, 6)
    half = np.interp(y, [-0.06, 0.0, 0.05, 0.10, 0.14, 0.18, 0.21, 0.23], [0.036, 0.036, 0.037, 0.044, 0.050, 0.044, 0.034, 0.018])
    Hh, W = H[None, :, None], half[None, :, None]
    q = np.clip(Z / Hh, 0, 1.4)
    foot = D[:, :, None] + W * (1 - np.sqrt(np.clip(1 - q ** 2.5, 0, 1))) + np.maximum(Z - Hh, 0) * 1.0
    # the shaft: an oval round the ankle, leaning as the shin does, a fuller back at the heel
    zs = [-0.02, 0.02, 0.05, 0.075, 0.100, 0.130, 0.165, 0.200]
    cx, cy = np.interp(Z, zs, [0.1925, 0.1925, 0.1920, 0.1905, 0.1885, 0.1855, 0.1820, 0.1790]), np.interp(Z, zs, [0.006, 0.006, 0.008, 0.013, 0.017, 0.018, 0.019, 0.021])
    a, b = np.interp(Z, zs, [0.0335, 0.0345, 0.0345, 0.0350, 0.0365, 0.0400, 0.0445, 0.047]), np.interp(Z, zs, [0.0550, 0.0550, 0.0530, 0.0500, 0.0490, 0.0510, 0.0530, 0.0550])
    r = np.sqrt(((X - cx) / a) ** 2 + ((Y - cy) / b) ** 2)
    shaft = (r - 1) * np.minimum(a, b) * 1.05
    f = smin(foot, shaft, 0.022)
    f = np.maximum(f, Z - 0.158)             # the top
    f = blur(f, 2)
    f = f - grow
    f = np.maximum(f, -(Z + (0.006 if flat else 0.030)))              # flat where it sits in the sole
    V, F = nets(f, lo, h)
    return relax(V, F, 2, 0.5), F


def ring(off, z):
    """The outline moved out by `off`, at the heights z."""
    d = np.roll(L0, -1, 0) - np.roll(L0, 1, 0)
    nrm = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
    nrm = blur(np.vstack([nrm] * 3), 3, 0)[N:2 * N]
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    # (counter-clockwise from the heel over the outside: the outside is where the normal points away from the middle)
    c = L0.mean(0)
    if ((L0 - c) * nrm).sum() < 0:
        nrm = -nrm
    p = L0 + nrm * np.asarray(off, float).reshape(-1, 1) if np.ndim(off) else L0 + nrm * off
    return np.c_[p, np.broadcast_to(z, (N,))]


def sole():
    y = L0[:, 1]
    s = lambda a, b: np.clip((y - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((y - a) / (b - a), 0, 1))
    spring = 0.0095 * np.clip((y - 0.150) / 0.08, 0, 1) ** 1.8          # the toe lifts a little
    top = spring * 0.75
    heel = 1 - s(0.026, 0.034)
    arch = 0.0105 * s(0.028, 0.044) * (1 - s(0.075, 0.105))
    low = -SOLE + spring + arch
    rows = [ring(-0.012, 0.0010 + top), ring(-0.001, 0.0016 + top), ring(0.0036, 0.0012 + top), ring(0.0050, -0.0006 + top), ring(0.0050, -0.0030 + top), ring(0.0034, -0.0046 + top),
            ring(0.0032, -0.0056 + top), ring(0.0052, -0.0070 + top), ring(0.0056, -0.0100 + top), ring(0.0050, low * 0.5 + (-0.010 + top) * 0.5), ring(0.0044, low + 0.0022), ring(0.0026, low), ring(-0.016, low)]
    V = np.concatenate(rows + [np.array([[0.19, 0.09, low.mean()]])])
    F = [(i * N + j, (i + 1) * N + j, (i + 1) * N + (j + 1) % N, i * N + (j + 1) % N) for i in range(len(rows) - 1) for j in range(N)]
    m = (len(rows) - 1) * N
    # the underside: strips across from side to side
    up = [m + j for j in range(N)]
    a, b = 0, N - 1
    order = np.argsort(y)
    half = N // 2
    j0 = int(np.argmin(y))
    r = [(j0 + k) % N for k in range(half + 1)]
    l = [(j0 - k) % N for k in range(half + 1)]
    for k in range(half):
        q = (m + r[k], m + l[k], m + l[k + 1], m + r[k + 1])
        F.append(q)
    # the heel's front face: pull the underside between heel and arch steep
    return V[:-1], np.array(F)


def weights(V):
    W = np.zeros((len(V), g.n))
    toe = P.np.clip((V[:, 1] - 0.112) / (0.160 - 0.112), 0, 1)
    toe = toe * toe * (3 - 2 * toe)
    sh = np.clip((V[:, 2] - 0.066) / (0.128 - 0.066), 0, 1)
    sh = sh * sh * (3 - 2 * sh)
    W[:, g.i["toe_r"]] = toe * (1 - sh)
    W[:, g.i["shin2_r"]] = sh
    W[:, g.i["foot_r"]] = 1 - W.sum(1)
    return W


def outward(V, F):
    """Make every face look outwards (by the volume they close)."""
    t = vw.tris(F)
    vol = (np.cross(V[t[:, 0]], V[t[:, 1]]) * V[t[:, 2]]).sum()
    return F if vol > 0 else F[:, ::-1]


def mirror(V, F, W):
    M = V * np.array([-1, 1, 1])
    p = [g.i[b[:-1] + ("l" if b[-1] == "r" else "r")] if b[-2:] in ("_l", "_r") else k for k, b in enumerate(g.names)]
    return M, F[:, ::-1], W[:, p]


def build():
    U, UF = upper()
    UF = outward(U, UF)
    S, SF = sole()
    SF = outward(S, SF)
    return U, UF, weights(U), S, SF, weights(S)


if __name__ == "__main__":
    U, UF, UW, S, SF, SW = build()
    print("upper", len(U), len(UF), "sole", len(S), len(SF))
    np.savez_compressed(WORK + "boots.npz", U=U, UF=UF, UW=UW, S=S, SF=SF, SW=SW)
    c = np.array([0.19, 0.09, 0.05])
    ims = []
    for d in ((1.0, 0.05, 0.12), (-0.9, 0.55, 0.45), (0.25, -1.0, 0.25), (0.1, 0.25, 1.0), (0.55, -0.8, 0.5), (0.6, 0.8, 0.35)):
        ims.append(vw.draw(vw.Cam(c + np.array(d) / np.linalg.norm(d) * 1.0, c, 21, (620, 460)), [(U, UF), (S, SF)], lamp=(0.9, -0.3, 1.6), lampat=tuple(c), floor=-0.028, key=0.62))
    print(vw.sheet(ims, 3, vw.OUT + "boot.png"))
