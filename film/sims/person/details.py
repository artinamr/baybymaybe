"""What makes sewn cloth look sewn: collar, cuffs, belt loops, buckle, back pockets, and how far each point is from a seam or a hem."""
import numpy as np
from sim import *
import garments as GM

g = P.rig()
G = np.load(WORK + "garb.npz")
N = len(G["X"])


def loft(rings, close=True):
    """Rings (k, m, 3) joined up; the profile goes round and closes on itself."""
    k, m = rings.shape[:2]
    V = rings.reshape(-1, 3)
    F = []
    for i in range(k if close else k - 1):
        a, b = i * m, ((i + 1) % k) * m
        j = np.arange(m)
        F.append(np.stack([a + j, a + (j + 1) % m, b + (j + 1) % m, b + j], 1))
    F = np.concatenate(F)
    j = np.tile(np.arange(m), k if close else k - 1)
    i = np.repeat(np.arange(k if close else k - 1), m)
    U = np.stack([np.stack([j, j + 1, j + 1, j], 1) / m, np.stack([i, i, i + 1, i + 1], 1) / k], -1)
    loft.uv = U
    # facing out: the solid's volume must be positive
    t = vw.tris(F)
    if np.einsum("ij,ij->", V[t[:, 0]], np.cross(V[t[:, 1]], V[t[:, 2]])) < 0:
        F = F[:, ::-1]
        loft.uv = U[:, ::-1]
    return V, F


def frame_of(R):
    """Along the ring, out of it, and up its middle line."""
    c = R.mean(0)
    t = np.roll(R, -1, 0) - np.roll(R, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = P.unit(np.linalg.svd(R - c)[2][2])
    o = np.cross(t, n)
    o /= np.linalg.norm(o, axis=1, keepdims=True)
    if (o * (R - c)).sum() < 0:
        o = -o
    return t, o, n


def rib(m, waves, deep):
    return 1 + 0 * np.arange(m), deep * (0.5 + 0.5 * np.cos(np.arange(m) * 2 * np.pi * waves / m))


def collar():
    """A ribbed neckband: 24 mm high, leaning in with the neck."""
    m = 360
    R = GM.on_ring(G["neck"], np.arange(m) / m)
    t, o, n = frame_of(R)
    if n[2] < 0:
        n = -n
    # (height up the neck, out from the ring's line)
    # (how far in the neck is at each height over the ring: the band leans in with it)
    hv = np.load(WORK + "head.npz")["V"]
    c = R.mean(0)
    for _ in range(44):
        R = 0.25 * np.roll(R, 1, 0) + 0.5 * R + 0.25 * np.roll(R, -1, 0)
    rr = ((R - c) * o).sum(1)
    lean = np.zeros(m)
    top_h = 0.0212
    z_ = (hv - c) @ n
    sl = hv[np.abs(z_ - top_h) < 0.0045] - c
    sl = sl - np.outer(sl @ n, n)
    e1 = P.unit(R[0] - c)
    e2 = np.cross(n, e1)
    aj, as_ = np.arctan2((R - c) @ e2, (R - c) @ e1), np.arctan2(sl @ e2, sl @ e1)
    ln = np.linalg.norm(sl, axis=1)
    lr = np.linalg.norm(R - c - np.outer((R - c) @ n, n), axis=1)
    for j in range(m):
        k = np.abs((as_ - aj[j] + np.pi) % (2 * np.pi) - np.pi) < 0.09
        lean[j] = (ln[k].max() + 0.0045 - lr[j]) / top_h if k.any() else 0.0
    lean = np.clip(lean, -1.15, 0.15)
    lean = blur(np.concatenate([lean] * 3), 90)[m:2 * m]
    print("the neckband leans", np.round(lean[::30], 2))
    prof = [(-0.0050, 0.0008), (-0.0046, 0.0024), (0.0010, 0.0032), (0.0080, 0.0026), (0.0150, 0.0010), (0.0195, -0.0008), (0.0212, -0.0022), (0.0206, -0.0036), (0.0180, -0.0040), (0.0080, -0.0020), (0.0000, -0.0008), (-0.0045, -0.0004)]
    # (heights are along the lean, so that the band keeps its width)
    ls = np.sqrt(1 + lean ** 2)[:, None]
    up = (n + o * lean[:, None]) / ls
    ou = (o - n * lean[:, None]) / ls
    prof = [(h, w if h < 0.012 else w + 0.0010) for h, w in prof]
    r = np.stack([R + (up if h > 0 else n) * h + (ou if h > 0 else o) * w for h, w in prof])
    V, F = loft(r)
    W = near_weights(np.repeat(R[None], len(prof), 0).reshape(-1, 3)[:m], smooth_=0.030, region=(BV[:, 2] > 1.38) & (np.abs(BV[:, 0]) < 0.13))
    return V, F, np.tile(W, (len(prof), 1))


LONG = 0.080                     # metres: the knitted cuff at its full length


def cuff(sd, down=False):
    """A knitted cuff: pushed up the forearm (32 mm of it, a little loose at the end), or come down to its full length, as it is when the arm hangs."""
    s = sd.lower()
    E0, W0 = g.H(f"fore1_{s}"), g.H(f"hand_{s}")
    l2 = np.linalg.norm(W0 - E0)
    d2 = (W0 - E0) / l2
    m = 240
    r_ = BW[:, [g.i[f"fore1_{s}"], g.i[f"fore2_{s}"], g.i[f"arm2_{s}"]]].sum(1) > 0.9
    rings, Ws = [], []
    prof = [(-0.0040, 0.0042), (-0.0036, 0.0062), (0.0030, 0.0072), (0.0075, 0.0069), (0.0120, 0.0066), (0.0170, 0.0063), (0.0220, 0.0060), (0.0258, 0.0059), (0.0290, 0.0058), (0.0318, 0.0048), (0.0312, 0.0034), (0.0280, 0.0028), (0.0120, 0.0028), (0.0000, 0.0030)]
    if down:
        # (the ends keep their roundness; between them it lies in a few soft waves)
        far = lambda x: x if x < 0.004 else LONG - (0.0318 - x) if x > 0.0275 else np.interp(x, [0.004, 0.0275], [0.004, LONG - 0.0045])
        prof = [(far(x), w + (0.0003 * np.sin(far(x) * 2 * np.pi / 0.031) if 0.004 < x < 0.0275 and w > 0.004 else 0.0) - (0.0006 if x > 0.0275 else 0.0)) for x, w in prof]
    for along, off in prof:
        c = E0 + d2 * (l2 * GM.CUFF + along)
        R = GM.ring_at(c, d2, off, near=0.09, up=np.array([0, 0, 1.0]))
        R = GM.on_ring(R, np.arange(m) / m)
        rings.append(R)
        Ws.append(np.tile(near_weights(GM.on_ring(R, np.arange(24) / 24), smooth_=0.030, region=r_).mean(0), (m, 1)))
    V, F = loft(np.array(rings))
    return V, F, np.concatenate(Ws)


def loops(belt):
    """Six belt loops, a plain buckle, and the shirt's tail inside the belt."""
    rt = G["belt_t"]
    c = rt.mean(0)
    zt = rt[0, 2]
    V, F, n = [], [], 0
    an = np.arctan2(rt[:, 1] - c[1], rt[:, 0] - c[0])
    for a in np.radians([-90, -38, -142, 22, 158, 62, 118]):
        i = np.argmin(np.abs((an - a + np.pi) % (2 * np.pi) - np.pi))
        p, q = rt[i], rt[(i + 1) % len(rt)]
        t = P.unit((rt[(i + 3) % len(rt)] - rt[i - 3]) * [1, 1, 0])
        o = np.array([t[1], -t[0], 0.0])
        if o @ (p - c) < 0:
            o = -o
        w = 0.0055
        # the strap's line, from under the belt up over it (height from the belt's middle, out)
        line = [(-0.030, 0.0006), (-0.0265, 0.0026), (-0.0225, 0.0052), (-0.0170, 0.0068), (0.0, 0.0074), (0.0170, 0.0068), (0.0222, 0.0052), (0.0238, 0.0022), (0.0225, 0.0000)]
        th = 0.0016
        L = []
        for k, (h, b) in enumerate(line):
            h0, b0 = line[max(k - 1, 0)]
            h1, b1 = line[min(k + 1, len(line) - 1)]
            tn = np.array([h1 - h0, b1 - b0])
            nn = np.array([-tn[1], tn[0]]) / np.linalg.norm(tn)
            nn = nn if nn[1] > 0 or abs(h) > 0.02 else -nn
            m_ = np.array([p[0], p[1], zt + 0.0 + 0.019 - 0.019]) + o * b + np.array([0, 0, h])
            u = o * nn[1] + np.array([0, 0, 1.0]) * nn[0]
            L.append([m_ - t * w, m_ - t * w + u * th * 0.7, m_ - t * w * 0.6 + u * th, m_ + t * w * 0.6 + u * th, m_ + t * w + u * th * 0.7, m_ + t * w])
        L = np.array(L)
        k, m = L.shape[:2]
        f = []
        for x in range(k - 1):
            for y in range(m):
                f.append([x * m + y, x * m + (y + 1) % m, (x + 1) * m + (y + 1) % m, (x + 1) * m + y])
        v, f = L.reshape(-1, 3), np.array(f)
        if (np.cross(v[f[3 * m + 2][1]] - v[f[3 * m + 2][0]], v[f[3 * m + 2][3]] - v[f[3 * m + 2][0]]) @ o) < 0:
            f = f[:, ::-1]
        V.append(v); F.append(f + n); n += len(v)
    # the buckle: a rounded frame of round bar in front
    i = np.argmin(np.abs(an - np.pi / 2))
    p = rt[i] + np.array([0, 0.0075, 0])
    p[2] = zt
    import math
    K, M = 64, 10
    pts = []
    for k in range(K):
        a = 2 * math.pi * k / K
        e = 0.32
        pts.append([0.0235 * np.sign(math.cos(a)) * abs(math.cos(a)) ** e, 0.0, 0.0225 * np.sign(math.sin(a)) * abs(math.sin(a)) ** e])
    pts = np.array(pts)
    pts = GM.on_ring(pts, np.arange(K) / K)
    # (bent to the waist)
    pts[:, 1] = -6.0 * pts[:, 0] ** 2
    t = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    o = np.cross(t, [0, 1.0, 0])
    r = 0.0022
    q = np.stack([p + pts + r * (np.cos(b) * o + np.sin(b) * np.array([0, 1.0, 0])) for b in np.arange(M) * 2 * np.pi / M])
    v, f = loft(q)
    V.append(v); F.append(f + n)
    # the shirt's tail: from its held edge down into the trousers, so that nobody looks into an empty shirt from above
    n += len(v)
    rs = G["belt_s"]
    line = ((1.0505, 0.0, -0.0012), (1.0465, 0.0, -0.0004), (1.0410, 0.12, 0.0), (1.0350, 0.38, 0.0), (1.0300, 0.72, 0.0), (1.0265, 1.0, 0.0002), (1.0200, 1.0, 0.0010))
    r = []
    for z, k, w in line:
        q = rs[:, :2] * (1 - k) + rt[:, :2] * k
        o = q - q.mean(0)
        r.append(np.c_[q + o / np.linalg.norm(o, axis=1, keepdims=True) * w, np.full(len(q), z)])
    v, f = loft(np.array(r), close=False)
    # (its good side is up and out)
    p, u = v[f].mean(1), np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    if u[:, 2].sum() < 0:
        f = f[:, ::-1]
    V.append(v); F.append(f + n)
    V, F = np.concatenate(V), np.concatenate(F)
    return V, F, belt_weights(len(V))


def pockets():
    """Two patch pockets on the seat: each point rides on a point of the trousers, a little way out."""
    J, off, NB, F, n = [], [], [], [], 0
    for nm in ("BR", "BL"):
        I = G["I_" + nm]
        r0, r1, c0, c1 = 9, 31, 8, 27
        rows, cols = np.arange(r0, r1 + 1), np.arange(c0, c1 + 1)
        A = I[np.ix_(rows, cols)]
        nb = np.stack([I[np.ix_(rows + 1, cols)], I[np.ix_(rows - 1, cols)], I[np.ix_(rows, cols + 1)], I[np.ix_(rows, cols - 1)]], -1)
        h, w = A.shape
        id_ = np.arange(h * w).reshape(h, w)
        top_ = np.full((h, w), 0.0021)
        q = np.stack([id_[:-1, :-1], id_[1:, :-1], id_[1:, 1:], id_[:-1, 1:]], -1).reshape(-1, 4)
        # the lower corners are cut off
        cut = {id_[-1, 0], id_[-1, -1]}
        q = np.array([f for f in q if not (set(f.tolist()) & cut)])
        # triangles where the corners were
        tri = [[id_[-2, 0], id_[-1, 1], id_[-2, 1], id_[-2, 1]], [id_[-2, -1], id_[-2, -2], id_[-1, -2], id_[-1, -2]]]
        edge = [id_[0, c] for c in range(w - 1, -1, -1)] + [id_[r, 0] for r in range(1, h - 1)] + [id_[-1, c] for c in range(1, w - 1)] + [id_[r, -1] for r in range(h - 2, 0, -1)]
        m = len(edge)
        base = h * w
        wall = [[edge[k], edge[(k + 1) % m], base + (k + 1) % m, base + k] for k in range(m)]
        f = np.concatenate([q, tri, wall])
        J.append(np.concatenate([A.ravel(), A.ravel()[edge]]))
        rr, cc = np.meshgrid(np.arange(h), np.arange(w), indexing="ij")
        rim = np.minimum(np.minimum(rr, h - 1 - rr), np.minimum(cc, w - 1 - cc)) * GM.H
        corner = np.minimum((h - 1 - rr) + cc, (h - 1 - rr) + (w - 1 - cc)) * GM.H / 2 ** 0.5 - GM.H / 2 ** 0.5
        rim = np.maximum(np.minimum(rim, corner), 0).ravel()
        pockets.S = np.concatenate([getattr(pockets, "S", np.zeros(0)), rim, np.zeros(m)])
        off.append(np.concatenate([top_.ravel(), np.full(m, -0.0022)]))
        NB.append(np.concatenate([nb.reshape(-1, 4), nb.reshape(-1, 4)[edge]]))
        F.append(f + n)
        n += base + m
    J, off, NB, F = np.concatenate(J), np.concatenate(off), np.concatenate(NB), np.concatenate(F)
    # which way is out
    X = G["X"]
    nn = np.cross(X[NB[:, 0]] - X[NB[:, 1]], X[NB[:, 2]] - X[NB[:, 3]])
    out = X[J] - np.array([0, 0.03, 0]) * 1.0
    s = np.sign((nn * (out * [1, 1, 0] - [0, 0.02, 0])).sum(1))
    sg = np.where(X[J, 0] > 0, np.sign(np.median(s[X[J, 0] > 0])), np.sign(np.median(s[X[J, 0] <= 0])))
    flip = sg < 0
    NB[flip] = NB[flip][:, [1, 0, 2, 3]]
    # faces look the same way
    nn = np.cross(X[NB[:, 0]] - X[NB[:, 1]], X[NB[:, 2]] - X[NB[:, 3]])
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    V = X[J] + nn * off[:, None]
    for a in range(len(F)):
        q = F[a]
        fn = np.cross(V[q[2]] - V[q[0]], V[q[3]] - V[q[1]])
        if off[q].min() > 0 and fn @ nn[q[0]] < 0:
            F[a] = q[::-1]
    # the walls: away from the pocket's middle
    for a in range(len(F)):
        q = F[a]
        if off[q].min() < 0:
            side = X[J[q]][:, 0].mean() > 0
            mid = V[(X[J][:, 0] > 0) == side].mean(0)
            fn = np.cross(V[q[2]] - V[q[0]], V[q[3]] - V[q[1]])
            if fn @ (V[q].mean(0) - mid) < 0:
                F[a] = q[::-1]
    return J, off, NB, F


def lines():
    """For each point of the clothes: signed way to the nearest seam (m, the lap lies on the + side), way to the nearest hem."""
    sd, hm = np.full(N, 9.0), np.full(N, 9.0)

    def put(I, d, sign):
        i, d = I.ravel(), d.ravel()
        o = np.argsort(-d)                       # the nearest is written last
        i, d = i[o], d[o]
        better = d < np.abs(sd[i])
        sd[i[better]] = np.sign(sign) * np.maximum(d[better], 1e-6)

    def across(uv):
        du = np.linalg.norm(uv[:, 1:] - uv[:, :-1], axis=-1)
        a = np.concatenate([np.zeros((len(uv), 1)), np.cumsum(du, 1)], 1)
        return a, a[:, -1:] - a

    def down(uv):
        dv = np.linalg.norm(uv[1:] - uv[:-1], axis=-1)
        a = np.concatenate([np.zeros((1, uv.shape[1])), np.cumsum(dv, 0)], 0)
        return a, a[-1:] - a

    rc = GM.rc
    for nm in ("FR", "BR", "FL", "BL"):
        I, uv = G["I_" + nm], G["uv_" + nm]
        a, b = across(uv)
        k = 1 if nm[0] == "B" else -1
        put(I, a, k)
        put(I[:rc + 1], b[:rc + 1], 1 if nm[1] == "R" else -1)
        put(I[rc + 1:], b[rc + 1:], k)
        hm[I.ravel()] = np.minimum(hm[I.ravel()], down(uv)[1].ravel())
    for nm in ("SF", "SB"):
        I, uv = G["I_" + nm], G["uv_" + nm]
        a, b = across(uv)
        k = 1 if nm == "SB" else -1
        r = GM.Ru + 1
        put(I[:r], np.minimum(a, b)[:r], k)
        put(I[r:], np.minimum(a, b)[r:], 1)
        t, u = down(uv)
        out = np.abs(np.linspace(-1, 1, uv.shape[1])) * 0.240 >= GM.NECKW
        put(I[:, out], u[:, out], -k)
        if nm == "SB":
            y = np.abs(t - t[GM.YOKE])
            put(I[GM.YOKE:], y[GM.YOKE:], 1)
            put(I[:GM.YOKE], y[:GM.YOKE], -1)
    for nm in ("AR", "AL"):
        I, uv = G["I_" + nm], G["uv_" + nm]
        a, b = across(uv)
        put(I, a, 1)
        put(I, b, -1)
        put(I, down(uv)[0], -1)
    return np.clip(sd, -0.06, 0.06), np.clip(hm, 0, 0.06)


def cloth_uv():
    """The pattern's own coordinates at every corner of every face (metres), panel beside panel."""
    F, FP, names = G["F"], G["FP"], [str(x) for x in G["names"]]
    UV = np.empty((*F.shape, 2))
    for pi, nm in enumerate(names):
        I, uv = G["I_" + nm], G["uv_" + nm]
        ids = np.arange(I.size).reshape(I.shape)
        q = np.stack([ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]], -1).reshape(-1, 4)
        m = FP == pi
        if not (I.ravel()[q] == F[m]).all():
            q = q[:, ::-1]
            assert (I.ravel()[q] == F[m]).all(), nm
        UV[m] = uv.reshape(-1, 2)[q] + [pi * 1.3, 0]
    return UV


if __name__ == "__main__":
    sd, hm = lines()
    print("seams", sd.min(), sd.max(), (np.abs(sd) < 0.001).sum(), "hems", (hm < 0.02).sum())
    for nm, q in (("collar", collar()), ("cuff", cuff("R")), ("loops", loops(None))):
        print(nm, q[0].shape, q[1].shape)
    J, off, NB, F = pockets()
    print("pockets", len(J), len(F), "uv", cloth_uv().shape)
