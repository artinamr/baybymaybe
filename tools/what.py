"""
What stands at a place in the picture? Shoots a ray from the lens through each pixel (of 1920 x 1080), and follows
it once more off a shiny floor.

    python tools/bl.py tools/what.py -- 157.0@900,950/1003,968 [152.4@100,200/...]
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))
import bpy
from mathutils import Vector

import camera as CAM
import lib as L
import world as WD

L.reset()
W = WD.World()
for a in L.argv():
    if "@" not in a:
        continue
    t, ps = a.split("@")
    t = float(t)
    W.pose(t)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    e, l, f = CAM.at(t)
    e, l = Vector(e), Vector(l)
    d = (l - e).normalized()
    r = d.cross(Vector((0, 0, 1))).normalized()
    u = r.cross(d)
    k = math.tan(math.radians(f / 2))
    for p in ps.split("/"):
        x, y = (float(v) for v in p.split(","))
        q = (d + r * (x / 960 - 1) * k - u * (y / 540 - 1) * k * 9 / 16).normalized()
        o = e
        for i in range(3):
            ok, at, n, face, ob, mx = bpy.context.scene.ray_cast(dg, o, q)
            if not ok:
                print(f"WHAT {t} {p} {'off it ' * i}nothing")
                break
            me = ob.evaluated_get(dg).data
            mat = ""
            try:
                mat = me.materials[me.polygons[face].material_index].name
            except Exception:
                pass
            c = mx.translation
            print(f"WHAT {t} {p} {'off it ' * i}{ob.name} ({ob.data.name if ob.data else '-'}, {mat}) at {tuple(round(v, 3) for v in at)} facing {tuple(round(v, 2) for v in n)} middle {tuple(round(v, 3) for v in c)}")
            q = q - 2 * q.dot(n) * n
            o = at + q * 1e-3
