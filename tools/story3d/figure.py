"""THE PERSON in the story film: one white, blank, gender-neutral figure in
plain clothes, made from the CC0 MakeHuman base body.

  python -I figure.py <mpfb2 data dir> <out.npz> [preview.png]

An even mix of the library's young woman and young man, of its three sets of
features; the head is swapped for a plain egg (no face, no hair, no ears), and
a jumper, trousers and shoes are draped over the body with a cloth simulation.
What comes out: the skin (positions, normals, four bone weights a vertex), a
second shape for hands that hold on to something, and the joints.
"""
import bpy, bmesh, sys, json, gzip, os, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

SRC, OUT = sys.argv[1], sys.argv[2]
PREV = sys.argv[3] if len(sys.argv) > 3 else None

# ---------------------------------------------------------------- the body
V, groups, g = [], {}, None
for l in open(f"{SRC}/3dobjs/base.obj"):
    p = l.split()
    if not p: continue
    if p[0] == "v": V.append([float(c) for c in p[1:4]])
    elif p[0] == "g": g = p[1]; groups.setdefault(g, [])
    elif p[0] == "f": groups[g].append([int(c.split("/")[0]) - 1 for c in p[1:]])
V = np.array(V)
def target(name, k):
    for l in gzip.open(f"{SRC}/targets/{name}.target.gz", "rt"):
        q = l.split()
        if len(q) == 4 and q[0].isdigit(): V[int(q[0])] += k * np.array([float(c) for c in q[1:]])
M = {"female": 0.42, "male": 0.58}
for sex, k in M.items():
    target(f"macrodetails/universal-{sex}-young-averagemuscle-averageweight", k)
    for r in ("african", "asian", "caucasian"): target(f"macrodetails/{r}-{sex}-young", k / 3)
V *= 0.1
J = {n[6:]: V[sorted({i for f in fs for i in f})].mean(0) for n, fs in groups.items() if n.startswith("joint-")}
low = V[sorted({i for f in groups["body"] for i in f})][:, 1].min()
V[:, 1] -= low
for k in J: J[k] = J[k] - np.array([0, low, 0])
S = 1.75 / V[sorted({i for f in groups["body"] for i in f})][:, 1].max()
V *= S
for k in J: J[k] = J[k] * S

W = json.load(open(f"{SRC}/rigs/standard/weights.default.json"))["weights"]
# The library's many bones onto ours (twist bones for the limbs, and the fingers for the grip).
def to(b):
    s = "l" if b.endswith(".L") else "r" if b.endswith(".R") else ""
    n = b.split(".")[0]
    if n.startswith("finger") or n.startswith("metacarpal") or n == "wrist": return f"hand_{s}" 
    for a, z in (("clavicle", "clav"), ("shoulder01", "clav"), ("upperarm01", "arm1"), ("upperarm02", "arm2"), ("lowerarm01", "fore1"), ("lowerarm02", "fore2"), ("upperleg01", "leg1"), ("upperleg02", "leg2"), ("lowerleg01", "shin1"), ("lowerleg02", "shin2"), ("foot", "foot"), ("toe", "foot"), ("pelvis", "hips")):
        if n.startswith(a): return z if z == "hips" else f"{z}_{s}"
    if n.startswith("neck"): return "neck"
    if n.startswith("spine"): return {"spine05": "hips", "spine04": "spine", "spine03": "spine", "spine02": "chest", "spine01": "chest"}[n]
    if n.startswith("breast"): return "chest"
    if n == "root": return "hips"
    return "head"
BONES = ["hips", "spine", "chest", "neck", "head"] + [f"{b}_{s}" for s in "lr" for b in ("clav", "arm1", "arm2", "fore1", "fore2", "hand", "leg1", "leg2", "shin1", "shin2", "foot")]
BI = {b: i for i, b in enumerate(BONES)}
bw = np.zeros((len(V), len(BONES)))
fw = {}
for b, ws in W.items():
    t = BI[to(b)]
    for i, w in ws:
        bw[i, t] += w
    if b.startswith("finger"):
        a = np.zeros(len(V))
        for i, w in ws: a[i] = w
        fw[b] = a
body = sorted({i for f in groups["body"] for i in f})
rem = {v: i for i, v in enumerate(body)}
B = V[body]
F = [[rem[i] for i in f] for f in groups["body"]]
bw = bw[body]
bw /= np.maximum(bw.sum(1, keepdims=True), 1e-9)
fw = {k: a[body] for k, a in fw.items()}

# ---------------------------------------------------------------- helpers
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def mesh(name, v, f):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(p) for p in v], [], f); m.update()
    o = bpy.data.objects.new(name, m); scene.collection.objects.link(o); return o
def arr(o):
    d = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(d); m = e.to_mesh()
    v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", v)
    f = [list(p.vertices) for p in m.polygons]; e.to_mesh_clear(); return v.reshape(-1, 3), f
def mod(o, kind, **kw):
    m = o.modifiers.new(kind, kind)
    for k, a in kw.items(): setattr(m, k, a)
    return m
def bake(o, name=None):
    v, f = arr(o); bpy.data.objects.remove(o); return mesh(name or "x", v, f)
def join(*os_):
    vs, fs, n = [], [], 0
    for o in os_:
        v, f = arr(o); vs.append(v); fs += [[i + n for i in q] for q in f]; n += len(v); bpy.data.objects.remove(o)
    return mesh("j", np.concatenate(vs), fs)
def nbrs(n, f):
    a = [set() for _ in range(n)]
    for q in f:
        for i in range(len(q)): a[q[i]].add(q[i - 1]); a[q[i - 1]].add(q[i])
    return a
def smooth(v, f, it, mask=None, k=0.5):
    n = len(v)
    e = np.array(sorted({(min(q[i], q[i - 1]), max(q[i], q[i - 1])) for q in f for i in range(len(q))}))
    d = np.bincount(e.ravel(), minlength=n)[:, None]
    m = np.ones((n, 1)) if mask is None else mask[:, None]
    for _ in range(it):
        s = np.zeros_like(v); np.add.at(s, e[:, 0], v[e[:, 1]]); np.add.at(s, e[:, 1], v[e[:, 0]])
        v = v + (s / np.maximum(d, 1) - v) * k * m
    return v
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

head = bw[:, BI["head"]]
neckJ, headJ = J["neck"], J["head"]
foot = {s: bw[:, BI[f"foot_{s}"]] for s in "lr"}

# ---------------------------------------------------------------- a plain chest and back
# (Neither a woman's nor a man's: the front is drawn level, its points gone, before anything is worn over it.)
_e = np.array(sorted({(min(q[i], q[i - 1]), max(q[i], q[i - 1])) for q in F for i in range(len(q))}))
_d = np.bincount(_e.ravel(), minlength=len(B))[:, None]
def level(v, mask, it):
    for _ in range(it):
        a = np.zeros_like(v); np.add.at(a, _e[:, 0], v[_e[:, 1]]); np.add.at(a, _e[:, 1], v[_e[:, 0]])
        v = v + (a / _d - v) * 0.5 * mask[:, None]
    return v
_l = np.zeros(len(B)); _len = np.linalg.norm(B[_e[:, 0]] - B[_e[:, 1]], axis=1); np.add.at(_l, _e[:, 0], _len); np.add.at(_l, _e[:, 1], _len); _l /= _d[:, 0]
_cy0, _cy1 = J["spine-2"][1], neckJ[1] - 0.1
for sx in (-1, 1):
    ok = (B[:, 0] * sx > 0.04) & (B[:, 0] * sx < 0.16) & (B[:, 1] > _cy0 - 0.1) & (B[:, 1] < _cy1) & (B[:, 2] > J["spine-1"][2])
    pt = B[np.where(ok)[0][np.argmin(_l[ok])]]
    print("point", np.round(pt, 3))
    B = level(B, sst(0.13, 0.05, np.linalg.norm(B - pt, axis=1)), 420)

# ---------------------------------------------------------------- the head: an egg on the neck
top = B[:, 1].max()
hc = B[head > 0.98]
cy = (hc[:, 1].min() + top) / 2
def egg():
    v, f = [], []
    N, R = 40, 26
    H = 0.236; w = 0.0775; d = 0.0985
    cz = headJ[2] + 0.028
    y0 = top - H
    for r in range(R + 1):
        t = r / R; a = t * math.pi
        y = -math.cos(a)
        # Fuller above, tapering to the chin.
        prof = math.sin(a) ** 0.92 * (1 - 0.17 * max(0, -y) ** 1.2)
        for s in range(N):
            b = s / N * 2 * math.pi
            x, z = math.cos(b), math.sin(b)
            lean = 0.016 * (-y) * 1.0           # the chin forward of the crown
            v.append([x * prof * w, y0 + (y + 1) / 2 * H, cz + z * prof * d + lean])
    for r in range(R):
        for s in range(N): f.append([r * N + s, (r + 1) * N + s, (r + 1) * N + (s + 1) % N, r * N + (s + 1) % N])
    return np.array(v), f
cut = neckJ[1] + 0.022
keep = [f for f in F if B[f][:, 1].mean() < cut]
used = sorted({i for f in keep for i in f}); rm = {v: i for i, v in enumerate(used)}
nk = mesh("nk", B[used], [[rm[i] for i in f] for f in keep])
# (close it where the neck was cut, and put a plain column in its place)
bm = bmesh.new(); bm.from_mesh(nk.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); bm.to_mesh(nk.data); bm.free()
def column():
    v, f = [], []; N, R = 32, 12
    a, b = neckJ + [0, -0.045, -0.012], np.array([0, top - 0.15, headJ[2] + 0.012])
    for r in range(R + 1):
        t = r / R; c = a + (b - a) * t; w = 0.054 + 0.016 * (1 - t) ** 3 - 0.004 * math.sin(t * math.pi)
        for s in range(N): q = s / N * 2 * math.pi; v.append([c[0] + math.cos(q) * w, c[1], c[2] + math.sin(q) * w * 1.06])
    for r in range(R):
        for s in range(N): f.append([r * N + s, (r + 1) * N + s, (r + 1) * N + (s + 1) % N, r * N + (s + 1) % N])
    f.append(list(range(N))); f.append([R * N + i for i in range(N)][::-1])
    return np.array(v), f
ev, ef = egg()
skin = join(nk, mesh("col", *column()), mesh("egg", ev, ef))

# ---------------------------------------------------------------- shoes: a last round each foot
def hull(p, grow):
    bm = bmesh.new()
    for q in p: bm.verts.new(tuple(q))
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[g for g in r["geom_interior"] if isinstance(g, bmesh.types.BMVert)], context="VERTS")
    m = bpy.data.meshes.new("h"); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new("h", m); scene.collection.objects.link(o)
    mod(o, "REMESH", mode="VOXEL", voxel_size=0.006); o = bake(o)
    v, f = arr(o); bpy.data.objects.remove(o)
    v = smooth(v, f, 14)
    c = v.mean(0); n = v - c
    v = c + n * (1 + grow / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6))
    return v, f
shoes = []
for s in "lr":
    p = B[(foot[s] > 0.55) & (B[:, 1] < 0.105)]
    v, f = hull(p, 0.008)
    v[:, 1] = np.maximum(v[:, 1], 0.0)
    shoes.append(mesh("shoe", v, f))
shoe = join(*shoes)

# ---------------------------------------------------------------- clothes, draped
bvh_v, bvh_f = arr(skin)
me = mesh("tmp", B, F); me.data.update()
N = np.empty(len(B) * 3); me.data.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); bpy.data.objects.remove(me)
arm = lambda s: sum(bw[:, BI[f"{b}_{s}"]] for b in ("clav", "arm1", "arm2", "fore1", "fore2", "hand"))
hand = bw[:, BI["hand_l"]] + bw[:, BI["hand_r"]]
wrist = {s: J[f"{s}-hand"] for s in "lr"}
elbow = {s: J[f"{s}-elbow"] for s in "lr"}
def along(s, p, a, b): d = b - a; return ((p - a) @ d) / (d @ d)
kb = KDTree(len(B))
for i, p in enumerate(B): kb.insert(Vector(p), i)
kb.balance()
def garment(planes, inside, off, smoothing, name, span):
    """The body's own skin, cut clean along the hems, moved out by `off`."""
    o = mesh(name, B, F); bm = bmesh.new(); bm.from_mesh(o.data)
    for co, no in planes: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector(co), plane_no=Vector(no), dist=1e-5)
    bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
    c = np.array([q.calc_center_median() for q in bm.faces])
    ok = inside(c, np.array([kb.find(Vector(q))[1] for q in c]))
    bmesh.ops.delete(bm, geom=[q for q, k in zip(bm.faces[:], ok) if not k], context="FACES")
    bm.normal_update()
    v = np.array([q.co[:] for q in bm.verts]); n = np.array([q.normal[:] for q in bm.verts])
    ix = {q: i for i, q in enumerate(bm.verts)}
    f = [[ix[q] for q in fc.verts] for fc in bm.faces]; bm.free(); bpy.data.objects.remove(o)
    near = np.array([kb.find(Vector(q))[1] for q in v])
    # (the hems stay where they were cut)
    cnt = {}
    for q in f:
        for i in range(len(q)): e = (min(q[i], q[i - 1]), max(q[i], q[i - 1])); cnt[e] = cnt.get(e, 0) + 1
    m = np.ones(len(v))
    for e, k in cnt.items():
        if k == 1: m[list(e)] = 0
    v = smooth(v + n * off(v, near)[:, None], f, smoothing, m)
    v = bridge(v, f, m * span(v, near), 220)
    assert np.isfinite(v).all(), name
    o = mesh(name, v, f); mod(o, "SUBSURF", levels=1, render_levels=1); return bake(o, name)
def bridge(v, f, mask, it):
    """Cloth spans what is hollow and lies over what is fine: out by its neighbours' mean, never in, but for points."""
    e = np.array(sorted({(min(q[i], q[i - 1]), max(q[i], q[i - 1])) for q in f for i in range(len(q))}))
    d = np.bincount(e.ravel(), minlength=len(v))[:, None]; t = np.array([(q[0], q[1], q[2]) for q in f] + [(q[0], q[2], q[3]) for q in f if len(q) == 4])
    L = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); el = np.zeros(len(v)); np.add.at(el, e[:, 0], L); np.add.at(el, e[:, 1], L); el /= d[:, 0]
    # (the library's mesh is dense where the body has a point: those go flat)
    fine = sst(0.72, 0.4, el / np.median(el[mask > 0.1]))[:, None]
    for _ in range(12): s = np.zeros_like(fine); np.add.at(s, e[:, 0], fine[e[:, 1]]); np.add.at(s, e[:, 1], fine[e[:, 0]]); fine = np.maximum(fine, s / d)
    for _ in range(it):
        a = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v)
        for i in range(3): np.add.at(n, t[:, i], a)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        s = np.zeros_like(v); np.add.at(s, e[:, 0], v[e[:, 1]]); np.add.at(s, e[:, 1], v[e[:, 0]])
        q = s / d - v; h = (q * n).sum(1, keepdims=True)
        v = v + (q - n * h * (1 - np.maximum(np.where(h > 0, 1.0, 0.06), fine))) * 0.5 * mask[:, None]
    return v
armk = np.maximum(arm("l"), arm("r"))
waist = J["pelvis"][1] - 0.035
nb = neckJ + [0, -0.012, 0]; nn = np.array([0, 1.0, 0.42])
def inJ(c, j):
    k = (c[:, 1] > waist) & (((c - nb) @ nn) < 0) & (head[j] < 0.5)
    for s in "lr": k = np.where(arm(s)[j] > 0.5, along(s, c, elbow[s], wrist[s]) < 0.95, k)
    return k
def inT(c, j): return (c[:, 1] < waist + 0.11) & (c[:, 1] > 0.085) & (armk[j] < 0.3)
jo = garment([((0, waist, 0), (0, 1, 0)), (nb, nn)] + [(elbow[s] + 0.95 * (wrist[s] - elbow[s]), wrist[s] - elbow[s]) for s in "lr"], inJ,
             lambda v, j: (0.021 - 0.005 * armk[j]) * (1 - 0.55 * sst(neckJ[1] - 0.07, neckJ[1] - 0.01, v[:, 1]) * (armk[j] < 0.5)), 10, "jumper", lambda v, j: 1 - 0.85 * sst(0.3, 0.8, armk[j]))
tr = garment([((0, waist + 0.11, 0), (0, 1, 0)), ((0, 0.085, 0), (0, 1, 0))], inT, lambda v, j: 0.012 + 0.016 * sst(0.75, 0.1, v[:, 1]), 8, "trousers", lambda v, j: 0.25 + 0 * v[:, 0])
col = join(mesh("a", *arr(skin)), mesh("b", *arr(shoe)))
c = col.modifiers.new("c", "COLLISION"); col.collision.thickness_outer = 0.004; col.collision.cloth_friction = 12
def drape(o, pin, shrink, frames, press):
    n = len(o.data.vertices)
    g = o.vertex_groups.new(name="pin")
    v = np.empty(n * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    for i, w in enumerate(pin(v)):
        if w > 0.001: g.add([i], float(min(1, w)), "REPLACE")
    m = o.modifiers.new("cloth", "CLOTH"); s = m.settings
    s.quality = 6; s.mass = 0.32
    s.tension_stiffness = 22; s.compression_stiffness = 22; s.shear_stiffness = 6; s.bending_stiffness = 0.55
    s.tension_damping = s.compression_damping = 12; s.air_damping = 2
    s.vertex_group_mass = "pin"; s.pin_stiffness = 1.0
    s.shrink_min = shrink
    if press: s.use_pressure = True; s.uniform_pressure_force = press
    m.collision_settings.collision_quality = 3; m.collision_settings.distance_min = 0.004
    m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = 0.004
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    for fr in range(1, frames + 1): scene.frame_set(fr)
    return bake(o)
scene.gravity = (0, -9.8, 0)
bodyJ = {k: J[k] for k in J}
def pinJ(v):
    t = np.zeros(len(v))
    r = np.linalg.norm(v[:, [0, 2]] - neckJ[[0, 2]], axis=1)
    t = np.maximum(t, sst(-0.035, -0.012, (v - nb) @ nn) * (r < 0.14))
    for s in "lr":
        a = along(s, v, elbow[s], wrist[s]); near = np.linalg.norm(v - wrist[s], axis=1) < 0.09
        t = np.maximum(t, near * sst(0.84, 0.9, a))
    t = np.maximum(t, 0.85 * sst(waist + 0.03, waist + 0.004, v[:, 1]) * (np.abs(v[:, 0]) < 0.25))
    return t
def pinT(v):
    return np.maximum(sst(waist + 0.02, waist + 0.05, v[:, 1]), 0.0)
jo = drape(jo, pinJ, -0.045, 34, 0)
tr = drape(tr, pinT, -0.03, 34, 0)

# ---------------------------------------------------------------- one skin
# (Cloth has clean edges: the simulated weave is kept, a rounded rim turned at every hem, no voxels.)
def cloth(o, sm, ring, fill=None):
    v, f = arr(o); bpy.data.objects.remove(o)
    cnt = {}
    for q in f:
        for i in range(len(q)): e = (min(q[i], q[i - 1]), max(q[i], q[i - 1])); cnt[e] = cnt.get(e, 0) + 1
    rim = [e for e, k in cnt.items() if k == 1]
    nb_ = {}
    for a, b in rim: nb_.setdefault(a, []).append(b); nb_.setdefault(b, []).append(a)
    # The hem runs in one even line: smoothed along itself.
    ids = np.array([i for i in nb_ if len(nb_[i]) == 2]); L = np.array([nb_[i] for i in ids])
    for _ in range(ring): t = v.copy(); t[ids] = 0.5 * v[ids] + 0.25 * (v[L[:, 0]] + v[L[:, 1]]); v = t
    m = np.ones(len(v)); m[list(nb_)] = 0
    if fill is not None: v = bridge(v, f, m * fill(v), 60)
    v = smooth(v, f, sm, m, 0.4)
    o = mesh("c", v, f)
    mod(o, "SOLIDIFY", thickness=0.009, offset=1)
    return bake(o)
jo, tr = cloth(jo, 6, 60, lambda v: sst(0.24, 0.17, np.abs(v[:, 0])) * sst(waist + 0.05, waist + 0.16, v[:, 1])), cloth(tr, 4, 60)
bpy.data.objects.remove(col)
parts = {}
def lod(o, vox, sm, tris):
    if vox: mod(o, "REMESH", mode="VOXEL", voxel_size=vox); o = bake(o)
    v, f = arr(o); bpy.data.objects.remove(o)
    if sm: v = smooth(v, f, sm)
    o = mesh("l", v, f); mod(o, "TRIANGULATE"); o = bake(o)
    n = len(o.data.polygons)
    if n > tris: mod(o, "DECIMATE", ratio=tris / n); o = bake(o)
    return arr(o)
hv = lod(skin, 0.0032, 5, 60000)
# (only what shows: the head and neck, and the hands)
def only(vf, test):
    v, f = vf; k = [q for q in f if test(v[q].mean(0))]
    u = sorted({i for q in k for i in q}); r = {a: i for i, a in enumerate(u)}
    return v[u], [[r[i] for i in q] for q in k]
hd = only(hv, lambda p: p[1] > neckJ[1] - 0.045 and abs(p[0]) < 0.12)
hands = [only(hv, lambda p, s=s: along(s, p, elbow[s], wrist[s]) > 0.8 and np.linalg.norm(p - wrist[s]) < 0.3) for s in "lr"]
def dec(vf, tris):
    o = mesh("d", *vf); n = len(o.data.polygons)
    if n > tris: mod(o, "DECIMATE", ratio=tris / n); o = bake(o)
    return arr(o)
P = [("skin", dec(hd, 1700)), ("skin", dec(hands[0], 1900)), ("skin", dec(hands[1], 1900)),
     ("jumper", lod(jo, 0, 1, 15000)), ("trousers", lod(tr, 0, 1, 7000)), ("shoe", lod(shoe, 0.004, 4, 1200))]

# ---------------------------------------------------------------- weights from the body underneath
kd = KDTree(len(B))
for i, p in enumerate(B): kd.insert(Vector(p), i)
kd.balance()
def weights(v, part):
    o = np.zeros((len(v), len(BONES))); fo = {k: np.zeros(len(v)) for k in fw}
    for i, p in enumerate(v):
        for co, j, d in kd.find_n(Vector(p), 10 if part in ("jumper", "trousers") else 5):
            w = 1 / (d + 0.004) ** 2
            o[i] += w * bw[j]
            for k in fw: fo[k][i] += w * fw[k][j]
        if part != "skin": o[i, [BI["hand_l"], BI["hand_r"]]] *= 0.3
        t = o[i].sum(); 
        for k in fw: fo[k][i] /= t
        o[i] /= t
    if part == "shoe":
        o[:] = 0
        o[v[:, 0] > 0, BI["foot_l"]] = 1; o[v[:, 0] <= 0, BI["foot_r"]] = 1
    return o, fo
allv, allf, allw, allp, n = [], [], [], [], 0
fing = {k: [] for k in fw}
for pi, (part, (v, f)) in enumerate(P):
    w, fo = weights(v, part)
    if part == "skin" and pi == 0:
        k = sst(headJ[1] - 0.02, headJ[1] + 0.035, v[:, 1]); w[:] = 0; w[:, BI["head"]] = k
        low_ = sst(neckJ[1] - 0.03, neckJ[1] + 0.012, v[:, 1]); w[:, BI["neck"]] = (1 - k) * low_; w[:, BI["chest"]] = (1 - k) * (1 - low_)
    allv.append(v); allf += [[i + n for i in q] for q in f]; allw.append(w); allp += [{"skin": 0, "jumper": 1, "trousers": 2, "shoe": 3}[part]] * len(v); n += len(v)
    for k in fw: fing[k].append(fo[k] if part == "skin" and pi > 0 else np.zeros(len(v)))
v = np.concatenate(allv); w = np.concatenate(allw); f = np.array(allf); part = np.array(allp)
fing = {k: np.concatenate(a) for k, a in fing.items()}
# Four a vertex.
ix = np.argsort(-w, axis=1)[:, :4]; ww = np.take_along_axis(w, ix, 1); ww /= ww.sum(1, keepdims=True)

# ---------------------------------------------------------------- the fingers: at ease, and holding on
def rot(p, o, ax, a):
    ax = ax / np.linalg.norm(ax); q = p - o
    return o + q * math.cos(a) + np.cross(ax, q) * math.sin(a) + np.outer(q @ ax, ax) * (1 - math.cos(a))
def curl(v, deg, thumb):
    out = v.copy()
    for s, S_ in (("l", "L"), ("r", "R")):
        a1, a5 = J[f"{s}-finger-2-1"], J[f"{s}-finger-5-1"]
        fwd = J[f"{s}-finger-3-1"] - J[f"{s}-hand"]
        across = a1 - a5
        # A positive turn about this folds the fingers into the palm.
        pn = np.cross(across, fwd); 
        if s == "r": pn = -pn
        palm = -pn if pn[1] > 0 else pn       # the palm faces down in the library's pose
        axis = np.cross(fwd, palm)
        PALM[s] = palm / np.linalg.norm(palm)
        for k in (2, 3, 4, 5, 1):
            js = [J[f"{s}-finger-{k}-{m}"] for m in (1, 2, 3, 4)]
            ax = axis
            d = deg if k > 1 else thumb
            if k == 1:
                ax = np.cross(js[3] - js[0], palm * 0.8 + (a5 - a1) / np.linalg.norm(a5 - a1) * 0.6 * np.linalg.norm(palm))
            fr = [(j.copy()) for j in js]
            # Posed chains, from the knuckle out; each vertex takes its share of each bone.
            pts = [out.copy() for _ in range(3)]
            for m in range(3):
                an = math.radians(d[m] * (1 + 0.06 * (k - 3) if k > 1 else 1))
                o_ = fr[m].copy(); 
                for q in range(m, 3): pts[q] = rot(pts[q], o_, ax, an)
                for q in range(m, 4): fr[q] = rot(fr[q][None], o_, ax, an)[0]
            ws = [fing[f"finger{k}-{m + 1}.{S_}"] for m in range(3)]
            rest_ = 1 - sum(ws)
            out = out * rest_[:, None] + sum(p * w_[:, None] for p, w_ in zip(pts, ws))
    return out
PALM = {}
ease = curl(v, (9, 13, 9), (4, 6, 6))
grip = curl(v, (52, 66, 42), (26, 28, 34))

def normals(v):
    n = np.zeros_like(v); a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], a)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
# Occlusion, from the shape itself.
bv = BVHTree.FromPolygons([tuple(p) for p in ease], [tuple(q) for q in f])
nr = normals(ease)
rng = np.random.default_rng(3); D = rng.normal(size=(40, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
ao = np.empty(len(v))
for i in range(len(v)):
    h = 0; t = 0
    for d in D:
        c_ = d @ nr[i]
        if c_ < 0: d = -d; c_ = -c_
        t += c_; o_ = Vector(ease[i] + nr[i] * 0.003)
        q = bv.ray_cast(o_, Vector(d), 0.22)
        if q[0] is None: h += c_
        else: h += c_ * (q[3] / 0.22) ** 1.5 * 0.8
    ao[i] = h / t
np.savez(OUT, v=ease, grip=grip, n=nr, gn=normals(grip), f=f, bi=ix, bw=ww, ao=ao, part=part, bones=np.array(BONES), joints=json.dumps({k: [float(c) for c in a] for k, a in J.items()} | {f"palm-{s}": [float(c) for c in PALM[s]] for s in PALM}))
print("verts", len(v), "tris", len(f), "height", ease[:, 1].max(), "low", ease[:, 1].min())
for k in ("pelvis", "spine-1", "spine-2", "spine-3", "spine-4", "neck", "head", "l-clavicle", "l-scapula", "l-shoulder", "l-elbow", "l-hand", "l-upper-leg", "l-knee", "l-ankle", "l-finger-3-1", "l-finger-2-1", "l-finger-5-1"): print(k, np.round(J[k], 3))

if PREV:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    def show(vv, x, ry):
        c, s = math.cos(ry), math.sin(ry)
        q = vv @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) + [x, 0, 0]
        o = mesh("p", np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1), [tuple(t) for t in f])
        for p in o.data.polygons: p.use_smooth = True
        o.data.materials.append(mat)
    mat = bpy.data.materials.new("m"); mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.75, 0.74, 0.72, 1); mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
    show(ease, -1.1, 0.0); show(ease, 0.1, 0.9); show(grip, 1.2, 2.6)
    bpy.ops.mesh.primitive_plane_add(size=20)
    L = bpy.data.lights.new("a", "AREA"); L.energy = 260; L.size = 1.6; lo = bpy.data.objects.new("a", L); lo.location = (-2.6, -2.4, 3.4); lo.rotation_euler = (Vector((0, 0, 0.9)) - lo.location).to_track_quat("-Z", "Y").to_euler(); scene.collection.objects.link(lo)
    w_ = bpy.data.worlds.new("w"); w_.use_nodes = True; w_.node_tree.nodes["Background"].inputs[0].default_value = (0.3, 0.34, 0.42, 1); w_.node_tree.nodes["Background"].inputs[1].default_value = 0.35; scene.world = w_
    ca = bpy.data.cameras.new("c"); ca.lens = 58; co = bpy.data.objects.new("c", ca); co.location = (0.05, -5.2, 1.15); co.rotation_euler = (Vector((0.05, 0, 0.9)) - co.location).to_track_quat("-Z", "Y").to_euler(); scene.collection.objects.link(co); scene.camera = co
    scene.render.engine = "CYCLES"; scene.cycles.samples = 14; scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 1000, 690; scene.render.filepath = PREV
    bpy.ops.render.render(write_still=True)
