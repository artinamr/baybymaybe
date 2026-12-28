"""
WHAT THE GREAT DOOR OPENS ON: the gulf at six in the evening, a low volcanic
island under a clear sky, the sun over the water. Rendered once, in its own
scene, as a picture with its real brightness, and hung outside the door.

    matte.py -- out=film/tex/evening.exr w=3072 spp=96
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import lib as L

# The picture's own window: from the hall's threshold, looking out.
EYE = 13.5                     # metres over the water
HFOV = 50.0
UP, DOWN = 21.0, 13.0          # degrees over and under the horizon
SUN_AZ, SUN_EL = 5.8, 8.4      # where the hall's evening sun stands (evening.SUN)


def fbm(x, y, octaves=6, seed=0, gain=0.5, lac=2.03):
    """Value noise, summed: numpy only."""
    rng = np.random.default_rng(seed)
    out = np.zeros(np.broadcast(x, y).shape)
    a, s = 1.0, 0.0
    for o in range(octaves):
        P = rng.random((256, 256))
        u, v = x + 17.3 * o, y - 9.1 * o
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        fx, fy = u - i, v - j
        fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
        g = lambda di, dj: P[(i + di) & 255, (j + dj) & 255]
        n = (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy
        out += a * (n * 2 - 1)
        s += a
        a *= gain
        x, y = x * lac, y * lac
    return out / s


def ridged(x, y, octaves=7, seed=0):
    out, a, s, w = 0.0, 1.0, 0.0, 1.0
    for o in range(octaves):
        n = 1 - np.abs(fbm(x + 3.7 * o, y + 1.3 * o, 1, seed + o))
        n = n * n * w
        w = np.clip(n * 1.8, 0, 1)
        out = out + a * n
        s += a
        a *= 0.52
        x, y = x * 2.07, y * 2.07
    return out / s


def height(x, y):
    """The land, in metres over the water, x to the right and y out to sea."""
    r = np.hypot(x, y)
    az = np.degrees(np.arctan2(x, y))
    h = np.full(np.broadcast(x, y).shape, -30.0)
    # The island: a shield of lava, very even, with the small steep cone on its top.
    cx, cy = math.sin(math.radians(-3.6)) * 8600, math.cos(math.radians(-3.6)) * 8600
    d = np.hypot((x - cx) * 0.98, (y - cy))
    wob = 1 + 0.05 * fbm(x / 900, y / 900, 4, 3)
    q = np.clip(1 - d * wob / 2950, 0, 1)
    isl = 232 * q ** 1.18
    cone = 74 * np.clip(1 - d / 520, 0, 1) ** 0.9 - 26 * np.exp(-((d / 95) ** 2))
    knob = 22 * np.exp(-(((x - cx - 560) / 210) ** 2 + ((y - cy) / 260) ** 2)) + 15 * np.exp(-(((x - cx + 700) / 260) ** 2 + ((y - cy) / 300) ** 2))
    isl = isl + np.maximum(cone, 0) + knob * (q > 0)
    # (Scrub and forest over old lava: a rough skin.)
    isl = isl + (q > 0) * (7.0 * fbm(x / 75, y / 75, 5, 11) + 3.0 * fbm(x / 17, y / 17, 3, 12)) * np.clip(q * 14, 0, 1)
    isl = np.where(q > 0, isl - 2.0, -30)
    h = np.maximum(h, isl)
    # The ranges a long way behind it.
    far = np.clip((r - 21000) / 5000, 0, 1) * np.clip((39000 - r) / 6000, 0, 1)
    R = 640 * ridged(x / 9000 + 3.1, y / 9000 + 1.7, 7, 21) * (0.45 + 0.55 * np.clip((np.abs(az + 3) - 3) / 12, 0, 1)) - 190
    h = np.maximum(h, np.where(far > 0, R * far - 20 * (1 - far), -30))
    # A long low island, nearer, to the right.
    cx2, cy2 = math.sin(math.radians(15.5)) * 5200, math.cos(math.radians(15.5)) * 5200
    e = np.hypot((x - cx2) / 1500, (y - cy2) / 620)
    lo = 82 * np.clip(1 - e ** 1.6, 0, 1) ** 0.8 * (0.62 + 0.55 * fbm(x / 420, y / 420, 5, 31)) + 4 * fbm(x / 22, y / 22, 3, 32) - 5
    h = np.maximum(h, np.where(e < 1, lo, -30))
    # The headland the hall stands on, coming in from the left, with its trees.
    ed = np.clip((-13.0 - az + 1.6 * fbm(r / 90, r * 0, 4, 41)) / 9.0, 0, 1)
    nr = np.clip((r - 230) / 90, 0, 1) * np.clip((760 - r) / 260, 0, 1)
    tr = fbm(x / 13, y / 13, 4, 43)
    hd = 46 * (ed ** 0.75) * nr * (0.8 + 0.3 * fbm(x / 120, y / 120, 4, 42)) + (ed > 0) * nr * np.clip(ed * 8, 0, 1) * (5.5 * np.clip(tr + 0.35, 0, 2) + 1.2 * fbm(x / 2.6, y / 2.6, 3, 44)) - 4
    h = np.maximum(h, np.where((ed > 0) & (nr > 0), hd, -30))
    return h


def land(c):
    A = np.radians(np.linspace(-HFOV / 2 - 3, HFOV / 2 + 3, 1500))
    parts = []
    for r0, r1, n in ((225, 800, 420), (4300, 6100, 330), (5600, 11800, 640), (20500, 39000, 420)):
        R = np.geomspace(r0, r1, n)
        a, r = np.meshgrid(A, R)
        x, y = r * np.sin(a), r * np.cos(a)
        z = height(x, y)
        near = r0 < 1000
        if near:
            keep = z > -20
        # (The earth falls away.)
        z = z - (r ** 2) / (2 * 6.371e6 * 7 / 6)
        V = np.stack([x, y, z], -1).reshape(-1, 3)
        k = len(A)
        i, j = np.meshgrid(np.arange(k - 1), np.arange(n - 1))
        f = np.stack([j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i], -1).reshape(-1, 4)
        up = z.reshape(-1)[f].max(1) > -3 - (r1 ** 2) / (2 * 7.43e6)
        parts.append((V, f[up]))
    m = L.Mat("land")
    P = m.coord("Position")
    n1 = m.noise(1 / 60, 8, 0.65, vec=P)
    n2 = m.noise(1 / 7, 4, 0.6, vec=P)
    col = m.mix(n1, (0.018, 0.022, 0.012), (0.060, 0.058, 0.028))
    col = m.mix(m.ramp(n2, 0.35, 0.8), col, (0.032, 0.036, 0.016))
    m.bsdf(col, 0.85, spec=0.1, normal=m.bump(m.add(m.mul(n2, 3.0), m.mul(m.noise(1 / 2.2, 3, 0.6, vec=P), 0.8)), 0.8, 1.0))
    mat = m.done()
    for q, (V, f) in enumerate(parts):
        L.obj(f"land{q}", L.mesh_from(f"land{q}", V, f, smooth=True, mats=[mat]), c)


def sea(c):
    A = np.radians(np.linspace(-HFOV / 2 - 4, HFOV / 2 + 4, 200))
    R = np.geomspace(25, 13900, 420)
    a, r = np.meshgrid(A, R)
    z = -(r ** 2) / (2 * 6.371e6 * 7 / 6)
    V = np.stack([r * np.sin(a), r * np.cos(a), z], -1).reshape(-1, 3)
    k, n = len(A), len(R)
    i, j = np.meshgrid(np.arange(k - 1), np.arange(n - 1))
    f = np.stack([j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i], -1).reshape(-1, 4)
    m = L.Mat("sea")
    P = m.coord("Position")
    # Wind from the left: crests run across; long lanes of smoother water lie between.
    w = lambda s, d, st: m.noise(1.0, d, 0.55, vec=m.scaled(P, (s * st, s, s)))
    lanes = m.ramp(m.noise(1.0, 4, 0.5, vec=m.scaled(P, (1 / 900, 1 / 160, 1 / 160))), 0.38, 0.62)
    amp = m.add(0.45, m.mul(lanes, 0.75))
    h = m.add(m.add(m.mul(w(1 / 26, 2, 0.45), 1.15), m.mul(w(1 / 6.5, 3, 0.5), 0.34)), m.add(m.mul(w(1 / 1.7, 3, 0.6), 0.105), m.mul(w(1 / 0.45, 2, 0.8), 0.022)))
    m.bsdf((0.006, 0.016, 0.020), 0.055, spec=0.5, normal=m.bump(m.mul(h, amp), 1.0, 1.0), ior=1.333)
    L.obj("sea", L.mesh_from("sea", V, f, smooth=True, mats=[m.done()]), c)


def sky():
    """A clear evening: warm at the horizon, thin high cloud catching the light."""
    w = bpy.data.worlds.new("evening")
    bpy.context.scene.world = w
    nt = w.node_tree
    N = nt.nodes
    bg = next(n for n in N if n.type == "BACKGROUND")
    new, link = N.new, nt.links.new

    def math_(op, a, b=None):
        n = new("ShaderNodeMath")
        n.operation = op
        for s, v in ((0, a), (1, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[s].default_value = v
            else:
                link(v, n.inputs[s])
        return n.outputs[0]

    tc, sx = new("ShaderNodeTexCoord"), new("ShaderNodeSeparateXYZ")
    link(tc.outputs["Generated"], sx.inputs[0])
    x, y, z = sx.outputs
    up = math_("MAXIMUM", z, 0.0)
    ramp = new("ShaderNodeValToRGB")
    link(math_("POWER", up, 0.62), ramp.inputs[0])
    E = ramp.color_ramp.elements
    stops = [(0.0, (1.00, 0.56, 0.27)), (0.10, (1.00, 0.635, 0.36)), (0.20, (0.96, 0.70, 0.48)), (0.32, (0.80, 0.70, 0.60)), (0.48, (0.50, 0.60, 0.72)), (0.72, (0.27, 0.42, 0.68)), (1.0, (0.14, 0.27, 0.54))]
    while len(E) < len(stops):
        E.new(0.5)
    for e, (p, c) in zip(E, stops):
        e.position, e.color = p, (*c, 1)
    # Towards the sun it is brighter and more golden.
    s = np.array([math.sin(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_EL)), math.cos(math.radians(SUN_AZ)) * math.cos(math.radians(SUN_EL)), math.sin(math.radians(SUN_EL))])
    dot = math_("ADD", math_("ADD", math_("MULTIPLY", x, float(s[0])), math_("MULTIPLY", y, float(s[1]))), math_("MULTIPLY", z, float(s[2])))
    ang = math_("ARCCOSINE", math_("MINIMUM", dot, 1.0))
    g1 = math_("EXPONENT", math_("MULTIPLY", ang, -1 / math.radians(16)))
    g2 = math_("EXPONENT", math_("MULTIPLY", ang, -1 / math.radians(3.4)))
    # High cloud: long, thin, combed by the wind.
    den = math_("ADD", up, 0.09)
    cx, cy = math_("DIVIDE", x, den), math_("DIVIDE", y, den)
    cv = new("ShaderNodeCombineXYZ")
    link(math_("ADD", math_("MULTIPLY", cx, 0.42), math_("MULTIPLY", cy, 0.10)), cv.inputs[0])
    link(math_("MULTIPLY", cy, 1.35), cv.inputs[1])
    nz = new("ShaderNodeTexNoise")
    link(cv.outputs[0], nz.inputs["Vector"])
    nz.inputs["Scale"].default_value = 1.35
    nz.inputs["Detail"].default_value = 9
    nz.inputs["Roughness"].default_value = 0.62
    nz.inputs["Distortion"].default_value = 0.55
    mr = new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHERSTEP"
    link(nz.outputs[0], mr.inputs[0])
    mr.inputs[1].default_value, mr.inputs[2].default_value = 0.50, 0.80
    fade = math_("MULTIPLY", math_("MINIMUM", math_("MULTIPLY", up, 12.0), 1.0), 0.72)
    cl = math_("MULTIPLY", mr.outputs[0], fade)

    def mix(f, a, b, how="MIX"):
        n = new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = how
        n.clamp_result = False
        for s_, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)):
                n.inputs[s_].default_value = v
            elif isinstance(v, tuple):
                n.inputs[s_].default_value = (*v, 1)
            else:
                link(v, n.inputs[s_])
        return n.outputs[2]

    base = mix(math_("MULTIPLY", g1, 0.75), ramp.outputs[0], (1.0, 0.66, 0.33))
    lit = mix(g1, (0.86, 0.60, 0.52), (1.0, 0.76, 0.48))
    col = mix(cl, base, lit)
    link(col, bg.inputs[0])
    k = math_("ADD", math_("ADD", 0.95, math_("MULTIPLY", g1, 1.35)), math_("MULTIPLY", g2, 4.2))
    k = math_("ADD", k, math_("MULTIPLY", cl, math_("ADD", 0.12, math_("MULTIPLY", g1, 1.1))))
    link(k, bg.inputs[1])
    return s


def main():
    A = dict(a.split("=", 1) for a in L.argv())
    out, w, spp = os.path.abspath(A["out"]), int(A.get("w", 768)), int(A.get("spp", 24))
    t0 = time.time()
    L.reset()
    c = L.collection("matte")
    s = sky()
    land(c)
    sea(c)
    sun = L.light("sun", "SUN", (0, 0, 100), 5.2, (1.0, 0.70, 0.42), 0.53, coll=c)
    from mathutils import Vector

    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = Vector(s).to_track_quat("Z", "Y")
    f = w / 2 / math.tan(math.radians(HFOV / 2))
    up, dn = f * math.tan(math.radians(UP)), f * math.tan(math.radians(DOWN))
    h = int(round((up + dn) / 2) * 2)
    sc = L.cycles((w, h), spp, threshold=0.02)
    cam = L.camera((0, 0, EYE), (0, 100, EYE), HFOV)
    cam.data.shift_y = float(((up - dn) / 2) / w)
    cam.data.clip_end = 60000
    vl = bpy.context.view_layer
    vl.use_pass_z = True
    st = sc.render.image_settings
    st.media_type = "MULTI_LAYER_IMAGE"
    st.file_format = "OPEN_EXR_MULTILAYER"
    st.color_depth = "32"
    st.exr_codec = "ZIP"
    tmp = os.path.splitext(out)[0] + ".tmp.exr"
    sc.render.filepath = tmp
    print(f"built {time.time() - t0:.1f}s", flush=True)
    bpy.ops.render.render(write_still=True)
    import comp as C

    img = C.read(tmp)
    rgb = img[next(k for k in img if k.lower() == "combined")][..., :3].astype(np.float32)
    z = img[next(k for k in img if k.lower() in ("depth", "z"))][..., 0]
    os.remove(tmp)
    # The air between: thicker low down and towards the sun, the colour of the sky behind.
    H, W = z.shape
    X = (np.arange(W) + 0.5 - W / 2) / f
    Y = (up - (np.arange(H) + 0.5)) / f
    X, Y = np.meshgrid(X, Y)
    n = np.sqrt(1 + X * X + Y * Y)
    d = np.minimum(z, 60000) * n
    dirs = np.stack([X / n, 1 / n, Y / n], -1)
    ang = np.degrees(np.arccos(np.clip(dirs @ s, -1, 1)))
    solid = z < 5e4
    hz = int(round(up))
    band = rgb[max(0, hz - int(0.030 * f)):max(1, hz - int(0.018 * f))].mean(0)[None]     # the sky just over the horizon
    k = np.ones(max(3, W // 24)) / max(3, W // 24)
    band = np.stack([np.convolve(np.pad(band[0, :, i], len(k), "edge"), k, "same")[len(k):-len(k)] for i in range(3)], -1)[None]
    a = 1 - np.exp(-np.maximum(d - 60, 0) / (15500 - 6500 * np.exp(-ang / 14)))[..., None]
    fogc = band * np.array([0.90, 0.90, 0.97])
    rgb = np.where(solid[..., None], rgb * (1 - a) + fogc * a, rgb)
    # The sun itself.
    disc = np.clip((0.36 - ang) / 0.05 + 0.5, 0, 1)[..., None]
    rgb = rgb + disc * np.array([1.0, 0.82, 0.55]) * 90 * (~solid)[..., None]
    np.save(os.path.splitext(out)[0] + ".npy", rgb.astype(np.float16)) if A.get("npy") else None
    C.write(os.path.splitext(out)[0] + ".jpg", C.film(rgb, ev=0.4, contrast=1.6, sat=1.14, clean=1.0, cev=-0.36, ccontrast=1.28, csat=1.13), quality=92)
    save(out, rgb)
    print(f"DONE {time.time() - t0:.0f}s {W}x{H}", flush=True)


def save(out, rgb):
    import OpenImageIO as oiio

    o = oiio.ImageOutput.create(out)
    sp = oiio.ImageSpec(rgb.shape[1], rgb.shape[0], 3, oiio.HALF)
    sp.attribute("compression", "dwaa:30")
    o.open(out, sp)
    o.write_image(np.ascontiguousarray(rgb.astype(np.float32)))
    o.close()


if __name__ == "__main__":
    main()
