"""THE LIGHT: night, the turn, the evening. And the one way a frame is rendered."""
import math
import os
import time

import bpy
import numpy as np

import comp as C
import lib as L


MOON = (-0.52, -0.40, 0.75)  # towards the moon


def night(hall, board, lamps=1.0, moon=1.0):
    hall.light_lamps(lamps)
    board.lit(1.0)
    L.sky_color((0.035, 0.05, 0.085), 0.10 * moon)
    # The louvres never close quite true: the moon comes through in blades.
    hall.open_roof(24)
    c = bpy.data.collections.get("night")
    if c is None:
        c = L.collection("night")
        L.light("moon", "SUN", (0, 0, 40), 2.6, L.kelvin(7800), 0.55, look=tuple(-40 * v + (40 if i == 2 else 0) for i, v in enumerate(MOON)), coll=c)
        L.light("moon.wall", "AREA", (0, 8.5, 17.6), 700, L.kelvin(8600), 60, 4, look=(0, 15, 5), coll=c, spread=140)
        L.light("moon.back", "AREA", (6, 10.5, 17.8), 900, L.kelvin(8200), 60, 3, look=(0, -8, 0), coll=c, spread=110)
    bpy.data.lights["moon"].energy = 2.6 * moon


GRADES = {
    "night": dict(ev=0.95, contrast=1.42, sat=1.04, tint=(0.95, 1.0, 1.08)),
    "day": dict(ev=0.0, contrast=1.16, sat=1.08),
}


def at(t, w):
    """The light at t: (grade, sun, air). The old world's is here; the turn and the evening follow."""
    h = w.hall
    lamps = 1.0
    # Through the one long night the moon goes over, and a grey morning comes in.
    import timeline as TM

    k = float(TM._night(t)) if t < 44 else (1.0 - min(1.0, max(0.0, (t - 58) / 8.0)))
    a = math.radians(-34 * math.sin(math.pi * k) * (1 if t < 44 else 0))
    d = MOON
    m = (d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2])
    night(h, w.board, lamps, 1.0)
    sun = bpy.data.objects["moon"]
    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = bpy_vec(m).to_track_quat("Z", "Y")
    return GRADES["night"], None, dict(sigma=0.010, ambient=(0.006, 0.009, 0.015))


def passes():
    vl = bpy.context.view_layer
    vl.use_pass_z = True
    vl.use_pass_combined = True


def lamps_of(hall):
    out = []
    for l in hall.lampo:
        p = l["pool"].energy
        if p > 1:
            m = l["e"].matrix_world @ bpy_vec((0, 0, -0.02))
            out.append(dict(pos=tuple(m), rgb=l["pool"].color[:], power=p / 1900 * 3.0, half=57, soft=3.2))
    return out


def bpy_vec(v):
    from mathutils import Vector

    return Vector(v)


def render(out, w, spp, cam, hall, grade="night", h=None, sun=None, sigma=0.010, ambient=(0.006, 0.009, 0.015), seed=0.0, keep=False, threshold=0.03, **kw):
    sc = L.cycles((w, h or w * 9 // 16), spp, threshold=threshold)
    passes()
    s = sc.render.image_settings
    s.media_type = "MULTI_LAYER_IMAGE"
    s.file_format = "OPEN_EXR_MULTILAYER"
    s.color_depth = "16"
    s.exr_codec = "DWAA"
    base = os.path.splitext(out)[0]
    sc.render.filepath = base + ".exr"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    t1 = time.time()
    img = C.read(base + ".exr")
    key = next(k for k in img if k.lower() == "combined")
    dk = next(k for k in img if k.lower() in ("depth", "z"))
    rgb, z = img[key][..., :3], img[dk][..., 0]
    bpy.context.view_layer.update()
    cm = C.Cam(cam, rgb.shape[1], rgb.shape[0])
    x = C.air(rgb, z, cm, lamps_of(hall), sun, sigma=sigma, ambient=ambient, seed=seed, low=max(2, rgb.shape[1] // 240))
    x = C.halation(x)
    C.write(out, C.film(x, **{**GRADES[grade], **kw}))
    if not keep:
        os.remove(base + ".exr")
    print(f"RENDER {t1 - t:.1f}s comp {time.time() - t1:.1f}s -> {out}", flush=True)
