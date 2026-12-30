"""
Look-dev for the new line, in the film's own hall, light and finish (world.py,
look.py), from views of its own or from the film's camera.

    python tools/bl.py film/test_newline.py -- <out dir> <width> <spp> <view[@t]> ...
                                            a view's name, view@t, or a time alone: the film's camera then
    STAND=1 ... the same, in a stand-in hall of its own
    python tools/bl.py film/test_newline.py -- deck <width> <spp>      the photo on the phone's page
    python tools/bl.py film/test_newline.py -- check                   builds, counts, times, compares
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector

import lib as L

# --------------------------------------------------------------------------
# the hall by day: a stand-in for the lead's
# --------------------------------------------------------------------------
# az: from straight behind the camera (0) round to the line's start (90); el: up.
RIG = dict(az=62.0, el=30.0, k=(1.0, 0.72, 0.45), e=22.0, soft=1.2, sky=4800.0, skyc=(0.42, 0.66, 1.0), world=0.32, air=0.07, sigma=0.002, amb=0.01, open=(1, 1, 1, 1, 1, 0, 0, 0, 0, 0))


DAY = dict(ev=0.45, contrast=1.6, sat=1.12, tint=(0.95, 1.0, 1.085))                          # what I would change in the day grade


def colour(k):
    return k if isinstance(k, tuple) else L.kelvin(k)


def towards(r):
    a, b = math.radians(r["az"]), math.radians(r["el"])
    return Vector((-math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))


def plaster(name, scale=0.16, color=(0.80, 0.785, 0.755), amount=0.80):
    import mats as M

    m = L.Mat(name)
    c, r, n = M.scan(m, "plastered_wall_04", scale, 0.55)
    big = m.noise(0.22, 6, 0.6)
    c = m.mix(amount, c, m.mix(big, tuple(v * 0.94 for v in color), color))
    m.bsdf(c, m.ramp(r, 0.6, 0.92), normal=n, spec=0.35)
    return m.done()


def paint(name, color=(0.70, 0.69, 0.665), rough=0.42):
    m = L.Mat(name)
    n = m.noise(1.3, 6, 0.6)
    m.bsdf(m.mix(n, tuple(v * 0.94 for v in color), color), m.ramp(n, rough - 0.05, rough + 0.1), normal=m.bump(m.noise(70, 3), 0.05, 0.001))
    return m.done()


class Day:
    def __init__(self):
        import hall as H
        import mats as M
        import tile as TL

        self.h = h = H.Hall()
        for c in (h.deck, h.lampc):
            c.hide_render = True
        wall, end, white = plaster("day.wall", color=(0.80, 0.795, 0.785), amount=0.86), plaster("day.end", color=(0.36, 0.36, 0.365), amount=0.9), paint("day.paint", (0.72, 0.715, 0.70))
        leaf = paint("day.leaf", (0.76, 0.75, 0.725), 0.5)
        dark = paint("day.dark", (0.20, 0.20, 0.205), 0.5)

        def dress(me, mat):
            for i in range(len(me.materials)):
                me.materials[i] = mat

        for o in h.c.all_objects:
            if o.type != "MESH":
                continue
            n = o.name.split(".")[0]
            if n == "wall":
                dress(o.data, end if o.name.startswith("wall.end") else wall)
            elif n in ("leaf", "jamb", "head", "runway", "rail"):
                dress(o.data, leaf)
        for me in bpy.data.meshes:
            if me.name.split(".")[0] in ("column", "truss", "blade"):
                dress(me, white)
            elif me.name.split(".")[0] in ("rivet",):
                dress(me, leaf)
        h.floor.hide_render = True
        base = L.obj("day.base", L.box("day.base", 116, 60, 0.1, mats=[dark]))
        base.location = (0, -12, 0.80)
        # The floor: every tile that was ever lost, laid down side by side.
        px, py = 0.728, 0.508
        nx, ny = int(112 / px), int(46 / py)
        rng = np.random.default_rng(3)
        X, Y = np.meshgrid((np.arange(nx) - nx / 2 + 0.5) * px, 14.9 - (np.arange(ny) + 0.5) * py)
        X, Y = X.ravel(), Y.ravel()
        n = len(X)
        clay = L.Mat("day.clay")
        c, r, gl = M._china(clay)
        clay.bsdf(c, r, spec=0.5, coat=0.5, coat_rough=0.10, coat_normal=gl)
        f = L.Copies("day.floor", TL.mesh("day.tile", [clay.done()]), n)
        tilt = L.quat_axis(np.concatenate([rng.normal(size=(n, 2)), np.zeros((n, 1))], 1), np.radians(np.abs(rng.normal(0, 0.45, n))))
        f.set(pos=np.stack([X, Y, 0.9 - TL.D / 2 + rng.normal(0, 0.0016, n)], 1), rot=L.quat_mul(tilt, np.tile(TL.FLAT_DOWN, (n, 1))), tone=0.35 + 0.65 * rng.random(n))
        self.sun = L.light("sun", "SUN", (0, 0, 40), 1.0, (1, 1, 1), 1.2)
        # The sky: through the roof, and a little from the open front of the room.
        self.top = L.light("sky.top", "AREA", (0, -4, 18.2), 1.0, (1, 1, 1), 104, 34, look=(0, -4, 0), spread=150)
        self.top.visible_camera = False
        self.world()
        self.rig()

    def rig(self, **kw):
        """Set the evening: where the sun stands, and which louvres are open."""
        import hall as H

        r = self.r = {**RIG, **kw}
        d = self.d = towards(r)
        k = len(self.h.blade_x)
        pat = np.array(r["open"], float)
        self.open = pat[np.arange(k) % len(pat)]
        # An open blade lies edge on to the sun, so it takes nothing from it but a line.
        edge = math.degrees(math.atan2(d.z, -d.x))
        self.h.open_roof(np.where(self.open > 0.5, edge, 2.0))
        self.sun.data.color = colour(r["k"])
        self.sun.data.angle = math.radians(r["soft"])
        L.aim(self.sun, self.sun.location - d * 40)
        self.level(1.0)

    def world(self):
        w = L.sky_color((1, 1, 1), 1.0)
        nt = w.node_tree
        bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
        tc, sx = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        cr = nt.nodes.new("ShaderNodeValToRGB")
        nt.links.new(tc.outputs["Generated"], sx.inputs[0])
        nt.links.new(sx.outputs[2], cr.inputs[0])
        nt.links.new(cr.outputs[0], bg.inputs[0])
        e = cr.color_ramp.elements
        e[0].position, e[0].color = 0.10, (0.16, 0.17, 0.19, 1)
        e[1].position, e[1].color = 0.55, (0.62, 0.78, 1.0, 1)
        self.bg = bg

    def level(self, day):
        """1 the evening, 0 three in the morning."""
        n, r = 1 - day, self.r
        self.day = day
        self.sun.data.energy = r["e"] * day
        self.sun.hide_render = day < 0.004
        self.top.data.energy = r["sky"] * day + 42 * n
        self.top.data.color = [a * day + b * n for a, b in zip(r["skyc"], (0.35, 0.62, 0.90))]
        self.bg.inputs[1].default_value = r["world"] * day + 0.004 * n

    def air(self):
        """The same light in the air, for the finishing."""
        import hall as H

        d = np.array(self.d)
        w = self.h.blade_w
        gap = self.open > 0.5
        x0 = self.h.blade_x[0] - w / 2

        def g(P):
            u = (H.ROOF - P[..., 2]) / d[2]
            x = P[..., 0] + d[0] * u
            y = P[..., 1] + d[1] * u
            i = np.floor((x - x0) / w).astype(int)
            ok = (i >= 0) & (i < len(gap)) & (y > -29) & (y < 15)
            return np.where(ok, gap[np.clip(i, 0, len(gap) - 1)], 0).astype(np.float32)

        r, k = self.r, self.day
        sun = dict(dir=tuple(d), rgb=colour(r["k"]), power=r["air"] * k, gate=g)
        return dict(sun=sun, sigma=r["sigma"], ambient=tuple(r["amb"] * k * c + q * (1 - k) for c, q in zip((0.80, 0.90, 1.0), (0.002, 0.003, 0.006))))


# --------------------------------------------------------------------------
# the views
# --------------------------------------------------------------------------
def views(N):
    sx = lambda t: float(N.sam_at(t)[0][0])
    return {
        # name: (t, eye, at, lens)
        "door": (100.7, lambda t: ((sx(t) - 3.0, 0.05, 3.98), (sx(t) + 4.5, 0.86, 3.86), 52)),
        "in": (102.6, lambda t: ((sx(t) - 2.6, 0.52, 3.80), (sx(t) + 4.5, 0.76, 3.66), 56)),
        "phone": (101.6, lambda t: ((-33.6, -6.4, 4.9), (-20.4, 0.15, 6.35), 62)),
        "back": (105.0, lambda t: ((-9.8, -6.6, 4.4), (-19.4, 0.8, 6.0), 58)),
        "say": (111.2, lambda t: ((-9, -8, 4.2), (-9, 2.4, 4.75), 40)),
        # From close on Booking, back slowly until all three stand in the right of the picture.
        "sheets": (129.9, lambda t: (lambda k: ((L.lerp(8.35, 8.7, k), L.lerp(-4.6, -11.4, k), L.lerp(4.75, 4.5, k)), (L.lerp(8.35, 8.7, k), 2.35, L.lerp(5.05, 4.95, k)), L.lerp(46, 62, k)))(float(L.smoothstep(t, 121.0, 129.9)))),
        "close": (123.4, lambda t: ((7.7, -0.75, 5.0), (8.45, 2.35, 5.15), 46)),
        "stars": (136.2, lambda t: ((22, -8, 4.5), (23.7, 3.3, 4.9), 40)),
        "wide": (124.0, lambda t: ((0, -24, 4), (0, 6, 5.4), 62)),
        "rise": (95.6, lambda t: ((-13, -15.5, 3.2), (-3, 4, 4.4), 62)),
        "near": (94.6, lambda t: ((-1.5, -5.2, 2.6), (1.8, 1.2, 1.9), 52)),
        "bend": (133.0, lambda t: ((19.5, -4.2, 5.2), (25.5, 3.6, 4.2), 52)),
        "thread": (107.0, lambda t: ((-14.6, -0.55, 3.95), (-9.0, 1.2, 3.75), 40)),
        "shelf": (115.9, lambda t: ((-7.6, -2.6, 3.9), (-6.95, 0.05, 3.5), 38)),
        "cam": (105.0, lambda t: ((-15.2, -2.2, 9.2), (-19.8, 0.1, 10.2), 40)),
    }


def shoot(out, W, SPP, names):
    """The film's own hall and light: what is judged here is what the film shows."""
    import camera as CAM
    import comp as C
    import look
    import newline as N
    import world as WD

    os.environ["FILM_STRICT"] = "1"
    t0 = time.time()
    L.reset()
    w = WD.World(tuple(os.environ.get("PARTS", "hall,board,lost,new").split(",")))
    print(f"world {time.time() - t0:.1f}s", flush=True)
    V = views(N)
    os.makedirs(out, exist_ok=True)
    sc = L.cycles((W, W * 9 // 16), SPP, threshold=0.03)
    look.passes()
    st = sc.render.image_settings
    st.media_type = "MULTI_LAYER_IMAGE"
    st.file_format = "OPEN_EXR_MULTILAYER"
    st.color_depth = "16"
    st.exr_codec = "DWAA"
    for nm in names:
        # "112.1[0.03,0.6,0.6,0.8]": only that part of the picture (left, top, right, bottom), at its full size.
        nm, _, part = nm.partition("[")
        part = [float(v) for v in part.rstrip("]").split(",")] if part else None
        r = sc.render
        r.use_border = part is not None
        if part:
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = part[0], part[2], 1 - part[3], 1 - part[1]
        key, _, tt = nm.partition("@")
        if key in V:
            t, f = V[key]
            t = float(tt or t)
            eye = f(t)
        else:
            t = float(key)
            eye = CAM.at(t)
        a = time.time()
        w.pose(t)
        cam = L.camera(*eye)
        exr = os.path.join(out, nm.replace("@", "-") + ".exr")
        sc.render.filepath = exr
        bpy.ops.render.render(write_still=True)
        b = time.time()
        img = C.read(exr)
        rgb = img[next(k for k in img if k.lower() == "combined")][..., :3]
        z = img[next(k for k in img if k.lower() in ("depth", "z"))][..., 0]
        if not os.environ.get("KEEP"):
            os.remove(exr)
        bpy.context.view_layer.update()
        x = C.air(rgb, z, C.Cam(cam, rgb.shape[1], rgb.shape[0]), look.lamps_of(w.hall), w.sun, seed=t, low=max(2, W // 240), **w.air)
        x = C.halation(x, at=1.2 + 3.8 * w.grade.get("clean", 0.0))
        x = C.film(x, **w.grade)
        if part:
            h, wd = x.shape[:2]
            x = x[int(part[1] * h) + 1:int(part[3] * h) - 1, int(part[0] * wd) + 1:int(part[2] * wd) - 1]
        C.write(exr[:-4] + ".png", x)
        print(f"RENDER {nm} {b - a:.1f}s finish {time.time() - b:.1f}s", flush=True)


def run(out, W, SPP, names):
    """names: view, view@t, or view@t+key=value+key=value (the light, tried another way)."""
    import comp as C
    import look
    import newline as N

    # By day a sunlit wall is brighter than the level where bulbs start to glow
    # on film: left there, it lays a brown veil over black type.
    glow = C.halation
    C.halation = lambda x: glow(x, 0.03, 5.0)
    t0 = time.time()
    L.reset()
    day = Day()
    t1 = time.time()
    line = N.NewLine()
    print(f"hall {t1 - t0:.1f}s line {time.time() - t1:.1f}s", flush=True)
    V = views(N)
    os.makedirs(out, exist_ok=True)
    for nm in names:
        base, *kw = nm.split("+")
        day.rig(**{k: eval(v) for k, v in (q.split("=") for q in kw)})
        key, _, tt = base.partition("@")
        t, f = V[key]
        t = float(tt or t)
        line.pose(t)
        day.level(1 - float(N.night_at(t)))
        cam = L.camera(*f(t))
        fn = "".join(c if c.isalnum() or c in ".=-" else "-" for c in nm.replace("@", "-"))
        look.render(os.path.join(out, fn[:60] + ".png"), W, SPP, cam, day.h, grade="day", keep=bool(os.environ.get("KEEP")), **{**DAY, "contrast": DAY["contrast"] - 0.28 * (1 - day.day), **day.air()})


# --------------------------------------------------------------------------
# the photograph on the phone's page: a new deck, about eight in the evening
# --------------------------------------------------------------------------
def deck(W, SPP, out=None):
    import comp as C

    L.reset()
    A = os.path.join(L.ASSETS, "models")

    def model(name):
        was = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(A, name, name + ".gltf"))
        got = [o for o in bpy.data.objects if o not in was]
        e = bpy.data.objects.new(name, None)
        L.link(e)
        for o in got:
            if o.parent is None:
                o.parent = e
        return e

    rng = np.random.default_rng(5)
    # The boards: a warm hardwood, oiled, running away from us.
    m = L.Mat("board")
    tone = m.attr("tone")
    P = m.coord()
    sh = m.node("ShaderNodeVectorMath", operation="ADD")
    m.put(sh.inputs[0], P)
    m.put(sh.inputs[1], m.vec(m.mul(tone, 31.0), m.mul(tone, 57.0), 0))
    g1 = m.noise(1.0, 6, 0.62, vec=m.scaled(sh.outputs[0], (26, 1.1, 26)))
    g2 = m.noise(1.0, 3, 0.5, vec=m.scaled(sh.outputs[0], (150, 4.0, 150)))
    c = m.mix(m.ramp(g1, 0, 1, 0.3, 0.72), (0.115, 0.044, 0.018), (0.40, 0.190, 0.080))
    c = m.mix(m.mul(m.ramp(g2, 0, 1, 0.45, 0.8), 0.35), c, (0.075, 0.028, 0.012))
    c = m.mix(0.42, c, m.mix(tone, (0.21, 0.085, 0.034), (0.43, 0.215, 0.098)))
    m.bsdf(c, m.ramp(g1, 0.32, 0.52), spec=0.5, normal=m.bump(m.add(g1, m.mul(g2, 0.35)), 0.22, 0.003))
    wood = m.done()
    n, ln, bw = 64, 9.6, 0.138
    b = L.Copies("boards", L.box("board", bw, ln, 0.024, 0.0035, 2, [wood]), n)
    b.set(pos=np.stack([(np.arange(n) - 20) * (bw + 0.006), np.full(n, ln / 2 - 1.2), np.full(n, -0.012)], 1), rot=np.tile([1.0, 0, 0, 0], (n, 1)), tone=rng.random(n))
    x1 = (n - 20 - 0.5) * (bw + 0.006)
    y1 = ln - 1.2
    trim = L.Copies("trim", L.box("trim", 0.026, ln + 0.05, 0.16, 0.003, 2, [wood]), 1)
    trim.set(pos=[[x1 + 0.014, ln / 2 - 1.2, -0.08]], tone=[0.3])
    trim2 = L.box("trim2", 9.4, 0.026, 0.16, 0.003, 2, [wood])
    L.obj("trim2", trim2).location = (x1 - 4.7, y1 + 0.014, -0.08)
    # Under the boards it is dark: nothing glints up through the gaps.
    L.obj("under", L.box("under", n * (bw + 0.006), ln - 0.02, 0.03, 0, 1, [L.flat("under", (0.010, 0.007, 0.006), 0.95)])).location = (x1 - n * (bw + 0.006) / 2, ln / 2 - 1.2, -0.075)
    # The house, on the left: dark cladding, a wide opening, the curtain lit from inside.
    clad = L.Mat("clad")
    x, y, z = clad.xyz(clad.coord())
    g = clad.noise(1.0, 5, 0.6, vec=clad.scaled(clad.coord(), (30, 30, 1.2)))
    clad.bsdf(clad.mix(g, (0.012, 0.0105, 0.010), (0.030, 0.026, 0.024)), 0.55, normal=clad.bump(g, 0.2, 0.002))
    cm = clad.done()
    wx = -1.62
    nb = 30
    ys = y1 - 0.1 - np.arange(nb) * 0.14
    far = [v for v in ys if v > 5.9]
    cl = L.Copies("clads", L.box("clad", 0.03, 0.132, 3.1, 0.003, 1, [cm]), len(far))
    cl.set(pos=[(wx, v, 1.55) for v in far], rot=np.tile([1.0, 0, 0, 0], (len(far), 1)))
    L.obj("lintel", L.box("lintel", 0.12, 9.0, 0.5, 0.004, 1, [cm])).location = (wx - 0.02, 4.0, 2.75)
    soff = L.Mat("soffit")
    g = soff.noise(1.0, 5, 0.6, vec=soff.scaled(soff.coord(), (22, 1.0, 22)))
    soff.bsdf(soff.mix(g, (0.24, 0.115, 0.050), (0.46, 0.25, 0.12)), 0.45)
    L.obj("eave", L.box("eave", 1.5, 10.6, 0.05, 0.004, 1, [soff.done()])).location = (wx + 0.55, 4.0, 3.02)
    L.obj("fascia", L.box("fascia", 0.05, 10.6, 0.24, 0.004, 1, [cm])).location = (wx + 1.32, 4.0, 3.08)
    fr = L.flat("frame", (0.012, 0.012, 0.013), 0.35)
    for yy in (5.86, 3.3, 0.7):
        L.obj("mull", L.box("mull", 0.09, 0.06, 2.5, 0.004, 1, [fr])).location = (wx, yy, 1.25)
    L.obj("sill", L.box("sill", 0.12, 8.0, 0.05, 0.004, 1, [fr])).location = (wx, 2.0, 0.025)
    cur = L.Mat("curtain")
    cur.bsdf((0.80, 0.70, 0.58), 0.9, emit=(1.0, 0.50, 0.18), emit_strength=cur.ramp(cur.xyz(cur.coord())[2], 0.42, 0.16, 0.2, 2.5))
    u = np.linspace(0, 6.4, 900)
    fx = 0.045 * np.sin(u * 34 + 2.0 * np.sin(u * 2.3)) + 0.02 * np.sin(u * 13)
    V = np.concatenate([np.stack([wx - 0.32 + fx, -0.6 + u, np.full_like(u, zz)], 1) for zz in (0.02, 2.5)])
    k = len(u)
    F = [[i, i + 1, k + i + 1, k + i] for i in range(k - 1)]
    L.obj("curtain", L.mesh_from("curtain", V, F, None, True, [cur.done()]))
    for yy in (1.2, 3.4, 5.4):
        L.light("down", "SPOT", (wx + 0.62, yy, 2.98), 42, L.kelvin(2700), 0.03, look=(wx + 0.62, yy, 0), spot=84, blend=0.7)
    # Two chairs that face the view.
    for (cx, cy, r) in ((1.55, 4.35, 158), (3.05, 4.75, 196)):
        e = model("modern_arm_chair_01")
        e.location = (cx, cy, 0)
        e.rotation_euler = (0, 0, math.radians(r))
    # A lake, the tree at the edge of it, and the hills.
    gr = L.Mat("lake")
    Pw = gr.coord()
    n1 = gr.noise(1.0, 5, 0.55, vec=gr.scaled(Pw, (0.55, 1.5, 1)))
    n2 = gr.noise(1.0, 3, 0.5, vec=gr.scaled(Pw, (2.6, 7.0, 1)))
    calm = gr.noise(1.0, 4, 0.55, vec=gr.scaled(Pw, (0.016, 0.075, 1)))
    k = gr.ramp(calm, 0.10, 0.55, 0.42, 0.62)
    gr.bsdf((0.010, 0.018, 0.020), 0.05, ior=1.33, normal=gr.bump(gr.add(n1, gr.mul(n2, 0.4)), k, 0.12))
    bank = L.Mat("bank")
    b1 = bank.noise(3.0, 8, 0.7)
    bank.bsdf(bank.mix(b1, (0.018, 0.026, 0.008), (0.070, 0.078, 0.024)), 0.9, normal=bank.bump(bank.noise(24, 6, 0.75), 1.0, 0.09))
    s = np.linspace(-1, 1, 200)
    X, Y = np.meshgrid(s * 160, np.linspace(0, 1, 160) ** 2 * 420 + 4)
    from mathutils import noise as Nz

    Z = np.array([[-0.42 - 0.02 * max(0, yy - 30) + 0.0 for yy in row] for row in Y])
    Vv = np.stack([X, Y, Z], -1).reshape(-1, 3)
    a, bb = X.shape
    i, j = np.meshgrid(np.arange(a - 1), np.arange(bb - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    Fq = np.stack([i * bb + j, i * bb + j + 1, (i + 1) * bb + j + 1, (i + 1) * bb + j], 1)
    L.obj("lawn", L.mesh_from("lawn", Vv, Fq, None, True, [gr.done()]))
    L.obj("near", L.lathe("near", [(0.01, 0.10), (3.0, 0.02), (4.3, -0.10), (5.2, -0.30), (5.6, -0.6)], 90, mats=[bank.done()])).location = (9.6, 12.6, -0.40)
    # One ridge behind the other, each further into the evening's haze, with trees along the near ones and mist on the water.
    for q, (dist, h, seed) in enumerate(((92, 6.4, 0.0), (126, 11.5, 1.3), (176, 20.0, 2.1), (250, 31.0, 3.7), (350, 47.0, 4.4), (500, 74.0, 2.0), (720, 118.0, 6.2))):
        xs = np.linspace(-dist * 1.5, dist * 1.5, 5600 if q < 3 else 2400)
        tree = max(0.0, 1.0 - q * 0.30)

        def ridge(v):
            u = v / dist
            a = 0.52 + 0.75 * Nz.fractal(Vector((u * 2.1 + seed * 7.7, seed * 3.1, 0)), 0.9, 2.1, 7)
            return h * a + tree * (0.55 * abs(Nz.noise(Vector((v * 0.9, seed, 3.0)))) + 0.45 * abs(Nz.noise(Vector((v * 2.6, seed, 7.0)))) + 0.20 * abs(Nz.noise(Vector((v * 7.0, seed, 9.0)))))

        hh = np.array([ridge(v) for v in xs])
        Vh = np.concatenate([np.stack([xs, np.full_like(xs, dist), np.full_like(xs, -30)], 1), np.stack([xs, np.full_like(xs, dist), hh], 1)])
        k = len(xs)
        hm = L.Mat(f"hill{q}")
        hx, _, hz = hm.xyz(hm.coord())
        far = 1 - math.exp(-dist / 620)                                  # how much of the evening's air stands before it
        side = hm.ramp(hx, 0, 1, -0.55 * dist, 0.75 * dist, smooth=True)    # cool on the left, gold towards the sun
        air = hm.mix(side, (0.36, 0.33, 0.42), (1.00, 0.60, 0.30))
        low = hm.math("POWER", 2.718, hm.mul(hm.math("MAXIMUM", hm.add(hz, 1.6 + 0.004 * dist), 0.0), -1.0 / (0.7 + 0.022 * dist)))
        wood = hm.noise(1.0, 6, 0.65, vec=hm.scaled(hm.coord(), (6.0 / dist ** 0.5, 1, 9.0 / dist ** 0.5)))
        hm.bsdf(hm.mix(wood, (0.012, 0.017, 0.010), (0.040, 0.048, 0.026)), 1.0, spec=0.0, emit=air, emit_strength=hm.add(hm.mul(0.42 * far ** 1.25, hm.ramp(wood, 0.93, 1.07)), hm.mul(low, 0.10 + 0.13 * far)))
        o = L.obj("hill", L.mesh_from("hill", Vh, [[i, i + 1, k + i + 1, k + i] for i in range(k - 1)], None, False, [hm.done()]))
        o.visible_shadow = False         # (the sun stands in a dip of the ridge: its light reaches the deck)
    e = model("island_tree_01")
    bpy.context.view_layer.update()
    lo = np.array([min((o.matrix_world @ Vector(c))[a] for o in e.children_recursive if o.type == "MESH" for c in o.bound_box) for a in range(3)])
    hi = np.array([max((o.matrix_world @ Vector(c))[a] for o in e.children_recursive if o.type == "MESH" for c in o.bound_box) for a in range(3)])
    print("tree", lo, hi)
    k = 6.2 / (hi[2] - lo[2])
    e.scale = (k, k, k)
    e.location = (7.4, 12.5, -0.45 - lo[2] * k)
    # The sun, low on the right, and the sky it leaves.
    az, el = 40.0, 4.2
    d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    o, bg, sk = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeTexSky")
    print("sky kinds", [i.identifier for i in sk.bl_rna.properties["sky_type"].enum_items])
    sk.sun_disc = False
    sk.sun_elevation = math.radians(el)
    sk.sun_rotation = math.radians(az)
    for a, v in (("dust_density", 2.2), ("aerosol_density", 2.2), ("air_density", 1.0), ("ozone_density", 1.4)):
        if hasattr(sk, a):
            setattr(sk, a, v)
    bg.inputs[1].default_value = 0.40
    nt.links.new(sk.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], o.inputs[0])
    L.light("sun", "SUN", (0, 0, 30), 5.2, L.kelvin(2850), 0.8, look=tuple(Vector((0, 0, 30)) - d * 30))
    cam = L.camera((0.62, -1.05, 1.34), (0.82, 6.0, 1.12), 50)
    H_ = int(round(W * PHOTO / 5.16))
    sc = L.cycles((W, H_), SPP, threshold=0.02)
    s = sc.render.image_settings
    s.media_type = "MULTI_LAYER_IMAGE"
    s.file_format = "OPEN_EXR_MULTILAYER"
    s.color_depth = "16"
    tmp = os.path.join(r"C:\Nerodyn\story-film\out\newline", "deck.exr")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    sc.render.filepath = tmp
    t = time.time()
    bpy.ops.render.render(write_still=True)
    img = C.read(tmp)
    x = img[next(k for k in img if k.lower() == "combined")][..., :3]
    x = C.halation(x, 0.03)
    p = out or os.path.join(L.HERE, "tex", "new", "deck.jpg")
    C.write(p, C.film(x, ev=0.10, contrast=1.30, sat=1.14, tint=(1.07, 1.0, 0.90)), quality=94)
    os.remove(tmp)
    print(f"deck {time.time() - t:.0f}s -> {p}")


PHOTO = 404.0 / (390 / 5.16)        # the photo's height on the page, metres


def check():
    import newline as N

    L.reset()
    t = time.time()
    line = N.NewLine()
    tb = time.time() - t
    dg = bpy.context.evaluated_depsgraph_get()
    tri, inst = 0, 0
    for i in dg.object_instances:
        o = i.object
        if o.type == "MESH" and o.data:
            k = sum(len(p.vertices) - 2 for p in o.data.polygons) if not hasattr(o.data, "_n") else 0
            inst += k
    seen = set()
    for me in bpy.data.meshes:
        if me.users and me.name not in seen:
            seen.add(me.name)
            me.calc_loop_triangles()
            tri += len(me.loop_triangles)
    print(f"build {tb:.2f}s, own triangles {tri}, with every copy {inst}")

    def snap():
        bpy.context.view_layer.update()
        out = []
        for o in sorted(line.c.all_objects, key=lambda o: o.name):
            out.append(np.array(o.matrix_world).ravel())
            if o.type == "LIGHT":
                out.append(np.array([o.data.energy]))
        for k in sorted(line.m):
            for q in sorted(line.m[k].v):
                out.append(np.array([line.m[k].v[q].default_value]))
        for me in (line.line.me, line.bando.data, line.threado.data, line.fins.me):
            v = np.zeros(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", v)
            out.append(v.astype(float))
        return np.concatenate(out)

    ts = [93.0, 95.0, 96.4, 98.0, 102.4, 109.4, 112.3, 115.6, 118.0, 122.0, 126.5, 131.0, 134.0, 137.2, 141.0, 150.0]
    a = {}
    for t in ts:
        line.pose(t)
        a[t] = snap()
    worst = 0
    for t in reversed(ts):
        line.pose(160 - t / 3)
        line.pose(t)
        worst = max(worst, float(np.abs(snap() - a[t]).max()))
    print("any order: worst difference", worst)
    t0 = time.time()
    for t in np.linspace(98, 150, 60):
        line.pose(float(t))
    t1 = time.time()
    for t in np.linspace(93, 98, 60):
        line.pose(float(t))
    print(f"pose {(t1 - t0) / 60 * 1000:.1f} ms, in the rise {(time.time() - t1) / 60 * 1000:.1f} ms")
    print("Sam x at", {t: round(float(N.sam_at(t)[0][0]), 2) for t in (98, 100, 102, 103.5, 105, 108, 110, 112.2, 113.6, 117, 120, 121.8, 125.2, 128.6, 131, 133, 135, 138.5, 140, 143, 156)})
    print("door at", line.t_door, "Aroha leaves at", N.OFF, "and is back at", N.BACK + N.BACK_D, "loop", N.LOOP, "pitch", N.PITCH)
    print("areas", list(N.AREAS))


if __name__ == "__main__":
    a = L.argv()
    if a[0] == "deck":
        deck(int(a[1]), int(a[2]), a[3] if len(a) > 3 else None)
    elif a[0] == "check":
        check()
    else:
        (run if os.environ.get("STAND") else shoot)(a[0], int(a[1]), int(a[2]), a[3:])
