"""The dressing room: hangs the sewn clothes on the moving body and lets them fall."""
import ctypes as ct
import os
import time
import numpy as np
from common import *
from boots import upper, sole, weights as boot_weights, mirror, outward, N as NB
UPPER, SOLE_ = None, None
from nets import blur
import nets
g = P.rig()
_h = os.path.join(os.path.dirname(os.path.abspath(__file__)), "c", os.environ.get("CLOTH", "cloth2.dll"))
dll = ct.CDLL(_h)
VP, I, D = ct.c_void_p, ct.c_int, ct.c_double


class St(ct.Structure):
    _fields_ = [("n", I), ("x", VP), ("v", VP), ("w", VP), ("p", VP), ("q", VP), ("npin", I), ("pin", VP), ("pin0", VP), ("pin1", VP), ("nd", I), ("di", VP), ("dl", VP), ("ds", VP), ("dc", VP), ("nb", I), ("bi", VP), ("bk", VP), ("bw", VP),
                ("nt", I), ("ti", VP), ("tl", VP), ("nbv", I), ("b0", VP), ("b1", VP), ("n0", VP), ("n1", VP), ("nbt", I), ("bt", VP), ("badj", VP), ("bm", VP), ("pm", VP), ("thick", VP), ("tri", VP), ("dist", VP), ("rad", D), ("deep", D),
                ("start", VP), ("items", VP), ("cap", I), ("mu", D), ("muself", D), ("selft", D), ("rest", VP), ("sstart", VP), ("sitems", VP), ("nstart", VP), ("nitems", VP), ("ncap", I), ("g", VP), ("drag", D), ("wind", VP), ("bdamp", D), ("vmax", D),
                ("floorz", D), ("layers", I), ("stat", I * 8), ("rstat", D * 8), ("kin", VP), ("kins", VP), ("ball", VP), ("bn", VP), ("wp", VP), ("visc", D), ("calm", I), ("bmode", I)]


dll.step.argtypes = [ct.POINTER(St), D, I, I, I]
dll.step.restype = I
dll.vnormals.argtypes = [I, VP, I, VP, VP]
dll.vnormals.restype = None
dll.adjacency.argtypes = [I, I, VP, VP, VP, VP]
dll.adjacency.restype = None
f8 = lambda a: np.ascontiguousarray(a, np.float64)
i4 = lambda a: np.ascontiguousarray(a, np.int32)
u1 = lambda a: np.ascontiguousarray(a, np.uint8)

LIFT = 0.028                    # the boots' soles
FILL = tuple(float(x) for x in os.environ.get("FILL", "0.780,0.040").split(","))      # where the seat begins to span from side to side, and over how much (was 0.812, 0.045)
REST = P.Pose(g.head[0] + np.array([0, -2.2, P.FLOOR + LIFT]), np.tile([1.0, 0, 0, 0], (g.n, 1)))


def belt_weights(n):
    W = np.zeros((n, g.n))
    W[:, g.i["pelvis"]], W[:, g.i["spine1"]], W[:, g.i["spine2"]] = 0.55, 0.33, 0.12
    return W


def near_weights(p, k=6, smooth_=0.012, region=None):
    """Skin weights for points beside the body: from the skin round them."""
    R = np.arange(len(BV)) if region is None else np.where(region)[0]
    out = np.empty((len(p), g.n))
    for a in range(0, len(p), 400):
        d = ((p[a:a + 400, None] - BV[R][None]) ** 2).sum(-1)
        m = d.min(1, keepdims=True)
        w = np.exp(-(d - m) / (2 * smooth_ ** 2))
        out[a:a + 400] = (w @ BW[R]) / w.sum(1, keepdims=True)
    return out


def smooth_skin():
    """The body the clothes feel: no hollows, nothing that would print through."""
    V = BV.copy()
    E = np.concatenate([BF[:, [i, (i + 1) % 4]] for i in range(4)])
    E = np.unique(np.sort(E, 1), axis=0)
    E = E[E[:, 0] != E[:, 1]]
    d = np.maximum(np.bincount(E.ravel(), minlength=len(V)), 1)[:, None]
    trunk = BW[:, [g.i[b] for b in ("pelvis", "spine1", "spine2", "spine3", "spine4", "spine5")]].sum(1) + 0.6 * BW[:, [g.i[b] for b in ("leg1_l", "leg1_r")]].sum(1)
    k = np.clip(trunk * 1.4 - 0.2, 0, 1)[:, None] * np.clip((1.40 - V[:, 2:]) / 0.08, 0, 1)
    k = np.maximum(k, 0.15 * np.clip((1.42 - V[:, 2:]) / 0.05, 0, 1))
    for _ in range(9):
        o = np.zeros_like(V)
        for a in range(3):
            o[:, a] = np.bincount(E[:, 0], V[E[:, 1], a], len(V)) + np.bincount(E[:, 1], V[E[:, 0], a], len(V))
        V = V + 0.5 * k * (o / d - V)
    # the seat of a pair of trousers spans from side to side: so does this
    for z0 in [0]:
        zz = np.linspace(0.78, 1.02, 60)
        near = np.abs(V[:, 0]) < 0.13
        back = np.array([V[near & (np.abs(V[:, 2] - q) < 0.012)][:, 1].min() for q in zz])
        back = blur(back, 3)
        m = near & (V[:, 1] < 0.02) & (V[:, 2] > FILL[0] - 0.012) & (V[:, 2] < 1.0)
        t = np.interp(V[m, 2], zz, back) + 0.0035
        flat = np.clip((0.075 - np.abs(V[m, 0])) / 0.035, 0, 1)
        flat = flat * flat * (3 - 2 * flat) * P.np.clip((V[m, 2] - FILL[0]) / FILL[1], 0, 1) * np.clip((1.0 - V[m, 2]) / 0.04, 0, 1)
        V[m, 1] = np.minimum(V[m, 1], V[m, 1] * (1 - flat) + t * flat)
    # (smoothing draws in: give the girth back)
    vn = vw.normals(BV, vw.tris(BF))
    return V + vn * np.clip(((BV - V) * vn).sum(1), 0, 0.02)[:, None] * 0.8 * k * np.clip((np.abs(V[:, :1]) - 0.02) / 0.04, 0, 1)


def thin(V, W, k):
    """The same body drawn in towards its bones: k = 1 as it is."""
    A = np.zeros_like(V)
    S = np.zeros(len(V))
    for j in range(g.n):
        w = W[:, j]
        m = w > 0.02
        if not m.any():
            continue
        a, b = g.head[j], g.tail[j]
        e = b - a
        t = np.clip(((V[m] - a) @ e) / max(e @ e, 1e-9), 0, 1)
        A[m] += w[m, None] * (a + t[:, None] * e)
        S[m] += w[m]
    # only what the shirt goes over: the trousers are cut round full-size legs
    up = W[:, [j for j, b in enumerate(g.names) if b.startswith(("arm", "fore", "clav", "scap", "hand")) or b in ("spine3", "spine4", "spine5", "neck1", "neck2")]].sum(1)
    up = np.clip(up * 1.3 - 0.1, 0, 1) * np.clip((V[:, 2] - 1.06) / 0.10, 0, 1)
    k = (1 - (1 - k) * up)[:, None]
    return A / S[:, None] * (1 - k) + V * k


class Body:
    """What the clothes touch: skin without head, hands and feet; the belt; the boots."""

    def __init__(self):
        dom = BW.argmax(1)
        nm = [g.names[j] for j in dom]
        bit = np.zeros(len(BV), int)
        for i, b in enumerate(nm):
            if b in ("pelvis",) or b.startswith(("spine", "clav", "scap", "neck")):
                bit[i] = 1
            elif b.startswith(("arm", "fore")):
                bit[i] = 2 if b.endswith("_l") else 4
            elif b.startswith(("leg", "shin")):
                bit[i] = 8
        keep = (bit > 0) & ~((bit == 8) & (BV[:, 2] < 0.115)) & (BV[:, 2] < 1.545)
        t = vw.tris(BF)
        t = t[keep[t].all(1)]
        used = np.unique(t)
        mp = -np.ones(len(BV), int)
        mp[used] = np.arange(len(used))
        SV = smooth_skin()
        V, W, T, M = [SV[used]], [BW[used]], [mp[t]], [np.bitwise_or.reduce(bit[t], 1)]
        # a deltoid's triangles belong to arm and trunk both
        self.nskin = len(used)
        n = len(used)
        # the belt
        G = np.load(WORK + "garb.npz")
        rt = G["belt_t"]
        c = rt.mean(0)
        o = rt - c
        o /= np.linalg.norm(o, axis=1, keepdims=True)
        prof = [(-0.019, 0.000), (-0.020, 0.0015), (-0.0185, 0.0036), (0.0, 0.0042), (0.0185, 0.0036), (0.0200, 0.0015), (0.019, 0.000)]
        zt = rt[0, 2] + 0.019
        m = len(rt)
        bv = np.concatenate([np.c_[(rt + o * q)[:, :2], np.full(m, zt + z)] for z, q in prof])
        bf = np.array([(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(prof) - 1) for j in range(m)])
        bt = vw.tris(bf)
        V.append(bv); W.append(belt_weights(len(bv))); T.append(bt + n); M.append(np.full(len(bt), 1))
        self.belt = (bv, bf)
        n += len(bv)
        # the boots, coarse
        U, UF = coarse_upper()
        for vv, ff in ((U, UF),):
            ww = boot_weights(vv)
            for a, b, w in ((vv, ff, ww), mirror(vv, ff, ww)):
                tt = vw.tris(b)
                V.append(a); W.append(w); T.append(tt + n); M.append(np.full(len(tt), 8))
                n += len(a)
        self.V, W, self.T, self.M = np.concatenate(V), np.concatenate(W), i4(np.concatenate(T)), u1(np.concatenate(M))
        self.W = W
        self.idx, self.wt = top(W, 6)
        self.adj = np.empty(3 * len(self.T), np.int32)
        a, b = np.empty(len(self.V), np.int32), np.empty(3 * len(self.T), np.int32)
        dll.adjacency(len(self.V), len(self.T), self.T.ctypes.data, self.adj.ctypes.data, a.ctypes.data, b.ctypes.data)

    def at(self, pose, k=1.0):
        V = self.V
        if k < 1:
            V = V.copy()
            V[:self.nskin] = thin(V[:self.nskin], self.W[:self.nskin], k)
        d = P.dual(*P.globals_of(pose))
        return f8(P.carry(P.blend(d, self.idx, self.wt), V)), d

    def belt_at(self, pose):
        v, f = self.belt
        d = P.dual(*P.globals_of(pose))
        i, w = top(belt_weights(len(v)), 6)
        return P.carry(P.blend(d, i, w), v), f

    def normals(self, v):
        n = np.empty_like(v)
        dll.vnormals(len(v), v.ctypes.data, len(self.T), self.T.ctypes.data, n.ctypes.data)
        return n


def coarse_upper():
    f = WORK + "upper_feel.npz"
    if not os.path.exists(f):
        U, UF = upper(0.0055, 0.0045, False)
        np.savez(f, U=U, UF=outward(U, UF))
    z = np.load(f)
    return z["U"], z["UF"]


_boots = []


def boots_at(pose):
    """The boots as they look, for the pictures."""
    if not _boots:
        z = np.load(WORK + "boots.npz")
        for a, b, c in (("U", "UF", "UW"), ("S", "SF", "SW")):
            for v, f, w in ((z[a], z[b], z[c]), mirror(z[a], z[b], z[c])):
                _boots.append((v, f, *top(w, 6)))
    d = P.dual(*P.globals_of(pose))
    return [(P.carry(P.blend(d, i, w), v), f) for v, f, i, w in _boots]


class Sim:
    def __init__(self, sub=26, iters=1, every=6):
        z = np.load(WORK + "garb.npz")
        self.z = z
        self.B = Body()
        n = self.n = len(z["X"])
        self.F = z["F"]
        self.sub, self.iters, self.every = sub, iters, every
        s = self.s = St()
        self.keep = {}
        k = lambda name, a: (self.keep.__setitem__(name, a), a.ctypes.data)[1]
        mass = z["mass"].copy()
        w = 1.0 / mass
        w[z["pin"]] = 0
        self.rest = f8(z["X"])
        x = self.x = f8(z["X"] + REST.root - g.head[0])
        s.n, s.x, s.v, s.w = n, k("x", x), k("v", np.zeros((n, 3))), k("w", f8(w))
        s.p, s.q = k("p", np.zeros((n, 3))), k("q", np.zeros(max(3 * n, 6 * len(self.B.V) + 6)))
        s.npin, s.pin = len(z["pin"]), k("pin", i4(z["pin"]))
        # what holds the held points: the belt, the neck, the forearms
        PA, kind = z["pinat"], z["pinkind"]
        W = np.zeros((len(PA), g.n))
        W[kind <= 1] = belt_weights((kind <= 1).sum())
        m = kind == 2
        W[m] = near_weights(PA[m], smooth_=0.030, region=(BV[:, 2] > 1.38) & (np.abs(BV[:, 0]) < 0.13))
        for q, sd in ((3, "r"), (4, "l")):
            m = kind == q
            r = BW[:, [g.i[f"fore1_{sd}"], g.i[f"fore2_{sd}"], g.i[f"arm2_{sd}"]]].sum(1) > 0.9
            W[m] = near_weights(PA[m], smooth_=0.030, region=r).mean(0)
        self.pinat, (self.pi, self.pw) = PA, top(W, 6)
        self.pinW = W
        s.pin0, s.pin1 = k("pin0", np.zeros((len(PA), 3))), k("pin1", np.zeros((len(PA), 3)))
        E = z["E"]
        s.nd, s.di, s.dl, s.ds, s.dc = len(E), k("di", i4(E)), k("dl", f8(z["L"])), k("ds", f8(z["S"])), k("dc", f8(z["C"]))
        s.nb, s.bi, s.bk, s.bw = len(z["BE"]), k("bi", i4(z["BE"])), k("bk", f8(z["BK"])), k("bw", f8(z["BW"]))
        s.nt, s.ti, s.tl = len(z["TT"]), k("ti", i4(z["TT"])), k("tl", f8(z["TL"]))
        b = self.B
        s.nbv, s.nbt, s.bt, s.badj, s.bm = len(b.V), len(b.T), k("bt", b.T), k("adj", b.adj), k("bm", b.M)
        for q in ("b0", "b1", "n0", "n1"):
            setattr(s, q, k(q, np.zeros((len(b.V), 3))))
        s.pm, s.thick = k("pm", u1(z["mask"])), k("thick", f8(z["thick"]))
        s.tri, s.dist = k("tri", np.full(n, -1, np.int32)), k("dist", np.zeros(n))
        s.rad, s.deep = 0.018, 0.020
        s.start, s.cap = k("start", np.zeros((1 << 18) + 1, np.int32)), 6000000
        s.items = k("items", np.zeros(s.cap, np.int32))
        s.mu, s.muself, s.selft, s.rest = 0.35, 0.15, 0.0056, k("rest", self.rest)
        s.sstart, s.sitems = k("ss", np.zeros((1 << 18) + 1, np.int32)), k("si", np.zeros(n, np.int32))
        s.ncap = 4000000
        s.nstart, s.nitems = k("ns", np.zeros(n + 1, np.int32)), k("ni", np.zeros(s.ncap, np.int32))
        s.g, s.wind = k("g", np.array([0, 0, -9.8])), k("wind", np.zeros(3))
        s.drag, s.vmax, s.floorz, s.layers = 1.5, 3.0, P.FLOOR + 0.003, 1
        st, it = kin(n, E, z["L"], 2.6 * 0.0056)
        s.kin, s.kins = k("kin", i4(st)), k("kins", i4(it))
        s.ball, s.bn = k("ball", np.zeros(4 * len(b.T))), k("bn", np.zeros(9 * len(b.V)))
        # the clothes' own weights: what the body beside each point is doing
        f = WORK + "cloth_w.npy"
        if os.path.exists(f) and np.load(f, mmap_mode="r").shape[0] == n:
            self.cw = top(np.load(f), 6)
        else:
            # (before the first dressing nothing is known yet: all of it goes with the pelvis)
            print("no weights for this cut yet")
            q = np.zeros((n, g.n)); q[:, 0] = 1
            self.cw = top(q, 6)
        s.wp, s.visc, s.calm, s.bmode = k("wp", np.zeros((n, 3))), 0.05, 1, 1
        self.air = 4.0
        # how the cloth is: the shirt a soft cotton, the trousers a drill
        sh = np.zeros(n, bool)
        for nm in ("SF", "SB", "AR", "AL"):
            sh[np.unique(z["I_" + nm])] = True
        self.keep["bk"][...] *= np.where(sh[z["BE"][:, 1]], 4.0, 2.2)
        self.tri = vw.tris(z["F"])
        self.breeze = None                      # f(places) -> the wind there, on top of the still air round the body
        self.last = None
        self.lastd = None
        self.t = 0

    def _set(self, name, a):
        self.keep[name][...] = a

    def frame(self, pose, dt=1 / 30, k=1.0, sub=None, layers=1, grav=1.0, drag=None):
        """One frame: the body moves from where it was to this pose, the clothes follow."""
        b, d = self.B.at(pose, k)
        nn = self.B.normals(b)
        pn = P.carry(P.blend(d, self.pi, self.pw), self.pinat)
        if self.last is None:
            self.last = (b, nn, pn, pose.root.copy())
        b0, n0, p0, r0 = self.last
        self._set("b0", b0); self._set("b1", b); self._set("n0", n0); self._set("n1", nn); self._set("pin0", p0); self._set("pin1", pn)
        self.keep["g"][2] = -9.8 * grav
        self._set("wind", (pose.root - r0) / dt)
        # the air between body and cloth goes with the body: where would each point be if it went along?
        bl = P.blend(d, *self.cw)
        if self.lastd is None or k < 1:
            self._set("wp", np.broadcast_to((pose.root - r0) / dt, self.x.shape))
        else:
            self._set("wp", (P.carry(bl, P.uncarry(self.lastd, self.x)) - self.x) / dt)
        self.lastd = bl
        if self.breeze is not None:
            # (it pushes on a cloth's face, and slides along it)
            w = self.breeze(self.x)
            m = vw.normals(self.x, self.tri)
            self.keep["wp"][...] += m * (w * m).sum(1, keepdims=True) * 0.85 + w * 0.15
        self.s.layers = layers
        self.s.drag = self.air if drag is None else drag
        r = dll.step(ct.byref(self.s), dt, sub or self.sub, self.iters, self.every)
        if r < 0:
            raise RuntimeError(f"grid too small: {-r}")
        self.last = (b, nn, pn, pose.root.copy())
        self.t += dt
        return self.x

    def look(self, eye, at, fov=24, res=(620, 760), pose=None, lamp=None, skin_=True, **kw):
        parts = [(self.x, self.F)]
        if pose is not None and skin_:
            v = skin(pose)
            k = (BV[:, 2] > 1.40) | (BW[:, [j for j, b in enumerate(g.names) if b.startswith(("hand", "f", "meta")) and b[0:4] != "foot"]].sum(1) > 0.02)
            f = BF[k[BF].any(1)]
            parts.append((v, f))
            parts += boots_at(pose) + [self.B.belt_at(pose)]
        at = np.array(at, float)
        return vw.draw(vw.Cam(np.array(eye, float), at, fov, res), parts, lamp=tuple(at + np.array([1.2, -2.0, 3.4])) if lamp is None else lamp, lampat=tuple(at), **kw)


def kin(n, E, L, far):
    """For each point the later points within `far` of it along the cloth."""
    a = np.concatenate([E[:, 0], E[:, 1]]).astype(np.int64)
    b = np.concatenate([E[:, 1], E[:, 0]]).astype(np.int64)
    l = np.concatenate([L, L])
    o = np.argsort(a, kind="stable")
    a, b, l = a[o], b[o], l[o]
    st = np.searchsorted(a, np.arange(n + 1))
    A, B, Dd = a, b, l
    for _ in range(3):
        c = st[B + 1] - st[B]
        r = np.repeat(np.arange(len(B)), c)
        off = np.arange(len(r)) - np.repeat(np.cumsum(c) - c, c)
        nb = b[st[B[r]] + off]
        d = Dd[r] + l[st[B[r]] + off]
        ok = (d < far) & (nb != A[r])
        A2, B2, D2 = np.concatenate([A, A[r][ok]]), np.concatenate([B, nb[ok]]), np.concatenate([Dd, d[ok]])
        key = A2 * n + B2
        o = np.lexsort((D2, key))
        key, A2, B2, D2 = key[o], A2[o], B2[o], D2[o]
        f = np.r_[True, key[1:] != key[:-1]]
        A, B, Dd = A2[f], B2[f], D2[f]
    ok = (B > A)
    A, B = A[ok], B[ok]
    return np.searchsorted(A, np.arange(n + 1)), B


def dress(sim, first, verbose=True, grow=45, settle=40, move=50):
    """From the cutting table to the first pose: a thin body grows into the clothes, then moves to where it starts."""
    t = time.time()
    for i in range(grow):
        k = 0.30 + 0.70 * P.soft(i / (grow - 1))
        sim.frame(REST, k=k, layers=0, grav=0.25, drag=6.0)
    for i in range(settle):
        sim.frame(REST, layers=1, grav=min(1.0, 0.25 + i / 15), drag=3.0)
    if verbose:
        print("dressed", round(time.time() - t, 1), "s; pairs", sim.s.stat[0])
    for i in range(move):
        sim.frame(P.mix(REST, first, P.smooth((i + 1) / move)))
    if verbose:
        print("in place", round(time.time() - t, 1), "s")
