"""sunmodel.py: the sun through the louvres on the back wall and the floor in the year, worked out from the film's own numbers
(film/look.py: read, not run): how often does any place on them turn from light to dark and back in a second? For the sun's path
as it was in g1, and as it stands in the working copy; and for a few others."""
import math, sys
import numpy as np
WALL_Y, ROOF, BAY = 15.0, 19.0, 7.6
W = BAY / 5
X = np.arange(-35, 35) * W + W / 2
OPEN = np.array((1, 1, 1, 1, 1, 0, 0, 0, 0, 0), float)
A, B = 135.0, 139.6
def s5(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a))); return u ** 3 * (u * (u * 6 - 15) + 10)
def spline(U, v, u):
    # (monotone enough for this: a natural cubic through the keys)
    n = len(U); h = np.diff(U); al = np.zeros(n)
    M = np.zeros((n, n)); r = np.zeros(n); M[0, 0] = M[-1, -1] = 1
    for i in range(1, n - 1):
        M[i, i - 1], M[i, i], M[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        r[i] = 6 * ((v[i + 1] - v[i]) / h[i] - (v[i] - v[i - 1]) / h[i - 1])
    m = np.linalg.solve(M, r)
    i = min(n - 2, max(0, int(np.searchsorted(U, u) - 1))); H = h[i]; a, b = (U[i + 1] - u) / H, (u - U[i]) / H
    return a * v[i] + b * v[i + 1] + ((a ** 3 - a) * m[i] + (b ** 3 - b) * m[i + 1]) * H * H / 6
def dir_(az, el):
    a, b = math.radians(az), math.radians(el)
    return np.array((-math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
def old(t):
    u = (t - (A - 0.35)) / (B - A + 0.75)
    if not 0 < u < 1: return dir_(50, 38), 1.0, 1.0
    u -= 0.85 * math.sin(2 * math.pi * u) / (2 * math.pi)
    U = np.array((0.0, 0.10, 0.36, 0.62, 0.82, 1.0)); f = lambda *v: float(spline(U, np.array(v, float), u))
    return dir_(f(50, 41, -6, -34, 8, 50), f(38, 44, 57, 35, 27, 38)), 1.0, f(1, 1, 1.02, 1, 0.80, 1)
def new(t, far=1.30, soft=4.0):
    a, b = A - 0.35, B + 0.40
    if not a < t < b: return dir_(50, 38), 1.0, 1.0
    u = 0.5 - 0.5 * math.cos(2 * math.pi * (t - a) / (b - a)); q = s5(t, a, a + 1.0) * (1 - s5(t, b - 1.15, b))
    el = 38 - 8 * u; az = math.degrees(math.asin((0.980 - far * u) * math.tan(math.radians(el))))
    return dir_(az, el), 1.0 + soft * q, 1 - 0.05 * u
def louvres(d, follow=True):
    edge = math.degrees(math.atan2(d[2], -d[0]))
    ref = d if follow else dir_(50, 38)
    x = X - (28.5 + ref[0] / ref[2] * (ROOF - 8.6))
    gap = lambda a, b: np.clip((np.minimum(x - a, b - x) + 0.76) / 1.3, 0, 1)
    want = np.zeros(len(X))
    for a, b in ((-60.0, -41.0), (-34.0, -26.0), (-15.0, -12.6), (-8.6, 6.0), (12.0, 15.0), (22.0, 40.0)): want = np.maximum(want, gap(a, b))
    return 2.0 + (edge - 2.0) * want * want * (3 - 2 * want)
def reach(P, d, deg, soft):
    a = np.radians(deg); half = np.abs(0.525 * W * (np.cos(a) + np.sin(a) * d[0] / d[2])); pen = math.radians(soft)
    u = np.maximum(ROOF - P[..., 2], 0) / d[2]; x = P[..., 0] + d[0] * u; y = P[..., 1] + d[1] * u
    i = np.clip(np.round((x - X[0]) / W).astype(int), 0, len(X) - 1); out = np.ones_like(x); e = 0.03 + u * pen
    for j in (-1, 0, 1):
        k = np.clip(i + j, 0, len(X) - 1); f = np.abs(x - (X[0] + k * W)) - half[k]; v = np.clip(f / e + 0.5, 0, 1); out = out * v * v * (3 - 2 * v)
    return np.where((y > WALL_Y - 44) & (y < WALL_Y + 1e-6), out, 0)
C = 0.16; N = 8          # (a point every 16 cm; a patch of eight of them, 1.3 m: about a sixteenth of the wide picture)
gx = np.arange(8, 48, C)
wall = np.stack(np.meshgrid(gx, np.arange(0.1, 12.9, C), indexing="xy"), -1); wall = np.stack([wall[..., 0], np.full(wall.shape[:2], WALL_Y), wall[..., 1]], -1)
fl = np.stack(np.meshgrid(gx, np.arange(2, 14.8, C), indexing="xy"), -1); floor = np.stack([fl[..., 0], fl[..., 1], np.zeros(fl.shape[:2])], -1)
def patches(a): h, w = a.shape[0] // N * N, a.shape[1] // N * N; return a[:h, :w].reshape(h // N, N, w // N, N).mean(axis=(1, 3))
def turns(L):
    hi, lo = L[0].copy(), L[0].copy(); way = np.zeros(L[0].shape, int); T = np.zeros(L.shape, int)
    for i, l in enumerate(L):
        hi, lo = np.maximum(hi, l), np.minimum(lo, l); dn = (way >= 0) & (hi - l >= 0.1) & (l < 0.8); up = (way <= 0) & (l - lo >= 0.1) & (lo < 0.8) & ~dn
        way[dn], way[up] = -1, 1; lo[dn] = l[dn]; hi[dn] = l[dn]; hi[up] = l[up]; lo[up] = l[up]; T[i] = dn | up
    return T
def test(name, path, follow=True, fps=60, sun=0.65, shade=0.2, keep=None):
    ts = np.arange(134.4, 140.4, 1 / fps); Lw, Lf = [], []
    for t in ts:
        d, soft, e = path(t); deg = louvres(d, follow)
        cw = max(0.0, -d[1]) / 0.507; cf = d[2] / 0.616
        Lw.append(patches(shade + sun * e * min(1.25, cw) * reach(wall, d, deg, soft))); Lf.append(patches(shade + sun * e * min(1.25, cf) * reach(floor, d, deg, soft)))
    res = []
    for where, L in (("wall", np.array(Lw)), ("floor", np.array(Lf))):
        T = turns(L); c = np.pad(T.cumsum(0), ((1, 0), (0, 0), (0, 0)))
        for speed in (1.11, 2.6):
            k = round(fps * speed); S = np.array([c[i + 1] - c[max(0, i + 1 - k)] for i in range(len(T))])
            worst = S.max(); share = (S >= 7).reshape(len(T), -1).mean(1).max()
            res.append(f"{where} at {speed}: up to {worst / 2:.1f} flashes in a second, over three on {share * 100:.0f}% of it")
    print(name); [print("   ", r) for r in res]
if __name__ == "__main__":
    test("g1 as drawn", old)
    test("the working copy (one swing 0.98 to -0.32, a sun of 5 degrees)", new)
    test("the working copy, a sun of 1 degree", lambda t: new(t, soft=0.0))
    test("the working copy, louvres standing still", new, follow=False)
