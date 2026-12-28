"""
TILES THAT FALL. Each one is carried until its moment, then let go with the
speed and spin it had; Bullet does the rest, on to the drifts, the deck and
each other.

    blender -b -P film/sims/fall.py -- <in.npz> <out.npz>
in: pos (n,3), rot (n,4), vel (n,3), spin (n,3 axis*rad/s), when (n,) s, t0, t1; boxes (k,6) centre+size static; keep-away none
    still_pos, still_rot: what lies there already; loose: which of those may be knocked about
out: pos (f,n,3), rot (f,n,4) at 60 a second from t0; loose, loose_pos (f,m,3), loose_rot (f,m,4)
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
import numpy as np
from mathutils import Matrix

import lib as L

FPS = 60


def ground(I):
    """The drifts as they lie, from the tiles themselves."""
    d = os.path.join(L.HERE, "data")
    P = []
    for nme, dy in (("front", -0.95), ("back", 0.15)):
        z = np.load(os.path.join(d, nme + ".npz"))
        p, lx = z["pos"].astype(float), float(z["lx"])
        for r in range(-3, 4):
            q = p.copy()
            q[:, 0] += r * lx + (lx * 0.37 if nme == "back" else 0)
            q[:, 1] += dy
            P.append(q)
    P = np.concatenate(P)
    x0, x1 = I["pos"][:, 0].min() - 9, I["pos"][:, 0].max() + 9
    g = 0.3
    nx, ny = int((x1 - x0) / g) + 1, int(37 / g) + 1
    Z = np.zeros((nx, ny))
    ix, iy = np.round((P[:, 0] - x0) / g).astype(int), np.round((P[:, 1] + 22) / g).astype(int)
    ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
    np.maximum.at(Z, (ix[ok], iy[ok]), P[ok, 2] + 0.03)
    for _ in range(2):
        Q = np.pad(Z, 1, mode="edge")
        Z = np.maximum(Z * 0.6, 0) + 0.4 * (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]) / 4
    gx, gy = np.meshgrid(x0 + np.arange(nx) * g, -22 + np.arange(ny) * g, indexing="ij")
    if "hole" in I:           # (there the tiles themselves are given)
        h = I["hole"]
        Z[(gx > h[0]) & (gx < h[1]) & (gy > h[2]) & (gy < h[3])] = -0.8
    V = np.stack([gx, gy, Z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    return L.obj("ground", L.mesh_from("ground", V, np.stack([i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1], 1), smooth=False))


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


def run(I, say=True):
    """`I`: what the file holds (see above), as a dict. -> what comes out, as a dict"""
    t0, t1 = float(I["t0"]), float(I["t1"])
    n = len(I["pos"])
    F = int(round((t1 - t0) * FPS)) + 1
    L.reset()
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, F
    bpy.ops.rigidbody.world_add()
    rw = sc.rigidbody_world
    rw.substeps_per_frame = 10
    rw.solver_iterations = 20
    rw.point_cache.frame_start = 1
    rw.point_cache.frame_end = F
    rigid([ground(I)], "PASSIVE", "MESH", friction=0.6, restitution=0.05, use_margin=True, collision_margin=0.0)
    bx = []
    for k, b in enumerate(I["boxes"]):
        o = L.obj(f"box{k}", L.box(f"box{k}", *b[3:]))
        o.location = b[:3]
        bx.append(o)
    if bx:
        rigid(bx, "PASSIVE", "BOX", friction=0.5, restitution=0.08)
    me = L.box("tile", 0.72, 0.066, 0.50)
    # What already lies there and does not move (the heap under the broken end).
    if "still_pos" in I:
        st = []
        lie = L.box("lie", 0.72, 0.066, 0.50)
        for k in range(len(I["still_pos"])):
            o = bpy.data.objects.new(f"s{k}", lie)
            o.rotation_mode = "QUATERNION"
            o.location, o.rotation_quaternion = I["still_pos"][k], I["still_rot"][k]
            sc.collection.objects.link(o)
            st.append(o)
        free = set(I["loose"].tolist()) if "loose" in I else set()
        rigid([o for k, o in enumerate(st) if k not in free], "PASSIVE", "BOX", friction=0.95, restitution=0.10, use_margin=True, collision_margin=0.0)
        # (They lie still until something comes down on them.)
        lo = [st[k] for k in I["loose"].tolist()] if free else []
        if lo:
            rigid(lo, "ACTIVE", "BOX", mass=3.0, friction=0.95, restitution=0.02, linear_damping=0.10, angular_damping=0.30, use_margin=True, collision_margin=0.0,
                  use_deactivation=True, use_start_deactivated=True, deactivate_linear_velocity=0.25, deactivate_angular_velocity=0.35)
    objs = []
    for k in range(n):
        o = bpy.data.objects.new(f"t{k}", me)
        o.rotation_mode = "QUATERNION"
        o.location, o.rotation_quaternion = I["pos"][k], I["rot"][k]
        sc.collection.objects.link(o)
        objs.append(o)
    rigid(objs, "ACTIVE", "BOX", mass=3.0, friction=float(I["mu"]) if "mu" in I else 0.45, restitution=0.12, linear_damping=0.03, angular_damping=0.06, use_margin=True, collision_margin=0.0)
    park = 60.0
    for k, o in enumerate(objs):
        f = max(6, int(round((float(I["when"][k]) - t0) * FPS)) + 1)
        p, q, v, w = I["pos"][k], I["rot"][k], I["vel"][k], I["spin"][k]
        ang = np.linalg.norm(w)
        # Out of the way until just before its moment, then carried along its line.
        o.location = (p[0], p[1], p[2] + park)
        o.keyframe_insert("location", frame=1)
        o.keyframe_insert("location", frame=f - 4)
        for s in range(-3, 2):
            dt = s / FPS
            o.location = p + v * dt
            o.rotation_quaternion = L.quat_mul(L.quat_axis(w / ang, ang * dt), q) if ang > 1e-6 else q
            o.keyframe_insert("location", frame=f + s)
            o.keyframe_insert("rotation_quaternion", frame=f + s)
        o.rigid_body.kinematic = True
        o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.keyframe_insert("rigid_body.kinematic", frame=f)
        o.rigid_body.kinematic = False
        o.keyframe_insert("rigid_body.kinematic", frame=f + 1)
        act = o.animation_data.action
        for fc in (act.fcurves if hasattr(act, "fcurves") else act.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR" if "kinematic" not in fc.data_path else "CONSTANT"

    P = np.zeros((F, n, 3), np.float32)
    Q = np.zeros((F, n, 4), np.float32)
    lo = lo if "still_pos" in I else []
    LP, LQ = np.zeros((F, len(lo), 3), np.float32), np.zeros((F, len(lo), 4), np.float32)
    s0 = time.time()
    for f in range(1, F + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for k, o in enumerate(objs):
            m = o.evaluated_get(dg).matrix_world
            P[f - 1, k] = m.translation[:]
            Q[f - 1, k] = m.to_quaternion()[:]
        for k, o in enumerate(lo):
            m = o.evaluated_get(dg).matrix_world
            LP[f - 1, k] = m.translation[:]
            LQ[f - 1, k] = m.to_quaternion()[:]
    out = dict(pos=P, rot=Q, when=I["when"], t0=t0, t1=t1)
    if lo:
        # Those that never stirred are left as they lay.
        far = np.linalg.norm(LP - LP[:1], axis=2).max(0)
        go = far > 0.004
        out.update(loose=I["index"][I["loose"][go]] if "index" in I else I["loose"][go], loose_pos=LP[:, go], loose_rot=LQ[:, go])
        if say:
            print("stirred", int(go.sum()), "of", len(lo), "the most", far.max().round(2), "still going at the end", np.linalg.norm(LP[-1] - LP[-20], axis=1).max().round(4), flush=True)
    if say:
        print("FALL", F, "frames", n, "tiles", f"{time.time() - s0:.0f}s", "lowest", P[-1, :, 2].min().round(2), "highest", P[-1, :, 2].max().round(2), flush=True)
    return out


if __name__ == "__main__":
    a = L.argv()
    z = np.load(a[0])
    out = run({k: z[k] for k in z.files})
    np.savez_compressed(a[1], **out)
