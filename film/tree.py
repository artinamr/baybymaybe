"""
THE TREE. Where the old line let its customers fall on a heap, the new line
turns back, and in that turn stands a big jacaranda in flower. Sam's tile is
carried towards it all through the day. When the job is done a year goes by in
it: the flowers come down, it is green, gold, bare, and it flowers again.

    T = Tree(); T.pose(t)

The wood is a scan (Poly Haven's jacaranda, CC0) turned and pruned for the
line by sims/tree/prune.py -> data/tree.npz. Every flower, leaf and petal is a
real small shape: nothing here is a see-through card. All of it is a pure
function of t.
"""
import math
import os

import bpy
import numpy as np

import deck as DK
import lib as L
import mats as M
import newline as NL

HERE = os.path.dirname(os.path.abspath(__file__))
ON = L.K("tree.on", 98.6)   # it stands there from here on (first in the picture at 99.6). Its shade came over the wall from one picture to the next: see tools/fadein.py
TEXD = os.path.join(HERE, "..", "assets", "models", "jacaranda_tree", "textures")
FLOOR = NL.FLOOR
BED_R, BED_H = 1.36, 0.17   # the round bed it stands in, until Sam's deck is built round it (deck.py): outer radius, height over the floor


def step(x, a, b):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def year(t):
    """0..1: how far the year has gone."""
    y = L.K("tree.y", None)
    if y is not None:
        return y
    a, b = NL.B["year"]
    return float(np.clip((t - a) / (b - a), 0, 1))


def when(u):
    a, b = NL.B["year"]
    return a + (b - a) * np.asarray(u, float)


# --------------------------------------------------------------------------
# shapes. Each point carries (how far along 0..1, a number of its flower's own, what it is).
# --------------------------------------------------------------------------
def _flower(rng, open_=1.0, n=15, fine=0):
    """One jacaranda flower, 45 mm long: a bent trumpet with five lobes. Its foot at 0, along +Z. (`fine`: so many rings, for one that comes near the lens.)"""
    th = np.arange(n) / n * 2 * np.pi
    lob = np.abs(np.cos(2.5 * th)) ** 0.7
    rings = [(0.000, 0.0022, 0), (0.007, 0.0034, 0), (0.017, 0.0078, 0), (0.028, 0.0100, 0), (0.036, 0.0142 * open_ + 0.004 * (1 - open_), 0.30), (0.0395, 0.0232 * open_ + 0.003, 1.0)]
    if fine:
        x = np.linspace(0, len(rings) - 1, fine)
        rings = np.stack([L.spline(np.arange(len(rings)), np.array(rings)[:, k], x) for k in range(3)], 1)
        rings[:, 2] = np.clip(rings[:, 2], 0, 1)
    V, K = [], []
    for i, (z, r, l) in enumerate(rings):
        rr = r * (1 - 0.40 * l * (1 - lob))
        zz = z + l * 0.0045 * (lob - 0.4) * (1 if open_ > 0.5 else 0) - l * 0.0035 * open_
        V.append(np.stack([rr * np.cos(th), rr * np.sin(th), np.full(n, zz) if np.isscalar(zz) else zz], 1))
        K.append(np.full(n, i / (len(rings) - 1)))
    V, K = np.concatenate(V), np.concatenate(K)
    V[:, 0] += 0.010 * (V[:, 2] / 0.04) ** 2
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)]
    return V, np.array(F), K


def _basis(d, roll):
    """Turns with +Z along d (k,3) and a roll about it."""
    d = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-12)
    a = np.where(np.abs(d[:, 2:3]) < 0.92, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    x = np.cross(a, d)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(d, x)
    c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]
    return np.stack([x * c + y * s, y * c - x * s, d], -1)


def quats(R):
    """The same as L.quat_from, for a whole stack of turns (n,3,3)."""
    r = lambda i, j: R[:, i, j]
    K = np.array([
        [r(0, 0) + r(1, 1) + r(2, 2), r(2, 1) - r(1, 2), r(0, 2) - r(2, 0), r(1, 0) - r(0, 1)],
        [r(2, 1) - r(1, 2), r(0, 0) - r(1, 1) - r(2, 2), r(1, 0) + r(0, 1), r(0, 2) + r(2, 0)],
        [r(0, 2) - r(2, 0), r(1, 0) + r(0, 1), r(1, 1) - r(0, 0) - r(2, 2), r(2, 1) + r(1, 2)],
        [r(1, 0) - r(0, 1), r(0, 2) + r(2, 0), r(2, 1) + r(1, 2), r(2, 2) - r(0, 0) - r(1, 1)],
    ])
    q = np.linalg.eigh(np.moveaxis(K, 2, 0))[1][:, :, -1]
    return np.where(q[:, :1] < 0, -q, q)


def _rod(a, b, r0, r1):
    """A thin three-sided stalk."""
    B = _basis((b - a)[None], np.array([0.3]))[0]
    th = np.arange(3) / 3 * 2 * np.pi
    q = np.stack([np.cos(th), np.sin(th), np.zeros(3)], 1) @ B.T
    V = np.concatenate([a + q * r0, b + q * r1])
    return V, np.array([(i, (i + 1) % 3, 3 + (i + 1) % 3, 3 + i) for i in range(3)])


class _Heap:
    """Puts small shapes together into one mesh."""

    def __init__(self):
        self.V, self.F, self.K, self.n = [], [], [], 0

    def add(self, V, F, k0, k1, k2):
        self.V.append(V)
        self.F.append(F + self.n)
        self.K.append(np.stack([np.broadcast_to(k0, len(V)), np.full(len(V), k1), np.full(len(V), k2)], 1))
        self.n += len(V)

    def mesh(self, name, mats):
        F = np.concatenate(self.F)
        me = L.mesh_from(name, np.concatenate(self.V), F, mats=mats)
        a = me.attributes.new("k", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.concatenate(self.K).astype(np.float32).ravel())
        return me


def panicle(seed, mat, flowers=19, buds=9):
    """A head of flowers, 21 cm: a stalk, its side stalks, open flowers below, buds at the tip."""
    rng = np.random.default_rng(seed)
    h = _Heap()
    top = np.array([0.012, 0.0, 0.205])
    ax = lambda u: np.array([0.012 * u * u, 0.0, 0.205 * u])
    V, F = _rod(ax(0), ax(0.55), 0.0022, 0.0016)
    h.add(V, F, 0.0, 0.5, 1.0)
    V, F = _rod(ax(0.55), top, 0.0016, 0.0008)
    h.add(V, F, 0.0, 0.5, 1.0)
    n = flowers + buds
    for i in range(n):
        u = 0.14 + 0.86 * (i + 0.5) / n + rng.normal() * 0.02
        a = i * 2.39996 + rng.normal() * 0.35
        bud = i >= flowers
        r = (0.074 * (1 - 0.72 * u) + 0.010) * (0.80 + 0.45 * rng.random())
        out = np.array([math.cos(a), math.sin(a), 0])
        p0 = ax(min(u, 1.0))
        p1 = p0 + out * r + np.array([0, 0, r * (0.10 + 0.5 * u)])
        V, F = _rod(p0, p1, 0.0011, 0.0008)
        h.add(V, F, 0.0, 0.5, 1.0)
        d = out * (1.0 - 0.45 * u) + np.array([0, 0, -0.42 + 1.35 * u]) + rng.normal(size=3) * 0.22
        B = _basis(d[None], np.array([rng.random() * 6.283]))[0]
        V, F, K = _flower(rng, 0.0 if bud else 1.0, 9 if bud else 15)
        s = (0.42 + 0.35 * rng.random()) if bud else (0.92 + 0.26 * rng.random())
        h.add((V * s) @ B.T + p1, F, K, rng.random(), 0.0)
    return h.mesh(f"panicle{seed}", (mat,))


def bloom(seed, mat):
    """One flower by itself, as it falls and lies: its middle at 0."""
    h = _Heap()
    V, F, K = _flower(np.random.default_rng(seed), n=60, fine=17)
    h.add((V - np.array([0.003, 0, 0.022])) * 1.12, F, K, 0.5, 0.0)
    return h.mesh(f"bloom{seed}", (mat,))


def _pinna(rng, n, w):
    """One side leaf, along +X, 1 long: small leaflets in two rows on a stalk."""
    V, F, K = [], [], []
    k = 0
    for i in range(n):
        u = 0.10 + 0.86 * i / (n - 1)
        ln = w * (0.55 + 1.0 * math.sin(math.pi * min(1, 0.18 + 0.80 * u)))
        for s in (-1, 1):
            a = math.radians(58 - 26 * u) * s
            d = np.array([math.cos(a), math.sin(a), 0.0])
            q = np.array([-d[1], d[0], 0.0])
            o = np.array([u, 0, 0])
            z = np.array([0, 0, 1.0])
            b = ln * 0.24
            V += [o, o + d * ln * 0.45 + q * b + z * ln * 0.05, o + d * ln - z * ln * 0.10, o + d * ln * 0.45 - q * b + z * ln * 0.05]
            F += [(k, k + 1, k + 2, k + 3)]
            K += [0.0, 0.5, 1.0, 0.5]
            k += 4
    return np.array(V), np.array(F), np.array(K)


def frond(seed, mat, pairs=11):
    """A jacaranda leaf, 1 long, along +X, its upper side +Z: a fern of side leaves, bowing a little."""
    rng = np.random.default_rng(seed)
    h = _Heap()
    bow = lambda x: -0.20 * x ** 2.2
    X = np.linspace(0, 1, 6)
    for a, b in zip(X, X[1:]):
        V, F = _rod(np.array([a, 0, bow(a)]), np.array([b, 0, bow(b)]), 0.0075 * (1 - 0.7 * a), 0.0075 * (1 - 0.7 * b))
        h.add(V, F, 0.0, 0.5, 1.0)
    for i in range(pairs):
        u = 0.20 + 0.80 * (i + 0.4) / pairs
        ln = 0.36 * math.sin(math.pi * min(1, 0.16 + 0.74 * u)) + 0.04
        for s in (-1, 1):
            V, F, K = _pinna(rng, 9, 0.17)
            a = math.radians(62 - 30 * u) * s
            c, q = math.cos(a), math.sin(a)
            V = V * ln * (0.92 + 0.16 * rng.random())
            V[:, 2] -= 0.35 * (V[:, 0] ** 2) / max(ln, 1e-3)
            tw = 0.35 * s + rng.normal() * 0.16                      # (each hangs a little on its own)
            V = V @ np.array([[1, 0, 0], [0, math.cos(tw), math.sin(tw)], [0, -math.sin(tw), math.cos(tw)]])
            V = np.stack([V[:, 0] * c - V[:, 1] * q, V[:, 0] * q + V[:, 1] * c, V[:, 2]], 1)
            h.add(V + np.array([u, 0, bow(u)]), F, K, rng.random(), 0.0)
    return h.mesh(f"frond{seed}", (mat,))


def sprig(seed, mat):
    """A piece of a gold leaf as it falls: 10 cm."""
    h = _Heap()
    V, F, K = _pinna(np.random.default_rng(seed), 9, 0.17)
    V = (V - np.array([0.5, 0, 0])) * 0.098
    V[:, 2] -= 3.4 * V[:, 0] ** 2
    h.add(V, F, K, 0.5, 0.0)
    return h.mesh(f"sprig{seed}", (mat,))


def stone(seed, mat):
    rng = np.random.default_rng(seed)
    n, k = 10, 6
    V, F = [], []
    for i in range(k + 1):
        a = math.pi * i / k
        for j in range(n):
            b = 2 * math.pi * j / n
            V.append((math.sin(a) * math.cos(b), 0.78 * math.sin(a) * math.sin(b), 0.52 * math.cos(a)))
    V = np.array(V)
    V *= 1 + 0.10 * np.sin(V @ rng.normal(size=(3, 5)) * 2.1 + rng.random(5) * 6).sum(1, keepdims=True) / 2.2
    F = np.array([(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k) for j in range(n)])
    return L.mesh_from(f"stone{seed}", V * 0.5, F, mats=(mat,))


# --------------------------------------------------------------------------
# surfaces
# --------------------------------------------------------------------------
def thin(m, color, through, amount, normal=None):
    """Something the light comes through: a petal, a leaf."""
    a = m.node("ShaderNodeBsdfDiffuse")
    m.put(a.inputs["Color"], color)
    b = m.node("ShaderNodeBsdfTranslucent")
    m.put(b.inputs["Color"], through)
    x = m.node("ShaderNodeMixShader")
    m.put(x.inputs[0], amount)
    m.nt.links.new(a.outputs[0], x.inputs[1])
    m.nt.links.new(b.outputs[0], x.inputs[2])
    return x.outputs[0]


def _k(m):
    n = m.node("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="k")
    return m.xyz(n.outputs["Vector"])


def petal_mat(name="petal", through=(1.30, 1.05, 1.15)):
    """Violet near the brand's indigo. Deep in the lobes, a lighter throat; no two heads quite the same, and some that the sun has bleached."""
    m = L.Mat(name)
    along, own, stalk = _k(m)
    tone, i = m.attr("tone"), m.attr("id")
    deep, mid, warm = L.K("petal.deep", (0.205, 0.108, 0.54)), L.K("petal.mid", (0.380, 0.232, 0.79)), L.K("petal.warm", (0.530, 0.270, 0.76))
    q = m.add(m.mul(tone, 0.72), m.mul(own, 0.28))
    c = m.mix(m.ramp(q, 0, 1, 0.15, 0.70), deep, mid)
    c = m.mix(m.ramp(q, 0, 1, 0.62, 1.00), c, warm)
    c = m.mix(m.ramp(i, 0, L.K("petal.old", 0.8), 0.66, 1.0), c, L.K("petal.pale", (0.56, 0.42, 0.86)))
    c = m.mix(m.ramp(along, 0.42, 0.0, 0.10, 0.80), c, (0.42, 0.33, 0.74))
    c = m.mix(stalk, c, (0.10, 0.075, 0.050))
    t = m.mix(1.0, c, through, "MULTIPLY")
    sh = thin(m, c, t, m.mixf(stalk, L.K("petal.thin", 0.49), 0.0))
    g = m.node("ShaderNodeBsdfGlossy")               # (waxy: a soft light on every curve)
    m.put(g.inputs["Color"], (1, 1, 1))
    m.put(g.inputs["Roughness"], 0.42)
    x = m.node("ShaderNodeMixShader")
    m.put(x.inputs[0], L.K("petal.wax", 0.04))
    m.nt.links.new(sh, x.inputs[1])
    m.nt.links.new(g.outputs[0], x.inputs[2])
    m.surface(x.outputs[0])
    return m.done()


def leaf_mat(name="leaf"):
    """tone 0 fresh, 0.5 full summer, 1 gold."""
    m = L.Mat(name)
    along, own, stalk = _k(m)
    tone, i = m.attr("tone"), m.attr("id")
    q = m.add(tone, m.mul(m.sub(own, 0.5), 0.10))
    c = m.mix(m.ramp(q, 0, 1, 0.02, 0.42), L.K("leaf.fresh", (0.270, 0.440, 0.045)), L.K("leaf.full", (0.115, 0.255, 0.040)))
    c = m.mix(m.ramp(q, 0, 1, 0.56, 0.80), c, (0.70, 0.56, 0.045))
    c = m.mix(m.ramp(q, 0, 1, 0.78, 1.00), c, L.K("leaf.gold", (0.86, 0.500, 0.045)))
    c = m.mix(1.0, c, m.mix(i, (0.80, 0.80, 0.80), (1.16, 1.16, 1.16)), "MULTIPLY")
    c = m.mix(stalk, c, m.mix(0.5, c, (0.16, 0.12, 0.05)))
    t = m.mix(1.0, c, (1.55, 1.35, 0.75), "MULTIPLY")
    sh = thin(m, c, t, m.mixf(stalk, 0.50, 0.0))
    g = m.node("ShaderNodeBsdfGlossy")
    m.put(g.inputs["Color"], (1, 1, 1))
    m.put(g.inputs["Roughness"], 0.38)
    x = m.node("ShaderNodeMixShader")
    m.put(x.inputs[0], 0.035)
    m.nt.links.new(sh, x.inputs[1])
    m.nt.links.new(g.outputs[0], x.inputs[2])
    m.surface(x.outputs[0])
    return m.done()


def bark_mat(part):
    m = L.Mat("bark." + part)
    uv = m.coord("UV")
    p = os.path.join(TEXD, f"jacaranda_tree_{part}_%s_2k.jpg")
    c = m.image(p % "diff", uv)
    _, r, _ = m.rgb(m.image(p % "arm", uv, data=True))
    n = m.normal_map(m.image(p % "nor_gl", uv, data=True), 1.0)
    h = m.node("ShaderNodeHueSaturation")
    m.put(h.inputs["Saturation"], L.K("bark.sat", 0.64))
    m.put(h.inputs["Value"], L.K("bark.val", 2.50))
    m.put(h.inputs["Color"], c)
    m.bsdf(h.outputs[0], m.ramp(r, 0.55, 0.95), normal=n, spec=0.35)
    return m.done()


def cut_mat(name="bark.cut", light=1.0):
    """Where a limb was taken off, years ago: weathered as dark as the bark."""
    m = L.Mat(name)
    n = m.noise(16, 5, 0.6)
    k = L.K("bark.val", 2.50) / 1.25 * light
    m.bsdf(m.mix(n, (0.055 * k, 0.043 * k, 0.033 * k), (0.125 * k, 0.100 * k, 0.078 * k)), 0.85, spec=0.2)
    return m.done()


def gravel_mat():
    m = L.Mat("gravel")
    i = m.attr("id")
    n = m.noise(30, 4, 0.6)
    c = m.mix(i, (0.30, 0.295, 0.285), (0.64, 0.62, 0.585))
    m.bsdf(m.mix(m.mul(n, 0.5), c, (0.22, 0.215, 0.21)), 0.72, spec=0.4)
    return m.done()


def earth_mat():
    m = L.Mat("earth")
    n = m.noise(26, 6, 0.7)
    m.bsdf(m.mix(n, (0.030, 0.024, 0.018), (0.095, 0.080, 0.064)), 0.95, spec=0.2, normal=m.bump(n, 0.9, 0.012))
    return m.done()


# --------------------------------------------------------------------------
class Tree:
    FALL = 14000             # flowers that come down as the year begins
    GOLD = 9000              # pieces of gold leaf in its autumn
    EASY = 150               # and the few that always do, on a still day

    def __init__(self):
        c = self.c = L.collection("tree")
        Z = np.load(os.path.join(HERE, "data", "tree.npz"))
        self.at = np.array([float(Z["at"][0]), float(Z["at"][1]), FLOOR + 0.035])
        e = self.e = bpy.data.objects.new("tree", None)
        e.location = self.at
        L.link(e, c)
        mats, wood = dict(trunk=bark_mat("trunk"), branch=bark_mat("branches"), cut=cut_mat()), {}
        for k in ("trunk", "branch", "cut"):
            V, F, UV = Z[k + "V"], Z[k + "F"], Z[k + "UV"] * [1, -1] + [0, 1]      # (their picture's first row is the top one)
            if len(F):
                o = wood[k] = L.obj("tree." + k, L.mesh_from("tree." + k, V, F, uvs=UV[F.ravel()], mats=(mats[k],), smooth=k != "cut"), c)
                o.parent = e
        # From the time of Sam's deck on (nothing before 107 s may change): the thick limb that was sawn off beside the bubble goes
        # on, up into the crown, with its own branch on it (sims/tree/limb.py), and the small saw cuts are as dark as the bark.
        self.until, self.later = [wood["cut"], wood["branch"]], []
        Y = np.load(os.path.join(HERE, "data", "limb.npz"))
        for k, m, uv in (("limb", "trunk", Y["limbC"]), ("wood", "branch", Y["woodUV"][Y["woodF"].ravel()])):
            self.later.append(L.obj("tree." + k, L.mesh_from("tree." + k, Y[k + "V"], Y[k + "F"], uvs=uv * [1, -1] + [0, 1], mats=(mats[m],)), c))
        V, F = Z["cutV"], Z["cutF"]
        F = F[np.linalg.norm(V[F].mean(1) - np.array([26.13 - self.at[0], 2.81 - self.at[1], 5.505]), axis=1) > 0.35]
        self.later.append(L.obj("tree.cut.later", L.mesh_from("tree.cut.later", V, F, mats=(cut_mat("bark.cut.later", 0.42),), smooth=False), c))
        # And the long low branch on the far side, whose loose end showed left of the bubble, just where the words stand, is not
        # seen any more (sims/tree/aside.py). It is all still there, wood, flowers and leaves, and so is its shade on the floor.
        X = np.load(os.path.join(HERE, "data", "aside.npz"))
        V, F, UV = Z["branchV"], Z["branchF"], Z["branchUV"] * [1, -1] + [0, 1]
        aside = np.unpackbits(X["faces"], count=len(F)).astype(bool)
        for k, f in (("later", F[~aside]), ("aside", F[aside])):
            q, f = np.unique(f, return_inverse=True)
            self.later.append(L.obj("tree.branch." + k, L.mesh_from("tree.branch." + k, V[q], f.reshape(-1, 3), uvs=UV[q][f.ravel()], mats=(mats["branch"],)), c))
        self.unseen(self.later[-1])
        for o in self.later:
            o.parent = e
        foot, way, flat = (Z[k].astype(float) for k in ("foot", "way", "flat"))
        self.aside, self.instead = np.zeros(len(foot), bool), np.arange(len(foot))
        self.aside[X["places"]], self.instead[X["places"]] = True, X["instead"]
        self.foot = foot
        n = len(foot)
        self.off = Z["off"] if "off" in Z else np.zeros(n, bool)      # (sims/tree/trim.py: places whose limb is gone; they keep their numbers)
        self.petal, self.leaf = petal_mat(), leaf_mat()
        self.panicles, self.leaves = [panicle(40 + k, self.petal) for k in range(3)], [frond(60 + k, self.leaf) for k in range(2)]
        self.heads, self.fronds = [], []
        rng = np.random.default_rng(12)
        self.w, self.has = self.grow(rng, foot, way, flat, self.off)
        # Twice: what lies round the tree in its bed, as it has been from the start (until 107 s this is drawn already:
        # not one flower of it may move), and everything that comes down on the deck.
        self.falls(rng, False)
        self.bed(rng)
        self.deck = DK.Deck()
        self.falls(np.random.default_rng(13), True)
        foot, way, flat = (Y[k].astype(float) for k in ("foot", "way", "flat"))
        self.grow(np.random.default_rng(16), foot, way, flat, np.zeros(len(foot), bool), ".later")
        self.pose(100.0)

    # ------------------------------------------------------------------
    @staticmethod
    def unseen(o):
        """The lens does not see it, nor in anything that mirrors; the light does."""
        o.visible_camera = o.visible_glossy = o.visible_transmission = False

    def cloud(self, name, mesh, tag, aside, **k):
        """
        Copies of one shape. While the deck is there those of the branch that is not seen (`aside`) are left out of it and
        stand in a cloud of their own. For each cloud: the copies, which ones they are, which of them are left out then,
        and whether it is there with the deck only.
        """
        out = []
        for part, j in ((tag, np.arange(len(aside))), (".aside", np.flatnonzero(aside))):
            if len(j):
                cp = L.Copies(name + part, mesh, len(j), self.c)
                cp.ob.parent = self.e
                cp.set(**{a: v[j] for a, v in k.items()})
                if part == ".aside":
                    self.unseen(cp.ob)
                    self.unseen(cp.src)
                out.append((cp, j, aside[j] & (part != ".aside"), bool(part)))
        return out

    def grow(self, rng, foot, way, flat, off, tag=""):
        """
        The flowers and leaves of these places. Each has its own delay in every season, 0..1 (that is given back, with
        which of them flower). `tag`: more of them, by the same rules and measures, for the time of the deck only.
        """
        n = len(foot)
        aside = np.zeros(n, bool) if tag else self.aside
        # --- a place's own delay in every season: from the outside and the top in, and from the left over to the right
        out = foot - np.array([0, 0, 5.0])
        far = np.linalg.norm(out * [1, 1, 1.15], axis=1)
        if not tag:
            self.span = [np.percentile(far, 98), foot[:, 0].min(), np.ptp(foot[:, 0])]
        far = np.clip(far / self.span[0], 0, 1)
        side = (foot[:, 0] - self.span[1]) / self.span[2]
        rnd = rng.random(n)
        w = np.clip(0.42 * (1 - far) + 0.34 * side + 0.24 * rnd, 0, 1)
        if not tag:
            self.span += [w.min(), np.ptp(w)]
        w = np.clip((w - self.span[3]) / self.span[4], 0, 1)
        o = out / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-9)
        wn = way / (np.linalg.norm(way, axis=1, keepdims=True) + 1e-9)

        # --- in flower
        if not tag:
            self.waves = rng.normal(size=(3, 9)) * 1.5, rng.random(9) * 6.283
        patch = np.sin(foot @ self.waves[0] + self.waves[1]).sum(1) / 2.1
        has = rng.random(n) < np.clip(L.K("tree.full", 0.74) + 0.10 * patch, 0.3, 1.0)
        kind = rng.integers(0, 3, n)
        d = 0.28 * wn + 0.42 * o + np.array([0, 0, 0.72]) + rng.normal(size=(n, 3)) * 0.20
        Q = quats(_basis(d, rng.random(n) * 6.283))
        tone = np.clip(0.5 + 0.20 * patch + rng.normal(size=n) * 0.17, 0, 1)
        size = L.K("tree.head", 1.12) * (0.78 + 0.50 * rng.random(n)) * ~off
        for k in range(3):
            i = np.nonzero(has & (kind == k))[0]
            for cp, j, gone, later in self.cloud(f"tree.heads{k}", self.panicles[k], tag, aside[i], pos=foot[i] + 0.25 * way[i], rot=Q[i], tone=tone[i], id=rng.random(len(i)), size=np.repeat(size[i, None], 3, 1)):
                self.heads.append((cp, w[i[j]], size[i[j]], gone, later))

        # --- in leaf
        up = np.where(flat[:, 2:3] < 0, -flat, flat) + np.array([0, 0, 0.55])
        X = wn + rng.normal(size=(n, 3)) * 0.12 + np.array([0, 0, -0.10])
        X /= np.linalg.norm(X, axis=1, keepdims=True)
        Y = np.cross(up, X)
        Y /= np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9
        Q = quats(np.stack([X, Y, np.cross(X, Y)], -1))
        lk = rng.integers(0, 2, n)
        lsize = np.clip(np.linalg.norm(way, axis=1), 0.17, 0.40) * L.K("tree.leaf", 0.86) * ~off
        for k in range(2):
            i = np.nonzero(lk == k)[0]
            both = self.cloud(f"tree.fronds{k}", self.leaves[k], tag, aside[i], pos=foot[i], rot=Q[i], id=rng.random(len(i)), size=np.zeros((len(i), 3)))
            r = rng.random(len(i))
            for cp, j, gone, later in both:
                self.fronds.append((cp, w[i[j]], r[j], lsize[i[j]], gone, later))
        return w, has

    # ------------------------------------------------------------------
    def bed(self, rng):
        """A low round of porcelain, gravel in it, and the tree out of that."""
        r, h, w = BED_R, BED_H, 0.15
        q = 0.045
        a = np.linspace(0, math.pi / 2, 7)
        prof = [(r, -0.05), (r, h - q)] + [(r - q + q * math.cos(v), h - q + q * math.sin(v)) for v in a[1:]] + [(r - w + q * 0.6 - q * 0.6 * math.sin(v), h - q * 0.6 + q * 0.6 * math.cos(v)) for v in a] + [(r - w, 0.05)]
        k = self.kerb = L.obj("tree.kerb", L.lathe("tree.kerb", prof, 160, mats=(NL.porcelain("nl.kerb"),)), self.c)
        k.location = (self.at[0], self.at[1], FLOOR)
        me = L.lathe("tree.earth", [(1e-3, 0.128), (0.5, 0.124), (r - w + 0.01, 0.110)], 96, mats=(earth_mat(),))
        k = L.obj("tree.earth", me, self.c)
        k.location = (self.at[0], self.at[1], FLOOR)
        g = gravel_mat()
        for j in range(3):
            n = 1300
            rad = (r - w - 0.02) * np.sqrt(rng.random(n))
            th = rng.random(n) * 6.283
            s = 0.016 + 0.030 * rng.random(n) ** 2.2
            p = np.stack([self.at[0] + rad * np.cos(th), self.at[1] + rad * np.sin(th), FLOOR + 0.118 + 0.10 * s], 1)
            cp = L.Copies(f"tree.gravel{j}", stone(j, g), n, self.c)
            cp.set(pos=p, rot=L.quat_mul(L.quat_axis(np.tile([0, 0, 1.0], (n, 1)), rng.random(n) * 6.283), L.quat_axis(rng.normal(size=(n, 3)), rng.normal(size=n) * 0.35)), id=rng.random(n), size=np.repeat(s[:, None], 3, 1))

    # ------------------------------------------------------------------
    def floor_z(self, P, deck):
        """How high the ground is at (x, y): the floor, the boards of the deck, its bench, the gravel round the trunk; or -1 where nothing may lie. (Without the deck: the floor, the kerb, the gravel.)"""
        x, y = P[:, 0], P[:, 1]
        r = np.hypot(x - self.at[0], y - self.at[1])
        z = np.full(len(P), FLOOR + 0.010)
        if not deck:
            z = np.where(r < BED_R - 0.15, FLOOR + 0.150, z)
            z = np.where((r >= BED_R - 0.17) & (r < BED_R + 0.02), -1.0, z)          # (not on the kerb's edge)
            return np.where(r < 0.55, -1.0, z)
        z = np.where(DK.eight(x, y) < DK.RI, FLOOR + 0.150, z)
        d = DK.ground(x, y)
        z = np.where(np.isnan(d), z, np.where(d < 0, -1.0, d + 0.008))
        return np.where(r < 0.55, -1.0, z)

    def way_free(self, A, B):
        """Does something falling from A to B miss the line, the jobs on it and the bubble?"""
        ok = np.ones(len(A), bool)
        for u in np.linspace(0, 1, 40):
            P = A + (B - A) * u
            x, y, z = P.T
            dy = y - NL.LINE_Y - NL.WIDE / 2
            d = np.where(x < NL.X1, np.abs(np.abs(dy) - NL.WIDE / 2), np.abs(np.hypot((x - NL.X1) * 0.93, dy) - NL.WIDE / 2))
            ok &= ~((d < 0.42) & (z > 3.2) & (z < 4.0) & (x < NL.X1 + 3.4))
            ok &= ~((np.abs(x - NL.SAY2_X) < 1.95) & (np.abs(y - NL.SAY2_Y) < 0.30) & (z < 7.2))
        return ok

    def drops(self, n, src, rng, wind, spread, deck):
        """n starting places (in the world) out of `src`, and where each comes to lie."""
        A, B, I = [], [], []
        while sum(len(a) for a in A) < n:
            i = rng.choice(src, n)
            a = self.at + self.foot[i] + rng.normal(size=(n, 3)) * 0.06
            f = (a[:, 2:3] - FLOOR) / 8.0
            b = a + np.array([*wind, 0.0]) * f + rng.normal(size=(n, 3)) * [spread, spread, 0] * np.sqrt(f)
            b[:, 2] = self.floor_z(b, deck)
            ok = (b[:, 2] > 0) & self.way_free(a, b)
            A.append(a[ok]), B.append(b[ok]), I.append(i[ok])
        A, B, I = np.concatenate(A)[:n], np.concatenate(B)[:n], np.concatenate(I)[:n]
        # (Out of a limb that is gone nothing falls: those take the way of another.)
        no, yes = np.flatnonzero(self.off[I]), np.flatnonzero(~self.off[I])
        k = yes[np.arange(len(no)) * 7919 % len(yes)]
        A[no], B[no], I[no] = A[k], B[k], I[k]
        if deck:
            # (And what would fall out of the branch that is not seen falls from the nearest twig that is, to the same place.)
            m = np.flatnonzero(self.aside[I])
            j = self.instead[I[m]]
            A[m] += self.foot[j] - self.foot[I[m]]
            I[m] = j
            m = m[~self.way_free(A[m], B[m])]                        # (the few that would then meet the bubble or the line: as another)
            k = np.setdiff1d(np.arange(n), m)[:len(m)]
            A[m], B[m], I[m] = A[k], B[k], I[k]
        return A, B, I

    @staticmethod
    def fewer(B, rng, near, far, beside):
        """Which of the things that come to lie at B there are at all: on the deck a share of `near` by the trunk and of `far` at its edge, on the floor a share of `beside`."""
        e = DK.eight(B[:, 0], B[:, 1])
        share = far + (near - far) * np.exp(-((np.maximum(e - DK.RO, 0) / 0.62) ** 2))
        return rng.random(len(B)) < np.where(e < DK.RI, near, np.where(B[:, 2] > FLOOR + 0.16, share, beside))

    @staticmethod
    def gust(B, u, rng):
        """The wind that clears the deck comes along the boards, from the left: when it gets to what lies at B, and how it takes it."""
        n = len(B)
        return dict(go=when(u) + 0.065 * np.clip(B[:, 0] - DK.X0, -4, 9) + 0.22 * rng.random(n) ** 1.5, v=5.0 + 2.6 * rng.random(n), dy=rng.normal(size=n) * 0.07, hop=0.05 + 0.15 * rng.random(n) ** 2, beat=5.0 + 4.0 * rng.random(n))

    @staticmethod
    def blown(P, q, z, t, f):
        """And off it goes: along the boards in small hops, round the trunk, over the far edge and out of the picture."""
        w = f["wind"]
        s = t - np.maximum(w["go"], f["t0"] + f["D"] + 0.06)
        m = np.flatnonzero((s > 0) & (z > 0))
        if not len(m):
            return P, q, z
        s, a, p = s[m], 0.22, P[m].copy()
        far = w["v"][m] * (s - a * (1 - np.exp(-s / a)))
        x0, y0 = p[:, 0].copy(), p[:, 1].copy()
        x, y = x0 + far, y0 + w["dy"][m] * far
        # (Round the trunk.)
        d = y0 - DK.EYE[1]
        aside = np.maximum(0.42 - np.abs(d), 0) * np.where(d < 0, -1, 1) * step(x, DK.EYE[0] - 1.0, DK.EYE[0] - 0.25) * (x0 < DK.EYE[0] - 0.2)
        ground = lambda x: DK.HIGH * step(x, DK.X0 - 0.5, DK.X0) * (1 - step(x, DK.X1, DK.X1 + 0.55)) * ((y0 > DK.Y0) & (y0 < DK.Y1))
        up = step(far, 0.0, 0.35)
        p[:, 0], p[:, 1] = x, y + aside
        p[:, 2] = np.maximum(p[:, 2] + ground(x) - ground(x0), FLOOR + ground(x) + 0.008) + w["hop"][m] * up * np.abs(np.sin(w["beat"][m] * s)) + 0.012 * up
        P, q, z = P.copy(), q.copy(), z.copy()
        P[m] = p
        q[m] = L.quat_mul(L.quat_mul(L.quat_axis(np.tile([0, 0, 1.0], (len(m), 1)), 2.4 * w["dy"][m] / 0.07 * s), L.quat_axis(np.tile([0, 1.0, 0], (len(m), 1)), w["v"][m] * 2.2 * (s - a * (1 - np.exp(-s / a))))), q[m])
        z[m] *= 1 - step(x, DK.X1 + 2.6, DK.X1 + 4.2)
        return P, q, z

    def falls(self, rng, deck):
        """What comes down, and what lies. Without the deck only the last two are ever seen; the first two are worked out all the same, or the chance in the others would be another."""
        c, tag = self.c, ".deck" if deck else ""
        has = np.nonzero(self.has)[0]
        lie = lambda n: L.quat_mul(L.quat_axis(np.tile([0, 0, 1.0], (n, 1)), rng.random(n) * 6.283), L.quat_axis(np.tile([0, 1.0, 0], (n, 1)), np.radians(rng.normal(size=n) * 14 + 84)))
        # 1. The flowers, as the year begins.
        n = self.FALL
        A, B, i = self.drops(n, has, rng, (0.7, -0.5), 0.75, deck)
        t0 = when(self.u_drop(self.w[i])) + 0.10 * rng.random(n)
        self.f1 = dict(A=A, B=B, t0=t0, D=0.55 + 0.070 * (A[:, 2] - B[:, 2]) + 0.30 * rng.random(n), q1=lie(n), ax=rng.normal(size=(n, 3)), om=rng.normal(size=n) * 7, ph=rng.random(n) * 6.283, r=0.10 + 0.22 * rng.random(n), s=0.85 + 0.40 * rng.random(n),
                       off=when(0.30 + 0.16 * rng.random(n)))
        k = dict(tone=np.clip(0.5 + rng.normal(size=n) * 0.2, 0, 1), id=rng.random(n))
        if deck:
            self.f1.update(s=self.f1["s"] * self.fewer(B, rng, 0.60, 0.24, 0.20), D=0.40 + 0.052 * (A[:, 2] - B[:, 2]) + 0.22 * rng.random(n), off=np.full(n, 1e9), wind=self.gust(B, 0.42, rng))
            self.c1 = L.Copies("tree.fall", bloom(1, self.petal), n, c)
            self.c1.set(**k)
        # 2. The gold.
        n = self.GOLD
        A, B, i = self.drops(n, np.arange(len(self.foot)), rng, (1.1, -0.4), 0.9, deck)
        t0 = when(self.u_gold(self.w[i])) + 0.10 * rng.random(n)
        flat = L.quat_mul(L.quat_axis(np.tile([0, 0, 1.0], (n, 1)), rng.random(n) * 6.283), L.quat_axis(rng.normal(size=(n, 3)) * [1, 1, 0.01], np.radians(rng.normal(size=n) * 9)))
        self.f2 = dict(A=A, B=B, t0=t0, D=0.42 + 0.050 * (A[:, 2] - B[:, 2]) + 0.28 * rng.random(n), q1=flat, ax=rng.normal(size=(n, 3)), om=rng.normal(size=n) * 6, ph=rng.random(n) * 6.283, r=0.16 + 0.30 * rng.random(n), s=0.80 + 0.55 * rng.random(n),
                       off=when(0.86 + 0.09 * rng.random(n)))
        k = dict(tone=0.80 + 0.20 * rng.random(n), id=rng.random(n))
        if deck:
            self.f2.update(s=self.f2["s"] * self.fewer(B, rng, 0.60, 0.38, 0.24), D=0.34 + 0.042 * (A[:, 2] - B[:, 2]) + 0.22 * rng.random(n), off=np.full(n, 1e9), wind=self.gust(B, 0.82, rng))
            self.c2 = L.Copies("tree.goldfall", sprig(2, self.leaf), n, c)
            self.c2.set(**k)
        # 3. What lies round it while it is in flower: before the year, and again after it.
        n = 5200
        A, B, i = self.drops(n, has, rng, (0.35, -0.25), 0.55, deck)
        c3 = L.Copies("tree.carpet" + tag, bloom(3, self.petal), n, c)
        q3 = lie(n)
        c3.set(pos=B, rot=q3, tone=np.clip(0.42 + rng.normal(size=n) * 0.22, 0, 1), id=rng.random(n))
        s3, o3 = 0.85 + 0.40 * rng.random(n), rng.random(n)
        if deck:
            # (What lies on the deck as the job is done; the first wind takes it. When the tree is in flower again some come down
            # beside the deck and by the trunk; the boards themselves stay clear, for the oil.)
            on = (B[:, 2] > FLOOR + 0.16)
            self.f3 = dict(A=A, B=B, t0=np.full(n, -99.0), D=np.ones(n), q1=q3, s=s3 * self.fewer(B, rng, 0.50, 0.16, 0.34), wind=self.gust(B, 0.41, rng))
            self.f4 = dict(A=A, B=B, t0=when(0.90) + 1.0 * rng.random(n), D=0.55 + 0.070 * (A[:, 2] - B[:, 2]) + 0.30 * rng.random(n), q1=q3, ax=rng.normal(size=(n, 3)), om=rng.normal(size=n) * 7, ph=rng.random(n) * 6.283,
                           r=0.10 + 0.22 * rng.random(n), s=s3 * ~on * self.fewer(B, rng, 0.45, 0.0, 0.30), off=np.full(n, 1e9))
        # 4. The one or two that always come down, at the pace they really do.
        n, k = self.EASY, 14
        A, B, i = self.drops(n * k, has, rng, (0.5, -0.35), 0.5, deck)
        easy = dict(A=A.reshape(n, k, 3), B=B.reshape(n, k, 3), T=11.0 + 5.0 * rng.random(n), ph=rng.random(n), ax=rng.normal(size=(n, 3)), q1=lie(n), s=0.90 + 0.35 * rng.random(n), r=0.10 + 0.16 * rng.random(n))
        c4 = L.Copies("tree.easy" + tag, bloom(4, self.petal), n, c)
        c4.set(tone=np.clip(0.5 + rng.normal(size=n) * 0.2, 0, 1), id=rng.random(n))
        self.lying = {**getattr(self, "lying", {}), deck: (c3, s3, o3, c4, easy)}

    # --- the seasons, for a place whose delay is w ------------------------------------
    # (Down on the deck, where the lens is: flowers until 0.43, clear boards in green shade, gold from 0.60 to 0.82, clear again.)
    u_drop = staticmethod(lambda w: 0.015 + 0.130 * w)
    u_leaf = staticmethod(lambda w: 0.130 + 0.130 * w)
    u_turn = staticmethod(lambda w: 0.340 + 0.090 * w)
    u_gold = staticmethod(lambda w: 0.500 + 0.100 * w)
    u_back = staticmethod(lambda w: 0.800 + 0.110 * w)

    @staticmethod
    def path(f, t):
        """Where falling things are: (place, turn, size)."""
        u = (t - f["t0"]) / f["D"]
        s = np.clip(u, 0, 1)
        a = 0.14
        h = (s - a * (1 - np.exp(-s / a))) / (1 - a * (1 - math.exp(-1 / a)))
        P = f["A"] + (f["B"] - f["A"]) * h[:, None]
        w = np.sin(np.pi * s) ** 0.7 * f["r"]
        g = f["ph"] + 5.2 * (t - f["t0"])
        P[:, 0] += w * np.cos(g)
        P[:, 1] += w * np.sin(g)
        q = L.quat_axis(f["ax"], f["ph"] + f["om"] * (t - f["t0"]))
        k = step(s, 0.90, 1.0)
        on = k > 0
        if on.any():
            q[on] = L.slerp(q[on], f["q1"][on], k[on])
        z = f["s"] * (u > 0) * (1 - step(t, f["off"], f["off"] + 0.22))
        return P, q, z

    def pose(self, t):
        self.deck.pose(t)
        deck = bool(DK.ON <= t < DK.OFF)
        for o in (self.kerb, *self.until):
            o.hide_render = deck
        for o in self.later:
            o.hide_render = not deck
        u = year(t)
        t = float(when(u)) if L.K("tree.y", None) is not None else float(t)
        # In flower.
        for cp, w, s, gone, later in self.heads:
            a = self.u_drop(w)
            b = self.u_back(w)
            k = 1 - step(u, a, a + 0.045)
            v = np.clip((u - b) / 0.075, 0, 1)
            k = k + np.where(v > 0, 1 - (1 - v) ** 2.4 * np.cos(v * 1.4), 0)
            k = np.where((k < 0.02) | (gone & deck), 0, k)
            on = bool((k > 0).any()) and (deck or not later)
            cp.ob.hide_render = not on
            if on:
                cp.set(size=np.repeat((s * k)[:, None], 3, 1))
        # In leaf.
        for cp, w, r, size, gone, later in self.fronds:
            a, b, g = self.u_leaf(w), self.u_gold(w), self.u_turn(w)
            v = np.clip((u - a) / 0.115, 0, 1)
            k = (1 - (1 - v) ** 2.2) * (1 - step(u, b, b + 0.03))
            k = np.where((k < 0.03) | (gone & deck), 0, k)
            on = bool((k > 0).any()) and (deck or not later)
            cp.ob.hide_render = not on
            if on:
                cp.set(size=np.repeat((size * k * (0.88 + 0.30 * r))[:, None], 3, 1), tone=np.clip(0.50 * step(u, a + 0.04, a + 0.20) + 0.50 * step(u, g, g + 0.11) + 0.10 * (r - 0.5), 0, 1))
        # Coming down, and lying.
        for f, cp in ((self.f1, self.c1), (self.f2, self.c2)):
            on = deck and f["t0"].min() < t < f["wind"]["go"].max() + 3.0
            cp.ob.hide_render = not on
            if on:
                P, q, z = self.blown(*self.path(f, t), t, f)
                cp.set(pos=P, rot=q, size=np.repeat(z[:, None], 3, 1))
        for q in self.lying[not deck][0], self.lying[not deck][3]:
            q.ob.hide_render = True
        c3, s3, o3, c4, f = self.lying[deck]
        if not deck:
            z = s3 * (1 - step(u, 0.30 + 0.14 * o3, 0.33 + 0.14 * o3) + step(u, 0.93 + 0.05 * o3, 0.96 + 0.04 * o3) * 0.8)
            c3.ob.hide_render = not (z > 0.01).any()
            c3.set(size=np.repeat(z[:, None], 3, 1))
        else:
            P, q, z = self.blown(self.f3["B"], self.f3["q1"], self.f3["s"], t, self.f3) if u < 0.7 else self.path(self.f4, t)
            c3.ob.hide_render = not (z > 0.01).any()
            c3.set(pos=P, rot=q, size=np.repeat(z[:, None], 3, 1))
        # The few on a still day (none while the year flies).
        x = t / f["T"] + f["ph"]
        c = np.floor(x).astype(int) % f["A"].shape[1]
        s = (x - np.floor(x)) * f["T"]
        j = np.arange(len(c))
        A, B = f["A"][j, c], f["B"][j, c]
        D = (A[:, 2] - B[:, 2]) / 1.15
        h = np.clip(s / D, 0, 1)
        P = A + (B - A) * h[:, None]
        w = np.sin(np.pi * h) ** 0.6 * f["r"]
        P[:, 0] += w * np.cos(3.1 * s + f["ph"] * 40)
        P[:, 1] += w * np.sin(3.1 * s + f["ph"] * 40)
        q = L.quat_mul(L.quat_axis(np.tile([0, 0, 1.0], (len(s), 1)), 4.2 * s * np.sign(f["ph"] - 0.5)), L.quat_axis(f["ax"], 0.9 + 0.35 * np.sin(2.3 * s)))
        k = step(h, 0.96, 1.0)
        q = np.where((k > 0)[:, None], L.slerp(q, f["q1"], k), q)
        z = f["s"] * (1 - step(s, f["T"] - 0.5, f["T"])) * (1 - step(u, 0.0, 0.04) + (step(u, 0.97, 1.0) if not deck else (t - s > when(0.95))))
        c4.set(pos=P, rot=q, size=np.repeat(z[:, None], 3, 1))
        c4.ob.hide_render = not (z > 0.01).any()

    def show(self, on):
        self.c.hide_render = self.c.hide_viewport = not on
        if not on:
            self.deck.show(False)
