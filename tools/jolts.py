"""
DOES ANYTHING JUMP? Steps through the film sixty times a second without drawing it, and follows
every tile, every part and every light: what changes its speed all at once (a jolt), and what
comes or goes while it stands in the picture (a pop).

    python tools/bl.py tools/jolts.py -- from=0 to=160 out=C:/Nerodyn/story-film/out/jolts.txt [px=14] [parts=...]

Tiles are followed as one crowd, whichever group draws them: a belt may hand its tile to a pile,
as long as there is a tile where that one should be. A jolt is measured in pixels at 1920 wide:
how far the nearest one is from where its last step would have taken it. What nobody can see
(behind something else) is left out: a ray from the camera says so.
(Landing on something is a jolt too, and a right one: read the list with the film in mind.)
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

import lib as L

L.TRY.setdefault("gulf.sea", "0")       # (the water outside the door is worked out anew for every picture: three seconds that nobody needs here)

COPIES = []
_init, _set = L.Copies.__init__, L.Copies.set


def init(self, *a, **k):
    _init(self, *a, **k)
    self.now = {}
    COPIES.append(self)


def put(self, pos=None, rot=None, size=None, id=None, tone=None, glow=None):
    if pos is not None:
        self.now["pos"] = np.array(pos, dtype=np.float64).reshape(-1, 3)
    if rot is not None:
        self.now["rot"] = np.array(rot, dtype=np.float64).reshape(-1, 4)
    if size is not None:
        self.now["size"] = np.array(size, dtype=np.float64).reshape(-1, 3)
    if L.Copies.real:
        _set(self, pos, rot, size, id, tone, glow)


L.Copies.real = True
L.Copies.__init__, L.Copies.set = init, put

import camera as CAM
import world as WD

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
T0, T1 = float(A.get("from", 0)), float(A.get("to", 160))
PX = float(A.get("px", 14))
W, H = 1920, 1080
DEEP = 300.0            # one part in a hundred nearer or further counts as three pixels
ROUND = ("rollers", "idlers", "drum")       # (these turn, and look the same)

L.reset()
w = WD.World(tuple(A["parts"].split(","))) if "parts" in A else WD.World()


def chain(o):
    m = o.matrix_basis.copy()
    if o.parent is not None:
        m = chain(o.parent) @ o.matrix_parent_inverse @ m
    return np.array(m, dtype=np.float64)


def walk(c, off, seen):
    for o in c.objects:
        if o.name not in seen or not off:
            seen[o.name] = off and seen.get(o.name, True)
    for k in c.children:
        walk(k, off or k.hide_render, seen)


def hidden():
    seen = {}
    walk(bpy.context.scene.collection, False, seen)
    return seen


SRC = {c.src.name for c in COPIES}
OWN = {c.ob.name for c in COPIES}
MESH = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in SRC and o.name not in OWN and len(o.data.vertices)]
LAMP = [o for o in bpy.data.objects if o.type == "LIGHT"]
VALS = [(m.name, n) for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.type == "VALUE"]
if bpy.context.scene.world and bpy.context.scene.world.node_tree:
    VALS += [("world", n) for n in bpy.context.scene.world.node_tree.nodes if n.type == "VALUE"]
ENDS = {}
DIRS = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)


def ends(o):
    """Eight corners' worth of a part's own points (read live: the person's parts bend)."""
    n = len(o.data.vertices)
    v = np.empty(n * 3, dtype=np.float32)
    o.data.vertices.foreach_get("co", v)
    return np.unique(np.argmax(v.reshape(-1, 3) @ DIRS.T, axis=0))


for o in MESH:
    ENDS[o.name] = [int(i) for i in ends(o)]
print(len(COPIES), "groups of copies,", len(MESH), "parts,", len(LAMP), "lights,", len(VALS), "values", flush=True)


def cam(t):
    e, l, fov = CAM.at(t)
    e, l = np.asarray(e, float), np.asarray(l, float)
    f = (l - e) / np.linalg.norm(l - e)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    return e, np.stack([r, np.cross(r, f), f]), W / 2 / math.tan(math.radians(fov) / 2)


def proj(P, c):
    e, B, k = c
    q = (P - e) @ B.T
    z = np.maximum(q[:, 2], 1e-3)
    s = np.stack([W / 2 + q[:, 0] / z * k, H / 2 - q[:, 1] / z * k], 1)
    ok = (q[:, 2] > 0.3) & (s[:, 0] > 0) & (s[:, 0] < W) & (s[:, 1] > 0) & (s[:, 1] < H)
    return s, ok, k / z, z


class State:
    pass


SPENT = {"pose": 0.0, "read": 0.0, "match": 0.0}


def state(t):
    s0 = time.time()
    L.Copies.real = t > 85.5 and w.storm is None        # (the storm reads where they all lie)
    if L.Copies.real:
        for g in COPIES:                                # (and what lay still since then was never written down)
            if "pos" in g.now:
                _set(g, **g.now)
    w.pose(t)
    s1 = time.time()
    s = State()
    c = cam(t)
    off = hidden()
    P, C, ON, g0 = [], [], [], {}
    n0 = 0
    for g in COPIES:
        if "pos" not in g.now:
            continue
        p = g.now["pos"]
        n = len(p)
        show = not (g.ob.hide_render or off.get(g.ob.name, False))
        sz = g.now.get("size")
        on = np.abs(sz).max(1) > 0.02 if sz is not None and len(sz) == n else np.ones(n, bool)
        if not show:
            on = np.zeros(n, bool)
        m = chain(g.ob)
        q = g.now.get("rot")
        a = np.zeros((n, 3))
        if q is not None and len(q) == n and not any(k in g.ob.name for k in ROUND):
            a = L.quat_rot(q, np.broadcast_to(np.array([0.33, 0.0, 0.2]), (n, 3)))
        P.append(p @ m[:3, :3].T + m[:3, 3])
        C.append((p + a) @ m[:3, :3].T + m[:3, 3])
        ON.append(on)
        g0[g.ob.name] = (n0, n)
        n0 += n
    s.groups = g0
    s.p = np.concatenate(P)
    s.on = np.concatenate(ON)
    s.x, s.ok, k, z = proj(s.p, c)
    s.c = proj(np.concatenate(C), c)[0]
    s.size = k * 0.6
    s.key = np.concatenate([s.x, DEEP * np.log(z)[:, None], s.c], 1)
    s.near = s.on & (np.abs(s.x - [W / 2, H / 2]) < [W / 2 + 200, H / 2 + 200]).all(1) & (z > 0.25)
    s.parts = {}
    for o in MESH:
        show = not (o.hide_render or off.get(o.name, False))
        m = chain(o)
        v = o.data.vertices
        p = np.array([v[i].co[:] for i in ENDS[o.name]], float) @ m[:3, :3].T + m[:3, 3]
        x, ok, k, z = proj(p, c)
        big = float(np.ptp(x[z > 0.3], axis=0).max()) if (z > 0.3).any() else 0.0
        s.parts[o.name] = (x, ok, show and big > 2, big, p)
    s.vals = {o.name: 0.0 if o.hide_render or off.get(o.name, False) else float(o.data.energy) * max(o.data.color) for o in LAMP}
    for i, (nm, n) in enumerate(VALS):
        s.vals[f"{nm}.{n.name}#{i}"] = float(n.outputs[0].default_value)
    SPENT["pose"] += s1 - s0
    SPENT["read"] += time.time() - s1
    return s


def tree(K, who):
    kd = KDTree(len(who))
    for i, r in zip(who.tolist(), K[who, :3].tolist()):
        kd.insert(r, i)
    kd.balance()
    return kd


def nearest(kd, key, C):
    """How far the best match is: its middle, its depth and its corner."""
    best = 1e9
    for co, i, d in kd.find_n(Vector(key[:3]), 6):
        best = min(best, max(d, float(np.hypot(*(C[i] - key[3:5])))))
    return best


ev = []
a = b = None
s0 = time.time()
if "deal" in A:             # on the farm: each machine its own stretch
    i, n = map(int, A["deal"].split("/"))
    T0, T1 = T0 + (T1 - T0) * i / n, T0 + (T1 - T0) * (i + 1) / n
N0, N1 = int(round(T0 * 60)), int(round(T1 * 60))
top = {}
L.Copies.real = False
for n in range(N0 - 2, N1 + 1):
    t = n / 60
    c = state(t)
    s1 = time.time()
    for k, v in c.vals.items():
        top[k] = max(top.get(k, 1e-6), abs(v))
    if a is not None:
        lost, new = [], []
        pred = np.full_like(b.key, 1e9)
        for name, (i0, m) in b.groups.items():
            if a.groups.get(name) != (i0, m) or c.groups.get(name) != (i0, m):
                continue
            s = slice(i0, i0 + m)
            step = b.key[s] - a.key[s]
            slot = a.on[s] & (np.linalg.norm(step[:, :2], axis=1) < 160)
            pred[s] = b.key[s] + np.where(slot[:, None], step, 0)
            d = np.maximum(np.linalg.norm(c.key[s][:, :3] - pred[s][:, :3], axis=1), np.linalg.norm(c.c[s] - pred[s][:, 3:5], axis=1))
            lim = np.maximum(PX, 0.10 * b.size[s])
            v = b.on[s] & b.ok[s] & (b.size[s] > 9)
            lost.append(i0 + np.flatnonzero(v & (~c.on[s] | (d > lim))))
            h = c.on[s] & c.ok[s] & (c.size[s] > 9) & (~b.on[s] | (d > lim))
            new.append(i0 + np.flatnonzero(h))
        lost, new = np.concatenate(lost or [[]]).astype(int), np.concatenate(new or [[]]).astype(int)
        inside = (np.abs(pred[lost, :2] - [W / 2, H / 2]) < [W / 2 - 4, H / 2 - 4]).all(1) if len(lost) else np.zeros(0, bool)
        lost = lost[inside]

        def gname(i):
            return next(k for k, (i0, m) in b.groups.items() if i0 <= i < i0 + m)

        if len(lost):
            kd = tree(c.key, np.flatnonzero(c.near))
            for i in lost[:1500]:
                d = nearest(kd, pred[i], c.c)
                if d > max(PX, 0.10 * b.size[i]):
                    ev.append((n - 1, "goes" if d > 60 else "jolt", gname(i), 1, min(d, 9999.0), *b.x[i], b.size[i], b.p[i]))
        if len(new):
            kd = tree(pred, np.flatnonzero(b.near & (pred[:, 0] < 1e8)))
            for i in new[:1500]:
                d = nearest(kd, c.key[i], pred[:, 3:5])
                if d > max(PX, 0.10 * c.size[i]) + 6:
                    ev.append((n, "comes" if d > 60 else "jolt", gname(i), 1, min(d, 9999.0), *c.x[i], c.size[i], c.p[i]))
        for name, (x2, o2, v2, g2, p2) in c.parts.items():
            x1, o1, v1, g1, p1 = b.parts[name]
            x0, o0, v0, g0, p0 = a.parts[name]
            if v1 and v2 and v0:
                d = np.where(o1 & o2 & o0, np.linalg.norm(x2 - 2 * x1 + x0, axis=1), 0)
                if g1 > 8 and d.max() > PX:
                    u = int(np.argmax(d))
                    ev.append((n - 1, "jolt", name, 1, float(d[u]), *x1[u], g1, p1[u]))
            elif v1 and not v2 and o1.any() and g1 > 8:
                ev.append((n - 1, "goes", name, 1, 9999.0, *x1[o1].mean(0), g1, p1))
            elif v2 and not v1 and o2.any() and g2 > 8:
                ev.append((n, "comes", name, 1, 9999.0, *x2[o2].mean(0), g2, p2))
        for k, v in c.vals.items():
            d = abs(v - 2 * b.vals[k] + a.vals[k])
            if d > 0.12 * top[k]:
                ev.append((n - 1, "light", k, 1, d, 0, 0, 0, None))
    a, b = b, c
    SPENT["match"] += time.time() - s1
    if (n - N0) % 120 == 0:
        print(f"{t:.1f} s, {time.time() - s0:.0f} s gone, {len(ev)} so far", {k: round(v) for k, v in SPENT.items()}, flush=True)

# Is it in sight? Go back to each of those moments and look.
L.Copies.real = True
sc = bpy.context.scene
keep = []
# (How much of a light's full strength a step is can only be said once its full strength is known.)
ev = [e if e[1] != "light" else (*e[:4], 100 * e[4] / top[e[2]], *e[5:]) for e in ev]
ev = [e for e in ev if e[1] != "light" or e[4] > 12]
by = {}
for e in ev:
    by.setdefault(e[0], []).append(e)
print(len(ev), "to look at, at", len(by), "moments", flush=True)
for n in sorted(by):
    keep += [e for e in by[n] if e[8] is None]
    E = [e for e in by[n] if e[8] is not None]
    if not E:
        continue
    w.pose(n / 60)
    for o in bpy.data.objects:
        o.hide_viewport = o.hide_render
    for k in bpy.data.collections:
        k.hide_viewport = k.hide_render
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eye = Vector([float(v) for v in CAM.at(n / 60)[0]])
    for e in E:
        free = False
        for p in np.atleast_2d(e[8])[:8]:
            d = Vector([float(v) for v in p]) - eye
            left = d.length - 0.42
            d.normalize()
            o = eye.copy()
            for _ in range(6):
                if left <= 0:
                    free = True
                    break
                hit, at, _n, _i, ob, _m = sc.ray_cast(dg, o, d, distance=left)
                if not hit:
                    free = True
                    break
                if ob.visible_camera and not ob.name.startswith(("air", "glass")):
                    break
                left -= (at - o).length + 0.002
                o = at + d * 0.002
            if free:
                break
        if free:
            keep.append(e)

# One line for each thing and stretch of neighbouring moments.
keep.sort(key=lambda e: (e[2], e[1], e[0]))
rows = []
for e in keep:
    e = list(e[:8])
    if rows and rows[-1][1] == e[1] and rows[-1][2] == e[2] and e[0] - rows[-1][8] <= 6:
        r = rows[-1]
        r[9] += e[0] != r[8]
        r[8] = e[0]
        r[3] += 1
        if e[4] > r[4]:
            r[4:8] = e[4:8]
    else:
        rows.append(e + [e[0], 1])
rows.sort(key=lambda r: r[0])
OUT = A.get("out", "jolts.txt")
if not OUT.endswith(".txt"):
    os.makedirs(OUT, exist_ok=True)
    OUT = os.path.join(OUT, f"jolts-{T0:06.2f}.txt")
with open(OUT, "w", encoding="utf-8") as f:
    for r in rows:
        f.write(f"{r[0] / 60:7.2f}-{r[8] / 60:7.2f}  {r[1]:5s} {r[2]:30s} x{r[3]:<5d} worst {r[4]:6.1f}{'%' if r[1] == 'light' else ' px'} at ({r[5]:5.0f},{r[6]:5.0f}) size {r[7]:5.0f} px, {r[9]} moments\n")
print("DONE", len(rows), "stretches,", len(keep), "of", len(ev), "in sight,", f"{time.time() - s0:.0f} s", flush=True)
