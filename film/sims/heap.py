"""
The finished, paid jobs under the broken end: poured one sheet after another on to a mound, against the drifts that
lie there already, and left to settle. All that is seen of it was poured; the mound itself is well under them.
    blender -b -P film/sims/heap.py -- <out.npz> [how many] [seed]
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
import numpy as np

import lib as L
import lost

A = L.argv()
N = int(A[1]) if len(A) > 1 else 900
SEED = int(A[2]) if len(A) > 2 else 5
CORE = lost.CORE
M = 26                              # to a sheet
GAP = 0.62                          # between one sheet and the next
REST = 150
DRY = dict(mass=3.0, friction=0.95, restitution=0.02, linear_damping=0.10, angular_damping=0.30, use_margin=True, collision_margin=0.0)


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


def tiles(P, Q, name):
    me = L.box(name, 0.72, 0.066, 0.50)
    out = []
    for k in range(len(P)):
        o = bpy.data.objects.new(f"{name}{k}", me)
        o.rotation_mode = "QUATERNION"
        o.location, o.rotation_quaternion = P[k], Q[k]
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    return out


def ground(F):
    """The floor, the mound, and the drifts' own tiles round about."""
    L.reset()
    sc = bpy.context.scene
    sc.render.fps = 60
    sc.frame_start, sc.frame_end = 1, F
    g = np.linspace(-6, 6, 61)
    x, y = np.meshgrid(g, g, indexing="ij")
    r = np.hypot(x, y * 1.12)
    z = lost.pile(x, y) - 0.03
    # (Rough, as if there were tiles in it already: they lodge, and do not slide off.)
    z = z + np.random.default_rng(4).uniform(-0.09, 0.09, z.shape) * np.exp(-((r / 3.4) ** 4))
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
    rigid([mound], "PASSIVE", "MESH", friction=1.0, use_margin=True, collision_margin=0.0)
    dk = L.obj("deck", L.box("deck", *lost.DECK[3:]))
    dk.location = (lost.DECK[0] - lost.HEAP_X, lost.DECK[1] - lost.HEAP_Y, lost.DECK[2])
    rigid([fl, dk], "PASSIVE", "BOX", friction=0.9)
    p, q = lost.beside_heap()
    rigid(tiles(p - [lost.HEAP_X, lost.HEAP_Y, 0], q, "by"), "PASSIVE", "BOX", friction=0.95, use_margin=True, collision_margin=0.0)
    print("beside it", len(p), flush=True)
    return sc


def where(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    m = [o.evaluated_get(dg).matrix_world for o in objs]
    return np.array([x.translation[:] for x in m]), np.array([x.to_quaternion()[:] for x in m])


def main():
    F = int(60 * (GAP * (N / M) / 3.2 + 2.6))
    sc = ground(F)
    rng = np.random.default_rng(SEED)
    P, Q = [], []
    k = sheet = 0
    while k < N:
        m = min(M, N - k)
        a = rng.uniform(0, 6.283) + np.arange(m) * 2.399
        # Wide at first, then more and more of them on to the top.
        wide = 3.5 - 1.7 * (k / N)
        rr = np.sqrt((np.arange(m) + rng.uniform(0.2, 0.8)) / m) * wide
        for q in range(m):
            lx, ly = rr[q] * np.cos(a[q]), rr[q] * np.sin(a[q]) / 1.12
            top = 1.95 * np.exp(-((rr[q] / 2.15) ** 2)) * (CORE + (1 - CORE) * k / N) + 0.15 + 0.5 * max(0.0, ly - 1.3)
            t = L.quat_axis(rng.normal(size=3), np.array(rng.normal(0, 0.40)))
            b = L.quat_axis(np.array([1.0, 0, 0]), np.array(np.pi / 2 * rng.choice([-1, -1, 1])))
            P.append((lx, ly, top + 0.6 + GAP * sheet + rng.uniform(-0.12, 0.12)))
            Q.append(L.quat_mul(t, L.quat_mul(L.quat_axis(np.array([0, 0, 1.0]), np.array(rng.uniform(0, 6.283))), b)))
            k += 1
        sheet += 1
    objs = tiles(np.array(P), np.array(Q), "t")
    # (Let down as if through water, three metres a second at most: they land, and stay where they land.)
    rigid(objs, "ACTIVE", "BOX", **{**DRY, "linear_damping": 0.95, "angular_damping": 0.6})
    s0 = time.time()
    for f in range(1, F + 1):
        sc.frame_set(f)
        if f % 60 == 0:
            print("pour", f, "of", F, f"{time.time() - s0:.0f}s", flush=True)
    P, Q = where(objs)
    ok = (P[:, 2] > 0) & (np.hypot(P[:, 0], P[:, 1]) < 6)
    # And then in air: whatever on top only the water held comes to rest. (What is under them stays: they press it down.)
    P, Q = P[ok], Q[ok]
    over = np.array([((np.hypot(P[:, 0] - p[0], P[:, 1] - p[1]) < 0.3) & (P[:, 2] > p[2] + 0.05)).sum() for p in P])
    top = over < 2
    sc = ground(REST)
    rigid(tiles(P[~top], Q[~top], "u"), "PASSIVE", "BOX", friction=0.95, use_margin=True, collision_margin=0.0)
    objs = tiles(P[top], Q[top], "t")
    rigid(objs, "ACTIVE", "BOX", **DRY, use_deactivation=True, deactivate_linear_velocity=0.25, deactivate_angular_velocity=0.35)
    P0, Q0 = P[~top], Q[~top]
    print("on top", int(top.sum()), flush=True)
    a = P[top]
    for f in range(1, REST + 1):
        sc.frame_set(f)
        if f % 40 == 0:
            b, Q = where(objs)
            print("rest", f, "moved, half of them and the most, m:", *np.percentile(np.linalg.norm(b - a, axis=1), [50, 95, 100]).round(3), flush=True)
            a = b
    P, Q = where(objs)
    P, Q = np.concatenate([P0, P]), np.concatenate([Q0, Q])
    ok = (P[:, 2] > 0) & (np.hypot(P[:, 0], P[:, 1]) < 6.5)
    P, Q = P[ok], Q[ok]
    r = np.hypot(P[:, 0], P[:, 1])
    np.savez_compressed(A[0], pos=P.astype(np.float32), rot=Q.astype(np.float32))
    print("HEAP", f"{time.time() - s0:.0f}s", len(P), "top", P[:, 2].max().round(2), [(a, int(((r < a) & (r >= a - 1)).sum())) for a in range(1, 8)], flush=True)


main()
