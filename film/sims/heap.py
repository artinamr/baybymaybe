"""The finished, paid jobs under the broken end: poured one after another on to a mound, and left to lie. blender -b -P film/sims/heap.py -- <out.npz>"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
import numpy as np

import lib as L

N, F = 760, 420
L.reset()
sc = bpy.context.scene
sc.render.fps = 60
sc.frame_start, sc.frame_end = 1, F
g = np.linspace(-6, 6, 61)
x, y = np.meshgrid(g, g, indexing="ij")
r = np.hypot(x, y * 1.12)
z = 1.95 * np.exp(-((r / 2.15) ** 2)) + 0.12 * np.sin(1.7 * x + 0.6) * np.exp(-((r / 3.5) ** 2))
i, j = np.meshgrid(np.arange(60), np.arange(60), indexing="ij")
i, j = i.ravel(), j.ravel()
mound = L.obj("mound", L.mesh_from("mound", np.stack([x, y, z], -1).reshape(-1, 3), np.stack([i * 61 + j, (i + 1) * 61 + j, (i + 1) * 61 + j + 1, i * 61 + j + 1], 1), smooth=False))
fl = L.obj("fl", L.box("fl", 60, 60, 0.2))
fl.location = (0, 0, -0.1)
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world
rw.substeps_per_frame = 8
rw.solver_iterations = 16
rw.point_cache.frame_end = F


def rigid(objs, kind, shape, **kw):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.rigidbody.objects_add(type=kind)
    for o in objs:
        o.rigid_body.collision_shape = shape
        for q, v in kw.items():
            setattr(o.rigid_body, q, v)


rigid([mound], "PASSIVE", "MESH", friction=1.0, use_margin=True, collision_margin=0.0)
rigid([fl], "PASSIVE", "BOX", friction=0.9)
rng = np.random.default_rng(9)
me = L.box("tile", 0.72, 0.066, 0.50)
objs = []
k = 0
layer = 0
while k < N:
    m = 26
    a = rng.uniform(0, 6.283) + np.arange(m) * 2.399
    rr = np.sqrt((np.arange(m) + 0.5) / m) * (3.0 - 1.1 * min(layer / 20, 1))
    for q in range(m):
        if k >= N:
            break
        o = bpy.data.objects.new(f"t{k}", me)
        o.rotation_mode = "QUATERNION"
        o.location = (rr[q] * np.cos(a[q]), rr[q] * np.sin(a[q]), 2.6 + layer * 0.62)
        t = L.quat_axis(rng.normal(size=3), np.array(rng.normal(0, 0.45)))
        b = L.quat_axis(np.array([1.0, 0, 0]), np.array(np.pi / 2 * rng.choice([-1, -1, 1])))
        o.rotation_quaternion = L.quat_mul(t, L.quat_mul(L.quat_axis(np.array([0, 0, 1.0]), np.array(rng.uniform(0, 6.283))), b))
        sc.collection.objects.link(o)
        objs.append(o)
        k += 1
    layer += 1
rigid(objs, "ACTIVE", "BOX", mass=3.0, friction=0.95, restitution=0.02, linear_damping=0.08, angular_damping=0.25, use_margin=True, collision_margin=0.0)
s0 = time.time()
for f in range(1, F + 1):
    sc.frame_set(f)
dg = bpy.context.evaluated_depsgraph_get()
P = np.array([o.evaluated_get(dg).matrix_world.translation[:] for o in objs], np.float32)
Q = np.array([o.evaluated_get(dg).matrix_world.to_quaternion()[:] for o in objs], np.float32)
r = np.hypot(P[:, 0], P[:, 1])
np.savez_compressed(L.argv()[0], pos=P, rot=Q)
print("HEAP", f"{time.time() - s0:.0f}s", "top", P[:, 2].max().round(2), [(a, int(((r < a) & (r >= a - 1)).sum())) for a in range(1, 8)], flush=True)
