"""
WHAT STANDS IN THE EYE OF THE STORM, as points: the works, the person and the
wooden round, each where it is at one moment, and how each of them moves until
the last (the works go down through the floor meanwhile).

    python tools/bl.py tools/stormworks.py -- <out.npz> from=5240 to=5440 [round=4.6]

(film/sims/round.py leads the storm's tiles round it.)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))

import bpy
import numpy as np
from mathutils import Vector

import lib as L
import storm as ST
import world as WD

a = sys.argv[sys.argv.index("--") + 1:]
K = dict(x.split("=", 1) for x in a if "=" in x)
OUT = a[0]
F0, F1, ROUND = int(K["from"]), int(K["to"]), float(K.get("round", 4.6))
SKIP = ("wall", "floor", "roof", "glass", "air", "fog", "sky", "pit", "lamp.glow")
L.reset()
w = WD.World(parts=("hall", "board", "lost", "drive", "old", "phone", "inbox", "presses", "person"))
w.pose(F0 / 60)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
flock = {w.flock.ob.name, w.bed.ob.name, w.end.ob.name, w.end_bed.ob.name, w.sam.name}
rng = np.random.default_rng(1)
pts, who, names, obs = [], [], [], []
for o in dg.object_instances:
    if o.is_instance or o.object.type != "MESH" or o.object.hide_render or not len(o.object.data.polygons):
        continue
    e = o.object
    if e.name in flock or any(k in e.name.lower() for k in SKIP):
        continue
    b = np.array([e.matrix_world @ Vector(c) for c in e.bound_box])
    lo, hi = b.min(0), b.max(0)
    d = np.maximum(np.maximum(lo[:2] - [ST.CX, ST.CY], [ST.CX, ST.CY] - hi[:2]), 0)
    if np.hypot(*d) > ROUND or hi[2] < 0.2 or (hi - lo).max() > 30:
        continue
    me = e.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    M = np.array(e.matrix_world)
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    A, B, C = co[tri.reshape(-1, 3)].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(B - A, C - A), axis=1) / 2
    m = int(min(max(area.sum() / 0.03 ** 2 * 2, 200), 400000))
    f = rng.choice(len(area), m, p=area / area.sum())
    u, v = rng.random(m), rng.random(m)
    s = u + v > 1
    u[s], v[s] = 1 - u[s], 1 - v[s]
    p = A[f] + (B[f] - A[f]) * u[:, None] + (C[f] - A[f]) * v[:, None]
    near = np.hypot(p[:, 0] - ST.CX, p[:, 1] - ST.CY) < ROUND + 1.0
    if not near.any():
        continue
    pts.append(p[near].astype(np.float32))
    who.append(np.full(int(near.sum()), len(names), np.int16))
    names.append(e.name)
    obs.append(e.original)
move = np.zeros((F1 - F0, len(obs), 3))
turn = np.zeros(len(obs))
first = None
for f in range(F0, F1):
    w.pose(f / 60)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    m = np.array([np.array(o.evaluated_get(dg).matrix_world) for o in obs])
    if first is None:
        first = m
    move[f - F0] = m[:, :3, 3] - first[:, :3, 3]
    turn = np.maximum(turn, np.abs(m[:, :3, :3] - first[:, :3, :3]).max((1, 2)))
np.savez_compressed(OUT, pts=np.concatenate(pts), who=np.concatenate(who), names=np.array(names), move=move.astype(np.float32), f0=F0)
for k, n in enumerate(names):
    g = pts[k]
    print(f"{n:22s} x {g[:,0].min():6.2f}..{g[:,0].max():6.2f} y {g[:,1].min():6.2f}..{g[:,1].max():6.2f} z {g[:,2].min():5.2f}..{g[:,2].max():5.2f}  moves {move[-1, k].round(2)}  turns {turn[k]:.3f}")
