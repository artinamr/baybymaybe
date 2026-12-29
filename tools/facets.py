"""
A CURVE MADE OF STRAIGHT PIECES? Goes through the film and measures, for every outline that comes near the lens,
how far its straight pieces stray from the curve they stand for, in points of the picture as it is drawn (2880 wide).

    python tools/bl.py tools/facets.py -- from=104 to=105 step=0.25 out=C:/Nerodyn/story-film/out/facets [least=0.3]
    python tools/farm.py send x2 10 "tool=facets from=-4 to=160 step=0.1"        (on the machines; then)
    python tools/facets.py C:/Nerodyn/story-film/farm/x2                          (all of it in one list)

Prints, for each thing, its worst moment: how far off, how long the pieces are and how sharply they turn, when, and
where in the picture (0..1 from the left and from the top). Only what the lens really sees is counted.
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))

if len(sys.argv) == 2 and os.path.isdir(sys.argv[1]):
    # The lists of all the machines, put together: the worst moment of each thing.
    best = {}
    for d, _, fs in os.walk(sys.argv[1]):
        for g in fs:
            if g.startswith("facets"):
                for q in open(os.path.join(d, g), encoding="utf8"):
                    if q.startswith("FACET "):
                        v, nm = float(q.split()[1]), q[q.index(" deg   ") + 7:q.index("   at ")]
                        if v > best.get(nm, (0,))[0]:
                            best[nm] = (v, q.rstrip())
    for v, q in sorted(best.values(), reverse=True):
        print(q)
    sys.exit(0)

import bpy
import numpy as np
from mathutils import Vector

import camera as CAM
import lib as L
import world as WD

W, H = 2880, 1620
A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
T = np.arange(float(A.get("from", 0)), float(A.get("to", 160)) + 1e-6, float(A.get("step", 0.5)))
if "deal" in A:
    i, n = map(int, A["deal"].split("/"))
    T = T[i::n]
LEAST = float(A.get("least", 0.30))
NOT = ("petal", "leaf", "gold.leaf", "gravel", "bark", "tree.", "blossom", "earth", "cloth", "fig.", "sea", "island", "hill", "sky")

L.reset()
w = WD.World()
SHAPE = {}


def shape(me, key):
    """Which faces meet at each edge."""
    if key in SHAPE:
        return SHAPE[key]
    ne, nl, nf = len(me.edges), len(me.loops), len(me.polygons)
    ev = np.empty(ne * 2, np.int32)
    me.edges.foreach_get("vertices", ev)
    le, ls, lt = np.empty(nl, np.int32), np.empty(nf, np.int32), np.empty(nf, np.int32)
    me.loops.foreach_get("edge_index", le)
    me.polygons.foreach_get("loop_start", ls)
    me.polygons.foreach_get("loop_total", lt)
    lf = np.repeat(np.arange(nf), lt)
    o = np.argsort(le, kind="stable")
    le, lf = le[o], lf[o]
    first = np.searchsorted(le, np.arange(ne), "left")
    cnt = np.searchsorted(le, np.arange(ne), "right") - first
    fa = np.where(cnt > 0, lf[np.minimum(first, max(nl - 1, 0))], -1)
    fb = np.where(cnt > 1, lf[np.minimum(first + 1, max(nl - 1, 0))], -1)
    SHAPE[key] = (ev.reshape(-1, 2), fa, fb, cnt)
    return SHAPE[key]


worst = {}
t0 = time.time()
for t in T:
    t = float(t)
    w.pose(t)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    e, l, f = CAM.at(t)
    e, l = np.asarray(e, float), np.asarray(l, float)
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1])
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    k = W / 2 / math.tan(math.radians(f / 2))
    by = {}
    for i in dg.object_instances:
        ob = i.object
        if ob.type != "MESH" or not ob.data.polygons:
            continue
        nm = ob.name
        if any(nm.startswith(x) or x in ob.data.name for x in NOT):
            continue
        me = ob.data
        n = len(me.vertices)
        if n > 400000:
            continue
        key = (nm, me.name, n)
        if key not in by:
            # (Read while we stand at it: what the list hands out is gone once the list has gone on.)
            co = np.empty(n * 3, np.float32)
            me.vertices.foreach_get("co", co)
            nf = len(me.polygons)
            fn, fc = np.empty(nf * 3, np.float32), np.empty(nf * 3, np.float32)
            me.polygons.foreach_get("normal", fn)
            me.polygons.foreach_get("center", fc)
            by[key] = ([], co.reshape(-1, 3).astype(float), fn.reshape(-1, 3).astype(float), fc.reshape(-1, 3).astype(float), shape(me, key))
        by[key][0].append(np.array(i.matrix_world))
    for key, (some, co, fn, fc, (ev, fa, fb, cnt)) in by.items():
        n = len(co)
        c, rad = (co.min(0) + co.max(0)) / 2, np.linalg.norm(co.max(0) - co.min(0)) / 2
        M = np.stack(some)
        C = M[:, :3, :3] @ c + M[:, :3, 3]
        S = np.linalg.norm(M[:, :3, 0], axis=1) * rad
        q = C - e
        z = q @ d
        big = S / np.maximum(z, 0.05) * k
        near = (z > -S) & (np.abs(q @ r) * k < np.maximum(z, 0.05) * W / 2 + S * k) & (np.abs(q @ u) * k < np.maximum(z, 0.05) * H / 2 + S * k) & (big > 14)
        idx = np.nonzero(near)[0]
        idx = idx[np.argsort(-big[idx])][:5]
        if not len(idx):
            continue
        for j in idx:
            m = M[j]
            try:
                eo = np.linalg.solve(m[:3, :3], e - m[:3, 3])
            except np.linalg.LinAlgError:
                continue
            front = ((eo - fc) * fn).sum(1) > 0
            sil = (cnt == 1) | ((cnt > 1) & (front[fa] != front[fb]))
            es = ev[sil]
            if len(es) < 3:
                continue
            P = co @ m[:3, :3].T + m[:3, 3] - e
            pz = P @ d
            ok = pz > 0.06
            x, y = P @ r / np.maximum(pz, 1e-6) * k, P @ u / np.maximum(pz, 1e-6) * k
            deg = np.bincount(es.ravel(), minlength=n)
            # At each point with two outline edges: the turn between them, and the shorter of the two.
            o = np.argsort(es.ravel(), kind="stable")
            v = es.ravel()[o]
            other = es[:, ::-1].ravel()[o]
            first = np.searchsorted(v, np.arange(n), "left")
            p = np.nonzero((deg == 2) & ok & (np.abs(x) < W / 2) & (np.abs(y) < H / 2))[0]
            if not len(p):
                continue
            a, b = other[first[p]], other[first[p] + 1]
            g = ok[a] & ok[b]
            p, a, b = p[g], a[g], b[g]
            v1 = np.stack([x[p] - x[a], y[p] - y[a]], 1)
            v2 = np.stack([x[b] - x[p], y[b] - y[p]], 1)
            l1, l2 = np.linalg.norm(v1, axis=1), np.linalg.norm(v2, axis=1)
            th = np.abs(np.arctan2(v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0], (v1 * v2).sum(1)))
            off = np.minimum(l1, l2) * np.tan(th / 4) / 2
            off[(th < math.radians(1.0)) | (th > math.radians(34))] = 0
            order = np.argsort(-off)[:12]
            for h in order:
                if off[h] < LEAST or off[h] <= worst.get(key[:2], (0,))[0]:
                    break
                to = P[p[h]]
                dist = float(np.linalg.norm(to))
                hit, at, *_ = bpy.context.scene.ray_cast(dg, Vector(e), Vector(to / dist), distance=dist * 1.2)
                if hit and np.linalg.norm(np.array(at) - e) < dist - 0.012 * max(1, dist / 3):
                    continue
                worst[key[:2]] = (off[h], min(l1[h], l2[h]), math.degrees(th[h]), t, x[p[h]] / W + 0.5, 0.5 - y[p[h]] / H, dist)
                break
OUT = A.get("out", "facets")
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, f"facets-{T[0]:07.2f}.txt"), "w", encoding="utf8") as g:
    for q in [f"FACETS {len(T)} moments in {time.time() - t0:.0f}s"] + [
            f"FACET {q[0]:5.2f} off, pieces of {q[1]:5.1f} turning {q[2]:4.1f} deg   {nm} / {dn}   at {q[3]:.2f} s, {q[4]:.2f} {q[5]:.2f}, {q[6]:.1f} m away"
            for (nm, dn), q in sorted(worst.items(), key=lambda v: -v[1][0])]:
        print(q)
        g.write(q + "\n")
