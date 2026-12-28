"""
Look-dev for the three presses, in the hall, on the line, at night.

    python tools/bl.py film/test_presses.py -- <out folder> <width> <samples> <shot>[@t][,<shot>[@t]...]

Shots: head1 head2 head3 (the framing that comes three times), wide, close,
far, side, and any of them at any film time: close@46.71. "check" measures
every joint through every stroke; "strike" renders one blow in 16 steps.
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import hall as H
import lib as L
import look
import mats as M
import oldline as OL
import presses as P
import sam as SM
import tile as TL
import timeline as TM

HEAD = lambda x: ((x, -7.25, 3.02), (x, 0.4, 3.13), 40)
CAMS = {
    "head1": (HEAD(7.5), 46.20), "head2": (HEAD(13.0), 49.70), "head3": (HEAD(18.5), 53.20),
    "wide": (((13.0, -15.0, 4.0), (13.0, 0.75, 4.15), 58), 46.60),
    "close": (((7.5 - 1.05, -2.05, 3.02), (7.5 + 0.02, 0.45, 2.78), 44), 46.66),
    "far": (((0.0, -24.0, 4.0), (6.0, 6.0, 6.2), 54), 46.60),
    "side": (((3.6, -5.2, 3.6), (7.9, 0.7, 3.9), 52), 46.62),
    "top": (((5.6, -3.4, 6.0), (7.6, 0.6, 5.0), 56), 46.64),
}
UNDER = 39  # Sam's number on the second belt


def main():
    a = L.argv()
    out, W, SPP, shots = a[0], int(a[1]), int(a[2]), a[3].split(",")
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    L.reset()
    p = P.Presses()
    t1 = time.time()
    once, drawn = p.tris()
    print(f"presses built in {t1 - t0:.1f}s, {once} triangles in memory, {drawn} drawn", flush=True)
    t2 = time.time()
    for i in range(60):
        p.pose(44 + i * 0.21)
    print(f"pose {(time.time() - t2) / 60 * 1000:.2f} ms", flush=True)
    if shots == ["check"]:
        ts = np.concatenate([np.arange(s[2] - 0.05, s[2] + P.TURN + 0.05, 1 / 240) for s in P.STROKES] + [np.arange(0, 84, 0.73)])
        w = P.assert_joints(p, ts)
        print(f"every joint closed at {len(ts)} moments; the worst is {w[0]}: {w[1]:.4f} mm at t = {w[2]:.3f}")
        return
    h, b = H.Hall(), H.Board()
    b.script([(-5, "11:47 PM", 0.0)])
    b.pose(20.0)
    line = OL.OldLine()
    face = P.sam_face_material()
    sam = L.obj("sam", TL.sam_mesh(face))
    sam.rotation_mode = "QUATERNION"
    if any(s.split("@")[0] in ("far", "wide") for s in shots):
        import drive

        d = drive.Drive()
        d.pose(46.0)
    print(f"scene {time.time() - t1:.1f}s", flush=True)

    def pose(t):
        p.pose(t)
        line.pose(t, hide=(UNDER,))
        # The blow goes through everything on the belt.
        A, B, I = line.at
        dz, rock = P.hop(t, A[:, 0])
        A, B = A.copy(), B.copy()
        A[:, 2] += dz
        A[:, 1] += -0.27 * np.sin(rock)
        B = L.quat_mul(L.quat_axis(np.tile([1.0, 0, 0], (len(A), 1)), rock), B)
        m = line.riders.tiles.me
        co = np.zeros(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        co[:len(A)] = A
        line.riders.tiles.set(pos=co)
        q, r = SM.at(t)
        dz, rock = P.hop(t, q[0])
        sam.location = (q[0], q[1], q[2] + float(dz))
        sam.rotation_quaternion = L.quat_mul(L.quat_axis([1.0, 0, 0], float(rock)), r)
        P.set_sam_print(face, *P.sam_print(t))

    if shots[0].startswith("strike"):
        shots = [f"{shots[0].split(':')[1] if ':' in shots[0] else 'close'}@{46.75 + u:.4f}" for u in (-0.42, -0.30, -0.22, -0.16, -0.11, -0.07, -0.035, 0.0, 0.033, 0.10, 0.16, 0.21, 0.27, 0.34, 0.44, 0.60)]
    for s in shots:
        nme, _, at = s.partition("@")
        cam, t = CAMS[nme]
        t = float(at) if at else t
        pose(t)
        look.night(h, b)
        c = L.camera(*cam)
        look.render(os.path.join(out, f"{s.replace('@', '-')}.jpg"), W, SPP, c, h, grade="night")


main()
