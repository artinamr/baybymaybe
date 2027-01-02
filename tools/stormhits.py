"""
WHICH TILES OF THE STORM GO THROUGH SOMETHING SOLID: the person, the round they stand on, the works.
    python tools/bl.py tools/stormhits.py -- <out.json> <from sixtieth> <to sixtieth> [step=1] [round=3.2] [px=40]
For every tile within `round` metres of the person: does its plate (drawn in by 6 mm) cut the surface of a thing, and is that
in the picture, in front of whatever else, and larger than `px` points of a picture 2880 wide? Written down: tile, thing, pictures, where.
(No drawing: sums only.)
"""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import camera as CAM
import lib as L
import storm as ST
import tile as TL
import world as WD

os.environ.setdefault("FILM_STRICT", "1")       # (a storm that falls back on its unsimulated way is not the film's)
a = L.argv()
out, f0, f1 = a[0], int(a[1]), int(a[2])
K = dict(x.split("=", 1) for x in a[3:] if "=" in x)
STEP, ROUND, PX = int(K.get("step", 1)), float(K.get("round", 3.2)), float(K.get("px", 40))
c0 = time.time()
L.reset()
w = WD.World(parts=("hall", "board", "lost", "drive", "old", "phone", "inbox", "presses", "person"))
w.pose(f0 / 60)
bpy.context.view_layer.update()
S = w.storm
print("world", round(time.time() - c0), "s", flush=True)
H = np.array([TL.W, TL.D, TL.H]) / 2 - 0.006
V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * H
QUADS = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
SKIP = ("wall", "floor", "roof", "glass", "air", "fog", "sky", "pit", "lamp.glow")


def solids(dg):
    """Everything with a surface whose box comes near the person."""
    r = []
    for o in dg.object_instances:
        if o.is_instance:
            continue
        e = o.object
        if e.type != "MESH" or e.hide_render or not len(e.data.polygons):
            continue
        b = np.array([e.matrix_world @ Vector(c) for c in e.bound_box])
        lo, hi = b.min(0), b.max(0)
        d = np.maximum(np.maximum(lo[:2] - [ST.CX, ST.CY], [ST.CX, ST.CY] - hi[:2]), 0)
        if np.hypot(*d) > ROUND or hi[2] < 0.2 or (hi - lo).max() > 30:
            continue
        r.append((e.original, e.name, lo, hi))
    return r


trees = {}
hits = {}
dg = bpy.context.evaluated_depsgraph_get()
who = None
for f in range(f0, f1, STEP):
    t = f / 60
    w.pose(t)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    if who is None:
        flock = {w.flock.ob.name, w.bed.ob.name, w.end.ob.name, w.end_bed.ob.name, w.sam.name}
        who = [s for s in solids(dg) if s[1] not in flock and not any(k in s[1].lower() for k in SKIP)]
        print(len(who), "things near:", ", ".join(sorted({s[1] for s in who}))[:1500], flush=True)
    p, q = S.at(t)
    near = np.flatnonzero(np.hypot(p[:, 0] - ST.CX, p[:, 1] - ST.CY) < ROUND + 0.5)
    R = ST.axes(q[near])                                    # rows = the tile's own axes, in the world
    C = p[near][:, None] + np.einsum("vk,nka->nva", V, R)   # its corners
    eye, aim, fov = CAM.at(t)
    eye, aim = np.array(eye, float), np.array(aim, float)
    fw = aim - eye
    fw /= np.linalg.norm(fw)
    rt = np.cross(fw, [0, 0, 1.0])
    rt /= np.linalg.norm(rt)
    up = np.cross(rt, fw)
    k = 0.5 / math.tan(math.radians(fov) / 2)
    for o, name, _, _ in who:
        e = o.evaluated_get(dg)
        if e.hide_render:
            continue
        M = np.array(e.matrix_world)
        soft = len(o.modifiers) > 0 or o.data.shape_keys is not None or o.parent_type == "ARMATURE" or "person" in name.lower()
        key = (name, f if soft else 0)
        if key not in trees:
            for z in [z for z in trees if z[0] == name]:
                del trees[z]
            me = e.data
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            me.calc_loop_triangles()
            tri = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", tri)
            trees[key] = (BVHTree.FromPolygons(co.tolist(), tri.reshape(-1, 3).tolist()), co.min(0), co.max(0))
        bvh, lo, hi = trees[key]
        I = np.linalg.inv(M)
        c = C @ I[:3, :3].T + I[:3, 3]
        m = np.flatnonzero(((c.max(1) > lo) & (c.min(1) < hi)).all(1))
        for j in m:
            b = BVHTree.FromPolygons(c[j].tolist(), QUADS)
            x = b.overlap(bvh)
            if not x:
                continue
            P = C[j] - eye
            z = P @ fw
            if z.min() < 0.05:
                continue
            u, v = 0.5 + k * (P @ rt) / z, 0.5 - k * (P @ up) / z * 16 / 9
            cu, cv = float(u.mean()), float(v.mean())
            if not (-0.02 < cu < 1.02 and -0.02 < cv < 1.02):
                continue
            size = float(max(np.ptp(u) * 2880, np.ptp(v) * 1620))
            if size < PX:
                continue
            hits.setdefault(f"{near[j]}|{name}", []).append([f, round(cu, 3), round(cv, 3), round(size), len(x)])
    if (f - f0) % 20 == 0:
        print(f, round(time.time() - c0), "s", len(hits), flush=True)
json.dump(hits, open(out, "w"))
for k, h in sorted(hits.items(), key=lambda z: -max(r[3] for r in z[1]))[:60]:
    print(k, f"{h[0][0]}..{h[-1][0]}", len(h), "pictures, at", h[len(h) // 2][1:3], "size", max(r[3] for r in h))
