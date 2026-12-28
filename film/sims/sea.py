"""
THE LOST JOBS, DROPPED FOR REAL. Tiles rain on to a dune (a height map) and
come to rest under Bullet's rigid-body physics. One patch repeats along the
hall, so its dune is periodic in x and the tiles that settle past one end are
carried round to the other.

    blender -b -P film/sims/sea.py -- <out.npz> <front|back|heap> <seed> [count]
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
import numpy as np

import lib as L

a = L.argv()
OUT, ZONE, SEED = a[0], a[1], int(a[2])
rng = np.random.default_rng(SEED)
W, H, D = 0.72, 0.50, 0.056  # the tile

LX = 16.0  # the patch's length along the line
if ZONE == "front":
    Y0, Y1, N = -21.0, -3.4, 2600
elif ZONE == "back":
    Y0, Y1, N = 3.0, 14.4, 2100
else:  # the heap of finished jobs under the broken end of the line
    LX, Y0, Y1, N = 11.0, -5.5, 5.5, 900
if len(a) > 3:
    N = int(a[3])

ph = rng.uniform(0, 2 * math.pi, 12)
k = 2 * math.pi / LX


def dune(x, y):
    """The ground under the tiles: long low drifts, periodic in x."""
    if ZONE == "heap":
        r = np.sqrt((x / 1.25) ** 2 + (y / 1.0) ** 2)
        return 2.3 * np.exp(-((r / 2.5) ** 2)) + 0.05
    v = (y - Y0) / (Y1 - Y0)
    w = (
        0.5
        + 0.30 * np.sin(k * x + ph[0] + 0.25 * y)
        + 0.20 * np.sin(2 * k * x + ph[1] - 0.32 * y)
        + 0.12 * np.sin(3 * k * x + ph[2] + 0.55 * y)
    )
    if ZONE == "front":
        # A bank against the line, then away towards the lens.
        return np.clip(w, 0.05, None) * (0.32 + 0.75 * np.exp(-(((v - 0.8) / 0.2) ** 2)) + 0.45 * np.exp(-(((v - 0.33) / 0.22) ** 2)))
    # Behind the line they are piled against the wall.
    return np.clip(w, 0.08, None) * (0.4 + 2.9 * v ** 1.35)


L.reset()
sc = bpy.context.scene
nx, ny = 97, 81
X = np.linspace(-LX * 0.75, LX * 0.75, nx)
Y = np.linspace(Y0 - 1.5, Y1 + 1.5, ny)
gx, gy = np.meshgrid(X, Y, indexing="ij")
gz = dune(gx, gy) - 0.02
V = np.stack([gx, gy, gz], -1).reshape(-1, 3)
i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij")
i, j = i.ravel(), j.ravel()
F = np.stack([i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1], 1)
ground = L.obj("ground", L.mesh_from("ground", V, F, smooth=False))
walls = []
# (They may not run off across the hall; along it they may, and are carried round.)
for nme, sx, sy, sz, x, y in (("wn", LX * 1.6, 0.4, 14, 0, Y1 + 0.5), ("ws", LX * 1.6, 0.4, 14, 0, Y0 - 0.5), ("ww", 0.4, 60, 14, -LX * 0.62, 0), ("we", 0.4, 60, 14, LX * 0.62, 0)):
    b = L.obj(nme, L.box(nme, sx, sy, sz))
    b.location = (x, y, 7)
    walls.append(b)

bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world
rw.substeps_per_frame = 12
rw.solver_iterations = 24
rw.point_cache.frame_end = 400


def rigid(objs, kind, shape, **kw):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.rigidbody.objects_add(type=kind)
    for o in objs:
        rb = o.rigid_body
        rb.collision_shape = shape
        for q, v in kw.items():
            setattr(rb, q, v)


tile = L.box("tile", W, D, H)
objs = []
# Rained down in sheets, a loose layer at a time, more where the drift is deep.
layers = max(6, int(N * W * H / ((Y1 - Y0) * LX) * 1.6))
per = N // layers
idx = 0
for l in range(layers):
    m = per if l < layers - 1 else N - per * (layers - 1)
    xs = rng.uniform(-LX / 2, LX / 2, m)
    ys = rng.uniform(Y0, Y1, m)
    if ZONE == "heap":
        r = np.sqrt(rng.random(m)) * (4.6 - 2.6 * l / layers)
        t = rng.uniform(0, 6.283, m)
        xs, ys = 1.2 * r * np.cos(t), r * np.sin(t)
    zs = dune(xs, ys) + 0.5 + l * 0.75 + rng.uniform(0, 0.55, m)
    q = L.quat_mul(L.quat_axis(np.tile([0, 0, 1.0], (m, 1)), rng.uniform(0, 6.283, m)), L.quat_axis(rng.normal(size=(m, 3)), rng.normal(0, 0.55, m) + math.pi / 2 * 0))
    lay = L.quat_axis(np.tile([1.0, 0, 0], (m, 1)), np.where(rng.random(m) < 0.68, -math.pi / 2, math.pi / 2))
    q = L.quat_mul(q, lay)
    for n in range(m):
        o = bpy.data.objects.new(f"t{idx}", tile)
        o.location = (xs[n], ys[n], zs[n])
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = q[n]
        sc.collection.objects.link(o)
        objs.append(o)
        idx += 1

rigid([ground], "PASSIVE", "MESH", friction=0.75, restitution=0.02, collision_margin=0.0)
rigid(walls, "PASSIVE", "BOX", friction=0.1)
rigid(objs, "ACTIVE", "BOX", mass=3.0, friction=0.55, restitution=0.06, linear_damping=0.06, angular_damping=0.12, collision_margin=0.0, use_margin=True)

t0 = time.time()
END = 210 if ZONE != "heap" else 260
for f in range(1, END + 1):
    sc.frame_set(f)
    if f % 30 == 0:
        print("sim", ZONE, f, f"{time.time() - t0:.0f}s", flush=True)
dg = bpy.context.evaluated_depsgraph_get()
M = np.array([np.array(o.evaluated_get(dg).matrix_world) for o in objs])
pos = M[:, :3, 3]
from mathutils import Matrix

rot = np.array([tuple(Matrix(m[:3, :3].tolist()).to_quaternion()) for m in M])
ok = (pos[:, 2] > -0.5) & (pos[:, 1] > Y0 - 1.4) & (pos[:, 1] < Y1 + 1.4)
pos, rot = pos[ok], rot[ok]
if ZONE != "heap":
    pos[:, 0] = (pos[:, 0] + LX / 2) % LX - LX / 2
np.savez_compressed(OUT, pos=pos.astype(np.float32), rot=rot.astype(np.float32), lx=LX, zone=ZONE)
print("SAVED", OUT, len(pos), "of", len(objs), "top", pos[:, 2].max().round(2), f"{time.time() - t0:.0f}s", flush=True)
