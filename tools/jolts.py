"""
DOES ANYTHING JUMP? Steps through the film sixty times a second without drawing it, and follows
every tile and every part across the picture: what changes its speed all at once (a jolt), and
what comes or goes while it stands in the picture (a pop).

    python tools/bl.py tools/jolts.py -- from=0 to=160 out=C:/Nerodyn/story-film/out/jolts.txt [px=14] [parts=...]

A jolt is measured in pixels at 1920 wide: how far a thing is from where its last step would have
taken it. (Landing on something is a jolt too, and a right one: read the list with the film in mind.)
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import bpy
import numpy as np

import lib as L

COPIES = []
_init, _set = L.Copies.__init__, L.Copies.set


def init(self, *a, **k):
    _init(self, *a, **k)
    self.now = {}
    COPIES.append(self)


def put(self, pos=None, rot=None, size=None, id=None, tone=None, glow=None):
    if pos is not None:
        self.now["pos"] = np.array(pos, dtype=np.float32).reshape(-1, 3)
    if rot is not None:
        self.now["rot"] = np.array(rot, dtype=np.float32).reshape(-1, 4)
    if size is not None:
        self.now["size"] = np.array(size, dtype=np.float32).reshape(-1, 3)


L.Copies.__init__, L.Copies.set = init, put

import camera as CAM
import world as WD

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
T0, T1 = float(A.get("from", 0)), float(A.get("to", 160))
PX = float(A.get("px", 14))
W, H = 1920, 1080

L.reset()
w = WD.World()


def chain(o):
    m = o.matrix_basis.copy()
    if o.parent is not None:
        m = chain(o.parent) @ o.matrix_parent_inverse @ m
    return np.array(m, dtype=np.float64)


HID = {}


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
PTS = {c.ob.name: c for c in COPIES}
MESH = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in SRC and o.name not in PTS and len(o.data.vertices)]
BOX = {}
for o in MESH:
    b = np.array([v[:] for v in o.bound_box], dtype=np.float64)
    BOX[o.name] = np.concatenate([b.mean(0, keepdims=True), b[[0, 6]]])
print(len(COPIES), "groups of copies,", len(MESH), "parts", flush=True)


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
    return s, ok, k / z


def state(t):
    w.pose(t)
    c = cam(t)
    off = hidden()
    out = {}
    for name, g in PTS.items():
        if "pos" not in g.now:
            continue
        show = not (g.ob.hide_render or off.get(name, False))
        m = chain(g.ob)
        p = g.now["pos"] @ m[:3, :3].T + m[:3, 3]
        n = len(p)
        s = g.now.get("size")
        on = (np.abs(s).max(1) > 0.02) if s is not None else np.ones(n, bool)
        q = g.now.get("rot")
        if q is not None:       # a corner as well, so a turn counts
            a = L.quat_rot(q, np.broadcast_to(np.array([0.33, 0.0, 0.2]), (n, 3))) @ m[:3, :3].T
            p = np.concatenate([p, p + a])
            on = np.concatenate([on, on])
        x, ok, k = proj(p, c)
        out[name] = (x, ok, on & show, k * 0.6)
    for o in MESH:
        show = not (o.hide_render or off.get(o.name, False))
        m = chain(o)
        p = BOX[o.name] @ m[:3, :3].T + m[:3, 3]
        x, ok, k = proj(p, c)
        size = np.linalg.norm(BOX[o.name][2] - BOX[o.name][1]) * np.abs(np.linalg.det(m[:3, :3])) ** (1 / 3)
        out[o.name] = (x, ok, np.full(len(p), show and size > 0.004), k * size)
    return out


def near(P, Q):
    """For each of P, how far the nearest of Q is."""
    if not len(P):
        return np.zeros(0)
    if not len(Q):
        return np.full(len(P), 1e9)
    return np.sqrt(((P[:, None] - Q[None]) ** 2).sum(-1)).min(1)


def seen(s, frame=True):
    """Every tile and part that stands in the picture at one moment, whichever group it belongs to."""
    return np.concatenate([x[o & k] if frame else x[o] for x, k, o, _ in s.values()] or [np.zeros((0, 2))])


ev = []
a = b = None
s0 = time.time()
if "deal" in A:             # on the farm: each machine its own stretch
    i, n = map(int, A["deal"].split("/"))
    T0, T1 = T0 + (T1 - T0) * i / n, T0 + (T1 - T0) * (i + 1) / n
N0, N1 = int(round(T0 * 60)), int(round(T1 * 60))
for n in range(N0 - 2, N1 + 1):
    t = n / 60
    c = state(t)
    if a is not None:
        now = before = None
        for name in c:
            if name not in b or name not in a:
                continue
            x2, k2, o2, z2 = c[name]
            x1, k1, o1, z1 = b[name]
            x0, k0, o0, z0 = a[name]
            if len(x2) != len(x1) or len(x1) != len(x0):
                continue
            step = 2 * x1 - x0                      # where each would be, going on as it was
            d = np.linalg.norm(x2 - step, axis=1)
            big = z1 > 8
            j = o2 & o1 & o0 & k2 & k1 & k0 & (d > PX) & big
            g = o1 & ~o2 & k1 & big
            q = o2 & ~o1 & k2 & (z2 > 8)
            if (j | g).any():
                if now is None:
                    now = seen(c, False)
                i = np.flatnonzero(j | g)[:400]     # (a belt hands its tiles on from slot to slot: is one where this one should be?)
                aim = np.where((o0 & (np.linalg.norm(x1 - x0, axis=1) < 90))[i][:, None], step[i], x1[i])
                m = near(aim, now)
                for kind, w_ in (("jolt", j[i]), ("goes", g[i])):
                    v = w_ & (m > PX)
                    if v.any():
                        u = int(np.argmax(np.where(v, np.minimum(m, d[i]) if kind == "jolt" else z1[i], 0)))
                        r = i[u]
                        ev.append((n - (kind == "jolt"), kind, name, int(v.sum()), float(min(m[u], d[r])), float(x1[r, 0]), float(x1[r, 1]), float(z1[r])))
            if q.any():
                if before is None:
                    before = seen(b, False)
                i = np.flatnonzero(q)[:400]
                m = near(x2[i], before)
                v = m > 45
                if v.any():
                    u = int(np.argmax(np.where(v, z2[i], 0)))
                    r = i[u]
                    ev.append((n, "comes", name, int(v.sum()), float(min(m[u], 9999)), float(x2[r, 0]), float(x2[r, 1]), float(z2[r])))
    a, b = b, c
    if (n - N0) % 120 == 0:
        print(f"{t:.1f} s, {time.time() - s0:.0f} s gone, {len(ev)} so far", flush=True)

# One line for each thing and stretch of neighbouring moments.
ev.sort(key=lambda e: (e[2], e[1], e[0]))
rows = []
for e in ev:
    if rows and rows[-1][1] == e[1] and rows[-1][2] == e[2] and e[0] - rows[-1][8] <= 6:
        r = rows[-1]
        r[8] = e[0]
        r[9] += 1
        r[3] = max(r[3], e[3])
        if e[4] > r[4]:
            r[4:8] = e[4:8]
    else:
        rows.append(list(e) + [e[0], 1])
rows.sort(key=lambda r: r[0])
OUT = A.get("out", "jolts.txt")
if not OUT.endswith(".txt"):
    os.makedirs(OUT, exist_ok=True)
    OUT = os.path.join(OUT, f"jolts-{T0:06.2f}.txt")
with open(OUT, "w", encoding="utf-8") as f:
    for r in rows:
        f.write(f"{r[0] / 60:7.2f}-{r[8] / 60:7.2f}  {r[1]:5s} {r[2]:26s} x{r[3]:<5d} worst {r[4]:6.1f} px at ({r[5]:5.0f},{r[6]:5.0f}) size {r[7]:5.0f} px, {r[9]} moments\n")
print("DONE", len(rows), "stretches,", f"{time.time() - s0:.0f} s", flush=True)
