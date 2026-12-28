"""Look-dev: the hall at night. blender -b -P film/test_hall.py -- <out.png> <shot> <width> <spp>"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import comp as C
import hall as H
import lib as L
import look
import lost
import mats as M

a = L.argv()
out, shot, W, SPP = a[0], a[1], int(a[2]), int(a[3])
t0 = time.time()
L.reset()
h = H.Hall()
b = H.Board()
sea = lost.Lost()
b.script([(-5, "THE QUIET LEAK", 0.0)])
b.pose(20.0)
look.night(h, b)
CAMS = {
    "master": ((0, -25, 4.2), (0, 6, 6.6), 52),
    "board": ((0, 0.5, 12.6), (0, 12.7, 12.7), 62),
    "low": ((-13, -14.5, 2.4), (6, 8, 5.4), 50),
    "tiles": ((3.0, -11.5, 2.2), (1.2, -6.5, 0.35), 42),
}
e, at, fov = CAMS[shot]
cam = L.camera(e, at, fov)
print(f"built {time.time() - t0:.1f}s")
look.render(out, W, SPP, cam, h, grade="night")
print(f"done {time.time() - t0:.1f}s")
