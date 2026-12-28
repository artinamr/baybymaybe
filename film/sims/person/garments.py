"""
The clothes as a tailor cuts them: flat panels on a woven grid, sewn along
their seams, set loosely round the rest body. Writes work/garb.npz: the sewn
grid, its threads, bends and tethers, what is held (waist, neck, cuffs) and
what the cloth may touch.
"""
import os
import numpy as np
from common import *
from boots import build as boot_parts, mirror
from measure import section
from nets import blur
g = P.rig()
H = 0.0075                        # between threads
s01 = lambda x, a=0.0, b=1.0: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

BELT = 1.030                      # the middle of the belt (rest body), 3.8 cm wide
WAIST_T, WAIST_S = BELT - 0.019, BELT + 0.017        # where the trousers start under it, and where the shirt goes into it
CUFF = 0.36                       # how far down the forearm the pushed-up sleeves end


class Panel:
    def __init__(self, name, uv, xyz, B, rho, mask, thick):
        self.name, self.uv, self.xyz, self.B, self.rho, self.mask, self.thick = name, uv, xyz, B, rho, mask, thick
        self.shape = uv.shape[:2]


panels, welds = {}, []


def add(name, uv, xyz, B, rho, mask, thick=0.0035):
    panels[name] = Panel(name, uv, xyz, B, rho, mask, thick)


def weld(a, sa, b, sb):
    welds.append(((a, sa), (b, sb)))


def ellipse(A, B, phi):
    return np.stack([A * np.cos(phi), B * np.sin(phi)], -1)


def even(points, n):
    """n+1 points evenly along a line of points."""
    d = np.linalg.norm(np.diff(points, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(d)])
    u = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(u, s, points[:, k]) for k in range(points.shape[1])], 1)


# ------------------------------------------------------------------ rings the cloth is held to
def ring_at(c, n, off, m=180, near=0.3, up=None, hull=True):
    """The skin's section through c square to n, made convex and smooth, `off` outside it: m points, counted by angle."""
    c, n = np.asarray(c, float), P.unit(n)
    a = P.unit(np.cross([0, 1, 0], n)) if up is None else P.unit(up - n * (up @ n))
    b = np.cross(n, a)
    p = section(c, n, near) - c
    q = np.stack([p @ a, p @ b], 1)
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    D = np.stack([np.cos(t), np.sin(t)], 1)
    if hull:
        sup = (q @ D.T).max(0)
        sup = blur(np.concatenate([sup] * 3), 8)[m:2 * m]
        ds = (np.roll(sup, -1) - np.roll(sup, 1)) / (4 * np.pi / m)
        P2 = D * sup[:, None] + np.stack([-np.sin(t), np.cos(t)], 1) * ds[:, None]
        P2 += D * off
    else:
        an = np.arctan2(q[:, 1], q[:, 0])
        r = np.array([np.hypot(*q.T)[np.abs((an - x + np.pi) % (2 * np.pi) - np.pi) < 0.12].max() for x in t])
        r = blur(np.concatenate([r] * 3), 10)[m:2 * m] + off
        P2 = D * r[:, None]
    return c + P2[:, :1] * a + P2[:, 1:] * b


def on_ring(R, k):
    """Points evenly along a closed ring, at fractions k of its length from its first point."""
    q = np.vstack([R, R[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    k = (np.asarray(k, float) % 1.0) * s[-1]
    return np.stack([np.interp(k, s, q[:, i]) for i in range(3)], -1)


def girth_of(R):
    return np.linalg.norm(np.roll(R, -1, 0) - R, axis=1).sum()


# ------------------------------------------------------------------ trousers
ZT = WAIST_T
LEN = 1.030
Rt, Ct = int(round(LEN / H)), 36
E_ = lambda k, d: float(os.environ.get(k, d))
CROTCH = E_("CROTCH", 0.262)     # how deep the seat is, down the side
rc = 31                          # the thread it is sewn at (the rows above it lie a little further apart than those below)
wt = ring_at((0, 0.032, WAIST_T), (0, 0, 1), 0.0060)
Gt = girth_of(wt)
print("trouser waist", round(Gt, 3))


def trousers():
    s = np.concatenate([np.linspace(0, CROTCH, rc + 1), np.linspace(CROTCH, LEN, Rt - rc + 1)[1:]])
    # widths from side seam to centre (or inside) seam: front and back
    qs = [0.0, 0.03, 0.09, 0.165, CROTCH, 0.36, 0.55, 0.80, LEN]
    more = E_("SEAT", 0)
    front = np.interp(s, qs, [Gt / 4 - 0.004, 0.222, 0.254, 0.272, 0.274 + more * 0.4, 0.264 + more * 0.3, 0.240, 0.226, 0.220])
    back = np.interp(s, qs, [Gt / 4 + 0.004, 0.224, 0.264, 0.290 + more, 0.296 + more * 1.2, 0.290 + more * 0.8, 0.266, 0.250, 0.244])
    front, back = (blur(np.concatenate([[2 * w[0] - w[i] for i in range(12, 0, -1)], w, [2 * w[-1] - w[-1 - i] for i in range(1, 13)]]), 14)[12:-12] for w in (front, back))
    front[0], back[0] = Gt / 4 - 0.004, Gt / 4 + 0.004
    t = np.clip((s - 0.085) / (CROTCH - 0.085), 0, 1)
    ef, eb = E_("EXTF", 0.042), E_("EXTB", 0.096)
    extf = np.where(s <= CROTCH, ef * t ** 2.6, ef * np.exp(-(s - CROTCH) / 0.10))
    extb = np.where(s <= CROTCH, eb * t ** 2.4, eb * np.exp(-(s - CROTCH) / 0.12))
    front, back = front + extf, back + extb
    # legs: the axis of each, a little outside the bones
    z = ZT - np.interp(s, [0, 0.45, LEN], [0, 0.45, ZT - 0.112])
    hip, knee, ank = g.H("leg1_r"), g.H("shin1_r"), g.H("foot_r")
    ax = np.stack([np.interp(z, [0.0, ank[2], knee[2], 0.80, 0.95], [ank[0] + 0.004, ank[0] + 0.002, knee[0] - 0.004, 0.121, 0.116]), np.interp(z, [0.0, ank[2], 0.29, knee[2], 0.80], [0.030, 0.022, 0.012, 0.022, 0.020]), z], 1)
    c = np.linspace(0, 1, Ct + 1)
    for side in (1, -1):
        for nm, w, k in (("F", front, 1), ("B", back, -1)):
            uv = np.empty((Rt + 1, Ct + 1, 2))
            uv[..., 0] = c[None, :] * w[:, None]
            # the seat: the back is cut higher in the middle, the front a touch lower
            raise_ = E_("RAISE", 0.040) if k < 0 else -0.004
            uv[..., 1] = -s[:, None] + raise_ * c[None, :] ** 1.6 * np.clip(1 - s[:, None] / CROTCH, 0, 1)
            X = np.empty((Rt + 1, Ct + 1, 3))
            girth = front + back
            for r in range(Rt + 1):
                # round the leg
                rad = girth[r] / (2 * np.pi)
                ph = np.pi * c
                L = np.stack([ax[r, 0] + rad * np.cos(ph), ax[r, 1] + k * rad * np.sin(ph), np.full(Ct + 1, ax[r, 2])], 1)
                if r <= rc:
                    # round the hips: side seam, over the widest part of the thigh or seat, to the middle seam
                    u = min(s[r] / CROTCH, 1.0)
                    mid = np.array([(0.152, 1.011), (0.156, 0.95), (0.155, 0.89), (0.130, 0.830), (0.075, 0.796), (0.012, 0.786)] if k > 0 else [(-0.070, 1.011), (-0.104, 0.95), (-0.116, 0.89), (-0.104, 0.830), (-0.055, 0.796), (0.012, 0.786)])
                    mid[:, 1] -= (CROTCH - 0.232) * np.clip((0.90 - mid[:, 1]) / 0.11, 0, 1)
                    M = even(mid, 200)[int(round(200 * (0.5 * u + 0.5 * u * u) if k > 0 else 200 * u))]
                    A, yc = np.interp(s[r], [0, 0.10, 0.20, 0.23], [0.160, 0.192, 0.212, ax[rc, 0] + rad]), np.interp(s[r], [0, 0.12, 0.23], [0.040, 0.018, ax[rc, 1]])
                    far = np.interp(s[r], [0, 0.06, 0.12, 0.23], [0.152, 0.158, 0.158, ax[rc, 1] + rad] if k > 0 else [-0.070, -0.104, -0.120, ax[rc, 1] - rad])
                    xb = np.interp(s[r], [0, 0.10, 0.23], [0.02, 0.085, ax[rc, 0]])
                    q = np.linspace(0, np.pi / 2, 120)
                    one = np.stack([xb + (A - xb) * np.cos(q), yc + (far - yc) * np.sin(q)], 1)
                    two = np.stack([xb * np.cos(q)[::-1] if False else xb * (1 - np.sin(q)), M[0] + (far - M[0]) * np.cos(q)], 1)
                    e = even(np.concatenate([one, two[1:]]), Ct)
                    E = np.c_[e, ax[r, 2] + (M[1] - ax[r, 2]) * s01(c) ]
                    if r == 0:
                        E = on_ring(wt, k * c * 0.25)
                    L = E
                    L[-1, 0] = 0.0
                X[r] = L
            X = X * np.array([side, 1, 1])
            add(f"{nm}{'R' if side > 0 else 'L'}", uv, X, 9.0e-5, 0.30, 1 | 8, 0.0042)
    al = slice(None)
    weld("FR", (al, 0), "BR", (al, 0))
    weld("FL", (al, 0), "BL", (al, 0))
    weld("FR", (slice(0, rc + 1), -1), "FL", (slice(0, rc + 1), -1))
    weld("BR", (slice(0, rc + 1), -1), "BL", (slice(0, rc + 1), -1))
    weld("FR", (slice(rc, None), -1), "BR", (slice(rc, None), -1))
    weld("FL", (slice(rc, None), -1), "BL", (slice(rc, None), -1))


# ------------------------------------------------------------------ the shirt
Cs = 80
BODYL = 0.505                    # neck point to waist
ARMH = 0.250                    # how deep the armhole is
Rs = int(round(BODYL / H))
Ru = Rs - int(round(ARMH / H))
NECKW = 0.088
ws = ring_at((0, 0.036, WAIST_S), (0, 0, 1), 0.0030)
Gs = girth_of(ws)
print("shirt waist", round(Gs, 3), "rows", Rs, "underarm row", Ru)
NC, NN = np.array([0, 0.018, 1.4655]), P.unit((0, 0.50, 1))
neck = ring_at(NC, NN, 0.0060, near=0.14, up=np.array([1.0, 0, 0]), hull=False)
print("neck", round(girth_of(neck), 3))
YOKE = Rs - int(round(0.105 / H))         # the row of the yoke's seam on the back


def shirt():
    r = np.arange(Rs + 1)
    c = np.linspace(-1, 1, Cs + 1)
    # columns: closer together where the neck and shoulder seams are not
    hw = np.where(r <= Ru, 0.290, 0.240 + 0.050 * np.clip(1 - (r - Ru) / (Rs - Ru), 0, 1) ** 2.4)
    y0 = r / Rs
    nk = int(round((Cs / 2) * NECKW / 0.240))
    mid = Cs // 2
    for nm, k in (("SF", 1), ("SB", -1)):
        uv = np.empty((Rs + 1, Cs + 1, 2))
        w = hw.copy()
        if k < 0:
            w[:YOKE] = w[:YOKE] + 0.030          # fullness gathered into the yoke
        uv[..., 0] = c[None, :] * w[:, None]
        a = np.abs(c) * 0.240
        slope = 0.044 * np.clip((a - NECKW) / (0.240 - NECKW), 0, 1)
        dip = (0.080 if k > 0 else 0.020) * np.sqrt(np.clip(1 - (a / NECKW) ** 2, 0, 1)) ** 1.1
        top = BODYL + (0.012 if k < 0 else 0.0) - slope - dip
        uv[..., 1] = y0[:, None] * top[None, :]
        X = np.empty((Rs + 1, Cs + 1, 3))
        # where the top edge lies: along the shoulders and round the neck
        T = np.empty((Cs + 1, 3))
        for j in range(Cs + 1):
            x = c[j] * 0.240
            if a[j] >= NECKW:
                q = np.clip((a[j] - NECKW) / (0.240 - NECKW), 0, 1)
                T[j] = [np.sign(x) * (0.088 + 0.152 * q), 0.014 + 0.008 * q, 1.468 - 0.085 * q ** 0.9]
            else:
                # (round the neck, by the angle from its side)
                f = 0.25 * (1 - x / NECKW)             # 0 at the right, 0.5 at the left
                T[j] = on_ring(neck, f if k > 0 else -f)
        for i in range(Rs + 1):
            t = min(i / Ru, 1.0)
            z = WAIST_S + (1.262 - WAIST_S) * t
            A, B, yc = np.interp(t, [0, 0.2, 1], [0.150, 0.190, 0.205]), np.interp(t, [0, 0.2, 1], [0.105, 0.150, 0.158]), 0.040
            ph = np.linspace(np.pi, 0, 400)
            e = ellipse(A, B, ph)
            e = even(np.c_[e[:, 0], yc + k * e[:, 1]], Cs)
            row = np.c_[e, np.full(Cs + 1, z)]
            if i == 0:
                row = on_ring(ws, k * (0.5 - 0.5 * (np.arange(Cs + 1) / Cs)))
            if i > Ru:
                u = (i - Ru) / (Rs - Ru)
                m = s01(u) * 0.5 + u * 0.5
                y_ = row[:, 1] * (1 - u ** 2.2) + T[:, 1] * u ** 2.2
                row = np.c_[row[:, 0] * (1 - m) + T[:, 0] * m, y_, z * (1 - u) + T[:, 2] * u]
                # the armhole's edge passes in front of the arm, and behind it
                edge = np.clip(1 - np.minimum(np.arange(Cs + 1), Cs - np.arange(Cs + 1)) / 9.0, 0, 1) ** 1.5
                row[:, 1] = row[:, 1] * (1 - edge) + (0.022 + k * 0.088 * np.sin(np.pi * min(u * 0.92 + 0.04, 1)) ** 0.8) * edge
            X[i] = row
        add(nm, uv, X, 3.2e-5, 0.19, 1 | 2 | 4, 0.0032)
    s = slice(0, Ru + 1)
    weld("SF", (s, 0), "SB", (s, 0))
    weld("SF", (s, -1), "SB", (s, -1))
    out = np.r_[0:mid - nk + 1, mid + nk:Cs + 1]
    weld("SF", (-1, out), "SB", (-1, out))
    shirt.neck = np.arange(mid - nk, mid + nk + 1)
    # sleeves
    I = 2 * (Rs - Ru)
    LU, CAP = 0.385, 0.085
    J = int(round((LU + CAP * 0.6) / H))
    i = np.arange(I + 1) / I
    for side, col, bit in (("R", -1, 4), ("L", 0, 2)):
        sg = 1 if side == "R" else -1
        cap = CAP * (0.5 - 0.5 * np.cos(2 * np.pi * i)) ** 0.9
        uv = np.empty((J + 1, I + 1, 2))
        X = np.empty((J + 1, I + 1, 3))
        S0, E0, W0 = g.H(f"arm1_{side.lower()}"), g.H(f"fore1_{side.lower()}"), g.H(f"hand_{side.lower()}")
        l1, l2 = np.linalg.norm(E0 - S0), np.linalg.norm(W0 - E0)
        d1, d2 = (E0 - S0) / l1, (W0 - E0) / l2
        cuff_c = E0 + d2 * l2 * CUFF
        R = ring_at(cuff_c, d2, 0.0040, near=0.09, up=np.array([0, 0, 1.0]))
        shirt.cuffs = getattr(shirt, "cuffs", {})
        shirt.cuffs[side] = R
        up1 = P.unit(np.array([0, 0, 1.0]) - d1 * d1[2])
        for j in range(J + 1):
            q = j / J
            wd = np.interp(q, [0, 0.10, 0.45, 0.85, 1.0], [0.470, 0.462, 0.405, 0.345, 0.310])
            uv[j, :, 0] = (i - 0.5) * wd
            uv[j, :, 1] = cap * (1 - q) - LU * q
            L = 0.062 + (l1 + l2 * CUFF - 0.062) * q
            # along the arm, round the elbow
            b = s01(L, l1 - 0.05, l1 + 0.05)
            C = S0 + d1 * min(L, l1) + d2 * max(L - l1, 0)
            d = P.unit(d1 * (1 - b) + d2 * b)
            upv = P.unit(up1 - d * (up1 @ d))
            bk = np.cross(d, upv)
            if bk[1] > 0:
                bk = -bk
            rad = wd / (2 * np.pi) * 0.97
            an = 2 * np.pi * i
            ringp = C + rad * (-np.cos(an)[:, None] * upv + np.sin(an)[:, None] * bk)
            X[j] = ringp
        # the held end: evenly round the cuff, starting underneath
        c0 = R - cuff_c
        end = X[-1] - cuff_c
        a = P.unit(c0[0])
        bb = np.cross(d2, a)
        ang = np.unwrap(np.arctan2(end @ bb, end @ a))
        k0 = ang[0] / (2 * np.pi)
        sgn = np.sign(ang[-1] - ang[0])
        rr = R if np.cross(R[0] - cuff_c, R[1] - cuff_c) @ d2 > 0 else R[::-1]
        X[-1] = on_ring(rr, k0 + sgn * i)
        add("A" + side, uv, X, 3.2e-5, 0.19, 1 | bit, 0.0032)
        weld("A" + side, (slice(None), 0), "A" + side, (slice(None), -1))
        n = Rs - Ru
        weld("A" + side, (0, slice(0, n + 1)), "SB", (slice(Ru, Rs + 1), col))
        weld("A" + side, (0, np.arange(n, 2 * n + 1)), "SF", (np.arange(Rs, Ru - 1, -1), col))
    shirt.J, shirt.I = J, I


# ------------------------------------------------------------------ sew
def sew():
    base, n = {}, 0
    for p in panels.values():
        base[p.name] = n
        n += p.shape[0] * p.shape[1]
    ids = {k: base[k] + np.arange(p.shape[0] * p.shape[1]).reshape(p.shape) for k, p in panels.items()}
    par = np.arange(n)
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    seam = np.zeros(n, bool)
    for (a, sa), (b, sb) in welds:
        x, y = np.ravel(ids[a][sa]), np.ravel(ids[b][sb])
        assert len(x) == len(y), (a, b, len(x), len(y))
        seam[x] = seam[y] = True
        for i, j in zip(x, y):
            i, j = find(i), find(j)
            if i != j:
                par[max(i, j)] = min(i, j)
    root = np.array([find(i) for i in range(n)])
    u, inv = np.unique(root, return_inverse=True)
    N = len(u)
    X = np.zeros((N, 3))
    cnt = np.bincount(inv, minlength=N)
    allx = np.concatenate([p.xyz.reshape(-1, 3) for p in panels.values()])
    for k in range(3):
        X[:, k] = np.bincount(inv, allx[:, k], N) / cnt
    G = {k: inv[v] for k, v in ids.items()}
    out = dict(X=X, seam=np.bincount(inv, seam, N) > 0)
    mass, mask, thick = np.zeros(N), np.zeros(N, int), np.zeros(N)
    E, L, S, C = [], [], [], []
    BE, BK, BW = [], [], []
    TT, TL = [], []
    F, FP = [], []
    for pi, (k, p) in enumerate(panels.items()):
        I, uv = G[k], p.uv
        d = lambda a, b: np.linalg.norm(a - b, axis=-1)
        du, dv = d(uv[:, 1:], uv[:, :-1]), d(uv[1:], uv[:-1])
        # areas
        g1, g2 = uv[1:, 1:] - uv[:-1, :-1], uv[1:, :-1] - uv[:-1, 1:]
        cell = np.abs(g1[..., 0] * g2[..., 1] - g1[..., 1] * g2[..., 0]) / 2
        ar = np.zeros(p.shape)
        for a in (slice(0, -1), slice(1, None)):
            for b in (slice(0, -1), slice(1, None)):
                ar[a, b] += cell / 4
        np.add.at(mass, I.ravel(), (ar * p.rho).ravel())
        np.bitwise_or.at(mask, I.ravel(), p.mask)
        np.maximum.at(thick, I.ravel(), p.thick)
        st, sh = 1 / 1200.0, 1 / 34.0
        for a, b, l, s_, c_ in ((I[:, 1:], I[:, :-1], du, st, 1 / 260.0), (I[1:], I[:-1], dv, st, 1 / 260.0), (I[1:, 1:], I[:-1, :-1], d(uv[1:, 1:], uv[:-1, :-1]), sh, sh * 1.3), (I[1:, :-1], I[:-1, 1:], d(uv[1:, :-1], uv[:-1, 1:]), sh, sh * 1.3)):
            E.append(np.stack([a.ravel(), b.ravel()], 1))
            L.append(l.ravel())
            S.append(np.full(l.size, s_))
            C.append(np.full(l.size, c_))
        for a, b, c, la, lb, w in ((I[:, :-2], I[:, 1:-1], I[:, 2:], du[:, :-1], du[:, 1:], None), (I[:-2], I[1:-1], I[2:], dv[:-1], dv[1:], None)):
            wdt = H
            kk = p.B * 4 / (la * lb) ** 2 * wdt * (la + lb) / 2
            if k[0] in "FB":
                # (the hem is three layers thick)
                firm = np.ones(p.shape[0])
                firm[-5:] = 5.0
                kk = kk * (firm[:, None] if kk.shape[0] == p.shape[0] else firm[1:-1, None])
            BE.append(np.stack([a.ravel(), b.ravel(), c.ravel()], 1))
            BK.append((1 / kk).ravel())
            BW.append(np.stack([(lb / (la + lb)).ravel(), (la / (la + lb)).ravel()], 1))
        # tethers, on every other thread: over 10 and 30 of them
        for m in (10, 30):
            for l, a in ((du, 1), (dv, 0)):
                if p.shape[a] <= m:
                    continue
                q = np.concatenate([np.zeros_like(np.take(l, [0], a)), np.cumsum(l, a)], a)
                e = p.shape[a]
                fro = np.unique(np.r_[0:e - m:3, e - 1 - m])
                ln = np.arange(0, p.shape[1 - a], 2)
                if a == 1:
                    TT.append(np.stack([I[np.ix_(ln, fro + m)].ravel(), I[np.ix_(ln, fro)].ravel()], 1))
                    TL.append((q[np.ix_(ln, fro + m)] - q[np.ix_(ln, fro)]).ravel() * 1.006)
                else:
                    TT.append(np.stack([I[np.ix_(fro + m, ln)].ravel(), I[np.ix_(fro, ln)].ravel()], 1))
                    TL.append((q[np.ix_(fro + m, ln)] - q[np.ix_(fro, ln)]).ravel() * 1.006)
        # faces, looking out
        q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
        c0 = X[q].mean(1)
        nn = np.cross(X[q[:, 2]] - X[q[:, 0]], X[q[:, 3]] - X[q[:, 1]])
        if k[0] == "A":
            s = k[1].lower()
            ax = g.H(f"arm1_{s}") + (g.H(f"fore1_{s}") - g.H(f"arm1_{s}")) * 0.6
            out_ = c0 - ax
        elif k[0] == "S":
            out_ = (c0 - [0, 0.04, 1.2]) * [1, 1, 0]
        else:
            out_ = (c0 - [0.12 if k[1] == "R" else -0.12, 0.02, 0.6]) * [1, 1, 0]
        if (nn * out_).sum() < 0:
            q = q[:, ::-1]
        F.append(q)
        FP.append(np.full(len(q), pi))
    # bends across the seams: from one panel's second line of threads over the seam to the other's (stiffer: the cloth is folded there)
    for (a, sa), (b, sb) in welds:
        def second(nm, s):
            I = G[nm]
            r, c = s
            if isinstance(c, (int, np.integer)):
                return I[r, 1 if c == 0 else -2]
            return I[1 if r == 0 else -2, c]
        x, y = np.ravel(second(a, sa)), np.ravel(second(b, sb))
        m = np.ravel(G[a][sa])
        ok = (x != m) & (y != m) & (x != y)
        x, y, m = x[ok], y[ok], m[ok]
        B = max(panels[a].B, panels[b].B) * 2.2
        kk = B * 4 / H ** 4 * H * H
        BE.append(np.stack([x, m, y], 1))
        BK.append(np.full(len(x), 1 / kk))
        BW.append(np.full((len(x), 2), 0.5))
    E, L, S, C = np.concatenate(E), np.concatenate(L), np.concatenate(S), np.concatenate(C)
    ok = E[:, 0] != E[:, 1]
    E, L, S, C = E[ok], L[ok], S[ok], C[ok]
    key = np.minimum(E[:, 0], E[:, 1]).astype(np.int64) * N + np.maximum(E[:, 0], E[:, 1])
    kk, first, iv, ct = np.unique(key, return_index=True, return_inverse=True, return_counts=True)
    L = np.bincount(iv, L) / ct
    E, S, C = E[first], S[first], C[first]
    o = np.argsort(first)
    E, L, S, C = E[o], L[o], S[o], C[o]
    TT, TL = np.concatenate(TT), np.concatenate(TL)
    ok = TT[:, 0] != TT[:, 1]
    # (hems are turned up twice: heavier)
    for nm in ("FR", "BR", "FL", "BL"):
        mass[np.unique(G[nm][-4:])] *= 1.7
    BE, BK, BW = np.concatenate(BE), np.concatenate(BK), np.concatenate(BW)
    out.update(mass=mass, mask=mask, thick=thick, E=E, L=L, S=S, C=C, BE=BE, BK=BK, BW=BW, TT=TT[ok], TL=TL[ok], F=np.concatenate(F), FP=np.concatenate(FP), names=np.array(list(panels)), layer=np.bincount(np.concatenate([v.ravel() for v in G.values()]), minlength=N))
    for k, v in G.items():
        out["I_" + k] = v
        out["uv_" + k] = panels[k].uv
    return out


if __name__ == "__main__":
    trousers()
    shirt()
    D = sew()
    N = len(D["X"])
    print("points", N, "threads", len(D["E"]), "bends", len(D["BE"]), "tethers", len(D["TT"]), "faces", len(D["F"]), "weight (kg)", round(D["mass"].sum(), 3))
    # what is held
    pin, at, kind = [], [], []
    def hold(ids, pts, k):
        pin.append(np.ravel(ids)); at.append(np.reshape(pts, (-1, 3))); kind.append(np.full(np.size(ids), k))
    for nm in ("FR", "FL", "BR", "BL"):
        hold(D["I_" + nm][0], D["X"][D["I_" + nm][0]], 0)
    for nm in ("SF", "SB"):
        hold(D["I_" + nm][0], D["X"][D["I_" + nm][0]], 1)
        hold(D["I_" + nm][-1][shirt.neck], D["X"][D["I_" + nm][-1][shirt.neck]], 2)
    for sd, k in (("R", 3), ("L", 4)):
        hold(D["I_A" + sd][-1], D["X"][D["I_A" + sd][-1]], k)
    pin, at, kind = np.concatenate(pin), np.concatenate(at), np.concatenate(kind)
    u, i = np.unique(pin, return_index=True)
    D.update(pin=u, pinat=at[i], pinkind=kind[i], belt_t=wt, belt_s=ws, neck=neck, cuffR=shirt.cuffs["R"], cuffL=shirt.cuffs["L"], necklen=len(shirt.neck))
    np.savez(WORK + "garb.npz", **D)
    U, UF, UW, S, SF, SW = boot_parts()
    C = np.array([0, 0.02, 0.76])
    ims = []
    for d in ((0.3, -1, 0.1), (1, 0.05, 0.1), (0.4, 1, 0.1)):
        ims.append(vw.draw(vw.Cam(C + P.unit(d) * 5.0, C, 21, (760, 900)), [(BV, BF, (0.5, 0.35, 0.3)), (D["X"], D["F"]), (U, UF), (S, SF)], lamp=tuple(C + np.array([1.5, -2, 3.0])), lampat=tuple(C), floor=-0.028, key=2.2))
    print(vw.sheet(ims, 3, vw.OUT + "garb0.png"))
