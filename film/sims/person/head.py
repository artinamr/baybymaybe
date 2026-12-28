"""The head: the real skull, jaw and neck with everything personal taken away. Writes work/head.npz (V, F, W)."""
import numpy as np
from common import *
from nets import nets, relax, blur
from sim import near_weights

g = P.rig()
C = np.array([0.0, 0.053, 1.632])                 # the middle of the skull
A = np.array([0.0735, 0.0995, 0.0945])            # its half axes
h = BV[:, 2] > 1.36
T = vw.tris(BF)
T = T[h[T].all(1)]


def rays(O, D, tri):
    """The furthest hit of each ray (nan where there is none)."""
    a, e1, e2 = BV[tri[:, 0]], BV[tri[:, 1]] - BV[tri[:, 0]], BV[tri[:, 2]] - BV[tri[:, 0]]
    out = np.full(len(D), np.nan)
    for i in range(0, len(D), 200):
        d, o = D[i:i + 200, None], O[i:i + 200, None]
        p = np.cross(d, e2[None])
        det = (e1[None] * p).sum(-1)
        ok = np.abs(det) > 1e-14
        inv = 1 / np.where(ok, det, 1)
        s = o - a[None]
        u = (s * p).sum(-1) * inv
        q = np.cross(s, np.broadcast_to(e1[None], s.shape))
        v = (d * q).sum(-1) * inv
        t = (e2[None] * q).sum(-1) * inv
        ok &= (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0.01)
        t = np.where(ok, t, -1)
        m = t.max(1)
        out[i:i + 200] = np.where(m > 0, m, np.nan)
    return out


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ell(D):
    return 1 / np.sqrt(((D / A) ** 2).sum(-1))


# ---- the skull and the face, seen from the middle
n = 4200
k = np.arange(n) + 0.5
z = 1 - 2 * k / n
ph = np.pi * (1 + 5 ** 0.5) * k
D = np.stack([np.sqrt(1 - z * z) * np.cos(ph), np.sqrt(1 - z * z) * np.sin(ph), z], 1)
r = rays(np.broadcast_to(C, D.shape), D, T)
X = C + D * r[:, None]
ok = np.isfinite(r)
side = np.abs(X[:, 0])
ear = (side > 0.0715) & (X[:, 1] > -0.012) & (X[:, 1] < 0.112) & (X[:, 2] > 1.548) & (X[:, 2] < 1.692)
ear |= (X[:, 1] > -0.006) & (X[:, 1] < 0.090) & (X[:, 2] > 1.538) & (X[:, 2] < 1.676) & (side > 0.046)
eye = (X[:, 1] > 0.085) & (side < 0.056) & (np.abs(X[:, 2] - 1.622) < 0.020)
nose = (X[:, 1] > 0.09) & (side < 0.034) & (X[:, 2] > 1.548) & (X[:, 2] < 1.628)
lips = (X[:, 1] > 0.09) & (side < 0.040) & (X[:, 2] > 1.520) & (X[:, 2] < 1.560)
under = (X[:, 2] < 1.508 + 0.32 * np.clip(0.150 - X[:, 1], 0, 0.2)) | (D[:, 2] < -0.80)
good = ok & ~ear & ~eye & ~nose & ~lips & ~under
s = np.where(good, r / ell(D), 0)
J0, JN = np.array([0, 0.146, 1.5085]), P.unit(np.array([0, -0.30, -1.0]))
dj = D @ JN
tj = np.where(dj > 0.05, ((J0 - C) @ JN) / np.where(dj > 0.05, dj, 1), 9)
HJ = C + D * tj[:, None]
useJ = (tj < 0.155) & under & (np.abs(HJ[:, 0]) < 0.018 + 0.30 * np.clip(0.150 - HJ[:, 1], 0, 0.12)) & (HJ[:, 1] > 0.02)
s = np.where(useJ, tj / ell(D), s)
good |= useJ
print("rays", n, "used", good.sum())
nt, npf = 91, 180
th, fi = np.linspace(0, np.pi, nt), np.arange(npf) * 2 * np.pi / npf
Q = np.stack([np.sin(th)[:, None] * np.cos(fi), np.sin(th)[:, None] * np.sin(fi), np.cos(th)[:, None] * np.ones(npf)], -1).reshape(-1, 3)


def spline(D, s, lam):
    """The smoothest surface over the ball that passes near the rays: near where lam is small, only roughly where it is large."""
    K = np.linalg.norm(D[:, None] - D[None], axis=-1) ** 3
    M = np.c_[np.ones(len(D)), D]
    A_ = np.block([[K + np.diag(lam), M], [M.T, np.zeros((4, 4))]])
    c = np.linalg.solve(A_, np.r_[s, np.zeros(4)])
    out = np.empty(len(Q))
    for i in range(0, len(Q), 1500):
        q = Q[i:i + 1500]
        out[i:i + 1500] = np.linalg.norm(q[:, None] - D[None], axis=-1) ** 3 @ c[:-4] + np.c_[np.ones(len(q)), q] @ c[-4:]
    return out


Dg, sg = D[good], s[good]
front = ramp(Dg[:, 1], 0.10, 0.60) * ramp(-Dg[:, 2], -0.80, -0.35)
R0 = (spline(Dg, sg, 10.0 ** (-1.9 + 1.7 * front)) * ell(Q)).reshape(nt, npf)
R0 = 0.5 * (R0 + R0[:, (npf // 2 - np.arange(npf)) % npf])           # the same on both sides
# what is left of a face: a soft brow, the shadow under it, a low ridge down the middle; no wings, no tip, no mouth
az = np.degrees(np.arctan2(Q[:, 0], Q[:, 1]))
zz = (C + Q * R0.ravel()[:, None])[:, 2]
bell = lambda x, m_, w_: np.exp(-((x - m_) / w_) ** 2)
wide = np.exp(-(az / 40.0) ** 4) * (Q[:, 1] > 0)
R0 = R0 + (wide * (0.0022 * bell(zz, 1.6500, 0.017) - 0.0030 * bell(zz, 1.6160, 0.0190) * (1 - 0.75 * np.exp(-(az / 8.0) ** 2)))).reshape(nt, npf)
R0 = R0 + (np.exp(-(az / 9.0) ** 2) * (Q[:, 1] > 0) * 0.0036 * ramp(zz, 1.548, 1.592) * ramp(-zz, -1.650, -1.596)).reshape(nt, npf)

R0 = R0 - (0.0040 * bell(zz, 1.570, 0.030) * ramp(np.abs(Q[:, 0]), 0.45, 0.90)).reshape(nt, npf)      # a lighter jaw

# ---- the neck, seen from its own middle line
zn = np.linspace(1.375, 1.60, 46)
cy = np.interp(zn, [1.38, 1.44, 1.47, 1.50, 1.60], [0.000, 0.020, 0.031, 0.040, 0.058])
na = 72
an = np.arange(na) * 2 * np.pi / na
O = np.stack([np.zeros((len(zn), na)), np.repeat(cy[:, None], na, 1), np.repeat(zn[:, None], na, 1)], -1).reshape(-1, 3)
Dn = np.stack([np.tile(np.sin(an), len(zn)), np.tile(np.cos(an), len(zn)), np.zeros(len(zn) * na)], 1)
rn = rays(O, Dn, T).reshape(len(zn), na)
top_ = 1.482 + 0.060 * np.clip(1 - np.cos(an), 0, 1)
for j in range(na):
    bad = (zn > min(top_[j], 1.556)) | ~np.isfinite(rn[:, j])
    if bad.all():
        continue
    q = np.where(~bad)[0]
    rn[bad, j] = np.interp(zn[bad], zn[q], rn[q, j])
rn = blur(blur(np.concatenate([rn, rn, rn], 1), 5, 1), 5, 0)[:, na:2 * na]
rn = 0.5 * (rn + rn[:, (-np.arange(na)) % na])


def grid2(Tb, a, b):
    a = np.clip(a, 0, Tb.shape[0] - 1.0001)
    i, j = a.astype(int), np.floor(b).astype(int)
    u, v = a - i, b - j
    m = Tb.shape[1]
    j0, j1 = j % m, (j + 1) % m
    return (Tb[i, j0] * (1 - v) + Tb[i, j1] * v) * (1 - u) + (Tb[i + 1, j0] * (1 - v) + Tb[i + 1, j1] * v) * u


def shape(p):
    d = p - C
    l = np.linalg.norm(d, axis=-1) + 1e-9
    q = d / l[..., None]
    fh = l - grid2(R0, np.arccos(np.clip(q[..., 2], -1, 1)) / np.pi * (nt - 1), (np.arctan2(q[..., 1], q[..., 0]) % (2 * np.pi)) / (2 * np.pi) * npf)
    y = p[..., 1] - np.interp(p[..., 2], zn, cy)
    fnk = np.hypot(p[..., 0], y) - grid2(rn, (p[..., 2] - zn[0]) / (zn[1] - zn[0]), (np.arctan2(p[..., 0], y) % (2 * np.pi)) / (2 * np.pi) * na)
    fnk = np.maximum(fnk, p[..., 2] - 1.595)
    k = 0.020
    h = np.clip(0.5 + 0.5 * (fnk - fh) / k, 0, 1)
    return fnk * (1 - h) + fh * h - k * h * (1 - h)


hh = 0.0034
lo, hi = np.array([-0.135, -0.125, 1.380]), np.array([0.135, 0.185, 1.745])
m = np.ceil((hi - lo) / hh).astype(int)
gx = np.stack(np.meshgrid(*[lo[i] + hh * np.arange(m[i]) for i in range(3)], indexing="ij"), -1)
V, F = nets(shape(gx), lo, hh)
V = relax(V, F, 6)
F = F[(V[F][:, :, 2] > 1.392).all(1)]
u = np.unique(F)
mp = -np.ones(len(V), int)
mp[u] = np.arange(len(u))
V, F = V[u], mp[F]
W = near_weights(V, smooth_=0.016, region=(BV[:, 2] > 1.33) & (np.abs(BV[:, 0]) < 0.16))
np.savez(WORK + "head.npz", V=V, F=F, W=W)
print("head", len(V), len(F), "box", V.min(0), V.max(0))
ims = []
for d in ((0.0, 1, 0.05), (0.7, 0.75, 0.05), (1, 0.0, 0.03), (-0.75, -0.7, 0.10), (0, -1, 0.12), (0.35, 1, 0.75)):
    at = np.array([0, 0.045, 1.575])
    s_ = 1 if d[1] > 0 else -1
    ims.append(vw.draw(vw.Cam(at + P.unit(np.array(d, float)) * 1.25, at, 19, (460, 520)), [(V, F)], lamp=tuple(at + np.array([1.3 * s_, 1.3 * s_, 1.5])), lampat=tuple(at), key=1.7))
print(vw.sheet(ims, 3, vw.OUT + "head.png"))
