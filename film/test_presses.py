"""
Look-dev for the three presses, in the film's own hall and light.

    python tools/bl.py film/test_presses.py -- <out folder> <width> <samples> <shot>[@t][,<shot>[@t]...]

Shots: head1 head2 head3 (one press filling the frame), wide, close, under,
far, side, top, back, film (the film's own camera), each at any film time:
close@46.61. "check" measures every joint through every stroke;
"strike:<shot>" renders one blow in 16 steps, "paid:<shot>" the last one.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import comp as C
import lib as L
import presses as P

HEAD = lambda x: ((x, -7.25, 3.02), (x, 0.4, 3.13), 40)
CAMS = {
    "head1": (HEAD(7.5), 46.20), "head2": (HEAD(13.0), 49.70), "head3": (HEAD(18.5), 53.20),
    "wide": (((13.0, -15.0, 4.0), (13.0, 0.75, 4.15), 58), 46.60),
    "close": (((7.5 - 1.05, -2.05, 3.02), (7.5 + 0.02, 0.45, 2.78), 44), 46.52),
    "under": (((7.5 - 0.95, -1.75, 2.36), (7.5 + 0.02, 0.45, 2.74), 46), 46.60),
    "far": (((0.0, -24.0, 4.0), (6.0, 6.0, 6.2), 54), 46.60),
    "side": (((3.6, -5.2, 3.6), (7.9, 0.7, 3.9), 52), 46.62),
    "top": (((5.6, -3.4, 6.0), (7.6, 0.6, 5.0), 56), 46.64),
    "back": (((3.4, 6.6, 5.2), (7.4, 1.4, 4.4), 52), 46.60),
}
STEPS = (-0.42, -0.30, -0.22, -0.17, -0.13, -0.095, -0.06, -0.03, 0.0, 0.05, 0.12, 0.17, 0.22, 0.28, 0.38, 0.58)


def check():
    t0 = time.time()
    p = P.Presses()
    once, drawn = p.tris()
    print(f"built in {time.time() - t0:.1f}s, {once} triangles in memory, {drawn} drawn", flush=True)
    t0 = time.time()
    for i in range(200):
        p.pose(44 + i * 0.063)
    print(f"pose {(time.time() - t0) / 200 * 1000:.2f} ms", flush=True)
    ts = np.concatenate([np.arange(s[2] - 0.05, s[0] + P.CATCH + P.RISE[s[4]] + 0.05, 1 / 240) for s in P.STROKES] + [np.arange(0, 84, 0.73)])
    w = P.assert_joints(p, ts)
    print(f"every joint closed at {len(ts)} moments; the worst is {w[0]}: {w[1]:.4f} mm at t = {w[2]:.3f}")


def main():
    a = L.argv()
    out, W, SPP, shots = a[0], int(a[1]), int(a[2]), a[3].split(",")
    os.makedirs(out, exist_ok=True)
    L.reset()
    if shots[0] == "check":
        return check()

    import camera as CAM
    import look
    import world as WD

    t0 = time.time()
    w = WD.World(("hall", "board", "lost", "drive", "old", "presses"))
    print(f"world {time.time() - t0:.1f}s", flush=True)
    sc = L.cycles((W, W * 9 // 16), SPP, threshold=0.03)
    look.passes()
    s = sc.render.image_settings
    s.media_type = "MULTI_LAYER_IMAGE"
    s.file_format, s.color_depth, s.exr_codec = "OPEN_EXR_MULTILAYER", "16", "DWAA"
    for k, ts in (("strike", 46.75), ("paid", 55.25)):
        if shots[0].startswith(k):
            shots = [f"{shots[0].split(':')[1] if ':' in shots[0] else 'close'}@{ts + u:.4f}" for u in STEPS]
    for q in shots:
        nme, _, at = q.partition("@")
        t = float(at) if at else (CAMS[nme][1] if nme in CAMS else 46.25)
        t0 = time.time()
        w.pose(t)
        P.rattle(w.old, t)
        if nme == "film":
            e, l, f = CAM.at(t)
        else:
            e, l, f = CAMS[nme][0]
            if t > 48.5 and nme in ("close", "under", "side", "top", "back"):  # the same view, of the press that is working
                d = 5.5 if t < 52 else 11.0
                e, l = (e[0] + d, *e[1:]), (l[0] + d, *l[1:])
        cam = L.camera(tuple(e), tuple(l), f)
        base = os.path.join(out, q.replace("@", "-"))
        sc.render.filepath = base + ".exr"
        bpy.ops.render.render(write_still=True)
        img = C.read(base + ".exr")
        rgb = img[next(k for k in img if k.lower() == "combined")][..., :3]
        z = img[next(k for k in img if k.lower() in ("depth", "z"))][..., 0]
        os.remove(base + ".exr")
        bpy.context.view_layer.update()
        x = C.air(rgb, z, C.Cam(cam, rgb.shape[1], rgb.shape[0]), look.lamps_of(w.hall), w.sun, seed=t, low=max(2, W // 240), **w.air)
        C.write(base + ".jpg", C.film(C.halation(x), **w.grade), quality=93)
        print(f"{q} {time.time() - t0:.1f}s", flush=True)


main()
