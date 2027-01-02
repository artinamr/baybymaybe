"""
THE THREE PRESSES: "You type the same details three times."

Each is a pair of cast-iron portals, front and back, with the line running
between them. In the round window a flywheel turns that never stops. A clutch
lends the crank one turn of it; the crank's rod drives a yoke down behind the
name plate; the yoke's two racks spin two pinions on a rocker shaft; and the
die, which has been standing up facing us with its type freshly inked, folds
over on that shaft like the type bar of a typewriter and strikes the job
against the anvil. A spring under the yoke takes up the overrun, the yoke's
nuts pull it off again. Nothing is keyed: `pose(t)` works the whole linkage
out from the crank, and `check(t)` proves that every joint is closed.

    p = Presses(); p.pose(t); p.show(True); p.light(1.0)
    dz, rock = hop(t, x)              what a tile standing at x does (metres, radians about Y)
    rattle(old, t)                    does it to every tile on an OldLine
    m = sam_face_material(); set_sam_print(m, *sam_print(t))

x is measured from a press's own middle; y and z are the hall's.
"""
import hashlib
import inspect
import math
import os
import re
from functools import lru_cache

import bpy
import numpy as np
from mathutils import Matrix

import lib as L
import mats as M
import tile as TL
import timeline as TM
from lib import Rx, Ry, Rz, S, T

DATA = os.path.join(L.HERE, "data")
TEX = os.path.join(L.HERE, "tex")

# --------------------------------------------------------------------------
# where everything is (metres)
# --------------------------------------------------------------------------
DECK = TM.DECK
FY, RY = -0.20, 1.70          # the two portals' middle planes
ZC = 5.75                     # the main shaft, the window's middle
RO, RW = 1.62, 1.27           # the arch, outside and inside
OPEN_W, OPEN_B, OPEN_T = 1.22, 1.42, 3.62  # the lower opening
PLATE_Z = 3.93                # the name plate's middle
COLX = 1.44                   # the columns' middle
SIDE_Z = 3.06                 # the bosses for the lamp and the hand wheel
PY, PZ = 0.47, 2.95           # the rocker shaft: the die folds about it
RP = 0.150                    # its pinions, at the pitch line
NT = 20                       # their teeth
RX = 0.61                     # where the racks run
FACE = 0.246                  # from the shaft to the die's type
CY = 0.27                     # the plane the crank, its rod and the yoke work in
LROD = 1.15                   # the rod, eye to eye
DRUM = (0.05, 3.769, 0.09)    # the ink drum (y, z, radius)
ROLL_R = 0.07                 # the form roller
WHEEL_Y, WHEEL_R = 1.10, 1.23
JACK_Y = 2.2                  # the cross shaft behind, under the line shaft
PULLEY_X, PULLEY_R, SHAFT_R = -1.92, 0.55, 0.36
SHAFT_Z = 7.2
BRIDGE_Z = 3.95               # the iron between the portals, behind the name plate
WIN_X, WIN_Y, WIN_BAY = (-6.0, 40.0), -15.0, 5.2  # the front windows the enamel sees


# --------------------------------------------------------------------------
# geometry in arrays: points, faces, and for every corner of every face its
# true normal, how worn it is (an outside edge) and how sheltered (an inside one)
# --------------------------------------------------------------------------
class Geo:
    __slots__ = ("V", "lo", "n", "N", "A", "UV", "mi", "mats")

    def __init__(self, V, lo, n, N, A=None, UV=None, mi=None, mats=()):
        self.V = np.asarray(V, np.float32).reshape(-1, 3)
        self.lo = np.asarray(lo, np.int32).ravel()
        self.n = np.asarray(n, np.int32).ravel()
        self.N = np.asarray(N, np.float32).reshape(-1, 3)
        k = len(self.lo)
        self.A = np.zeros((k, 2), np.float32) if A is None else np.asarray(A, np.float32).reshape(-1, 2)
        self.UV = np.zeros((k, 2), np.float32) if UV is None else np.asarray(UV, np.float32).reshape(-1, 2)
        self.mi = np.zeros(len(self.n), np.int32) if mi is None else np.asarray(mi, np.int32).ravel()
        self.mats = list(mats)

    def at(self, *Ms):
        Q = np.eye(4)
        for m in Ms:
            Q = Q @ np.array(m)
        R = Q[:3, :3]
        V = self.V @ R.T + Q[:3, 3]
        N = self.N @ np.linalg.inv(R)
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        g = Geo(V, self.lo, self.n, N, self.A, self.UV, self.mi, self.mats)
        return g.turned() if np.linalg.det(R) < 0 else g

    def turned(self):
        """The same faces, wound the other way."""
        st = np.concatenate([[0], np.cumsum(self.n)[:-1]])
        k = np.repeat(st, self.n)
        i = np.arange(len(self.lo)) - k
        p = k + np.repeat(self.n, self.n) - 1 - i
        return Geo(self.V, self.lo[p], self.n, self.N[p], self.A[p], self.UV[p], self.mi, self.mats)

    def of(self, mat):
        return Geo(self.V, self.lo, self.n, self.N, self.A, self.UV, np.zeros(len(self.n), np.int32), [mat])

    def tris(self):
        return int((self.n - 2).sum())

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(self.V))
        me.vertices.foreach_set("co", self.V.ravel())
        me.loops.add(len(self.lo))
        me.loops.foreach_set("vertex_index", self.lo)
        me.polygons.add(len(self.n))
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(self.n)[:-1]]).astype(np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(self.n), bool))
        me.polygons.foreach_set("material_index", self.mi)
        for m in self.mats:
            me.materials.append(m)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", self.UV.ravel())
        for i, k in enumerate(("wear", "cave")):
            me.attributes.new(k, "FLOAT", "CORNER").data.foreach_set("value", self.A[:, i].copy())
        me.attributes.new("custom_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", self.N.ravel())
        me.update(calc_edges=True)
        return me


def join(parts):
    """Many into one. Each part a Geo, or (Geo, matrix), or (Geo, matrix, material)."""
    gs = []
    for p in parts:
        if isinstance(p, tuple):
            g = p[0].at(p[1])
            if len(p) > 2 and p[2] is not None:
                g = g.of(p[2])
        else:
            g = p
        gs.append(g)
    mats, mi, o, lo = [], [], 0, []
    for g in gs:
        r = []
        for m in g.mats:
            if m not in mats:
                mats.append(m)
            r.append(mats.index(m))
        mi.append(np.asarray(r or [0], np.int32)[np.minimum(g.mi, max(len(r) - 1, 0))])
        lo.append(g.lo + o)
        o += len(g.V)
    return Geo(np.concatenate([g.V for g in gs]), np.concatenate(lo), np.concatenate([g.n for g in gs]), np.concatenate([g.N for g in gs]),
               np.concatenate([g.A for g in gs]), np.concatenate([g.UV for g in gs]), np.concatenate(mi), mats)


def take(me, mat=None, angle=35):
    """A Blender mesh as a Geo (its corners as they are shaded)."""
    if angle:
        L.autosmooth(me, angle)
    k, l, f = len(me.vertices), len(me.loops), len(me.polygons)
    V, lo, st = np.zeros(k * 3, np.float32), np.zeros(l, np.int32), np.zeros(f, np.int32)
    me.vertices.foreach_get("co", V)
    me.loops.foreach_get("vertex_index", lo)
    me.polygons.foreach_get("loop_start", st)
    N = np.zeros(l * 3, np.float32)
    me.corner_normals.foreach_get("vector", N)
    mi = np.zeros(f, np.int32)
    me.polygons.foreach_get("material_index", mi)
    n = np.diff(np.concatenate([st, [l]]))
    g = Geo(V, lo, n, N, None, None, mi, [m for m in me.materials])
    bpy.data.meshes.remove(me)
    return g.of(mat) if mat is not None else g


# --------------------------------------------------------------------------
# the lathe, the plate, the nut
# --------------------------------------------------------------------------
def eased(pts, r=0.004, k=3):
    """
    A profile with each corner turned to a radius (one number, or one a point;
    0 leaves it sharp). Returns points, normals, wear, cave.
    """
    P = np.asarray(pts, float)
    m = len(P)
    rr = np.full(m, r, float) if np.isscalar(r) else np.asarray(r, float)
    out, nor, we, ca = [], [], [], []
    d = np.diff(P, axis=0)
    ln = np.linalg.norm(d, axis=1)
    d = d / np.maximum(ln, 1e-9)[:, None]
    nn = np.stack([d[:, 1], -d[:, 0]], 1)
    out.append(P[0]); nor.append(nn[0]); we.append(0); ca.append(0)
    for i in range(1, m - 1):
        a, b = d[i - 1], d[i]
        cr = a[0] * b[1] - a[1] * b[0]
        th = math.atan2(cr, float(np.dot(a, b)))
        if abs(th) < 1e-4:
            continue
        if rr[i] <= 0:
            for q in (nn[i - 1], nn[i]):
                out.append(P[i]); nor.append(q); we.append(0); ca.append(0)
            continue
        t = min(rr[i] * math.tan(abs(th) / 2), 0.48 * ln[i - 1], 0.48 * ln[i])
        R = t / math.tan(abs(th) / 2)
        sg = 1 if th > 0 else -1
        c = P[i] - a * t - sg * R * nn[i - 1]
        seg = max(1, int(math.ceil(abs(th) / (math.pi / 2) * k)))
        for j in range(seg + 1):
            q = th * j / seg
            v = np.array([nn[i - 1][0] * math.cos(q) - nn[i - 1][1] * math.sin(q), nn[i - 1][0] * math.sin(q) + nn[i - 1][1] * math.cos(q)])
            out.append(c + sg * R * v); nor.append(v)
            e = math.sin(math.pi * (j + 0.5) / (seg + 1))
            we.append(e if sg > 0 else 0); ca.append(0 if sg > 0 else e)
    out.append(P[-1]); nor.append(nn[-1]); we.append(0); ca.append(0)
    return np.array(out), np.array(nor), np.array(we), np.array(ca)


def turn(pts, r=0.004, seg=48, axis="Z", mat=None, k=5):
    """Turned on the lathe: a profile [(radius, height)...] from the bottom of the axis, out, up and back in."""
    P, Nn, we, ca = eased(pts, r, k)
    m = len(P)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    V = np.stack([(P[:, 0:1] * c), (P[:, 0:1] * s), np.repeat(P[:, 1:2], seg, 1)], -1).reshape(-1, 3)
    N = np.stack([(Nn[:, 0:1] * c), (Nn[:, 0:1] * s), np.repeat(Nn[:, 1:2], seg, 1)], -1).reshape(-1, 3)
    keep = [i for i in range(m - 1) if np.linalg.norm(P[i + 1] - P[i]) > 1e-7]
    i, j = np.meshgrid(np.array(keep), np.arange(seg), indexing="ij")
    i, j = i.ravel(), j.ravel()
    j2 = (j + 1) % seg
    F = np.stack([i * seg + j, i * seg + j2, (i + 1) * seg + j2, (i + 1) * seg + j], 1)
    lo = F.ravel()
    A = np.stack([np.repeat(we, seg), np.repeat(ca, seg)], 1)[lo]
    u = np.stack([j, j + 1, j + 1, j], 1).ravel() / seg
    v = np.stack([i, i, i + 1, i + 1], 1).ravel() / max(m - 1, 1)
    if axis == "X":
        V, N = V[:, [2, 0, 1]], N[:, [2, 0, 1]]
    elif axis == "Y":
        V, N = V[:, [1, 2, 0]], N[:, [1, 2, 0]]
    return Geo(V, lo, np.full(len(F), 4), N[lo], A, np.stack([u, v], 1), None, [mat] if mat else [])


def flatbar(outline, d, e=0.006, k=3, mat=None, uvbox=None):
    """
    A plate cut to an outline in XZ, d thick in Y, its edges eased to e. The
    front looks to -Y; its uv runs 0..1 over uvbox (width, height).
    """
    O = np.asarray(outline, float)
    n = len(O)
    q = np.roll(O, -1, 0)
    if np.sum(O[:, 0] * q[:, 1] - q[:, 0] * O[:, 1]) < 0:
        O = O[::-1]
    t = np.roll(O, -1, 0) - np.roll(O, 1, 0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    nr = np.stack([t[:, 1], -t[:, 0]], 1)
    e = min(e, d / 2 - 1e-5)
    rings = []
    for j in range(k + 1):
        a = math.pi / 2 * j / k
        rings.append((e * (1 - math.sin(a)), -d / 2 + e * (1 - math.cos(a)), math.sin(a), -math.cos(a), math.sin(math.pi * (j + 0.5) / (k + 1))))
    rings += [(i, -y, s, -c, w) for i, y, s, c, w in reversed(rings)]
    V, N, A = [], [], []
    for ins, y, s, c, w in rings:
        q = O - nr * ins
        V.append(np.stack([q[:, 0], np.full(n, y), q[:, 1]], 1))
        N.append(np.stack([nr[:, 0] * s, np.full(n, c), nr[:, 1] * s], 1))
        A.append(np.tile([w, 0.0], (n, 1)))
    V, N, A = np.concatenate(V), np.concatenate(N), np.concatenate(A)
    R = len(rings)
    i, j = np.meshgrid(np.arange(R - 1), np.arange(n), indexing="ij")
    i, j = i.ravel(), j.ravel()
    j2 = (j + 1) % n
    F = np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + j2, i * n + j2], 1)
    lo = np.concatenate([F.ravel(), np.arange(n), ((R - 1) * n + np.arange(n))[::-1]])
    NL, AL = N[lo], A[lo]
    NL[-2 * n:-n], NL[-n:], AL[-2 * n:] = (0, -1, 0), (0, 1, 0), 0
    w, h = uvbox or (np.ptp(O[:, 0]), np.ptp(O[:, 1]))
    UV = np.stack([V[lo, 0] / w + 0.5, V[lo, 2] / h + 0.5], 1)
    return Geo(V, lo, np.concatenate([np.full(len(F), 4), [n, n]]), NL, AL, UV, None, [mat] if mat else [])


def plate(w, h, d, r=0.02, e=0.006, seg=6, mat=None):
    """A rounded plate, centred, its face to -Y."""
    return flatbar(L.rounded_rect(w, h, max(r, 1e-4), seg), d, e, 3, mat, (w, h))


def nut(af, h, mat, seg=30):
    """A hexagon nut or bolt head, sat on the XY plane, its corners turned off at 30 degrees."""
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False) + math.pi / seg * 0
    R = af / 2 / np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
    r0 = af / 2 * 0.94
    zt = h - (R - r0) * math.tan(math.radians(30))
    ring = lambda q, z: np.stack([q * np.cos(a), q * np.sin(a), np.broadcast_to(z, a.shape)], 1)
    V = np.concatenate([ring(R, 0.0), ring(R, zt), ring(np.full(seg, r0), h), [[0, 0, h]]])
    F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(2) for j in range(seg)]
    F += [(2 * seg + j, 2 * seg + (j + 1) % seg, 3 * seg) for j in range(seg)]
    me = L.mesh_from("nut", V, F, None, True)
    return take(me, mat, 24)


def stud(af, mat, washer=None, th=None, tall=1.0):
    """A nut on its washer with the end of its stud showing."""
    h = af * 0.62 * tall
    w = 0.12 * af
    sg = 40 if af > 0.09 else (30 if af > 0.045 else 20)
    p = [(turn([(af * 0.76, 0), (af * 0.80, w * 0.2), (af * 0.80, w), (af * 0.3, w)], [0, 0, 0.05 * af, 0], sg, mat=washer or mat), T()), (nut(af, h, mat, 30 if af > 0.045 else 18), T(0, 0, w))]
    q = af * 0.29
    p.append((turn([(q, w + h - 0.002), (q, w + h + 0.20 * af), (0, w + h + 0.20 * af)], 0.05 * af, max(12, sg // 2), mat=th or mat, k=2), T()))
    return join(p)


def capscrew(r, mat, seg=28):
    """A slotted brass screw, let in flush, facing -Y."""
    a = turn([(r, 0), (r, r * 0.30), (0, r * 0.42)], [0, r * 0.12, 0], seg, mat=mat)
    s = plate(r * 1.9, r * 0.26, r * 0.10, r * 0.02, r * 0.02, 2, BLACK())
    return join([(a, Rx(90)), (s, T(0, -r * 0.385, 0))])


def coil(r, wire, turns, h, mat, seg=9, per=26):
    """A spring standing on XY, its ends ground flat."""
    n = int(turns * per)
    u = np.linspace(0, 1, n)
    z = wire + (h - 2 * wire) * np.clip((u * turns - 0.8) / (turns - 1.6), 0, 1)
    a = u * turns * 2 * np.pi
    return take(L.tube("coil", np.stack([r * np.cos(a), r * np.sin(a), z], 1), wire, seg), mat, 60)


def R_FACE(axis):
    """Turns something that stands on XY to stand on a face looking along an axis."""
    return {"-Y": Rx(90), "Y": Rx(-90), "Z": T(), "-Z": Rx(180), "X": Ry(90), "-X": Ry(-90)}[axis]


# --------------------------------------------------------------------------
# the foundry: castings described as signed distances
# --------------------------------------------------------------------------
def U(a, b, r=0.0):
    """Joined, the corner between them filled to a radius, as a pattern maker would with leather."""
    if r <= 0:
        return np.minimum(a, b)
    u, v = np.maximum(r - a, 0), np.maximum(r - b, 0)
    return np.maximum(r, np.minimum(a, b)) - np.sqrt(u * u + v * v)


def I(a, b, r=0.0):
    """What both have in common, the edge rounded."""
    if r <= 0:
        return np.maximum(a, b)
    u, v = np.maximum(r + a, 0), np.maximum(r + b, 0)
    return np.minimum(-r, np.maximum(a, b)) + np.sqrt(u * u + v * v)


def D(a, b, r=0.0):
    """The first with the second cut out of it."""
    return I(a, -b, r)


def rect(u, v, bu, bv, r=0.0):
    qu, qv = np.abs(u) - bu + r, np.abs(v) - bv + r
    return np.hypot(np.maximum(qu, 0), np.maximum(qv, 0)) + np.minimum(np.maximum(qu, qv), 0) - r


def block(x, y, z, bx, by, bz, r=0.0):
    qx, qy, qz = np.abs(x) - bx + r, np.abs(y) - by + r, np.abs(z) - bz + r
    return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2) + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - r


def drum(u, v, w, R, hw, r=0.0):
    """A round bar along w."""
    return I(np.hypot(u, v) - R, np.abs(w) - hw, r)


def bar2(u, v, a, b, ra, rb=None):
    """A tapering bar from a to b, flat, round at both ends."""
    rb = ra if rb is None else rb
    du, dv = b[0] - a[0], b[1] - a[1]
    t = np.clip(((u - a[0]) * du + (v - a[1]) * dv) / (du * du + dv * dv), 0, 1)
    return np.hypot(u - a[0] - t * du, v - a[1] - t * dv) - (ra + (rb - ra) * t)


CAST, _NEW = {}, []  # what has been poured, by its drawing


_src = lru_cache(None)(inspect.getsource)


def _drawing(name, f, args):
    """A name for exactly this drawing: its own lines, those of all it calls, the constants they name, the numbers it was given."""
    g = globals()
    todo, seen, num = [f] + [g[k] for k in ("pour", "_thin", "_fill", "_loops")], {}, {}
    while todo:
        q = todo.pop()
        s = _src(q)
        if s in seen:
            continue
        seen[s] = 1
        for w in set(re.findall(r"[A-Za-z_]\w*", s)):
            v = g.get(w)
            if w in ("CAST", "_NEW", "_drawing", "_corners"):
                continue
            if isinstance(v, (int, float, tuple, list)):
                num[w] = repr(v)
            elif inspect.isfunction(v) and v.__module__ == __name__:
                todo.append(v)
    cl = [repr(q.cell_contents) for q in (f.__closure__ or ())]
    return name + "-" + hashlib.sha1(repr((sorted(seen), sorted(num.items()), cl, args)).encode()).hexdigest()[:12]


def _corners(V, F, N, A, flat):
    """A Geo from a casting's points: rounded corners take the points' normals, flats their own."""
    P = V[F]
    nf = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    nf /= np.maximum(np.linalg.norm(nf, axis=1, keepdims=True), 1e-12)
    q, w = N[F].copy(), A[F].copy()
    q[flat == 1] = nf[flat == 1][:, None]
    w[flat > 0] = 0
    return Geo(V, F.ravel(), np.full(len(F), 3), q.reshape(-1, 3), w.reshape(-1, 2))


def pour(name, f, lo, hi, h, faces, eps=0.0008):
    """
    A casting from its distance field: meshed fine, on a grid of h; every true
    plane found and set aside; the roundings and fillets between them thinned
    to about `faces` triangles, long ones along each edge; every point then put
    exactly on the surface it stands for, and the planes closed again. Kept in
    film/data, so the same drawing is only ever poured once.
    """
    key = _drawing(name, f, (h, faces, eps, tuple(lo), tuple(hi)))
    if key in CAST:
        c = CAST[key]
        return _corners(c["V"], c["T"], c["N"].astype(np.float32) / 32000.0, c["A"].astype(np.float32) / 255.0, c["f"])
    import openvdb as vdb

    lo, hi = np.asarray(lo, float) - 2.5 * h, np.asarray(hi, float) + 2.5 * h
    nb = 10
    dims = np.ceil((hi - lo) / (nb * h)).astype(int)
    band = 3.0 * h
    ax = [lo[k] + (np.arange(dims[k]) * nb + (nb - 1) / 2) * h for k in range(3)]
    C = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    dc = f(C[:, 0], C[:, 1], C[:, 2])
    near = np.abs(dc) < 0.5 * math.sqrt(3) * nb * h * 1.35 + band
    A = np.full(dims * nb, band, np.float32)
    B = A.reshape(dims[0], nb, dims[1], nb, dims[2], nb).transpose(0, 2, 4, 1, 3, 5)  # (a view)
    q = np.argwhere((~near & (dc < 0)).reshape(dims))
    B[q[:, 0], q[:, 1], q[:, 2]] = -band
    idx = np.argwhere(near.reshape(dims))
    o = (np.arange(nb) * h).astype(np.float32)
    ox, oy, oz = np.meshgrid(o, o, o, indexing="ij")
    for s in range(0, len(idx), 400):
        q = idx[s:s + 400]
        b = (lo + q * nb * h).astype(np.float32)[:, :, None, None, None]
        v = f((b[:, 0] + ox).ravel(), (b[:, 1] + oy).ravel(), (b[:, 2] + oz).ravel())
        B[q[:, 0], q[:, 1], q[:, 2]] = np.clip(v, -band, band).reshape(len(q), nb, nb, nb)
    g = vdb.FloatGrid(band)
    g.copyFromArray(A)
    pts, tri, quad = g.convertToPolygons(0.0, 0.0)
    del A, B, g
    V = (lo + pts * h).astype(np.float32)
    E = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], np.float32)

    def probe(V, e=eps):
        G, s = np.zeros_like(V), np.zeros(len(V), np.float32)
        for q in E:
            v = f(V[:, 0] + q[0] * e, V[:, 1] + q[1] * e, V[:, 2] + q[2] * e)
            G += q * v[:, None]
            s += v
        return G / (4 * e), s

    def settle(V, n=3):
        """Newton's way onto the surface."""
        for _ in range(n):
            G, _s = probe(V)
            d = f(V[:, 0], V[:, 1], V[:, 2])
            st = d[:, None] * G / np.maximum(np.sum(G * G, 1), 0.3)[:, None]
            ln = np.linalg.norm(st, axis=1, keepdims=True)
            V = V - st * np.minimum(1, h / np.maximum(ln, 1e-9))
        return V

    def look(V):
        N, _s = probe(V)
        return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

    V = settle(V)
    N = look(V)
    q = np.asarray(quad, np.int32).reshape(-1, 4)
    F = np.concatenate([np.asarray(tri, np.int32).reshape(-1, 3), q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if np.sum(nf * N[F[:, 0]]) < 0:
        F = F[:, ::-1].copy()
    V, N, F, plane = _thin(V, N, F, faces, settle, look)
    e2 = 0.004
    _g, s = probe(V, e2)
    # The field's own curvature: 1/radius on an outside edge, less than nothing in a fillet.
    k = (s - 4 * f(V[:, 0], V[:, 1], V[:, 2])) / (2 * e2 * e2)
    W = np.stack([np.clip((k - 8) / 34, 0, 1), np.clip((-k - 6) / 24, 0, 1)], 1).astype(np.float32)
    fl = np.where(plane, 2, 0).astype(np.uint8)
    # What was left among the roundings but is flat all the same is shaded flat up to its corners.
    r = np.flatnonzero(~plane)
    P = V[F[r]]
    nf = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    nf /= np.maximum(np.linalg.norm(nf, axis=1, keepdims=True), 1e-12)
    c = P.mean(1, keepdims=True)
    g1 = look((c + (P - c) * 0.62).reshape(-1, 3)).reshape(-1, 3, 3)
    fl[r[(np.sum(g1 * nf[:, None], -1) > math.cos(math.radians(0.7))).all(1)]] = 1
    CAST[key] = dict(V=V.astype(np.float32), T=F.astype(np.int32), N=np.round(N * 32000).astype(np.int16), A=np.round(W * 255).astype(np.uint8), f=fl)
    _NEW.append(name)
    return _corners(V, F, N, W, fl)


def _twins(F, n):
    """For every directed edge of some triangles, the one that runs back along it (-1 at an open border)."""
    a, b = F.ravel().astype(np.int64), np.roll(F, -1, 1).ravel().astype(np.int64)
    key = np.minimum(a, b) * n + np.maximum(a, b)
    o = np.argsort(key, kind="stable")
    same = key[o][1:] == key[o][:-1]
    t = np.full(len(a), -1)
    e0, e1 = o[:-1][same], o[1:][same]
    t[e0], t[e1] = e1, e0
    return a, b, t


def _loops(a, b):
    """Directed edges joined end to end into closed rings."""
    nxt = {}
    for i, k in zip(a.tolist(), b.tolist()):
        nxt.setdefault(i, []).append(k)
    out = []
    while nxt:
        st = next(iter(nxt))
        ln, cur = [st], nxt[st].pop()
        if not nxt[st]:
            del nxt[st]
        while cur != st and cur in nxt:
            ln.append(cur)
            w = nxt[cur].pop()
            if not nxt[cur]:
                del nxt[cur]
            cur = w
        if len(ln) > 2:
            out.append(np.array(ln))
    return out


def _groups(m, x, y):
    """m things, some of them joined in pairs (x[i], y[i]): one number for each lot that hangs together."""
    lab = np.arange(m)
    while True:
        k = np.minimum(lab[x], lab[y])
        new = lab.copy()
        np.minimum.at(new, lab[x], k)
        np.minimum.at(new, lab[y], k)
        while (new[new] != new).any():
            new = new[new]
        if (new == lab).all():
            return lab
        lab = new


def _fill(p, sizes):
    """Triangles filling closed rings (points p, one ring after another), whatever lies inside an odd number of them."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt

    e, o = [], 0
    for k in sizes:
        i = np.arange(k)
        e.append(np.stack([o + i, o + (i + 1) % k], 1))
        o += k
    e = np.concatenate(e)
    vs, es, fs, back, oe, _of = delaunay_2d_cdt([Vector(q) for q in p.tolist()], e.tolist(), [], 0, 1e-9)
    vs = np.array([tuple(q) for q in vs])
    t = np.array([f for f in fs if len(f) == 3], int).reshape(-1, 3)
    # The rings cut the triangles into fields; one look for each field says whether it is inside.
    wall = np.array([sorted(k) for k, w in zip(es, oe) if w], int).reshape(-1, 2) @ np.array([len(vs), 1])
    a, b, tw = _twins(t, len(vs))
    free = (tw >= 0) & ~np.isin(np.minimum(a, b) * len(vs) + np.maximum(a, b), wall)
    f = np.repeat(np.arange(len(t)), 3)
    g = _groups(len(t), f[free], f[tw[free]])
    q = vs[t]
    ar = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]))
    c, a, b = q.mean(1), p[e[:, 0]], p[e[:, 1]]
    dy = np.where(b[:, 1] == a[:, 1], 1.0, b[:, 1] - a[:, 1])
    inside = np.zeros(len(t), bool)
    order = np.lexsort((-ar, g))
    for i in order[np.concatenate([[True], np.diff(g[order]) > 0])]:
        x, y = c[i]
        n = np.sum(((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / dy + a[:, 0]))
        inside[g[i]] = n % 2 == 1
    back = np.array([w[0] if w else -1 for w in back])
    t = back[t[inside[g]]]
    return t[(t >= 0).all(1)]


def _thin(V, N, F, faces, settle, look):
    """
    Fewer triangles, the same casting. True planes are taken out whole, what is
    left is thinned by Blender's own edge collapse, and each plane is closed
    again from the border that remains. Returns points, normals, triangles and
    which of them lie in a plane.
    """
    P = V[F].astype(float)
    nf = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ar = np.linalg.norm(nf, axis=1) / 2
    nf /= np.maximum(2 * ar, 1e-15)[:, None]
    c0 = math.cos(math.radians(0.12))
    ok = (np.sum(N[F].astype(float) * nf[:, None], -1) > c0).all(1)
    m = len(F)
    _a, _b, tw = _twins(F, len(V))
    f = np.repeat(np.arange(m), 3)
    j = (tw >= 0) & ok[f] & ok[f[tw]] & (np.sum(nf[f] * nf[f[tw]], 1) > c0)
    x, y = f[j], f[tw[j]]
    lab = np.where(ok, _groups(m, x, y), -1)
    # Which of them are worth taking out: true, and not small.
    order = np.argsort(lab, kind="stable")
    ids, first, cnt = np.unique(lab[order], return_index=True, return_counts=True)
    planes, area = {}, {}
    for g, s0, c in zip(ids, first, cnt):
        i = order[s0:s0 + c]
        if g < 0 or c < 24:
            lab[i] = -1
            continue
        n = (nf[i] * ar[i, None]).sum(0)
        n /= np.linalg.norm(n)
        d = V[np.unique(F[i])].astype(float) @ n
        if np.ptp(d) > 1.5e-4:
            lab[i] = -1
            continue
        planes[g], area[g] = (n, float(d.mean())), float(ar[i].sum())
    # Two planes that meet in a bare corner, with no rounding between: the smaller stays with the roundings.
    for g in sorted(planes, key=area.get, reverse=True):
        if g not in planes:
            continue
        e = np.flatnonzero(lab[f] == g)
        for q in np.unique(lab[f[tw[e][tw[e] >= 0]]]).tolist():
            if q >= 0 and q != g and q in planes:
                lab[lab == q] = -1
                del planes[q]
    rest = F[lab < 0]
    used, inv = np.unique(rest, return_inverse=True)
    me = L.mesh_from("thin", V[used], inv.reshape(-1, 3).astype(np.int32), None, True)
    ob = L.obj("thin", me)
    md = ob.modifiers.new("d", "DECIMATE")
    md.ratio = min(1.0, faces / len(rest))
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    m2.calc_loop_triangles()
    V2, F2 = np.zeros(len(m2.vertices) * 3, np.float32), np.zeros(len(m2.loop_triangles) * 3, np.int32)
    m2.vertices.foreach_get("co", V2)
    m2.loop_triangles.foreach_get("vertices", F2)
    V2, F2 = V2.reshape(-1, 3), F2.reshape(-1, 3)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    a, b, tw = _twins(F2, len(V2))
    e = tw < 0
    rings = _loops(b[e], a[e])  # (as the planes see them)
    edge = np.zeros(len(V2), bool)
    edge[a[e]] = edge[b[e]] = True
    V3 = V2.copy()
    V3[~edge] = settle(V2[~edge], 3)
    N3 = look(V3)
    # Planes that are one and the same in space are closed together.
    same = {}
    for g, (n, d) in planes.items():
        for q in same:
            if np.dot(q[0], n) > 0.999999 and abs(q[1] - d) < 2e-4:
                same[q].append(g)
                break
        else:
            same[(tuple(n), d)] = [g]
    keys = list(same)
    nn, dd = np.array([k[0] for k in keys]), np.array([k[1] for k in keys])
    mine = {i: [] for i in range(len(keys))}
    for r in rings:
        dev = np.abs(V3[r].astype(float) @ nn.T - dd).max(0) + 1e-3 * (1 - (N3[r].astype(float) @ nn.T).mean(0))
        mine[int(np.argmin(dev))].append(r)
    tris = []
    for i, rs in mine.items():
        n, d = nn[i], dd[i]
        if not rs:
            continue
        u = np.cross(n, [0.0, 0.0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0.0, 0.0])
        u /= np.linalg.norm(u)
        v = np.cross(n, u)
        al = np.concatenate(rs)
        V3[al] -= ((V3[al].astype(float) @ n - d)[:, None] * n).astype(np.float32)
        N3[al] = n
        t = al[_fill(np.stack([V3[al].astype(float) @ u, V3[al].astype(float) @ v], 1), [len(q) for q in rs])]
        p = V3[t].astype(float)
        cr = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        want = sum(area[g] for g in same[keys[i]])
        got = 0.5 * np.linalg.norm(cr, axis=1).sum()
        if abs(got - want) > 0.03 * want + 1e-4:
            print(f"    a plane did not close: {got:.4f} of {want:.4f} m2, n {np.round(n, 2)}", flush=True)
        tris.append(np.where((cr @ n < 0)[:, None], t[:, ::-1], t))
    T = np.concatenate(tris) if tris else np.zeros((0, 3), int)
    return V3, N3, np.concatenate([F2, T]), np.concatenate([np.zeros(len(F2), bool), np.ones(len(T), bool)])


def cast_load():
    """What an earlier run poured from these same drawings."""
    p = os.path.join(DATA, "presses.npz")
    if CAST or not os.path.exists(p):
        return
    try:
        z = np.load(p)
        for i, k in enumerate(z["keys"]):
            CAST[str(k)] = {q: z[f"{i}.{q}"] for q in "VTNAf"}
    except (OSError, KeyError, ValueError):
        CAST.clear()


def cast_save(used):
    """Keep this run's castings, and drop the ones no drawing asks for any more."""
    if not _NEW:
        return
    keep = {k: v for k, v in CAST.items() if k.rsplit("-", 1)[0] in used and k in used[k.rsplit("-", 1)[0]]}
    d = {"keys": np.array(list(keep))}
    for i, c in enumerate(keep.values()):
        for q, v in c.items():
            d[f"{i}.{q}"] = v
    try:
        os.makedirs(DATA, exist_ok=True)
        np.savez_compressed(os.path.join(DATA, "presses.npz"), **d)
    except OSError:
        pass
    _NEW.clear()


# --------------------------------------------------------------------------
# the drawings
# --------------------------------------------------------------------------
TIES = [(1.30, 4.60), (1.02, 6.77)]           # where the front portal is bolted to the back one
FOOT_TIE = (1.44, 1.16)
BOSS = [(COLX, PLATE_Z, 0.160), (COLX, SIDE_Z, 0.105)] + [(x, z, 0.120) for x, z in TIES] + [(*FOOT_TIE, 0.115)]
LIP = 0.080               # the flange that runs round every edge
WEB, FLG = 0.075, 0.150   # half thicknesses
PAD = FLG + 0.012         # a boss stands this far from the middle plane


LEAN = math.radians(0.95)  # the legs spread this much, straight from the arch to the feet


def portal2(x, z):
    """The portal's outline, negative inside the metal."""
    ax = np.abs(x)
    s = np.clip((z - DECK) / 0.72, 0, 1)
    fl, df = 0.155 * (1 - s) ** 3, 0.465 * (1 - s) ** 2 / 0.72
    cs, sn = math.cos(LEAN), math.sin(LEAN)
    leg = (ax * cs - (ZC - z) * sn - RO - fl) / np.sqrt(1 + df * df)
    out = np.where((ZC - z) * cs + ax * sn < 0, np.hypot(ax, z - ZC) - RO, leg)
    zm, hz = (OPEN_B + OPEN_T) / 2, (OPEN_T - OPEN_B) / 2
    low = rect(ax, z - zm, OPEN_W, hz, np.where(z > zm, 0.30, 0.12))
    win = np.hypot(ax, z - ZC) - RW
    return np.maximum(np.maximum(out, DECK - z), -np.minimum(low, win))


def portal_f(x, y, z):
    ax, ay = np.abs(x), np.abs(y)
    s = portal2(x, z)
    d = I(s, ay - WEB, 0.018)
    d = U(d, I(np.maximum(s, -(s + LIP)), ay - FLG, 0.024), 0.042)
    for bx, bz, r in BOSS:
        d = U(d, I(np.hypot(ax - bx, z - bz) - r, ay - PAD, 0.010), 0.034)
    # The pad the name plate is screwed to.
    d = U(d, block(x, y + 0.075, z - PLATE_Z, 1.175, 0.060, 0.193, 0.012), 0.022)
    # Its feet: a plate that spreads the load, stiffened by a rib.
    foot = block(ax - 1.50, y, z - DECK - 0.045, 0.43, 0.33, 0.045, 0.016)
    rib = I(np.abs(ax - COLX) - 0.036, (ay - 0.30) * 0.966 + (z - DECK - 0.09) * 0.259, 0.014)
    d = U(U(d, foot, 0.040), rib, 0.040)
    return np.maximum(d, DECK - z)


def stripe2(x, z):
    """The flat field left on a portal's face, its corners turned the way a liner's brush turns them."""
    ax, r = np.abs(x), 0.10
    d = portal2(x, z) + LIP
    for bx, bz, q in BOSS:
        d = I(d, q - np.hypot(ax - bx, z - bz), r)
    d = I(d, -rect(x, z - PLATE_Z, 1.175, 0.193, 0.012), r)
    d = I(d, 0.036 - np.maximum(np.abs(ax - COLX), z - 1.72), r)
    return I(d, DECK + 0.09 - z, r)


def wheel_f(R, rim, hw, hub, hh, n, sweep, a0, a1, b0, b1, bore, r1=0.02, r2=0.05):
    """A cast wheel on Y with swept arms: they leave the hub straight and lean into the rim, so the casting could shrink as it cooled."""

    def f(x, y, z):
        r = np.hypot(x, z)
        ri = R - rim
        t = np.clip((r - hub) / (ri - hub), 0, 1)
        dsw = sweep * 6 * t * (1 - t) / (ri - hub)
        p = 2 * np.pi / n
        q = np.mod(np.arctan2(x, z) - sweep * t * t * (3 - 2 * t) + p / 2, p) - p / 2
        lat = q * r / np.sqrt(1 + (r * dsw) ** 2)
        aw, bw = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
        k0, k1 = np.hypot(lat / aw, y / bw), np.hypot(lat / aw ** 2, y / bw ** 2)
        arm = np.where(k0 > 0.02, k0 * (k0 - 1) / np.maximum(k1, 1e-5), -np.minimum(aw, bw))
        arm = np.maximum(np.maximum(arm, r - (R - rim * 0.5)), hub * 0.5 - r)
        ring = rect(r - (R - rim / 2), y, rim / 2, hw, r1)
        d = U(U(ring, arm, r2), I(r - hub, np.abs(y) - hh, r1), r2)
        return I(d, bore - r, 0.004)

    return f


RC = 0.2556  # the crank's throw; checked against the geometry below


def crank_f(x, y, z):
    """The crank disc, on Y, its pin straight up. A web, a rim, a boss for the pin and the weight that balances it."""
    r = np.hypot(x, z)
    ay = np.abs(y)
    d = I(r - 0.415, ay - 0.026, 0.010)
    d = U(d, rect(r - 0.388, y, 0.027, 0.060, 0.012), 0.018)
    d = U(d, I(I(r - 0.385, z + 0.085, 0.03), ay - 0.052, 0.014), 0.018)
    d = U(d, I(r - 0.150, ay - 0.070, 0.012), 0.022)
    d = U(d, I(np.hypot(x, z - RC) - 0.122, ay - 0.066, 0.012), 0.022)
    return U(d, I(bar2(x, z, (0, 0), (0, RC), 0.070), ay - 0.054, 0.012), 0.02)


def rod_f(x, y, z):
    """The connecting rod, from the yoke's pin at 0 up to the crank's at LROD: fluted, polished, split at the big end."""
    ay = np.abs(y)
    t = np.clip(z / LROD, 0, 1)
    w = 0.058 + 0.028 * t
    sh = I(I(np.abs(x) - w, np.abs(z - LROD / 2) - LROD / 2), ay - 0.040, 0.008)
    fl = I(I(np.abs(x) - (w - 0.024), np.abs(z - 0.53) - 0.33, 0.028), 0.022 - ay, 0.006)
    sh = D(sh, fl, 0.006)
    d = U(sh, I(np.hypot(x, z) - 0.112, ay - 0.050, 0.010), 0.055)
    big = I(np.hypot(x, z - LROD) - 0.160, ay - 0.056, 0.012)
    big = U(big, block(np.abs(x) - 0.128, y, z - LROD, 0.040, 0.044, 0.098, 0.012), 0.022)
    d = U(d, big, 0.075)
    d = D(d, np.hypot(x, z - LROD) - 0.100, 0.004)
    d = D(d, np.hypot(x, z) - 0.066, 0.004)
    return np.maximum(d, np.where(np.abs(x) > 0.10, 0.0022 - np.abs(z - LROD), -1))


def yoke_f(x, y, z):
    """The yoke: a fish-bellied beam that carries the two racks and takes the rod in its fork."""
    ax, ay = np.abs(x), np.abs(y)
    hh = 0.070 + 0.055 * (0.5 + 0.5 * np.cos(np.pi * np.clip(ax / RX, 0, 1)))
    b = I(np.maximum(np.abs(z + 0.005) - hh, ax - RX), ay - 0.062, 0.016)
    pk = I(np.maximum(np.abs(z + 0.005) - hh + 0.030, np.abs(ax - 0.335) - 0.155), 0.026 - ay, 0.012)
    b = D(b, pk, 0.012)
    d = U(b, I(np.hypot(x, z) - 0.138, ay - 0.100, 0.014), 0.040)
    d = U(d, I(np.hypot(ax - RX, y) - 0.088, np.abs(z) - 0.105, 0.012), 0.034)
    d = D(d, block(x, y, z - 0.20, 0.172, 0.056, 0.324, 0.03), 0.006)
    return D(d, np.hypot(ax - RX, y) - 0.047, 0.004)


def bridge_f(x, y, z):
    """The iron that ties the portals together at the crosshead, and the pedestal that stands on it with the main bearing."""
    ax = np.abs(x)
    zz = z - BRIDGE_Z
    a = block(x, y - CY, zz, 1.40, 0.100, 0.170, 0.022)
    a = D(a, I(np.maximum(np.abs(zz) - 0.115, np.abs(ax - 0.90) - 0.16), 0.040 - np.abs(y - CY), 0.02), 0.014)
    b = block(x, y - 0.66, zz, 1.40, 0.150, 0.170, 0.022)
    c = block(ax - 1.43, y - 0.75, zz, 0.095, 0.81, 0.170, 0.022)
    d = U(U(a, b, 0.045), c, 0.045)
    d = U(d, I(np.hypot(ax - RX, y - CY) - 0.104, np.abs(zz + 0.005) - 0.205, 0.012), 0.034)
    # The pedestal: two legs drawn together under the bearing.
    u = np.clip((ZC - 0.10 - z) / (ZC - 0.10 - BRIDGE_Z), 0, 1)
    w = 0.145 + 0.33 * u ** 1.7
    s = np.maximum(np.maximum(ax - w, z - ZC), BRIDGE_Z - z)
    hole = np.maximum(ax - (w - 0.095), np.abs(z - 4.62) - 0.44)
    hole = I(ax - (w - 0.095), np.abs(z - 4.62) - 0.44, 0.09)
    s = np.maximum(s, -hole) * 0.96
    ay = np.abs(y - 0.66)
    p = U(I(s, ay - 0.050, 0.014), I(np.maximum(s, -(s + 0.045)), ay - 0.115, 0.016), 0.024)
    d = U(d, p, 0.045)
    d = U(d, I(np.hypot(x, z - ZC) - 0.180, ay - 0.165, 0.014), 0.040)
    cap = U(I(np.hypot(x, z - ZC) - 0.192, ay - 0.100, 0.012), block(ax - 0.195, ay, z - ZC, 0.060, 0.075, 0.060, 0.014), 0.030)
    d = U(d, np.maximum(cap, -0.06 - (z - ZC)), 0.020)
    d = np.maximum(d, np.where(ax > 0.10, 0.0025 - np.abs(z - ZC - 0.004), -1))
    d = I(d, 0.088 - np.hypot(x, z - ZC), 0.004)
    return D(d, np.hypot(ax - RX, y - CY) - 0.060, 0.004)


def rear_f(x, y, z):
    """Across the back portal's window: the rear bearing, and the gearbox that turns the drive through a right angle."""
    ax = np.abs(x)
    zz = z - ZC
    hb = 0.095 + 0.075 * (1 - np.clip(ax / RW, 0, 1) ** 2)
    a = y - 1.66
    s = np.maximum(np.abs(zz) - hb, ax - RW - 0.03)
    d = U(I(s, np.abs(a) - 0.032, 0.012), I(np.maximum(s, -(s + 0.036)), np.abs(a) - 0.080, 0.014), 0.024)
    d = U(d, block(ax - 1.235, a, zz, 0.032, 0.105, 0.230, 0.014), 0.034)
    d = U(d, drum(x, zz, y - 1.70, 0.172, 0.170, 0.014), 0.040)
    g = block(x, y - JACK_Y, zz, 0.27, 0.27, 0.27, 0.085)
    g = U(g, drum(x, zz, y - 1.93, 0.165, 0.085, 0.014), 0.040)
    g = U(g, drum(y - JACK_Y, zz, x + 0.26, 0.128, 0.085, 0.012), 0.034)
    g = U(g, I(np.maximum(np.abs(zz) - 0.012, np.maximum(ax - 0.315, np.abs(y - JACK_Y) - 0.315)), -0.0 * x - 1, 0.0), 0.010)
    d = U(d, g, 0.030)
    # The cross shaft's outer bearing, on an arm from the back portal.
    d = U(d, U(block(x + 1.47, y - 2.03, zz, 0.075, 0.20, 0.080, 0.018), drum(y - JACK_Y, zz, x + 1.47, 0.118, 0.095, 0.012), 0.034))
    d = U(d, block(x + 1.45, y - 1.875, zz, 0.150, 0.028, 0.190, 0.012), 0.030)
    return np.maximum(d, np.where(np.abs(x + 1.47) < 0.2, 0.058 - np.hypot(y - JACK_Y, zz), -1))


def anvil_f(x, y, z):
    """What the blow lands on: a head behind the job, a barrel, and a beam across the back portal."""
    ax = np.abs(x)
    zz = z - 2.655
    d = block(x, y - 0.945, zz, 0.545, 0.050, 0.335, 0.016)
    t = np.clip((y - 0.95) / 0.30, 0, 1)
    cone = I(rect(x, zz, 0.42 - 0.20 * t, 0.27 - 0.06 * t, 0.12) * 0.85, np.abs(y - 1.10) - 0.17)
    d = U(d, cone, 0.040)
    d = U(d, drum(x, zz, y - 1.28, 0.215, 0.20, 0.012), 0.030)
    for q in (0, 1):  # ribs, the way the force goes
        a, b = (ax, np.abs(zz)) if q else (np.abs(zz), ax)
        d = U(d, I(a - 0.018, np.maximum(np.abs(y - 1.15) - 0.20, b - (0.29 if q else 0.50) + (y - 0.95) * 0.55), 0.008), 0.030)
    s = np.maximum(np.abs(zz) - 0.245, ax - 1.40)
    a = np.abs(y - 1.46)
    b = U(I(s, a - 0.045, 0.014), I(np.maximum(s, -(s + 0.055)), a - 0.100, 0.018), 0.030)
    return U(d, b, 0.045)


SHOE_Z = PZ + 0.262   # where the racks are held in to their pinions


def bracket_f(x, y, z):
    """Each end of the rocker shaft: its bearing on an arm from the front portal, and the shoe that holds the rack in to its pinion."""
    ax = np.abs(x)
    zz, yy = z - PZ, y - PY
    d = drum(yy, zz, ax - 1.05, 0.132, 0.105, 0.014)
    d = U(d, block(ax - 1.05, np.abs(yy) - 0.125, zz, 0.062, 0.045, 0.060, 0.012), 0.030)
    d = U(d, block(ax - 1.31, y - 0.22, zz, 0.095, 0.27, 0.080, 0.026), 0.045)
    d = U(d, block(ax - 1.19, yy, zz, 0.16, 0.085, 0.080, 0.026), 0.045)
    d = U(d, block(ax - 1.345, y + 0.022, z - 3.06, 0.165, 0.026, 0.300, 0.014), 0.040)
    a = z - SHOE_Z
    d = U(d, block(ax - 1.30, y - 0.07, a, 0.070, 0.112, 0.062, 0.022), 0.040)
    w = 0.046 + 0.022 * np.clip((ax - 0.62) / 0.7, 0, 1)
    d = U(d, I(np.maximum(np.abs(a) - w, np.abs(ax - 0.95) - 0.39), np.abs(y - 0.146) - 0.034, 0.014), 0.034)
    d = U(d, block(ax - RX, y - 0.146, a, 0.076, 0.036, 0.086, 0.013), 0.026)
    d = U(d, block(np.abs(ax - RX) - 0.062, y - 0.215, a, 0.013, 0.070, 0.086, 0.006), 0.0)
    d = np.maximum(d, 0.066 - np.hypot(yy, zz))
    return np.maximum(d, np.where((ax < 1.17) & (ax > 0.9) & (np.abs(yy) > 0.07) & (y > 0.30), 0.002 - np.abs(zz), -1))


def braces2(x, z):
    """The ribs on the die's back, drawn flat: two braces that spread from the hub to the plate's feet, in a frame. Negative inside the iron."""
    ax = np.abs(x)
    # (Where they meet, under the hub, the corner between them is filled, as it would be in any pattern shop.)
    brace = U(np.abs(ax * 0.8036 + (z + 0.050) * 0.5952) - 0.021, np.hypot(ax, z + 0.066) - 0.050, 0.060)
    # (And the sides flare as they run up into the collars, which stand in a little from them.)
    side = U(np.abs(ax - 0.412) - 0.021, np.hypot(ax - 0.404, z + 0.084) - 0.064, 0.070)
    return brace, side, np.abs(z + 0.610) - 0.020


def panel2(x, z):
    """The three fields between them, negative inside, their corners turned the way a liner's brush turns them."""
    a, b, c = braces2(x, z)
    # (The braces stand high: outside them the line keeps farther off, so that it is not half behind one.)
    a = np.where(np.abs(x) * 0.8036 + (z + 0.050) * 0.5952 > 0, a - 0.026, a)
    return I(I(I(-a, -b, 0.072), -c, 0.072), I(z + 0.136, np.abs(x) - 0.391, 0.072), 0.072)


def rocker_f(x, y, z):
    """The die's carrier as it stands at the blow: hub at the origin, a braced platen hanging from it. The type goes on its +Y side."""
    ax = np.abs(x)
    d = drum(y, z, x, 0.092, 0.42, 0.012)
    d = U(d, drum(y, z, ax - 0.405, 0.114, 0.052, 0.012), 0.024)
    p = block(x, y - 0.138, z + 0.332, 0.435, 0.030, 0.300, 0.012)
    d = U(d, p, 0.045)
    ln = -(y + 0.086) * 0.9664 - z * 0.2572
    pl = np.maximum(np.maximum(ln, np.abs(z + 0.312) - 0.312), y - 0.15)
    a, b, c = braces2(x, z)
    for q, r in ((a, 0.028), (b, 0.020)):
        d = U(d, I(q, np.maximum(np.maximum(pl, z + 0.040), ax - 0.433), 0.010), r)
    return U(d, I(c, np.maximum(np.maximum(ln + 0.010, ax - 0.425), y - 0.15), 0.009), 0.026)


def side_f(x, y, z):
    """The base casting on each side, front portal to back, with an arch through it. The line goes over the top."""
    ax = np.abs(np.abs(x) - 1.44)
    s = np.maximum(np.abs(y - 0.75) - 0.83, np.maximum(DECK - z, z - 1.80))
    arch = I(np.abs(y - 0.75) - 0.52, np.abs(z - 0.98) - 0.50, 0.42)
    s = np.maximum(s, -arch)
    d = U(I(s, ax - 0.040, 0.014), I(np.maximum(s, -(s + 0.070)), ax - 0.105, 0.020), 0.034)
    d = U(d, block(ax, y - 0.75, z - DECK - 0.03, 0.150, 0.83, 0.030, 0.012), 0.030)
    return np.maximum(d, DECK - z)


# --------------------------------------------------------------------------
# finishes. "wear" is 1 along an outside edge, "cave" along an inside one
# --------------------------------------------------------------------------
def _start(name):
    m = L.Mat(name)
    g = m.node("ShaderNodeObjectInfo").outputs["Random"]
    o = m.node("ShaderNodeVectorMath", operation="ADD")
    m.put(o.inputs[0], m.coord("Object"))
    m.put(o.inputs[1], m.vec(m.mul(g, 31.0), m.mul(g, 17.0), m.mul(g, 23.0)))
    v = o.outputs[0]
    return m, v, m.attr("wear", "GEOMETRY"), m.attr("cave", "GEOMETRY")


def _dust(m, v, amount=0.5):
    """Lies on what faces up, gathers where a cloth does not reach."""
    return m.mul(M.up(m, 0.55, 0.97), m.ramp(m.noise(3.3, 8, 0.62, vec=v), 0, amount, 0.33, 0.72))


@lru_cache(None)
def ENAMEL(name="press.enamel", color=(0.0056, 0.0059, 0.0072), dust=0.30):
    """Black stove enamel, three coats, rubbed down between them: a deep gloss, thin on the edges, a little dust in the corners."""
    m, v, wear, cave = _start(name)
    n = m.noise(1.7, 7, 0.6, vec=v)
    k = m.noise(7.0, 8, 0.68, vec=v)
    # (Rubbed through only here and there, and only on the very edge.)
    spot = m.ramp(m.noise(0.9, 3, 0.55, vec=v), 0, 1, 0.50, 0.66)
    chip = m.mul(m.mul(m.ramp(k, 0, 1, 0.545, 0.575), spot), m.ramp(wear, 0, 1, 0.55, 0.85))
    d = m.math("MAXIMUM", _dust(m, v, dust), m.mul(m.mul(cave, 0.16), m.ramp(k, 0, 1, 0.35, 0.65)))
    c = m.mix(n, color, tuple(q * 1.7 + 0.0012 for q in color))
    c = m.mix(chip, c, (0.105, 0.092, 0.080))
    c = m.mix(d, c, (0.080, 0.074, 0.067))
    r = m.mixf(d, m.mixf(chip, m.ramp(m.noise(5.0, 6, 0.6, vec=v), 0.10, 0.25, 0.3, 0.72), 0.40), 0.75)
    peel = m.bump(m.noise(26, 2, 0.5, vec=v), 0.045, 0.004)
    m.bsdf(c, r, m.mul(chip, 0.8), normal=peel, spec=m.mixf(chip, 0.20, 0.5), coat=m.sub(0.95, m.mul(m.math("MAXIMUM", d, chip), 0.95)), coat_rough=0.040, coat_normal=m.bump(m.noise(9, 2, 0.5, vec=v), 0.02, 0.006))
    return m.done()


@lru_cache(None)
def FLATTED(name="press.flatted"):
    """
    The same black on the die's back, but flatted: it comes round at us four
    times, close, and in full gloss it showed the brown hall in every rib. So
    a lamp is a soft bar on it, and the ribs' edges are bare bright iron. (The
    far side of the hub, which is what one sees of it while it waits, has the
    gloss of all the rest.)
    """
    m, v, wear, cave = _start(name)
    x, y, z = m.xyz(m.coord("Object"))
    AB = lambda q: m.math("ABSOLUTE", q)
    k = m.math("MAXIMUM", m.ramp(z, 1, 0, -0.20, -0.08), m.ramp(y, 1, 0, -0.070, -0.028))
    # The edges, from the drawing itself (see `braces2`, `rocker_f`): where a rib's side and its top both end, and no other rib joins it.
    small, big = (lambda a, b: m.math("MINIMUM", a, b)), (lambda a, b: m.math("MAXIMUM", a, b))
    ax, r = AB(x), 0.060
    top = m.sub(m.mul(m.add(y, 0.086), -0.9664), m.mul(z, 0.2572))
    line = m.sub(AB(m.add(m.mul(ax, 0.8036), m.mul(m.add(z, 0.050), 0.5952))), 0.021)
    hyp = lambda a, b: m.math("SQRT", m.add(m.mul(a, a), m.mul(b, b)))
    boss = m.sub(hyp(ax, m.add(z, 0.066)), 0.050)
    brace = m.sub(big(small(line, boss), r), hyp(big(m.sub(r, line), 0.0), big(m.sub(r, boss), 0.0)))
    side, foot = m.sub(AB(m.sub(ax, 0.412)), 0.021), m.sub(AB(m.add(z, 0.610)), 0.020)
    edge = lambda q, h, *others: m.mul(m.ramp(big(AB(q), AB(h)), 1, 0, 0.0030, 0.0098), m.mul(*(m.ramp(o, 0, 1, 0.006, 0.030) for o in others)))
    rib = big(big(edge(brace, top, side, foot), edge(side, top, brace, foot)), edge(foot, m.add(top, 0.010), brace, side))
    rib = m.mul(rib, m.ramp(z, 1, 0, -0.260, -0.190))      # (none up by the hub, where no cloth gets in)
    n = m.noise(1.7, 7, 0.6, vec=v)
    f = m.noise(7.0, 8, 0.68, vec=v)
    grain = m.noise(64, 4, 0.7, vec=v)
    spot = m.ramp(m.noise(0.9, 3, 0.55, vec=v), 0, 1, 0.50, 0.66)
    gloss = m.mul(m.mul(m.mul(m.ramp(f, 0, 1, 0.545, 0.575), spot), m.ramp(wear, 0, 1, 0.55, 0.85)), m.ramp(y, 0, 1, -0.02, 0.02))      # (chipped only on the far side)
    bare = m.mul(m.ramp(m.noise(4, 5, 0.6, vec=v), 0.30, 1, 0.34, 0.60), rib)
    e = m.mixf(k, gloss, bare)
    d = m.math("MAXIMUM", m.mul(_dust(m, v, 0.30), m.mixf(k, 1.0, 0.5)), m.mul(m.mul(m.mul(cave, 0.16), m.ramp(f, 0, 1, 0.35, 0.65)), m.sub(1.0, k)))
    c = m.mix(k, m.mix(n, (0.0056, 0.0059, 0.0072), (0.0107, 0.0112, 0.0134)), m.mix(n, L.K("rock.lo", (0.0100, 0.0128, 0.0178)), L.K("rock.hi", (0.0165, 0.0205, 0.0278))))
    c = m.mix(e, c, m.mix(k, (0.105, 0.092, 0.080), (0.33, 0.335, 0.345)))
    c = m.mix(d, c, (0.080, 0.074, 0.067))
    r = m.mixf(k, m.ramp(m.noise(5.0, 6, 0.6, vec=v), 0.10, 0.25, 0.3, 0.72), m.ramp(n, L.K("rock.r0", 0.40), L.K("rock.r1", 0.54), 0.3, 0.72))
    r = m.mixf(d, m.mixf(e, r, m.mixf(k, 0.40, 0.28)), 0.75)
    coat = m.mul(m.mixf(k, 0.95, L.K("rock.coat", 0.12)), m.sub(1.0, m.math("MAXIMUM", d, e)))
    b = m.bsdf(c, r, m.mul(e, m.mixf(k, 0.8, 0.95)), normal=m.bump(m.mixf(k, m.noise(26, 2, 0.5, vec=v), grain), m.mixf(k, 0.045, 0.16), 0.004), spec=m.mixf(e, m.mixf(k, 0.20, 0.35), 0.5), coat=coat,
           coat_rough=m.mixf(k, 0.040, 0.24))
    m.put(b.inputs["Specular Tint"], m.mix(k, (1.0, 1.0, 1.0), L.K("rock.tint", (0.74, 0.87, 1.0))))      # (black, among so much brown)
    return m.done()


@lru_cache(None)
def IRON(name="press.iron", tone=1.0):
    """Cast iron, blacked and oiled by hand for years; bright where it is handled."""
    m, v, wear, cave = _start(name)
    n = m.noise(3.0, 8, 0.6, vec=v)
    grain = m.noise(70, 4, 0.7, vec=v)
    e = m.mul(wear, m.ramp(m.noise(6, 8, 0.66, vec=v), 0.15, 1, 0.38, 0.62))
    d = m.math("MAXIMUM", _dust(m, v, 0.45), m.mul(cave, 0.12))
    c = m.mix(n, tuple(q * tone for q in (0.024, 0.024, 0.026)), tuple(q * tone for q in (0.060, 0.057, 0.055)))
    c = m.mix(e, c, (0.36, 0.345, 0.33))
    c = m.mix(d, c, (0.080, 0.074, 0.067))
    r = m.mixf(e, m.ramp(n, 0.33, 0.52, 0.3, 0.75), 0.26)
    m.bsdf(c, m.mixf(d, r, 0.8), m.mixf(d, 0.9, 0.1), normal=m.bump(m.add(m.mul(grain, 0.55), m.mul(n, 0.5)), 0.13, 0.005), coat=m.mixf(d, 0.25, 0.0), coat_rough=0.2)
    return m.done()


@lru_cache(None)
def STEEL(name="press.steel", along="Z", rough=0.20, tone=1.0):
    """Machined, oiled steel: the tool's fine marks run round `along`."""
    m, v, wear, cave = _start(name)
    n = m.noise(2.6, 6, 0.55, vec=v)
    s = {"X": (170, 3, 3), "Y": (3, 170, 3), "Z": (3, 3, 170), "XZ": (2.5, 40, 210)}[along]
    cut = m.noise(1.0, 3, 0.6, vec=m.scaled(v, s))
    k = 0.58 * tone
    c = m.mix(m.ramp(n, 0, 1, 0.25, 0.75), (k * 0.80, k * 0.775, k * 0.74), (k, k * 0.985, k * 0.96))
    c = m.mix(m.mul(cave, 0.6), c, (0.05, 0.043, 0.036))
    r = m.add(m.ramp(n, rough * 0.85, rough * 1.25, 0.3, 0.75), m.mul(m.sub(cut, 0.5), 0.16))
    m.bsdf(c, r, 1.0, normal=m.bump(cut, 0.045, 0.0012))
    return m.done()


@lru_cache(None)
def HANDRIM(name="press.handrim"):
    """
    The hand wheels' rims: polished steel, as STEEL has it. The Value node "dark" turns them to black japan (see rims): a bright
    ring this near the lens would lie behind the words.
    """
    m, v, wear, cave = _start(name)
    dark = m.node("ShaderNodeValue", name="dark", label="dark").outputs[0]
    n = m.noise(2.6, 6, 0.55, vec=v)
    cut = m.noise(1.0, 3, 0.6, vec=m.scaled(v, (3, 170, 3)))
    k = 0.58 * 1.05
    c = m.mix(m.ramp(n, 0, 1, 0.25, 0.75), (k * 0.80, k * 0.775, k * 0.74), (k, k * 0.985, k * 0.96))
    c = m.mix(m.mul(cave, 0.6), c, (0.05, 0.043, 0.036))
    r = m.add(m.ramp(n, 0.14 * 0.85, 0.14 * 1.25, 0.3, 0.75), m.mul(m.sub(cut, 0.5), 0.16))
    m.bsdf(m.mix(dark, c, (0.021, 0.020, 0.020)), m.mixf(dark, r, 0.36), m.mixf(dark, 1.0, 0.0), normal=m.bump(cut, 0.045, 0.0012))
    return m.done()


@lru_cache(None)
def BRASS(name="press.brass", polish=0.65, along=None):
    """Brass: bright where the cloth goes every morning, brown in the corners."""
    m, v, wear, cave = _start(name)
    n = m.noise(4.2, 8, 0.62, vec=v)
    k = m.sub(m.math("MAXIMUM", m.mul(wear, 0.95), m.ramp(n, 0, 1, 0.60 - polish * 0.42, 0.86 - polish * 0.42)), m.mul(cave, 0.8))
    c = m.mix(k, (0.150, 0.082, 0.032), (0.80, 0.535, 0.215))
    r = m.mixf(k, 0.44, m.ramp(m.noise(19, 4, vec=v), 0.13, 0.27, 0.3, 0.7))
    nm = m.bump(m.noise(1.0, 3, 0.6, vec=m.scaled(v, {"X": (150, 3, 3), "Y": (3, 150, 3), "Z": (3, 3, 150)}[along])), 0.05, 0.001) if along else m.bump(m.noise(40, 3, vec=v), 0.03, 0.002)
    m.bsdf(c, r, 1.0, normal=nm)
    return m.done()


def _brushed(m, axis):
    """The tangent for metal cut along the other axis: its lights are drawn out along this one."""
    n = m.node("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD")
    m.put(n.inputs[0], axis)
    return n.outputs[0]


@lru_cache(None)
def TYPE(name="press.type"):
    """The die: hard yellow brass, faced on the shaper, wiped ten thousand times. The ink stays in close round the type."""
    m, v, wear, cave = _start(name)
    n = m.noise(4.6, 6, 0.6, vec=v)
    cut = m.noise(1.0, 2, 0.5, vec=m.scaled(v, (0.5, 60, 520)))
    rag = m.noise(9.0, 5, 0.6, 1.4, vec=v)
    ao = m.node("ShaderNodeAmbientOcclusion", samples=3, only_local=True)
    m.put(ao.inputs["Distance"], 0.020)
    near = m.ramp(ao.outputs["AO"], 1, 0, 0.42, 0.98)
    dirt = m.math("MAXIMUM", m.mul(near, m.ramp(rag, 0.25, 0.95, 0.36, 0.60)), m.ramp(m.add(m.mul(n, 0.5), m.mul(rag, 0.5)), 0, 0.26, 0.50, 0.68))
    dirt = m.sub(m.math("MAXIMUM", dirt, m.mul(cave, 0.7)), m.mul(wear, 0.8))
    c = m.mix(m.ramp(n, 0, 1, 0.3, 0.7), (0.78, 0.600, 0.310), (0.89, 0.720, 0.420))
    c = m.mix(dirt, c, (0.046, 0.036, 0.027))
    r = m.mixf(dirt, m.add(m.ramp(rag, 0.150, 0.235, 0.3, 0.7), m.mul(m.sub(cut, 0.5), 0.045)), 0.42)
    m.bsdf(c, r, m.mixf(dirt, 1.0, 0.75), normal=m.bump(cut, 0.014, 0.0006), aniso=0.45, tangent=_brushed(m, (0.0, 0.0, 1.0)))
    return m.done()


def _wet(name, color, deep):
    m, v, _w, _c = _start(name)
    tack = m.add(m.noise(120, 4, 0.62, vec=v), m.mul(m.noise(23, 3, 0.6, vec=v), 0.8))
    m.bsdf(m.mix(m.noise(14, 5, vec=v), color, deep), m.ramp(m.noise(30, 4, vec=v), 0.07, 0.17, 0.35, 0.7), 0.0, spec=0.7, coat=1.0, coat_rough=0.035, coat_normal=m.bump(tack, 0.20, 0.0016), normal=m.bump(tack, 0.12, 0.0016))
    return m.done()


@lru_cache(None)
def INK(name="press.ink"):
    """Printer's black, fresh: a thick wet film that never lies quite flat."""
    return _wet(name, (0.0045, 0.0045, 0.0055), (0.009, 0.0085, 0.009))


@lru_cache(None)
def INK_RED(name="press.ink.red"):
    return _wet(name, (0.205, 0.022, 0.010), (0.115, 0.012, 0.007))


@lru_cache(None)
def GOLD(name="press.gold"):
    """Gold bronze under varnish, laid with a sword liner."""
    m, v, _w, _c = _start(name)
    n = m.noise(13, 6, 0.62, vec=v)
    m.bsdf(m.mix(n, (0.50, 0.295, 0.082), (0.86, 0.58, 0.215)), m.ramp(n, 0.25, 0.42, 0.3, 0.7), 0.88, coat=0.5, coat_rough=0.08)
    return m.done()


@lru_cache(None)
def IVORY(name="press.ivory"):
    m, v, _w, _c = _start(name)
    m.bsdf(m.mix(m.noise(11, 6, 0.62, vec=v), (0.60, 0.50, 0.33), (0.80, 0.70, 0.51)), 0.32, 0.0, coat=0.5, coat_rough=0.08)
    return m.done()


@lru_cache(None)
def BLACK(name="press.black"):
    """What a cut slot or an open bore looks like."""
    return L.flat(name, (0.004, 0.0038, 0.0036), 0.6)


@lru_cache(None)
def RUBBER(name="press.roller"):
    """A composition roller with ink on it: black, tacky, very slightly pebbled."""
    m, v, _w, _c = _start(name)
    t = m.noise(85, 3, 0.6, vec=v)
    m.bsdf((0.0065, 0.0062, 0.007), m.ramp(m.noise(1.0, 4, vec=m.scaled(v, (2.2, 14, 14))), 0.11, 0.24, 0.3, 0.7), 0.0, spec=0.7, coat=0.9, coat_rough=0.06, coat_normal=m.bump(t, 0.10, 0.001), normal=m.bump(t, 0.06, 0.001))
    return m.done()


@lru_cache(None)
def GLASS(name="press.glass"):
    """A thin watch glass: mostly not there, a reflection at the rim."""
    m = L.Mat(name)
    a, b, x = m.node("ShaderNodeBsdfTransparent"), m.node("ShaderNodeBsdfGlossy"), m.node("ShaderNodeMixShader")
    m.put(a.inputs[0], (0.965, 0.975, 0.97))
    m.put(b.inputs["Roughness"], 0.02)
    f = m.node("ShaderNodeFresnel")
    m.put(f.inputs[0], 1.22)      # (thin, and bloomed: the face behind it matters more)
    # It throws no shadow on what it covers.
    m.put(x.inputs[0], m.mul(f.outputs[0], m.sub(1.0, m.node("ShaderNodeLightPath").outputs["Is Shadow Ray"])))
    m.nt.links.new(a.outputs[0], x.inputs[1])
    m.nt.links.new(b.outputs[0], x.inputs[2])
    m.surface(x.outputs[0])
    return m.done()


@lru_cache(None)
def OIL(name="press.oil"):
    return L.flat(name, (0.42, 0.155, 0.018), 0.05, 0.0, coat=1.0, coat_rough=0.02, spec=0.6)


@lru_cache(None)
def WOOD(name="press.grip"):
    m, v, _w, _c = _start(name)
    g = m.noise(1.0, 6, 0.6, vec=m.scaled(v, (60, 60, 6)))
    m.bsdf(m.mix(g, (0.030, 0.011, 0.005), (0.115, 0.045, 0.018)), 0.28, coat=0.6, coat_rough=0.1)
    return m.done()


def _plaque(name, picture, glazed):
    """A plate with lettering cut into it and filled with black."""
    m, v, wear, cave = _start(name)
    a = m.image(os.path.join(TEX, picture), m.coord("UV"), data=True, interp="Cubic", ext="EXTEND")
    if glazed:
        n = m.noise(4, 6, vec=v)
        c = m.mix(a, m.mix(n, (0.73, 0.69, 0.60), (0.85, 0.82, 0.74)), (0.010, 0.010, 0.011))
        m.bsdf(c, 0.22, coat=0.7, coat_rough=0.05, normal=m.bump(m.noise(9, 2, vec=v), 0.03, 0.004))
        return m.done()
    n = m.noise(4.0, 8, 0.62, vec=v)
    lines = m.noise(1.0, 3, 0.6, vec=m.scaled(v, (1.6, 60, 210)))
    k = m.math("MAXIMUM", wear, m.ramp(n, 0, 1, 0.24, 0.56))
    c = m.mix(k, (0.285, 0.168, 0.066), (0.80, 0.54, 0.22))
    r = m.mixf(k, 0.40, m.ramp(m.add(m.mul(lines, 0.6), m.mul(m.noise(15, 4, vec=v), 0.4)), 0.17, 0.34, 0.3, 0.7))
    # The cloth has left a little brown where it could not reach, close round every letter.
    m.bsdf(m.mix(a, c, (0.0045, 0.0042, 0.0044)), m.mixf(a, r, 0.42), m.sub(1.0, a), spec=m.mixf(a, 0.5, 0.18), normal=m.bump(m.sub(m.mul(lines, 0.02), a), 0.8, 0.0022))
    return m.done()


@lru_cache(None)
def BELT(name="press.belt"):
    """A driving belt: oak-tanned leather, its splice passing. Its Value node "run" is how far it has run."""
    m = L.Mat(name)
    run = m.node("ShaderNodeValue", name="run", label="run").outputs[0]
    u, w, _ = m.xyz(m.coord("UV"))
    uu = m.sub(u, run)
    v = m.vec(uu, w, 0.0)
    c, r, n = M.scan(m, "brown_leather", 1.15, 0.8, vec=v, box=False)
    c = m.mix(0.78, c, (0.040, 0.0225, 0.0125))
    # The faces are polished by the pulleys in bands; the splice is laced.
    f = m.math("FRACT", m.mul(uu, 1 / 5.6))
    sp = m.mul(m.ramp(m.math("ABSOLUTE", m.sub(f, 0.5)), 1, 0, 0.0085, 0.0095), 1.0)
    dash = m.ramp(m.math("ABSOLUTE", m.sub(m.math("FRACT", m.mul(w, 38.0)), 0.5)), 1, 0, 0.17, 0.24)
    lace = m.mul(m.mul(sp, m.ramp(m.math("ABSOLUTE", m.sub(m.math("ABSOLUTE", m.sub(f, 0.5)), 0.0045)), 1, 0, 0.0026, 0.0032)), dash)
    cut = m.ramp(m.math("ABSOLUTE", m.sub(f, 0.5)), 1, 0, 0.0004, 0.0008)
    c = m.mix(m.mul(sp, 0.35), c, (0.022, 0.012, 0.007))
    c = m.mix(lace, c, (0.20, 0.145, 0.085))
    c = m.mix(cut, c, (0.004, 0.003, 0.002))
    edge = m.ramp(m.math("ABSOLUTE", w), 0, 1, 0.055, 0.085)
    m.bsdf(m.mix(m.mul(edge, 0.4), c, (0.020, 0.011, 0.006)), m.ramp(r, 0.26, 0.55), normal=n, spec=0.45)
    return m.done()


@lru_cache(None)
def BULB(name="press.bulb"):
    """The little lamp's filament glass. Its Value node "on" is how bright."""
    m = L.Mat(name)
    on = m.node("ShaderNodeValue", name="on", label="on")
    on.outputs[0].default_value = 1.0
    e = m.node("ShaderNodeEmission")
    m.put(e.inputs[0], L.kelvin(2700))
    m.put(e.inputs[1], m.mul(on.outputs[0], 55.0))
    m.surface(e.outputs[0])
    return m.done()


# --------------------------------------------------------------------------
# Sam's tile
# --------------------------------------------------------------------------
FACES = []      # every face made; Presses.pose keeps them in step


def sam_face_material(name="sam.pressed"):
    """
    The face of Sam's tile, whatever has been printed on it. Two Value nodes
    set it: "which" (0 the job, 1 the spreadsheet, 2 the quote, 3 the invoice,
    4 the invoice stamped PAID) and "wet" (1 at the blow, 0 once dry).
    Presses.pose(t) sets both; set_sam_print does it by hand. A third, "undo",
    takes the last of them off again, from the right edge to the left.
    """
    m = L.Mat(name)
    which = m.node("ShaderNodeValue", name="which", label="which").outputs[0]
    wet = m.node("ShaderNodeValue", name="wet", label="wet").outputs[0]
    undo = m.node("ShaderNodeValue", name="undo", label="undo").outputs[0]
    c, r, gl = M._china(m)
    c = m.mix(0.55, c, (0.86, 0.80, 0.69))
    uv = m.coord("UV")
    front = m.ramp(m.xyz(m.node("ShaderNodeTexCoord").outputs["Normal"])[1], 1, 0, -0.9, -0.6)
    past = m.sub(m.xyz(uv)[0], m.sub(1.03, m.mul(undo, 1.06)))         # (how far a place is past the line that takes it off)
    which = m.sub(which, m.math("GREATER_THAN", past, 0.0))
    spark = m.mul(m.mul(front, m.ramp(m.math("ABSOLUTE", past), 1, 0, 0.0, 0.014)), m.ramp(m.math("ABSOLUTE", m.sub(undo, 0.5)), 1, 0, 0.44, 0.5))

    def on(k):
        """1 while print number k is the one to show (3 stays on under PAID)."""
        d = m.math("ABSOLUTE", m.sub(which, float(k)))
        return m.math("LESS_THAN", d, 0.5) if k < 3 else m.math("GREATER_THAN", which, k - 0.5)

    dry = m.mul(m.sub(1.0, m.image(os.path.join(TEX, "sam-job.png"), uv, data=True, interp="Cubic", ext="EXTEND")), on(0))
    fat, high = 0.0, 0.0
    for k, f in ((1, "sam-sheet-wet.png"), (2, "sam-quote-wet.png"), (3, "sam-invoice-wet.png")):
        a, b, h = m.rgb(m.image(os.path.join(TEX, f), uv, data=True, interp="Cubic", ext="EXTEND"))
        w = on(k)
        dry = m.add(dry, m.mul(a, w))
        fat = m.add(fat, m.mul(b, w))
        high = m.add(high, m.mul(h, w))
    a, b, h = m.rgb(m.image(os.path.join(TEX, "sam-paid-wet.png"), uv, data=True, interp="Cubic", ext="EXTEND"))
    paid = on(4)
    # Only the last thing printed is wet: the invoice has dried by the time PAID comes down on it.
    wet_black = m.mul(wet, m.sub(1.0, paid))
    wet_red = m.mul(wet, paid)
    ink = m.mul(m.mixf(wet_black, dry, m.math("MAXIMUM", dry, fat)), front)
    # A stamp never inks quite evenly.
    pull = m.ramp(m.add(m.mul(m.noise(7, 6, 0.6), 0.65), m.mul(m.noise(70, 3, 0.7), 0.5)), 0.52, 1.0, 0.36, 0.56)
    red = m.mul(m.mul(m.mul(m.mixf(wet_red, a, m.math("MAXIMUM", a, b)), paid), front), m.mixf(wet_red, pull, 1.0))
    c = m.mix(m.mul(ink, m.mixf(wet_black, 0.94, 0.995)), c, m.mix(wet_black, M.INK, (0.0035, 0.0033, 0.0040)))
    c = m.mix(m.mul(red, m.mixf(wet_red, 0.90, 0.98)), c, m.mix(wet_red, (0.255, 0.036, 0.018), (0.165, 0.014, 0.007)))
    film = m.math("MAXIMUM", m.mul(m.mul(high, wet_black), front), m.mul(m.mul(h, wet_red), front))
    shine = m.math("MAXIMUM", m.mul(ink, wet_black), m.mul(red, wet_red))
    tack = m.mul(m.noise(95, 3, 0.6), 0.10)
    hh = m.add(m.mul(film, m.add(1.0, tack)), m.mul(m.math("MAXIMUM", ink, red), 0.12))
    m.bsdf(c, m.mixf(shine, m.mixf(ink, r, 0.42), 0.05), coat=m.mixf(shine, 0.6, 1.0), coat_rough=m.mixf(shine, 0.07, 0.02),
           coat_normal=m.bump(hh, 0.9, 0.0016, normal=gl), normal=m.bump(hh, 0.5, 0.0016), spec=0.5, emit=(1.0, 0.42, 0.06), emit_strength=m.mul(spark, 1.6))
    FACES.append(m.done())
    # (All that ever glows here is the thin line that takes a print off: nobody aims at it, World.__init__.)
    return FACES[-1]


def set_sam_print(mat, which, wet=0.0, undo=0.0):
    """Show a print on Sam's tile: set_sam_print(m, *sam_print(t))."""
    for k, v in (("which", which), ("wet", wet), ("undo", undo)):
        mat.node_tree.nodes[k].outputs[0].default_value = float(v)


# --------------------------------------------------------------------------
# the movement: everything below is a pure function of the film's time
# --------------------------------------------------------------------------
OMEGA = 2 * math.pi                 # the flywheel at work: one turn a second
S_HIT = math.pi * RP                # the racks' travel that folds the die right over
PROUD, PAID_AT = 0.0045, (0.1501, 0.1354)   # the PAID block stands this far forward of the type; where its middle is on the job
S_PAID = S_HIT - RP * PROUD / (PZ - TM.RIDE - 0.005 - PAID_AT[1])  # so it lands that much sooner, and the type behind it does not touch
STAMPS = list(TM.STAMPS)
GEARBOX = 2.5                       # the cross shaft turns this much slower than the flywheel

# It is a drop stamp. The shaft lifts the yoke, slowly, by the crank; there is a free wheel in the crank's hub, so once
# the crank has been carried over the top nothing holds the yoke back any more, and it falls by its own weight, faster
# and faster, until the die hits the tile with all of its speed. The springs under the yoke take what is left, the crank
# comes to rest at the bottom of its turn, which locks the die home, and stays until the shaft has caught up and lifts it.
OVER = (0.46, 0.46, 0.46, 0.24, 0.30)     # how long the crank takes over the top before the weight has it, for each blow (the last: BEATS)
TIP = 0.030                         # how far down the yoke is by then
WEIGHT = 8.6                        # how fast it falls, m/s2 (the die has to be swung round as well)
SOFT = 0.005                        # (the iron gives, so the type is home this long after the yoke says so)
CATCH = 0.030                       # the shaft has caught up this long after the blow
RISE = (0.95, 1.00, 0.62, 1.05, 0.455)    # and has the die up again so long after that
EASE = ((0.05, 0.30), (0.05, 0.30), (0.05, 0.12), (0.05, 0.30), (0.05, 0.09))     # taking hold, and coming to rest at the top


def yoke_z(a):
    """The height of the yoke's pin for a crank angle."""
    return ZC + RC * np.cos(a) - np.sqrt(LROD ** 2 - (RC * np.sin(a)) ** 2)


Y_TOP = float(yoke_z(0.0))
_AA = np.linspace(0, math.pi, 4001)
_SS = Y_TOP - yoke_z(_AA)
S_ALL = float(_SS[-1])              # the yoke's whole travel


def _fall(smax, lean):
    """(how fast the yoke goes when the weight takes it, how long it falls, how fast it is when the die is home)"""
    a1 = float(np.interp(TIP, _SS, _AA))
    v1 = float(np.interp(a1, _AA, np.gradient(_SS, _AA))) * 2 * a1 / lean
    v = math.sqrt(v1 * v1 + 2 * WEIGHT * (smax - TIP))
    return v1, (v - v1) / WEIGHT, v


# (blow, how many presses, clutch in, travel, which)
STROKES = [(ts, 3 if i < 3 else 1, ts - SOFT - _fall(S_HIT if i < 3 else S_PAID, OVER[i])[1] - OVER[i], S_HIT if i < 3 else S_PAID, i) for i, ts in enumerate(STAMPS)]


# From across the hall (and nobody's in particular under them) they work without a stop: the line runs, and every job that
# comes under a press gets its blow, all three together, for they stand five jobs apart. (flow.second: one metre a second.)
BEAT = TM.PITCH / 1.0
SPELLS = [(4.0, 9.70, 4.275), (68.0, 71.60, 67.97), (75.6, 79.90, 75.67)]   # from, to (no press is seen just before or after), and one blow in it
BEATS = [b + BEAT * n for a, e, b in SPELLS for n in range(-1, 7) if a - 0.7 < b + BEAT * n < e + 0.7]
STROKES += [(ts, 3, ts - SOFT - _fall(S_HIT, OVER[4])[1] - OVER[4], S_HIT, 4) for ts in BEATS]


def strokes(k):
    """The strokes press k (0, 1, 2) makes."""
    return [s for s in STROKES if s[1] == 3 or k == 2]


def works(t, k):
    """(crank angle, yoke's drop, racks' drop) of press k at t. The spring under the yoke takes up the difference."""
    for ts, _, t0, smax, i in strokes(k):
        if not t0 <= t < ts + CATCH + RISE[i]:
            continue
        v1, long, v = _fall(smax, OVER[i])
        u = t - t0
        if u < OVER[i]:                                 # over the top
            a = float(np.interp(TIP, _SS, _AA)) * (u / OVER[i]) ** 2
            s = float(np.interp(a, _AA, _SS))
        elif u < OVER[i] + long:                        # falling
            u -= OVER[i]
            s = TIP + v1 * u + WEIGHT * u * u / 2
            a = float(np.interp(s, _SS, _AA))
        elif t < ts + CATCH:                            # home, and the springs give
            u -= OVER[i] + long
            d = S_ALL - smax
            s = smax + d * math.sin(min(u * v / d, math.pi / 2))
            a = float(np.interp(s, _SS, _AA))
        else:                                           # lifted
            u = t - ts - CATCH
            p, q = EASE[i]
            w = math.pi / (RISE[i] - (p + q) / 2)
            left = RISE[i] - u
            a = math.pi + (w * u * u / (2 * p) if u < p else w * (u - p / 2) if left > q else math.pi - w * left * left / (2 * q))
            s = Y_TOP - float(yoke_z(a))
        # The iron gives a millimetre or two: the die stops in a few thousandths of a second, not in none.
        e = 0.0030
        return a, s, 0.5 * (s + smax - math.sqrt((s - smax) ** 2 + e * e)) + 0.5 * (math.sqrt(smax ** 2 + e * e) - smax)
    return 0.0, 0.0, 0.0


_WT = np.arange(42.0, 59.0, 1 / 240)


def _wheel_rate(t):
    b = L.smoothstep(t, 42.4, 45.3) * (1 - L.smoothstep(t, 56.25, 58.5))
    v = np.minimum((TM.phase(t + 1e-3) - TM.phase(t - 1e-3)) / 2e-3, 2.0)
    return 1.4 * v * (1 - b) + OMEGA * b


_WA = np.concatenate([[0], np.cumsum((_wheel_rate(_WT[1:]) + _wheel_rate(_WT[:-1])) / 2 / 240)])
# The wheel comes to the first clutch with an arm straight up, so the crank always leaves with one.
_WA += 1.4 * float(TM.phase(_WT[0]))
_W0 = -float(np.interp(46.271855075582245, _WT, _WA))         # (a spoke stands upright there; so the wheels stand as they do in all the rest of the film)


_ARM = math.radians(79.76)          # (how it stands then for Sam's)


def belted(t):
    """What the flywheel's turn would be if it hung on the line shaft alone (radians): so the cross shaft, its belt and its pulley overhead go."""
    t = np.asarray(t, float)
    after = _WA[-1] + 1.4 * (TM.phase(np.maximum(t, _WT[-1])) - TM.phase(_WT[-1]))
    return _W0 + np.where(t < _WT[0], 1.4 * TM.phase(np.minimum(t, _WT[0])), np.where(t > _WT[-1], after, np.interp(t, _WT, _WA)))


def flywheel(t):
    """The flywheel's turn (radians, clockwise as we see it): with the line, and at its own pace while the line stands still."""
    for a, e, b in SPELLS:                          # (a turn for every blow, and an arm straight up as each of them leaves the top: the gears behind are changed)
        if np.ndim(t) == 0 and a < t < e:
            return float(_ARM + 2 * math.pi * (t - (b - SOFT - _fall(S_HIT, OVER[4])[1] - OVER[4])) / BEAT)
    return belted(t)


# The roller: down over the type and up again, before each blow that needs black ink.
ROLL_TOP = DRUM[0] + 0.0            # (kept for reading: the drum's y)
ROLL_Y = PY - FACE - ROLL_R + 0.001
ROLL_Z0 = 3.651                     # parked against the drum
ROLL_Z1 = PZ + 0.026                # the last line of type
ROLL_T = (-1.92, -0.80)             # from the blow (the die stands upright all that while)


def roller(t):
    """How far down the roller is (metres)."""
    d = 0.0
    for ts in STAMPS[:3]:
        u = (t - ts - ROLL_T[0]) / (ROLL_T[1] - ROLL_T[0])
        if 0 < u < 1:
            d = max(d, (ROLL_Z0 - ROLL_Z1) * (0.5 - 0.5 * math.cos(2 * math.pi * u)))
    return d


def paid_out(t):
    """How far the PAID block stands forward of the type (0..1): the operator's last stamp, set just before it is wanted."""
    ts = STAMPS[3]
    return float(L.smoothstep(t, ts - 0.80, ts - 0.62) * (1 - L.smoothstep(t, ts + 0.75, ts + 0.95)))


def _ring(tau, f, decay):
    """A blow ringing on: 0 before it."""
    return np.where(tau > 0, np.exp(-np.clip(tau, 0, None) / decay) * np.sin(2 * math.pi * f * np.clip(tau, 0, None)), 0.0)


def hop(t, x):
    """
    What the blows do to a tile standing at x (metres along the line) at time
    t: (how far it jumps, metres; how far it rocks, radians, in its own plane,
    about Y). It rocks on its corners, so the jump always clears the belt.
    Arrays welcome. Strong beside a press, gone in a third of a second; the
    tile under the die is held, and only shivers.
    """
    x = np.asarray(x, float)
    dz, rock = np.zeros_like(x), np.zeros_like(x)
    g = 9.81
    for ts, n, *_ in STROKES[:len(STAMPS)]:
        if not ts - 0.01 < t < ts + 0.75:
            continue
        for px in (TM.PRESS_X if n == 3 else TM.PRESS_X[2:]):
            d = np.abs(x - px)
            s = np.exp(-d / 2.1)
            # Each tile answers a little differently, and the same every time.
            h1 = np.modf(np.abs(np.sin(np.round(x, 2) * 127.1 + px) * 43758.5453))[0]
            h2 = np.modf(np.abs(np.sin(np.round(x, 2) * 311.7 + px) * 24634.6345))[0]
            tau = t - ts - d / 90.0
            under = d < 0.45
            v = np.sqrt(2 * g * 0.0275 * s * (0.78 + 0.44 * h1)) * np.where(under, 0.0, 1.0)
            w, z, live = np.maximum(tau, 0), np.zeros_like(x), tau > 0
            t0 = np.zeros_like(x)
            for _ in range(4):
                T_ = 2 * v / g
                u = w - t0
                z = np.where(live & (u >= 0) & (u < T_), np.maximum(z, v * u - g * u * u / 2), z)
                t0, v = t0 + T_, v * 0.40
            dz = np.maximum(dz, z)
            a = 0.050 * s * (0.6 + 0.8 * h2) * np.where(under, 0.06, 1.0)
            rock = rock + a * np.where(h1 > 0.5, 1, -1) * _ring(tau, 9.5 + 4 * h2, 0.085)
    return np.maximum(dz, 0.355 * np.abs(np.sin(rock))), rock


def rattle(old, t):
    """The blow goes through every tile on the old line: call it after OldLine.pose(t)."""
    if not any(-0.01 < t - ts < 0.75 for ts in STAMPS):
        return
    dz, rock = hop(t, old.now[1][:, 0])
    old.nudge(dz, np.stack([np.cos(rock / 2), 0 * rock, np.sin(rock / 2), 0 * rock], 1))


def tons(t, k):
    """What press k's gauge says: idling at six, thrown up by a blow within a twelfth of a second, and swinging back to rest."""
    v = 6.0 + 0.35 * math.sin(2.2 * t + k)
    for ts, *_ in strokes(k):
        b = t - ts
        if -0.02 < b < 1.6:
            up = float(L.smoothstep(b, -0.02, 0.065))
            v += 40.0 * up * math.exp(-max(b - 0.04, 0) / 0.30) * (0.78 + 0.22 * math.cos(2 * math.pi * 2.9 * max(b - 0.065, 0)))
    return v


def sam_print(t):
    """(which, wet) for Sam's face at t: what the blows have printed so far, and how wet the last of it is."""
    k = int(sum(t >= ts for ts in STAMPS))
    if k == 0:
        return 0, 0.0
    u = float(np.clip((t - STAMPS[k - 1]) / 2.3, 0, 1))
    return k, (1 - u) ** 1.6


# --------------------------------------------------------------------------
# the parts
# --------------------------------------------------------------------------
USED = {}


def cast(name, f, lo, hi, h, mat, faces):
    USED.setdefault(name, set()).add(_drawing(name, f, (h, faces, 0.0008, tuple(lo), tuple(hi))))
    return pour(name, f, lo, hi, h, faces).of(mat)


def rod(r, a, b, axis, mat, e=0.004, seg=40):
    """A plain turned bar from a to b along its axis."""
    return turn([(0, a), (r, a), (r, b), (0, b)], e, seg, axis, mat)


def collar(r0, r1, a, b, axis, mat, e=0.005, seg=56):
    return turn([(r0, a), (r1, a), (r1, b), (r0, b)], e, seg, axis, mat)


def band(r0, r1, y, mat, seg=160):
    """A painted ring, facing us."""
    return turn([(r0, y), (r1, y)], 0, seg, "Y", mat)


def oil_cup(r=0.024):
    """A brass oil cup with its hinged lid, standing on XY."""
    b = BRASS()
    return join([(turn([(0, 0), (r * 0.62, 0), (r * 0.62, r * 0.5), (r * 0.42, r * 0.7), (r * 0.42, r * 1.2), (r, r * 1.7), (r, r * 3.1), (r * 1.08, r * 3.2), (r * 1.08, r * 3.45), (r * 0.80, r * 3.9), (0, r * 4.1)], r * 0.12, 28, mat=b), T()),
                 (turn([(0, 0), (r * 0.16, 0), (r * 0.16, r * 0.35), (0, r * 0.4)], r * 0.05, 12, mat=b), T(0, 0, r * 4.05))])


def oiler(r=0.030):
    """A sight-feed oiler: a glass you can see the oil in, between brass ends. Returns (brass, glass); the oil is its own part."""
    b = BRASS()
    br = join([(turn([(0, 0), (r * 0.55, 0), (r * 0.55, r * 0.7), (r * 1.15, r * 1.0), (r * 1.15, r * 1.35), (0, r * 1.35)], r * 0.1, 36, mat=b), T()),
               (turn([(0, r * 4.15), (r * 1.15, r * 4.15), (r * 1.15, r * 4.55), (r * 0.6, r * 4.9), (r * 0.3, r * 4.95), (r * 0.3, r * 5.5), (r * 0.62, r * 5.6), (r * 0.62, r * 6.1), (0, r * 6.2)], r * 0.1, 36, mat=b), T())]
              + [(rod(r * 0.09, r * 1.3, r * 4.2, "Z", b, 0.0005, 8), T(r * 1.04 * math.cos(a), r * 1.04 * math.sin(a), 0)) for a in (0.6, 2.7, 4.8)])
    gl = turn([(r * 0.92, r * 1.36), (r * 0.92, r * 4.14)], 0, 36, mat=GLASS())
    return br, gl


def involute(N, m, w, mat, extra=None):
    """A spur gear on X: true involute flanks, 20 degrees."""
    R, al = N * m / 2, math.radians(20)
    rb, ro, ri = R * math.cos(al), R + m, R - 1.25 * m
    inv = lambda q: math.tan(q) - q
    psi = lambda r: math.pi / (2 * N) + inv(al) - inv(math.acos(min(1, rb / max(r, rb))))
    rr = np.linspace(max(ri, rb * 0.995), ro, 7)
    one = [(ri, -psi(ri) - 0.035)] + [(r, -psi(r)) for r in rr] + [(r, psi(r)) for r in rr[::-1]] + [(ri, psi(ri) + 0.035)]
    P = []
    for i in range(N):
        # A gap lies towards -Y, where the rack's tooth comes in.
        c = math.pi + (i + 0.5) * 2 * math.pi / N
        P += [(r * math.cos(c + a), r * math.sin(c + a)) for r, a in one]
    return _toothed(np.array(P), w, mat)


def _toothed(P, w, mat, e=0.0012):
    """A toothed outline in YZ, w wide along X, lightly chamfered, its flanks shaded as they were cut."""
    g = flatbar(P, w, e, 1, mat)
    # (Averaged normals would melt the teeth: every wall takes its own face's normal unless its neighbour is close to it.)
    n4 = int((g.n == 4).sum())
    lo = g.lo[:n4 * 4].reshape(-1, 4)
    p = g.V[lo]
    f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-12)
    N = g.N[:n4 * 4].reshape(-1, 4, 3)
    ok = np.sum(N * f[:, None], -1, keepdims=True) > math.cos(math.radians(14))
    g.N[:n4 * 4] = np.where(ok, N, f[:, None]).reshape(-1, 3)
    return g.at(Rz(90))


def rack_geo(z0, z1, z2, w, m, mat):
    """A rack with its teeth towards +Y, cut from z0 to z1, plain bar from there to z2. A tooth stands level with the pinion's middle. Origin on the pitch line, level with it."""
    p = math.pi * m
    t = math.tan(math.radians(20))
    top, bot = m, -1.25 * m
    k0, k1 = math.ceil((z0 + p / 2) / p), math.floor((z1 - p / 2) / p)
    P = [(-0.062, z0), (bot, z0)]
    for k in range(k0, k1 + 1):
        c = k * p
        P += [(bot, c - p / 4 - 1.25 * m * t), (top, c - p / 4 + m * t), (top, c + p / 4 - m * t), (bot, c + p / 4 + 1.25 * m * t)]
    P += [(bot, z2), (-0.062, z2)]
    return _toothed(np.array(P), w, mat, 0.0015)


def contours(f, x0, x1, z0, z1, h, level):
    """The closed lines where f(x, z) = level: marching squares, then every point put exactly on the line."""
    xs, zs = np.arange(x0, x1 + h, h), np.arange(z0, z1 + h, h)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    F = f(X, Z) - level
    s = F < 0
    nxt, pt = {}, {}
    side = lambda i, j, k: {0: (i, j, 0), 1: (i + 1, j, 1), 2: (i, j + 1, 0), 3: (i, j, 1)}[k]
    c = s[:-1, :-1] * 1 + s[1:, :-1] * 2 + s[1:, 1:] * 4 + s[:-1, 1:] * 8
    TAB = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 5: [(3, 0), (1, 2)], 6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)], 9: [(2, 0)], 10: [(0, 1), (2, 3)], 11: [(2, 1)], 12: [(1, 3)], 13: [(1, 0)], 14: [(0, 3)]}
    for i, j in np.argwhere((c > 0) & (c < 15)):
        for a, b in TAB[int(c[i, j])]:
            nxt[side(i, j, a)] = side(i, j, b)
    for (i, j, k) in nxt:
        a, b = F[i, j], (F[i + 1, j] if k == 0 else F[i, j + 1])
        t = a / (a - b)
        pt[(i, j, k)] = (xs[i] + (t * h if k == 0 else 0), zs[j] + (t * h if k == 1 else 0))
    out = []
    while nxt:
        e0, e = next(iter(nxt.items()))
        del nxt[e0]
        ln = [pt[e0]]
        while e in nxt:
            ln.append(pt[e])
            e = nxt.pop(e)
        if e == e0 and len(ln) > 8:
            P = np.array(ln)
            for _ in range(4):
                e1 = 5e-4
                gx = (f(P[:, 0] + e1, P[:, 1]) - f(P[:, 0] - e1, P[:, 1])) / (2 * e1)
                gz = (f(P[:, 0], P[:, 1] + e1) - f(P[:, 0], P[:, 1] - e1)) / (2 * e1)
                d = f(P[:, 0], P[:, 1]) - level
                q = np.maximum(gx * gx + gz * gz, 0.3)
                P -= np.clip(np.stack([d * gx / q, d * gz / q], 1), -h, h)
            out.append(P)
    return out


# ---- letters in relief
def _rings(key):
    z = np.load(os.path.join(TEX, "press-type.npz"))
    p, n, s = z[key + "_p"].astype(float), z[key + "_r"].astype(int), z[key + "_s"].astype(int)
    out, i, seen = [], 0, set()
    for k, q in zip(n, s):
        r = p[i:i + k]
        i += k
        a = np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1])
        outer = int(q) not in seen
        seen.add(int(q))
        if (a > 0) != outer:
            r = r[::-1]
        out.append(r)
    return out


def relief(rings, top, tall, inked, metal, e=0.0011, run=0.0022):
    """Letters standing `tall` proud, their faces at y = top looking to +Y: inked faces, and the ink a little way down their sides."""
    ins, parts = [], []
    for r in rings:
        s = np.roll(r, -1, 0) - r
        s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
        nj = np.stack([s[:, 1], -s[:, 0]], 1)          # of the side that starts at j
        np_ = np.roll(nj, 1, 0)                         # of the one that ends there
        av = nj + np_
        ln = np.maximum(np.linalg.norm(av, axis=1, keepdims=True), 1e-6)
        av = av / ln
        soft = np.sum(nj * np_, 1, keepdims=True) > math.cos(math.radians(28))
        q = r - av * e * np.minimum(2 / ln, 1.8)
        ins.append(q)
        n = len(r)
        j2 = (np.arange(n) + 1) % n
        na, nb = np.where(soft, av, nj), np.where(soft, av, np_)[j2]
        lv = [(q, top, 1, 1.0), (r, top - e, 1, 0.0), (r, top - run, 0, 0.0), (r, top - tall, 0, 0.0)]
        V = np.concatenate([np.stack([c[:, 0], np.full(n, y), c[:, 1]], 1) for c, y, _, _ in lv])
        F, N, W, mi = [], [], [], []
        for i in range(3):
            a = np.arange(n)
            F.append(np.stack([i * n + a, i * n + j2, (i + 1) * n + j2, (i + 1) * n + a], 1))
            k0, k1 = (0.7, 0.7) if i == 0 else (0.0, 0.0)
            v = lambda q2, k: np.stack([q2[:, 0] * math.sqrt(1 - k * k), np.full(n, k), q2[:, 1] * math.sqrt(1 - k * k)], 1)
            N.append(np.stack([v(na, k0), v(nb, k0), v(nb, k1), v(na, k1)], 1))
            mi.append(np.full(n, 0 if i < 2 else 1))
            W.append(np.full((n, 4, 2), (0.0, 0.0)))
            if i == 2:
                W[-1][:, 2:, 1] = 1.0
        g = Geo(V, np.concatenate(F), np.full(3 * n, 4), np.concatenate(N).reshape(-1, 3), np.concatenate(W).reshape(-1, 2), None, np.concatenate(mi), [inked, metal])
        a, b, c = g.V[g.lo[:3]]
        u, v = b - a, c - a
        parts.append(g if np.dot((u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]), g.N[0]) > 0 else g.turned())
    P = np.concatenate(ins)
    t = _fill(P, [len(q) for q in ins])
    p = P[t]
    ccw = (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0]) > 0
    t = np.where(ccw[:, None], t[:, ::-1], t)
    parts.append(Geo(np.stack([P[:, 0], np.full(len(P), top), P[:, 1]], 1), t.ravel(), np.full(len(t), 3), np.tile([0, 1.0, 0], (3 * len(t), 1)), None, None, None, [inked]))
    return join(parts)




# ---- what stands still, and is the same three times
MOD_ = 2 * RP / NT


def body_geo():
    """Everything on a press that never moves and is alike on all three."""
    en, st, br, ir = ENAMEL(), STEEL(along="Z"), BRASS(), IRON()
    P = []
    size = (-2.0, -0.36, 0.88), (2.0, 0.36, 7.40)
    P.append((cast("portal", portal_f, *size, 0.0125, en, 46000), T(0, FY, 0)))
    P.append((cast("back", portal_f, *size, 0.0160, en, 17000), T(0, RY, 0) @ Rz(180)))
    P.append(cast("bridge", bridge_f, (-1.55, -0.08, 3.70), (1.55, 1.58, 5.98), 0.0110, en, 21000))
    P.append(cast("rear", rear_f, (-1.68, 1.44, 5.40), (1.36, 2.56, 6.12), 0.0120, en, 11000))
    P.append(cast("anvil", anvil_f, (-1.42, 0.88, 2.26), (1.42, 1.60, 3.05), 0.0125, en, 9000))
    P.append(cast("bracket", bracket_f, (-1.54, -0.10, 2.70), (1.54, 0.66, 3.40), 0.0085, en, 18000))
    P.append(cast("side", side_f, (-1.62, -0.10, 0.88), (1.62, 1.60, 1.82), 0.0150, en, 7000))

    # The liner's work on the front portal: a gold line, and an ivory hair inside it.
    y = FY - WEB - 0.0007
    for lev, w, m, sd in ((-0.0500, 0.0085, GOLD(), 3), (-0.0665, 0.0030, IVORY(), 5)):
        P.append(ribbon(contours(stripe2, -1.80, 1.80, 0.92, 7.40, 0.007, lev), w, y, m, sd))

    # Stays between the portals, and the nuts that draw them up.
    a, b = FY + FLG, RY - FLG
    stay = join([rod(0.042, a - 0.02, b + 0.02, "Y", STEEL(along="Y"), 0.002)]
                + [collar(0.041, 0.074, *q, "Y", STEEL(along="Y"), 0.006) for q in ((a, a + 0.045), (b - 0.045, b))])
    big = stud(0.135, st, st)
    for sx in (-1, 1):
        for x, z in TIES:
            P.append((stay, T(sx * x, 0, z)))
            P.append((big, T(sx * x, FY - PAD, z) @ Rx(90) @ Rz(17 * x + 9 * z)))
            P.append((big, T(sx * x, RY + PAD, z) @ Rx(-90) @ Rz(17 * x)))
        P.append((stud(0.125, st, st), T(sx * FOOT_TIE[0], FY - PAD, FOOT_TIE[1]) @ Rx(90) @ Rz(11 * sx)))
        # Held down to the deck.
        ft = stud(0.070, ir, ir, STEEL(along="Z"), 1.0)
        for bx in (1.215, 1.80):
            for by in (-0.235, 0.235):
                P.append((ft, T(sx * bx, FY + by, DECK + 0.089) @ Rz(40 * bx + 100 * by)))
                P.append((ft, T(sx * bx, RY + by, DECK + 0.089) @ Rz(60 * bx + 70 * by)))
    # The eye it was lifted in by.
    ey = [(0.074 * math.cos(q), 0, 0.074 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    eye = join([(take(L.tube("eye", ey, 0.0245, 16, True), ir, 60), T(0, 0, 0.128)), (turn([(0, 0), (0.076, 0), (0.076, 0.016), (0.040, 0.044), (0.030, 0.066), (0, 0.066)], 0.006, 40, mat=ir), T())])
    for yy in (FY, RY):
        P.append((eye, T(0, yy, ZC + RO - 0.005)))

    # The main bearing: a bronze shell, its cap's studs, its oil cup.
    sh = STEEL(along="Y")
    P.append((collar(0.080, 0.112, 0.485, 0.835, "Y", br, 0.006), T(0, 0, ZC)))
    P.append((collar(0.080, 0.112, 1.520, 1.880, "Y", br, 0.006), T(0, 0, ZC)))
    nt = stud(0.058, st, st)
    for sx in (-1, 1):
        P.append((nt, T(sx * 0.215, 0.66, ZC + 0.058)))
    P.append((oil_cup(0.027), T(0, 0.66, ZC + 0.188)))
    P.append((oil_cup(0.024), T(0, 1.66, ZC + 0.168)))
    # The bridge's bolts into the front portal's back are out of sight; its bushes for the two rack rods are not.
    for sx in (-1, 1):
        # (The rod runs in the upper bush; the lower one lets the bar of the rack up into the iron.)
        P.append((collar(0.0455, 0.076, BRIDGE_Z - 0.020, BRIDGE_Z + 0.222, "Z", br, 0.006), T(sx * RX, CY, 0)))
        P.append((collar(0.0550, 0.078, BRIDGE_Z - 0.235, BRIDGE_Z - 0.090, "Z", br, 0.006), T(sx * RX, CY, 0)))

    # The anvil's face: a ground steel plate let into its head.
    face = plate(1.06, 0.70, 0.108, 0.030, 0.007, 6, STEEL("press.ground", "XZ", 0.17, 1.0))
    P.append((face, T(0, 0.842, 2.638)))
    cs = capscrew(0.020, st)
    for sx in (-1, 1):
        for z in (2.345, 2.931):
            P.append((cs, T(sx * 0.470, 0.7885, z) @ Ry(33 * sx + z * 90)))
        for z in (2.50, 2.81):
            P.append((stud(0.066, st, st), T(sx * 1.31, 1.36, z) @ Rx(90) @ Rz(20 * z)))

    # The rocker shaft's bearings: split bronze, two nuts each, a sight-feed oiler on top.
    ob, og = oiler(0.030)
    nt = stud(0.046, st, st)
    sx_ = STEEL(along="X")
    for s in (-1, 1):
        P.append((collar(0.0605, 0.096, 0.935, 1.168, "X", br, 0.005), T(0, PY, PZ) @ (T() if s > 0 else Rz(180))))
        for q in (-1, 1):
            P.append((nt, T(s * 1.05, PY + q * 0.137, PZ + 0.058) @ Rz(25 * q)))
        P += [(ob, T(s * 1.05, PY, PZ + 0.126)), (og, T(s * 1.05, PY, PZ + 0.126))]
        # Bolts through the bracket's flange, seen past the column's edge.
        # The brass slipper the rack runs against.
        P.append((plate(0.094, 0.186, 0.073, 0.008, 0.004, 3, br), T(s * RX, 0.2210, SHOE_Z)))
        for q in (-0.055, 0.055):
            P.append((stud(0.026, st, st), T(s * RX, 0.111, SHOE_Z + q) @ Rx(90) @ Rz(300 * q)))
        P.append((stud(0.036, st, st), T(s * 1.12, 0.113, SHOE_Z) @ Rx(90) @ Rz(12)))

    # The ink drum's cheeks, hung from the bridge, and the guides for the roller's hangers.
    dy, dz, dr = DRUM
    ck = [(-0.052, -0.070), (0.052, -0.070), (0.128, 0.020), (0.128, 0.200), (0.010, 0.200), (-0.060, 0.030)]
    for s in (-1, 1):
        o = _rounded(np.array(ck), 0.030)
        P.append((flatbar(o, 0.020, 0.005, 3, ir), T(s * 0.515, dy, dz) @ Rz(90)))
        P.append((collar(0.020, 0.036, -0.016, 0.016, "X", br, 0.003, 32), T(s * 0.515, dy, dz)))
        P.append((plate(0.052, 0.060, 0.022, 0.006, 0.004, 3, br), T(s * 0.478, 0.1605, 4.02)))
        P.append((plate(0.052, 0.040, 0.012, 0.006, 0.003, 3, br), T(s * 0.478, 0.1290, 4.02)))

    # The cross shaft's bearing and the gearbox: flange bolts all round, a level glass.
    P.append((collar(0.056, 0.086, -1.575, -1.365, "X", br, 0.005), T(0, JACK_Y, ZC)))
    P.append((oil_cup(0.022), T(-1.47, JACK_Y, ZC + 0.115)))
    nt = stud(0.030, st, st)
    for q in (-0.21, -0.07, 0.07, 0.21):
        for s in (-1, 1):
            P.append((nt, T(s * 0.292, JACK_Y + q, ZC + 0.012)))
            P.append((nt, T(q, JACK_Y + s * 0.292, ZC + 0.012)))
    # The bracket flanges' bolts and the clutch's trip on the crank side.
    trip = [(-0.030, -0.030), (0.030, -0.030), (0.034, 0.150), (0.012, 0.260), (-0.012, 0.260), (-0.034, 0.150)]
    P.append((flatbar(_rounded(np.array(trip), 0.016), 0.026, 0.005, 3, STEEL(along="Z")), T(0.300, 0.600, ZC - 0.30) @ Ry(-24)))
    P.append((stud(0.040, st, st), T(0.300, 0.586, ZC - 0.30) @ Rx(90)))

    # On the columns: rings for the gauge and the number, the lamp's foot, the hand wheel's bearing.
    fy = FY - PAD
    P.append((turn([(0.120, 0), (0.158, 0), (0.158, 0.012), (0.149, 0.026), (0.136, 0.026), (0.132, 0.018)], 0.004, 72, mat=br), T(COLX, fy, PLATE_Z) @ Rx(90)))
    P.append((turn([(0.124, 0), (0.150, 0), (0.150, 0.008), (0.142, 0.017), (0.133, 0.017), (0.129, 0.010)], 0.003, 72, mat=br), T(-COLX, fy, PLATE_Z) @ Rx(90)))
    P.append((flatbar(L.circle(0.131, 72), 0.010, 0.002, 2, _plaque("press.dial", "press-dial.png", True), (0.262, 0.262)), T(COLX, fy - 0.0145, PLATE_Z)))
    P.append((turn([(0.1345, 0.0245), (0.090, 0.0290), (0.045, 0.0312), (0, 0.0318)], 0, 48, mat=GLASS()), T(COLX, fy, PLATE_Z) @ Rx(90)))
    P.append(lamp_geo())
    return join(P)


def _rounded(P, r, seg=6):
    """Any outline with its corners turned to a radius."""
    P = np.asarray(P, float)
    n = len(P)
    out = []
    for i in range(n):
        a, p, b = P[i - 1], P[i], P[(i + 1) % n]
        u, v = (a - p), (b - p)
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        u, v = u / lu, v / lv
        th = math.acos(np.clip(np.dot(u, v), -1, 1))
        t = min(r / math.tan(th / 2), 0.45 * lu, 0.45 * lv)
        q0, q1 = p + u * t, p + v * t
        for k in np.linspace(0, 1, seg + 1):
            out.append((1 - k) ** 2 * q0 + 2 * k * (1 - k) * p + k * k * q1)
    return np.array(out)


def ribbon(lines, w, y, mat, seed=1, hand=0.10):
    """A brush line w wide, never quite even, facing us."""
    rng = np.random.default_rng(seed)
    V, F, o = [], [], 0
    for P in lines:
        # Even steps along it, as many as its bends need.
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([P, P[:1]]), axis=0), axis=1))])
        Q = np.concatenate([P, P[:1]])
        tq = np.diff(Q, axis=0)
        bend = np.abs((np.diff(np.unwrap(np.arctan2(tq[:, 1], tq[:, 0])), append=np.nan)))
        bend = np.nan_to_num(bend, nan=0.0)
        # (Steps as short as the bend is sharp: 5 degrees each, and never more than 40 mm.)
        g = np.concatenate([[0], np.cumsum(np.maximum(np.diff(d) / 0.040, np.convolve(bend, [0.25, 0.5, 0.25], "same") / math.radians(5.0)))])
        n = max(24, int(g[-1]))
        s = np.interp(np.linspace(0, g[-1], n, endpoint=False), g, d)
        P = np.stack([np.interp(s, d, Q[:, 0]), np.interp(s, d, Q[:, 1])], 1)
        t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        nr = np.stack([-t[:, 1], t[:, 0]], 1)
        a = np.arange(n) / n * 2 * np.pi
        wob = sum(np.sin(a * k + rng.uniform(0, 6.28)) for k in rng.integers(3, max(5, n // 12), 6)) / 3.5
        ww = w / 2 * (1 + hand * wob)[:, None]
        for q in (P + nr * ww, P - nr * ww):
            V.append(np.stack([q[:, 0], np.full(n, y), q[:, 1]], 1))
        i = np.arange(n)
        j = (i + 1) % n
        f = np.stack([o + i, o + j, o + n + j, o + n + i], 1)
        v = np.concatenate(V[-2:])
        a_, b_, c_ = v[f[0] - o][:3]
        F.append(f if np.cross(b_ - a_, c_ - a_)[1] < 0 else f[:, ::-1])
        o += 2 * n
    F = np.concatenate(F)
    return Geo(np.concatenate(V), F, np.full(len(F), 4), np.tile([0, -1.0, 0], (4 * len(F), 1)), None, None, None, [mat])


LAMP_AT = Matrix.Translation((1.020, -0.485, 3.215))
LAMP_AIM = (0.0, 0.50, 2.690)


# Its light comes out of the whole of its mouth, thirty centimetres across. While we stand close it is taken from the
# lower near side of that: from the middle the right-hand rack throws its shadow over a corner of the job, just where PAID is.
FROM = (-0.069, -0.072, 0.0)
AMBER = 1.6                         # (what mats.amber burns with)


def close(t):
    """1 while the film is among the presses, 0 when it is anywhere else: what is set for the near view is put back with this."""
    return float(L.smoothstep(t, 42.4, 44.0) * (1 - L.smoothstep(t, 57.0, 58.3)))


def rims(t):
    """How dark the hand wheels' rims are: black before the first of them comes into the picture (44.8), steel again when the last has left it (57.75)."""
    return float(L.smoothstep(t, 43.4, 44.5) * (1 - L.smoothstep(t, 57.95, 58.35)))


def edge_light(t):
    """
    Sam's own light is driven out under the die at every blow: what is left to see of the tile then is its lit edge, and the eye
    keeps hold of it. (Called for every moment of the film, so that nothing of it is left on the tile anywhere else.)
    """
    lit = sum(math.exp(-(t - ts) / 0.34) if t > ts else max(0.0, 1 - (ts - t) / 0.07) ** 2 for ts in STAMPS) * close(t)
    for n in M.amber().node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            n.inputs["Emission Strength"].default_value = AMBER * (1 + L.K("amber.blow", 1.5) * lit)


def _lamp_turn():
    from mathutils import Vector

    d = Vector(LAMP_AIM) - LAMP_AT.translation
    return LAMP_AT @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()


def lamp_geo():
    """The minder's lamp: an enamel reflector on a jointed brass arm, bolted to the right-hand column, looking at the work."""
    br, en = BRASS(), ENAMEL("press.lampshade", (0.0065, 0.0095, 0.0080), 0.18)
    fy = FY - PAD
    st = STEEL(along="Z")
    P = [(turn([(0, 0), (0.072, 0), (0.072, 0.010), (0.050, 0.020), (0.024, 0.030), (0.020, 0.062), (0, 0.062)], 0.004, 40, mat=br), T(COLX, fy, SIDE_Z) @ Rx(90))]
    for a in (30, 150, 270):
        P.append((stud(0.017, st, st), T(COLX + 0.056 * math.cos(math.radians(a)), fy - 0.010, SIDE_Z + 0.056 * math.sin(math.radians(a))) @ Rx(90)))
    a, b = np.array([COLX, fy - 0.075, SIDE_Z]), np.array([1.300, -0.610, 3.500])
    M_ = _lamp_turn()
    n = np.array(M_ @ Matrix.Translation((0, 0, -0.178)).to_translation())
    for p in (a, b):
        P.append((turn([(0, -0.024), (0.021, -0.024), (0.026, -0.012), (0.026, 0.012), (0.021, 0.024), (0, 0.024)], 0.004, 28, "Y", mat=br), T(*p)))
        P.append((turn([(0, 0), (0.011, 0), (0.011, 0.010), (0.004, 0.014), (0, 0.014)], 0.002, 18, mat=br), T(*(p + np.array([0, -0.024, 0]))) @ Rx(90)))
    P.append((take(L.tube("arm", [a, a + (b - a) * 0.5, b], 0.0105, 14), br, 50), T()))
    P.append((take(L.tube("arm", [b, b + (n - b) * 0.45 + np.array([0, 0, 0.012]), n], 0.0095, 14), br, 50), T()))
    # The shade looks along +Z of its own: a spun cone that opens a little faster towards its mouth, a neck
    # with two cooling slots, and the white of its inside carried over the rolled lip.
    r_ = lambda z: 0.0480 + 0.104 * ((z + 0.090) / 0.140) ** 1.22
    cone = [(r_(z), z) for z in np.linspace(-0.086, 0.046, 15)]
    neck = [(0.024, -0.166), (0.0305, -0.163), (0.0305, -0.150), (0.0285, -0.149), (0.0285, -0.145), (0.0305, -0.144), (0.0305, -0.134), (0.0285, -0.133), (0.0285, -0.129), (0.0305, -0.128), (0.0305, -0.112), (0.0340, -0.101)]
    P.append((turn(neck + cone + [(0.1530, 0.0480)], 0.0012, 80, mat=en, k=2), M_))
    lip = [(0.1530, 0.0475), (0.1590, 0.0490), (0.1615, 0.0530), (0.1600, 0.0575), (0.1555, 0.0590), (0.1510, 0.0560)]
    ins = [(q - 0.0034, z + 0.0020) for q, z in cone[::-1]] + [(0.036, -0.089), (0, -0.090)]
    P.append((turn(lip + ins, 0.0015, 80, mat=M.white_enamel(), k=2), M_))
    for z, w in ((0.0290, 0.0036), (-0.0760, 0.0026)):
        P.append((turn([(r_(z - w / 2) - 0.0004, z - w / 2), (r_(z - w / 2) + 0.0006, z - w / 2), (r_(z + w / 2) + 0.0006, z + w / 2), (r_(z + w / 2) - 0.0004, z + w / 2)], 0.0002, 80, mat=GOLD(), k=1), M_))
    P.append((turn([(0, -0.186), (0.022, -0.186), (0.024, -0.182), (0.024, -0.164), (0, -0.164)], 0.002, 28, mat=br), M_))
    P.append((turn([(0.017, -0.095), (0.017, -0.070), (0, -0.070)], 0.002, 24, mat=br), M_))
    P.append((turn([(0.0, -0.072), (0.014, -0.070), (0.017, -0.055), (0.030, -0.030), (0.033, -0.010), (0.024, 0.012), (0, 0.022)][0:], 0.012, 28, mat=BULB()), M_))
    return join(P)


# ---- what moves
def wheel_geo():
    """The flywheel on its shaft. Origin on the shaft, at the wheel's middle."""
    en, st = ENAMEL(), STEEL(along="Y")
    R = WHEEL_R
    w = cast("wheel", wheel_f(R, 0.185, 0.105, 0.215, 0.150, 6, 0.42, 0.074, 0.048, 0.070, 0.044, 0.0, 0.018, 0.050), (-R, -0.16, -R), (R, 0.16, R), 0.0115, en, 20000)
    P = [w]
    # The tread and the two lips of the rim are turned bright.
    P.append(turn([(R - 0.020, -0.1062), (R - 0.003, -0.1062), (R + 0.0022, -0.100), (R + 0.0022, 0.100), (R - 0.003, 0.1062), (R - 0.020, 0.1062)], 0.002, 180, "Y", STEEL("press.tread", "Y", 0.15, 1.05)))
    for s in (1, -1):
        g = [band(R - 0.052, R - 0.0425, -0.1058, GOLD()), band(R - 0.0635, R - 0.0605, -0.1058, IVORY()), band(R - 0.1585, R - 0.149, -0.1058, GOLD()), band(0.162, 0.1695, -0.1508, GOLD(), 72)]
        P += [(q, Rx(0) if s > 0 else Rz(180)) for q in g]
    # Its shaft runs from the clutch to the gearbox; the key is drawn up in the hub.
    P.append(rod(0.080, 0.855 - WHEEL_Y, 1.98 - WHEEL_Y, "Y", st, 0.004, 56))
    for s in (-1, 1):
        P.append(collar(0.079, 0.108, *sorted((s * 0.149, s * 0.186)), "Y", st, 0.006))
    P.append((plate(0.036, 0.055, 0.075, 0.003, 0.003, 2, BRASS()), T(0, -0.170, 0.103)))
    # The clutch's drum, notched: the trip drops into it once a turn.
    P.append(collar(0.079, 0.185, 0.860 - WHEEL_Y, 0.935 - WHEEL_Y, "Y", st, 0.006))
    for i in range(6):
        P.append((stud(0.030, BRASS(), BRASS()), Ry(60 * i + 30) @ T(0, 0.860 - WHEEL_Y, 0.150) @ Rx(90)))
    return join(P)


def crank_geo():
    """The crank, its pin straight up. Origin on the main shaft, in the disc's middle plane (y = 0.42)."""
    en, st = ENAMEL(), STEEL(along="Y")
    c = cast("crank", crank_f, (-0.42, -0.08, -0.42), (0.42, 0.08, 0.42), 0.0075, en, 9000)
    P = [c, collar(0.408, 0.4172, -0.052, 0.052, "Y", STEEL("press.tread", "Y", 0.15, 1.05), 0.004, 120)]
    P += [band(0.373, 0.379, -0.0607, GOLD(), 120)]
    P.append(rod(0.079, -0.074, 0.430, "Y", st, 0.006, 56))
    P.append((stud(0.070, st, st), T(0, -0.074, 0) @ Rx(90)))
    # The pin the rod turns on.
    y0 = CY - 0.42
    P.append((rod(0.062, y0 - 0.074, -0.05, "Y", st, 0.005, 48), T(0, 0, RC)))
    P.append((collar(0.060, 0.092, y0 + 0.059, -0.064, "Y", st, 0.004), T(0, 0, RC)))
    P.append((turn([(0, 0), (0.090, 0), (0.090, 0.014), (0.082, 0.020), (0, 0.020)], 0.004, 48, mat=st), T(0, y0 - 0.060, RC) @ Rx(90)))
    P.append((stud(0.046, BRASS(), None), T(0, y0 - 0.080, RC) @ Rx(90) @ Rz(14)))
    return join(P)


def rod_geo():
    """The connecting rod, standing on its lower pin."""
    st, br = STEEL("press.rod", "Z", 0.17, 0.95), BRASS()
    r = cast("rod", rod_f, (-0.18, -0.07, -0.13), (0.18, 0.07, LROD + 0.18), 0.0062, st, 9000)
    P = [r, (collar(0.0625, 0.101, -0.0585, 0.0585, "Y", br, 0.004), T(0, 0, LROD)), collar(0.0405, 0.067, -0.0525, 0.0525, "Y", br, 0.004)]
    n = stud(0.040, st, st)
    for s in (-1, 1):
        P.append((n, T(s * 0.128, 0, LROD + 0.097)))
        P.append((n, T(s * 0.128, 0, LROD - 0.097) @ Rx(180)))
    P.append((oil_cup(0.020), T(0, 0, LROD + 0.158)))
    return join(P)


def yoke_geo():
    """The yoke. Origin on its pin, in the rod's plane."""
    en, st, br = ENAMEL(), STEEL(along="Y"), BRASS()
    y = cast("yoke", yoke_f, (-0.72, -0.11, -0.16), (0.72, 0.11, 0.16), 0.0072, en, 10000)
    P = [y, rod(0.0400, -0.118, 0.118, "Y", st, 0.004, 40)]
    P.append((turn([(0, 0), (0.066, 0), (0.066, 0.010), (0.058, 0.016), (0, 0.016)], 0.004, 40, mat=br), T(0, -0.100, 0) @ Rx(90)))
    P.append((stud(0.030, st, None), T(0, -0.116, 0) @ Rx(90)))
    for s in (-1, 1):
        P.append((collar(0.0455, 0.064, -0.112, 0.110, "Z", br, 0.004), T(s * RX, 0, 0)))
    return join(P)


COLLAR = Y_TOP - 0.105 - 0.104      # the top of the collars the springs stand on, at rest


def racks_geo():
    """Both racks with their rods and nuts, as they hang at rest. Origin on the pinions' level, in the rod's plane."""
    st, br = STEEL("press.rack", "Z", 0.17, 0.92), BRASS()
    # One forging: the bar still fills its shoe when the die is right down, and only then does the rod begin.
    rk = rack_geo(-0.105, 0.545, 0.842, 0.076, MOD_, STEEL("press.teeth", "Z", 0.20, 0.85))
    P = []
    z0 = -PZ
    for s in (-1, 1):
        X = T(s * RX, 0, 0)
        P.append((rk, T(s * RX, PY - RP - CY, 0)))
        P.append((turn([(0, 0), (0.0525, 0), (0.0525, 0.012), (0.0452, 0.034), (0, 0.034)], 0.004, 44, mat=st), T(s * RX, 0, 0.840)))
        P.append((rod(0.045, 0.850, Y_TOP + 0.335 + z0, "Z", st, 0.007, 44), X))
        P.append((collar(0.044, 0.070, COLLAR - 0.0195 + z0, COLLAR + z0, "Z", st, 0.005), X))
        # Two nuts, one locked on the other.
        P.append((turn([(0.044, 0), (0.074, 0), (0.074, 0.010), (0.044, 0.010)], 0.003, 44, mat=st), T(s * RX, 0, Y_TOP + 0.1105 + z0)))
        P.append((nut(0.124, 0.060, br), T(s * RX, 0, Y_TOP + 0.1205 + z0) @ Rz(12 * s)))
        P.append((nut(0.124, 0.040, br), T(s * RX, 0, Y_TOP + 0.1825 + z0) @ Rz(40 + 9 * s)))
    return join(P)


def spring_geo():
    return coil(0.0600, 0.0085, 4.6, 1.0, STEEL("press.spring", "Z", 0.22, 0.75))


def rocker_geo():
    """What the die is carried by, as it stands at the blow. Origin on the rocker shaft."""
    st = STEEL(along="X")
    r = cast("rocker", rocker_f, (-0.48, -0.16, -0.66), (0.48, 0.18, 0.13), 0.0048, FLATTED(), 70000)
    P = [r, rod(0.060, -1.235, 1.235, "X", st, 0.006, 48)]
    pin = involute(NT, MOD_, 0.156, STEEL("press.teeth", "Z", 0.20, 0.85))
    for s in (-1, 1):
        P.append((pin, T(s * RX, 0, 0)))
        P.append(collar(0.059, 0.098, *sorted((s * (RX + 0.076), s * (RX + 0.118))), "X", st, 0.006))
        P.append(collar(0.059, 0.098, *sorted((s * (RX - 0.076), s * (RX - 0.100))), "X", st, 0.005))
        P.append(collar(0.059, 0.082, *sorted((s * 1.180, s * 1.212)), "X", st, 0.006))
        P.append((stud(0.020, st, None), T(s * (RX + 0.097), 0, 0.097)))
    # The chase: a steel frame that carries the brass, held at its corners.
    P.append((plate(0.900, 0.626, 0.042, 0.020, 0.005, 5, STEEL("press.chase", "XZ", 0.22, 0.62)), T(0, 0.188, -0.332)))
    # The liner's work here too, a gold line in each field between the braces, seen as it comes over.
    P.append(ribbon(contours(panel2, -0.46, 0.46, -0.66, -0.06, 0.004, -0.034), 0.0070, 0.138 - 0.030 - 0.0007, GOLD(), 7))
    return join(P)


def die_plate(k):
    """Press k's brass: the plate, the type standing on it, the bar and screws that lock it. In the rocker's own place."""
    ty, st = TYPE(), STEEL("press.clamp", "X", 0.2, 0.8)
    zc = TM.RIDE + 0.005 - PZ                  # the job's middle, from the shaft
    P = []
    hole = None
    if k == 2:
        cx, cz, a, w, h = _paid_at()
        o = L.rounded_rect(w + 0.034, h + 0.030, 0.012, 5)
        c, s = math.cos(a), math.sin(a)
        hole = np.stack([cx + o[:, 0] * c - o[:, 1] * s, cz + zc + o[:, 0] * s + o[:, 1] * c], 1)
    out = L.rounded_rect(0.862, 0.588, 0.010, 5) + np.array([0, -0.332])
    if hole is None:
        P.append(flatbar(out, 0.030, 0.0035, 3, ty).at(T(0, 0.221, 0)))
    else:
        g = take(L.extrude("die", out, 0.030, 0.0025, 2, [hole[::-1]]), ty, 32)
        P.append(g.at(T(0, 0.221, 0)))
    P.append(relief([r + np.array([0, zc]) for r in _rings(("sheet", "quote", "invoice")[k])], FACE, 0.0105, INK(), ty))
    # Locked up: a steel bar along the head, five screws; one in each corner.
    P.append((plate(0.800, 0.046, 0.0085, 0.008, 0.003, 4, st), T(0, 0.2395, -0.108)))
    sc = capscrew(0.0125, st)
    for x in (-0.34, -0.17, 0, 0.17, 0.34):
        P.append((sc, T(x, 0.2434, -0.108) @ Rz(180) @ Ry(37 + 410 * x)))
    sc = capscrew(0.0105, st)
    for x in (-0.405, 0.405):
        for z in (-0.605, -0.332, -0.060):
            P.append((sc, T(x, 0.2358, z) @ Rz(180) @ Ry(90 * x + 700 * z)))
    return join(P)


def _paid_at():
    return [float(v) for v in np.load(os.path.join(TEX, "press-type.npz"))["paid_at"]]


PAID_DROP = 0.0135    # the PAID block waits this far behind the type


def paid_geo():
    """The PAID block: its own little brass, its own red ink. Stands forward of the type when it is wanted."""
    zc = TM.RIDE + 0.005 - PZ
    cx, cz, a, w, h = _paid_at()
    b = plate(w + 0.028, h + 0.024, 0.026, 0.010, 0.003, 5, TYPE())
    P = [(b, T(cx, FACE + PROUD - 0.0105 - 0.013, cz + zc) @ Ry(-math.degrees(a)))]
    P.append(relief([r + np.array([0, zc]) for r in _rings("paid")], FACE + PROUD, 0.0105, INK_RED(), TYPE()))
    return join(P)


def roller_geo():
    """The form roller on its two hangers. Origin on the roller's middle."""
    st, br = STEEL(along="X"), BRASS()
    P = [rod(ROLL_R, -0.433, 0.433, "X", RUBBER(), 0.004, 72)]
    P.append(rod(0.0165, -0.500, 0.500, "X", st, 0.003, 28))
    return join(P)


def hanger_geo():
    """What the roller hangs in: two flat bars, up through their guides. Origin on the roller's middle."""
    st, br = STEEL("press.hanger", "Z", 0.2, 0.85), BRASS()
    P = []
    for s in (-1, 1):
        o = np.concatenate([[(0.034 * math.cos(a), 0.034 * math.sin(a)) for a in np.linspace(math.radians(152), math.radians(388), 26)], [(0.0145, 0.10), (0.0145, 0.93), (-0.0145, 0.93), (-0.0145, 0.10)]])
        P.append((flatbar(_rounded(o, 0.010, 3), 0.024, 0.004, 3, st), T(s * 0.478, 0, 0) @ Rz(90)))
        P.append((collar(0.016, 0.0275, 0.0115, 0.017, "X", br, 0.002, 28), T(s * 0.478, 0, 0) @ (T() if s > 0 else Rz(180))))
    return join(P)


def drum_geo():
    r = DRUM[2]
    return join([rod(r, -0.455, 0.455, "X", STEEL("press.drum", "X", 0.10, 0.35), 0.005, 80), rod(0.019, -0.535, 0.535, "X", STEEL(along="X"), 0.003, 28)])


def pulley_geo(R, name):
    """A flat-belt pulley on X, its arms swept, its face crowned and bright."""
    f = wheel_f(R, 0.052, 0.098, 0.098, 0.125, 5, 0.40, 0.040, 0.026, 0.034, 0.022, 0.0, 0.010, 0.026)
    w = cast(name, f, (-R, -0.13, -R), (R, 0.13, R), 0.0095, IRON(), 5500)
    P = [(w, Rz(-90))]
    P.append(turn([(R - 0.012, -0.0985), (R - 0.001, -0.0985), (R + 0.0015, -0.095), (R + 0.0050, 0), (R + 0.0015, 0.095), (R - 0.001, 0.0985), (R - 0.012, 0.0985)], 0.0015, 128, "X", STEEL("press.face", "X", 0.16, 0.9)))
    P.append((stud(0.028, STEEL(along="Z"), None), T(0.070, 0, 0.096)))
    return join(P)


def jack_geo():
    """The cross shaft and its pulley. Origin on the shaft, at the pulley."""
    st = STEEL(along="X")
    P = [pulley_geo(PULLEY_R, "pulley")]
    x0 = PULLEY_X
    P.append(rod(0.055, -2.075 - x0, -0.10 - x0, "X", st, 0.005, 40))
    P.append(collar(0.054, 0.086, -1.355 - x0, -1.320 - x0, "X", st, 0.005))
    P.append(collar(0.054, 0.086, -1.620 - x0, -1.585 - x0, "X", st, 0.005))
    return join(P)


def belt_geo():
    """The leather from the line shaft down to the press. Its u is metres along it."""
    c1, r1, c2, r2 = np.array([JACK_Y, ZC]), PULLEY_R + 0.0095, np.array([JACK_Y, SHAFT_Z]), SHAFT_R + 0.0095
    d = c2 - c1
    D_ = np.linalg.norm(d)
    off = math.acos((r1 - r2) / D_)
    base = math.atan2(d[1], d[0])
    pts = [c1 + r1 * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(base + off, base + 2 * math.pi - off, 72)]
    e0, e1 = pts[-1], c2 + r2 * np.array([math.cos(base - off), math.sin(base - off)])
    pts += [e0 + (e1 - e0) * k for k in np.linspace(0, 1, 12)[1:-1]]
    pts += [c2 + r2 * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(base - off, base + off, 48)]
    e0, e1 = pts[-1], pts[0]
    pts += [e0 + (e1 - e0) * k for k in np.linspace(0, 1, 12)[1:-1]]
    P = np.array(pts)
    n = len(P)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([P, P[:1]]), axis=0), axis=1))])
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nr = np.stack([t[:, 1], -t[:, 0]], 1)
    w, h = 0.085, 0.0042
    sec = [(-w, h - 0.002, -0.7, 0.7), (-w + 0.002, h, 0, 1), (w - 0.002, h, 0, 1), (w, h - 0.002, 0.7, 0.7), (w, -h + 0.002, 0.7, -0.7), (w - 0.002, -h, 0, -1), (-w + 0.002, -h, 0, -1), (-w, -h + 0.002, -0.7, -0.7)]
    k = len(sec)
    V = np.stack([np.stack([np.full(n, a), P[:, 0] + nr[:, 0] * b, P[:, 1] + nr[:, 1] * b], 1) for a, b, _, _ in sec], 1).reshape(-1, 3)
    N = np.stack([np.stack([np.full(n, a), nr[:, 0] * b, nr[:, 1] * b], 1) for _, _, a, b in sec], 1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
    i, j = i.ravel(), j.ravel()
    i2, j2 = (i + 1) % n, (j + 1) % k
    F = np.stack([i * k + j, i * k + j2, i2 * k + j2, i2 * k + j], 1)
    u = np.stack([s[i], s[i], s[i + 1], s[i + 1]], 1)
    v = np.array([q[0] for q in sec])
    UV = np.stack([u, np.stack([v[j], v[j2], v[j2], v[j]], 1)], -1).reshape(-1, 2)
    g = Geo(V, F, np.full(len(F), 4), N[F.ravel()], None, UV, None, [BELT()])
    a, b, c = g.V[g.lo[:3]]
    return g if np.dot(np.cross(b - a, c - a), g.N[0] + g.N[2]) > 0 else g.turned()


def hand_geo():
    """The hand wheel that sets the impression. Origin on its boss, turning on Y."""
    br, st = BRASS(), HANDRIM()
    P = [(turn([(0, 0), (0.044, 0), (0.044, 0.018), (0.026, 0.030), (0.026, 0.078), (0.040, 0.088), (0.040, 0.118), (0.030, 0.126), (0.018, 0.130), (0, 0.131)], 0.004, 40, mat=br), Rx(90))]
    R = 0.185
    ri = [(R * math.sin(a), -0.128, R * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 72, endpoint=False)]
    P.append((take(L.tube("hr", ri, 0.0155, 18, True), st, 60), T()))
    for i in range(5):
        q = [(0.030, 0.100), (0.070, 0.098), (0.120, 0.112), (R - 0.006, 0.127)]
        P.append((take(L.tube("hs", [(0, -b, a) for a, b in q], [0.0135, 0.0115, 0.0105, 0.0120], 14), IRON(), 60), Ry(72 * i)))
    P.append((turn([(0, 0), (0.011, 0), (0.011, 0.016), (0.015, 0.024), (0.0185, 0.055), (0.0165, 0.090), (0.0105, 0.106), (0, 0.110)], 0.004, 24, mat=WOOD()), T(0, -0.140, R) @ Rx(90)))
    P.append((turn([(0, 0), (0.0135, 0), (0.0135, 0.010), (0, 0.010)], 0.002, 20, mat=br), T(0, -0.136, R) @ Rx(90)))
    return join(P)


def needle_geo():
    o = np.array([(-0.0032, -0.030), (0.0032, -0.030), (0.0022, 0.040), (0.0007, 0.098), (-0.0007, 0.098), (-0.0022, 0.040)])
    return join([flatbar(o, 0.0016, 0.0004, 1, BLACK()), (turn([(0, 0), (0.0105, 0), (0.0105, 0.004), (0, 0.006)], 0.001, 24, mat=BRASS()), Rx(90))])


def name_geo(k):
    """The name plate, its number, and the screws that hold them on."""
    y = FY - 0.135 - 0.0062
    P = [(plate(2.30, 0.34, 0.012, 0.012, 0.003, 5, _plaque(f"press.name.{k + 1}", f"press-name-{k + 1}.png", False)), T(0, y, PLATE_Z))]
    st = BRASS("press.screw", 0.9)
    for x in (-1.118, 1.118):
        for z in (-0.138, 0.138):
            P.append((capscrew(0.0115, st), T(x, y - 0.0058, PLATE_Z + z) @ Ry(150 * x + 400 * z)))
    P.append((flatbar(L.circle(0.129, 72), 0.012, 0.003, 2, _plaque(f"press.no.{k + 1}", f"press-no-{k + 1}.png", True), (0.258, 0.258)), T(-COLX, FY - PAD - 0.0065, PLATE_Z)))
    return join(P)


# ==== END OF THE DRAWINGS


# --------------------------------------------------------------------------
# the three of them
# --------------------------------------------------------------------------
class Presses:
    """
    The three presses. Build once, then pose(t) for any t in any order:
        p = Presses(); p.pose(46.7)
    """

    def __init__(self, coll=None):
        cast_load()
        c = self.c = coll or L.collection("presses")
        self.x = list(TM.PRESS_X)
        g = {}
        g["body"] = body_geo()
        g["wheel"], g["crank"], g["rod"], g["yoke"] = wheel_geo(), crank_geo(), rod_geo(), yoke_geo()
        g["racks"], g["spring"], g["rocker"] = racks_geo(), spring_geo(), rocker_geo()
        g["roller"], g["hanger"], g["drum"] = roller_geo(), hanger_geo(), drum_geo()
        g["jack"], g["head"], g["belt"] = jack_geo(), pulley_geo(SHAFT_R, "headpulley"), belt_geo()
        g["hand"], g["needle"] = hand_geo(), needle_geo()
        g["oil"] = turn([(0, 0), (0.0268, 0), (0.0268, 0.0002), (0.0268, 1.0), (0, 1.0)], 0, 28, mat=OIL())
        for k in range(3):
            g[f"die{k}"], g[f"name{k}"] = die_plate(k), name_geo(k)
        g["paid"] = paid_geo()
        self.count = {k: v.tris() for k, v in g.items()}
        me = {k: v.mesh("press." + k) for k, v in g.items()}
        del g
        self.set = []
        self.lamps = []
        # What the lamps throw on the work, and what they throw on the machine, are set apart (see POWER).
        rest = bpy.data.collections.get("press.rest") or bpy.data.collections.new("press.rest")
        rest.children.link(c)
        rest.collection_children[len(rest.children) - 1].light_linking.link_state = "EXCLUDE"
        for k, x in enumerate(self.x):
            root = bpy.data.objects.new(f"press{k + 1}", None)
            root.empty_display_size = 0.2
            L.link(root, c)
            root.location = (x, 0, 0)
            o = {"root": root}

            def add(key, mesh=None, m=None):
                ob = L.obj(f"press{k + 1}.{key}", me[mesh or key], c)
                ob.parent = root
                ob.rotation_mode = "QUATERNION"
                if m is not None:
                    ob.matrix_basis = m
                o[key] = ob

            for key in ("body", "wheel", "crank", "rod", "yoke", "racks", "rocker", "roller", "hanger", "drum", "jack", "head", "needle"):
                add(key)
            add("belt", m=T(PULLEY_X, 0, 0))
            add("hand", m=T(-COLX, FY - PAD, SIDE_Z) @ Ry(24 + 31 * k))
            add("die", f"die{k}")
            add("name", f"name{k}")
            for s in (0, 1):
                add(f"spring{s}", "spring")
                add(f"oil{s}", "oil")
            if k == 2:
                add("paid")
            # The light the work is seen by (in the shade's mouth, clear of its own bulb).
            self._lamp0, self._lamp1 = _lamp_turn(), T(0, 0, 0.064) @ Rx(180)
            for on in (c, rest):
                l = L.light(f"press{k + 1}.lamp", "SPOT", (0, 0, 0), 1.0, L.kelvin(2850), 0.032, spot=128, blend=0.45, coll=c)
                l.parent = root
                l.matrix_basis = self._lamp0 @ self._lamp1
                l.light_linking.receiver_collection = on
                self.lamps.append(l)
            self.set.append(o)
        cast_save(USED)
        self.dust = self._dust_make(c)
        self.windows = self._windows(c)
        self.k = 1.0
        self.t = None
        self.pose(0.0)

    def _windows(self, c):
        """
        The hall's tall front windows at night, as the black enamel and the brass
        see them. Polished black shows nothing but what stands in front of it;
        only the presses are lit by these (light linking), and no camera sees them.
        """
        m = L.Mat("press.windows")
        x, _y, z = m.xyz(m.node("ShaderNodeNewGeometry").outputs["Position"])
        bay = m.math("ABSOLUTE", m.sub(m.math("FRACT", m.mul(x, 1 / WIN_BAY)), 0.5))       # 0 in a window's middle
        pane = m.math("ABSOLUTE", m.sub(m.math("FRACT", m.mul(x, 5 / WIN_BAY)), 0.5))
        row = m.math("ABSOLUTE", m.sub(m.math("FRACT", m.mul(z, 1 / 1.30)), 0.5))
        g = m.mul(m.ramp(bay, 1, 0, 0.385, 0.405), m.mul(m.ramp(pane, 1, 0.12, 0.455, 0.475), m.ramp(row, 1, 0.12, 0.468, 0.482)))
        g = m.mul(g, m.mul(m.ramp(m.mul(z, 0.1), 0.42, 1.0, 0.15, 0.85), m.ramp(m.noise(0.16, 3, 0.55, vec=m.vec(x, 3.0, z)), 0.55, 1.15, 0.3, 0.7)))
        on = m.node("ShaderNodeValue", name="on", label="on")
        on.outputs[0].default_value = 1.0
        e = m.node("ShaderNodeEmission")
        m.put(e.inputs[0], L.kelvin(5800))
        m.put(e.inputs[1], m.mul(g, on.outputs[0]))
        m.surface(e.outputs[0])
        self._win = on
        x0, x1, z0, z1 = WIN_X[0], WIN_X[1], 1.3, 12.6
        me = L.mesh_from("press.windows", [(x0, WIN_Y, z0), (x0, WIN_Y, z1), (x1, WIN_Y, z1), (x1, WIN_Y, z0)], [(0, 1, 2, 3)], None, False, [m.done()])
        ob = L.obj("press.windows", me, c)
        ob.visible_camera = ob.visible_shadow = ob.visible_transmission = ob.visible_volume_scatter = False
        ob.light_linking.receiver_collection = c
        return ob

    # ------------------------------------------------------------------
    N_FALL, N_PUFF = 300, 180          # a press: what comes down from the crosshead; what is driven out from under the die
    N_DUST = N_FALL + N_PUFF

    def _dust_make(self, c):
        """What a blow shakes down, and what it drives out before the die."""
        a = [(0.9, 0.1, -0.2), (-0.7, 0.6, 0.1), (-0.5, -0.8, 0.2), (0.1, 0.05, 0.8), (0.0, -0.1, -0.7)]
        f = [(0, 1, 3), (1, 2, 3), (2, 0, 3), (1, 0, 4), (2, 1, 4), (0, 2, 4)]
        me = L.mesh_from("press.dust", np.array(a) * 0.5, f, None, True, [L.flat("press.dust", (0.60, 0.53, 0.44), 0.95)])
        n = self.N_DUST * 3
        d = L.Copies("press.motes", me, n, c)
        r = np.random.default_rng(77)
        puff = np.arange(n) % self.N_DUST >= self.N_FALL
        q = dict(puff=puff, x=r.uniform(-1.15, 1.15, n), y=r.uniform(-0.36, 0.34, n), z=np.where(r.random(n) < 0.55, 3.735, r.uniform(3.60, 4.20, n)),
                 s=0.0005 + 0.0023 * r.random(n) ** 3.0, d=r.random(n) ** 1.8 * 0.45, vx=r.normal(0, 0.08, n), vy=r.normal(-0.04, 0.10, n), vz=np.zeros(n), drag=np.full(n, 0.30),
                 v=0.75 + 0.5 * r.random(n), w=r.uniform(-9, 9, n), p=r.uniform(0, 6.28, n))
        # The air between die and tile has nowhere to go but out, along the tile's edges.
        e = r.uniform(0, 2 * (TL.W + TL.H), n)
        w, h = TL.W, TL.H
        side = np.digitize(e, [w, w + h, 2 * w + h])
        ex = np.choose(side, [e - w / 2, np.full(n, w / 2), w / 2 - (e - w - h), np.full(n, -w / 2)])
        ez = np.choose(side, [np.full(n, h / 2), h / 2 - (e - w), np.full(n, -h / 2), (e - 2 * w - h) - h / 2])
        ox, oz = np.choose(side, [0.0, 1.0, 0.0, -1.0]), np.choose(side, [1.0, 0.0, -1.0, 0.0])
        sp = r.lognormal(0.25, 0.55, n)
        q["x"][puff], q["y"][puff], q["z"][puff] = ex[puff], r.uniform(0.665, 0.705, n)[puff], (2.4725 + ez)[puff]
        q["vx"][puff] = (sp * (ox + r.normal(0, 0.28, n)))[puff]
        q["vz"][puff] = (sp * (0.8 * oz + r.normal(0.10, 0.25, n)))[puff]
        q["vy"][puff] = (-sp * r.uniform(0.05, 0.75, n))[puff]
        q["drag"][puff] = r.uniform(0.07, 0.17, n)[puff]
        q["s"][puff] = (0.0004 + 0.0011 * r.random(n) ** 2.6)[puff]
        q["d"][puff] = (r.random(n) ** 2 * 0.05)[puff]
        q["ax"] = r.normal(size=(n, 3))
        self._d = q
        d.set(rot=np.tile([1.0, 0, 0, 0], (n, 1)), size=np.zeros((n, 3)))
        return d

    def _dust_pose(self, t):
        D_, n = self._d, self.N_DUST
        P, Z = np.zeros((3 * n, 3)), np.zeros(3 * n)
        for k in range(3):
            last = max([s[0] for s in strokes(k) if s[0] <= t and s[4] < len(STAMPS)], default=None)      # (from across the hall there is none to be seen)
            if last is None or t - last > 2.9:
                continue
            i = slice(k * n, (k + 1) * n)
            g = {q: v[i] for q, v in D_.items()}
            w = np.maximum(t - last - g["d"], 0)
            # Grit drops; the finest hangs about in the lamplight. Whatever was thrown is soon stopped by the air.
            vt = g["v"] * np.where(g["puff"], 0.03 + 60 * g["s"], 0.16 + 620 * g["s"])
            fall = vt * (w - vt / 9.81 * (1 - np.exp(-w * 9.81 / vt)))
            go = g["drag"] * (1 - np.exp(-w / g["drag"]))
            sway = np.minimum(w, 1.0)
            P[i, 0] = self.x[k] + g["x"] + g["vx"] * go + 0.022 * sway * np.sin(2.1 * w + g["p"])
            P[i, 1] = g["y"] + g["vy"] * go + 0.018 * sway * np.sin(1.7 * w + 1.3 * g["p"])
            P[i, 2] = g["z"] + g["vz"] * go - fall
            Z[i] = np.where((w > 0) & (P[i, 2] > DECK), g["s"] * L.smoothstep(2.9 - (t - last), 0, np.where(g["puff"], 1.9, 1.0)), 0)
        # (Without it: what the lamp in the reader's hand goes by where the film stands. There the picture has none either, tools/spots.py.)
        Z *= L.K("press.dust", 1.0)
        self.dust.set(pos=P, rot=L.quat_axis(D_["ax"], D_["p"] + D_["w"] * (t % 60)), size=np.repeat(Z[:, None], 3, 1))

    # ------------------------------------------------------------------
    def pose(self, t):
        """Everything for film time t."""
        t = float(t)
        self.t = t
        w = float(flywheel(t))
        jw = float(belted(t)) / GEARBOX
        run = jw * PULLEY_R
        BELT().node_tree.nodes["run"].outputs[0].default_value = run % 5.6
        HANDRIM().node_tree.nodes["dark"].outputs[0].default_value = rims(t)
        down = roller(t)
        for k, o in enumerate(self.set):
            a, s, q = works(t, k)
            m = lambda key, M_: setattr(o[key], "matrix_basis", M_)
            # The frame gives.
            blows = [t - ts for ts, *_ in strokes(k) if 0 <= t - ts < 0.8]
            jolt = float(sum(_ring(np.array(b), 15.0, 0.090) for b in blows))
            # The minder's lamp trembles on its arm, and its light with it.
            sh = [float(sum(_ring(np.array(b), f, 0.17) for b in blows)) for f in (8.5, 6.8)]
            near = close(t)
            for l in self.lamps[2 * k:2 * k + 2]:
                l.matrix_basis = T(*(q * near for q in FROM)) @ self._lamp0 @ Rx(1.1 * sh[0]) @ Ry(0.7 * sh[1]) @ self._lamp1
            o["root"].location = (self.x[k], 0.0006 * jolt, -0.0030 * jolt)
            m("wheel", T(0, WHEEL_Y, ZC) @ Matrix.Rotation(w % (2 * math.pi), 4, "Y"))
            m("crank", T(0, 0.42, ZC) @ Matrix.Rotation(a, 4, "Y"))
            zy = Y_TOP - s
            m("yoke", T(0, CY, zy))
            m("rod", T(0, CY, zy) @ Matrix.Rotation(math.asin(RC * math.sin(a) / LROD), 4, "Y"))
            m("racks", T(0, CY, PZ - q))
            m("rocker", T(0, PY, PZ) @ Matrix.Rotation(q / RP - math.pi, 4, "X"))
            m("die", o["rocker"].matrix_basis)
            if "paid" in o:
                m("paid", o["rocker"].matrix_basis @ T(0, -PAID_DROP * (1 - paid_out(t)), 0))
            # The springs fill whatever is left between the collars and the yoke.
            z0, z1 = COLLAR - q, zy - 0.112
            for i, sx in enumerate((-1, 1)):
                m(f"spring{i}", T(sx * RX, CY, z0) @ S(1, 1, z1 - z0))
            zr = ROLL_Z0 - down
            m("hanger", T(0, ROLL_Y, zr))
            m("roller", T(0, ROLL_Y, zr) @ Matrix.Rotation(-down / ROLL_R, 4, "X"))
            m("drum", T(0, DRUM[0], DRUM[1]) @ Matrix.Rotation(0.45 * w % (2 * math.pi), 4, "X"))
            m("jack", T(PULLEY_X, JACK_Y, ZC) @ Matrix.Rotation(jw % (2 * math.pi), 4, "X"))
            m("head", T(PULLEY_X, JACK_Y, SHAFT_Z) @ Matrix.Rotation(jw * PULLEY_R / SHAFT_R % (2 * math.pi), 4, "X"))
            # The gauge kicks and comes back; the oil in the glasses jumps.
            m("needle", T(COLX, FY - PAD - 0.0222, PLATE_Z) @ Ry(-135 + 4.5 * tons(t, k)))
            lev = 0.052 + 0.0011 * math.sin(3.0 * t + 1.7 * k) + 0.016 * abs(jolt)
            for i, sx in enumerate((-1, 1)):
                m(f"oil{i}", T(sx * 1.05, PY, PZ + 0.126 + 0.0412) @ S(1, 1, lev * (1.0 if i else 0.72)))
        self._dust_pose(t)
        self._lit(t)
        for f in FACES:
            set_sam_print(f, *sam_print(t))

    def show(self, on):
        self.c.hide_render = not on

    def light(self, k=1.0, power=None, windows=None):
        """
        How bright the three lamps on the presses are (1 is right); if wanted, their
        watts (on the machine, on the job) and the night windows in the enamel.
        """
        self.k = k
        if power is not None:
            self.POWER = power
        if windows is not None:
            self.WINDOWS = windows
        self._lit(self.t)

    POWER, WINDOWS = (40.0, 135.0), 0.60      # (watts: on the brass, which throws it straight back at us; on the job)

    def _lit(self, t):
        """Lamps burn until the hall's go out, and go out with their neighbours."""
        for i, l in enumerate(self.lamps):
            u = min(1.0, max(0.0, (t - (83.9, 83.3, 82.95)[i // 2]) / 0.30))
            v = self.k * (1 - u) ** 2.2
            l.data.energy = self.POWER[i % 2] * v
            l.hide_render = v <= 1e-4
        BULB().node_tree.nodes["on"].outputs[0].default_value = self.k * (1 - min(1.0, max(0.0, (t - 82.95) / 0.9))) ** 2.2
        import look

        self._win.outputs[0].default_value = self.WINDOWS * (1 + 0.8 * look.morning(t) * close(t)) * (1 - float(L.smoothstep(t, 88.0, 92.0)))

    def tris(self):
        """(triangles in memory, triangles as drawn with every copy counted)"""
        once = sum(self.count.values())
        per = sum(self.count[k] for k in ("body", "wheel", "crank", "rod", "yoke", "racks", "rocker", "roller", "hanger", "drum", "jack", "head", "belt", "hand", "needle")) + 2 * self.count["spring"] + 2 * self.count["oil"]
        return once, 3 * per + sum(self.count[f"{q}{k}"] for q in ("die", "name") for k in range(3)) + self.count["paid"]

    # ------------------------------------------------------------------
    def check(self, t):
        """Pose at t and measure every joint, from where the parts really are. Returns {press.joint: millimetres apart}."""
        from mathutils import Vector

        self.pose(t)
        out = {}
        at = lambda o, p: o.matrix_basis @ Vector(p)
        for k, o in enumerate(self.set):
            _a, s, q = works(t, k)
            n = f"{k + 1}."
            pin = at(o["crank"], (0, CY - 0.42, RC))
            out[n + "crank pin / big end"] = (pin - at(o["rod"], (0, 0, LROD))).length
            out[n + "small end / yoke pin"] = (at(o["rod"], (0, 0, 0)) - at(o["yoke"], (0, 0, 0))).length
            for i, sx in enumerate((-1, 1)):
                r, y = at(o["racks"], (sx * RX, 0, 0)), at(o["yoke"], (sx * RX, 0, 0))
                out[n + f"rack rod {i} / yoke bore"] = math.hypot(r.x - y.x, r.y - y.y)
                # Spring: its feet on the collar and under the yoke.
                foot, head = at(o[f"spring{i}"], (0, 0, 0)), at(o[f"spring{i}"], (0, 0, 1))
                out[n + f"spring {i} / collar"] = abs(foot.z - at(o["racks"], (0, 0, COLLAR - PZ)).z)
                out[n + f"spring {i} / yoke"] = abs(head.z - (y.z - 0.112))
                # Rack and pinion: a tooth on the pitch line of each, rolled by the same amount.
                turn_ = 2 * math.acos(max(-1, min(1, abs(o["rocker"].matrix_basis.to_quaternion().w))))
                out[n + f"rack {i} / pinion"] = abs((PZ - r.z) - RP * (math.pi - turn_))
            # Never pulled past its nuts.
            out[n + "yoke / nuts"] = max(0.0, q - s)
            # From the blow until it lets go again, the type is on the glaze (the PAID block, for the last one).
            for i, (ts, *_) in enumerate(STROKES):
                if 0 <= t - ts < (0.12 if i < 4 else 0.09) and (i != 3 or k == 2):       # (in a spell it lets go sooner)
                    z = TM.RIDE + 0.005 - PZ
                    face = at(o["paid"], (PAID_AT[0], FACE + PROUD, z + PAID_AT[1])) if i == 3 else at(o["die"], (0, FACE, z))
                    out[n + ("paid" if i == 3 else "type") + " / glaze"] = abs(face.y - (TM.LINE_Y - 0.034))
            out[n + "roller / hanger"] = (at(o["roller"], (0, 0, 0)) - at(o["hanger"], (0, 0, 0))).length
        return {k: v * 1000 for k, v in out.items()}


def assert_joints(p, times, tol=1.0):
    """Every joint, at every one of these times, closed to better than `tol` millimetres. Returns the worst."""
    worst = ("", 0.0, 0.0)
    for t in times:
        for k, v in p.check(float(t)).items():
            if v > worst[1]:
                worst = (k, v, float(t))
            assert v < tol, f"{k}: {v:.3f} mm apart at t = {t:.3f}"
    return worst
