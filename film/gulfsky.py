"""
THE EVENING OUTSIDE THE GREAT DOOR, its raw parts: a photographed evening sky (Poly Haven, CC0), seen through the door's own
window, and the land under it (matte.py's), each a layer of its own. Made once, on a free machine; put together by gulf.py.

    shot.py -- run=film/gulfsky.py out=out sky=flamingo_pan w=3328
"""
import json
import math
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import OpenImageIO as oiio

import lib as L
import matte as MT

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
OUT, W = os.path.abspath(A.get("out", "out")), int(A.get("w", 3328))
SKIES = A.get("sky", "flamingo_pan").split(",")
TOP = float(A.get("top", 24.0))                    # degrees over the horizon
i, n = map(int, A.get("deal", "0/1").split("/"))
UA = {"User-Agent": "Mozilla/5.0"}
os.makedirs(OUT, exist_ok=True)
f = W / 2 / math.tan(math.radians(MT.HFOV / 2))
UP = int(round(f * math.tan(math.radians(TOP))))   # rows over the horizon


def save(name, a, comp="dwaa:20"):
    o = oiio.ImageOutput.create(name)
    sp = oiio.ImageSpec(a.shape[1], a.shape[0], a.shape[2], oiio.HALF)
    sp.attribute("compression", comp)
    o.open(name, sp)
    o.write_image(np.ascontiguousarray(a.astype(np.float32)))
    o.close()


def cubic(u):
    return np.stack([((-0.5 * u + 1) * u - 0.5) * u, (1.5 * u - 2.5) * u * u + 1, ((-1.5 * u + 2) * u + 0.5) * u, (0.5 * u - 0.5) * u * u], -1)


def sky(k):
    t0 = time.time()
    g = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=600)
    fs = json.loads(g(f"https://api.polyhaven.com/files/{k}").read())["hdri"]
    big = max(fs, key=lambda r: int(r[:-1]))
    p = f"{k}.hdr"
    with open(p, "wb") as o, g(fs[big]["hdr"]["url"]) as r:
        while b := r.read(1 << 22):
            o.write(b)
    print(f"{k} {big} {os.path.getsize(p) / 1e6:.0f} MB in {time.time() - t0:.0f} s", flush=True)
    im = oiio.ImageInput.open(p)
    sp = im.spec()
    H, WW = sp.height, sp.width
    d = WW / 360
    row = lambda el: int(round((90 - el) / 180 * H))
    # The sun: the brightest place near the horizon.
    y0, y1 = row(34), row(-3)
    a = np.empty((y1 - y0, WW, 3), np.float32)
    for y in range(y0, y1, 64):
        e = min(y1, y + 64)
        a[y - y0:e - y0] = np.asarray(im.read_scanlines(y, e, 0, 0, 3, oiio.FLOAT)).reshape(e - y, WW, 3)
    im.close()
    small = a[: len(a) // 16 * 16, : WW // 16 * 16].mean(2).reshape(len(a) // 16, 16, WW // 16, 16).mean((1, 3))
    lo = int((34 - 12) * d / 16)
    q = np.unravel_index(small[lo:].argmax(), small[lo:].shape)
    xs, ys = (q[1] + 0.5) * 16, y0 + (lo + q[0] + 0.5) * 16
    print(f"  sun at column {xs:.0f} of {WW}, {90 - ys / H * 180:.2f} degrees up; brightest {a.max():.0f}, usual {np.median(small[lo:]):.3f}", flush=True)
    # Through the door's window: columns are true directions, rows too.
    X = (np.arange(W) + 0.5 - W / 2) / f
    az = np.degrees(np.arctan(X))
    cx = (xs + (az - MT.SUN_AZ) * d - 0.5) % WW
    out = np.empty((UP, W, 3), np.float32)
    ix = np.floor(cx).astype(int)
    wx = cubic(cx - ix)
    for j in range(UP):
        el = np.degrees(np.arctan((UP - j - 0.5) / f / np.sqrt(1 + X * X)))
        cy = (90 - el) / 180 * H - 0.5 - y0
        iy = np.floor(cy).astype(int)
        wy = cubic(cy - iy)
        v = np.zeros((W, 3), np.float32)
        for b in range(4):
            r = np.zeros((W, 3), np.float32)
            for c in range(4):
                r += a[np.clip(iy + b - 1, 0, len(a) - 1), (ix + c - 1) % WW] * wx[:, c, None]
            v += r * wy[:, b, None]
        out[j] = np.maximum(v, 0)
    save(os.path.join(OUT, f"sky_{k}.exr"), out)
    # And all round it, small: what the water sees. 120 degrees wide, from -2 to 34.
    x = int(xs) + np.arange(int(-60 * d), int(60 * d))
    e = a[:, x % WW]
    s = max(1, int(d / 12))
    e = e[: len(e) // s * s, : e.shape[1] // s * s].reshape(len(e) // s, s, e.shape[1] // s, s, 3).mean((1, 3))
    save(os.path.join(OUT, f"round_{k}.exr"), e)
    print(f"  {out.shape} and {e.shape}, {time.time() - t0:.0f} s", flush=True)
    os.remove(p)


def land():
    t0 = time.time()
    L.reset()
    c = L.collection("matte")
    s = MT.sky()
    MT.land(c)
    from mathutils import Vector

    sun = L.light("sun", "SUN", (0, 0, 100), 5.2, (1.0, 0.70, 0.42), 0.53, coll=c)
    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = Vector(s).to_track_quat("Z", "Y")
    dn = int(round(f * math.tan(math.radians(1.5))))
    top = int(round(f * math.tan(math.radians(6.0))))
    h = (top + dn) // 2 * 2
    sc = L.cycles((W, h), int(A.get("spp", 48)), threshold=0.02)
    sc.render.film_transparent = True
    cam = L.camera((0, 0, MT.EYE), (0, 100, MT.EYE), MT.HFOV)
    cam.data.shift_y = float((top - h / 2) / W)
    cam.data.clip_end = 60000
    bpy.context.view_layer.use_pass_z = True
    st = sc.render.image_settings
    st.media_type = "MULTI_LAYER_IMAGE"
    st.file_format = "OPEN_EXR_MULTILAYER"
    st.color_depth = "32"
    st.exr_codec = "ZIP"
    tmp = os.path.join(OUT, "land.tmp.exr")
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    import comp as C

    img = C.read(tmp)
    rgba = img[next(k for k in img if k.lower() == "combined")][..., :4].astype(np.float32)
    z = img[next(k for k in img if k.lower() in ("depth", "z"))][..., 0]
    os.remove(tmp)
    save(os.path.join(OUT, "land.exr"), rgba)
    q = np.pad(z, 1, mode="edge")
    z = np.min([q[1 + a:h + 1 + a, 1 + b:W + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
    save(os.path.join(OUT, "land_z.exr"), np.minimum(z, 60000)[..., None] / 1000, "zip")
    print(f"land {W}x{h}, horizon at row {top}, {time.time() - t0:.0f} s", flush=True)


jobs = [lambda k=k: sky(k) for k in SKIES] + [land]
for q, j in enumerate(jobs):
    if q % n == i:
        j()
