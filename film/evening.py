"""
SIX O'CLOCK: a small table where the wheel stood (a lamp, a closed laptop, a
cup), and what the great door opens on: the evening, low over the hills.

    e = Evening()
    e.pose(t)      the table comes up with the new line; the lamp; the door's light
"""
import math
import os

import bpy
import numpy as np

import hall as H
import lib as L
import mats as M
from lib import Rx, Ry, Rz, S, T

FLOOR = 0.9
SUN_P = L.K("evsun", 17.0)                          # the low sun, through the door
TX, TY = 1.25, -2.05                 # the table (0.05 m clear of the person's way out)
LX, LY = 1.075, -2.095               # the lamp on it (person.SWITCH: the knob on its top)
RISE = (95.4, 97.4)
WIDE, SHUT = 0.440, 0.270            # the opening it comes up through: for its top, and for good
OFF = 150.0                          # the lamp goes out
OPEN = (150.6, 154.4)                # the great door rolls back


def ss(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def s5(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * u * (u * (u * 6 - 15) + 10)


SUN = (0.0399, 0.9946, 0.0958)        # towards the evening sun, through the door (matte.SUN_AZ, SUN_EL)
VIEW = (0.0, 4.0, 4.3)                # where the picture outside was taken from (film/matte.py)
FAR = 230.0                           # how far off it hangs
EDGE = 19.5                           # the terrace ends here; under it, the water


class Evening:
    def __init__(self):
        c = self.c = L.collection("evening")
        self.k = 0.0
        self.table(c)
        self.outside()
        self.pose(100.0)

    # ------------------------------------------------------------------
    def table(self, c):
        e = self.e = bpy.data.objects.new("table", None)
        L.link(e, c)
        m = L.Mat("ev.white")
        n = m.noise(3, 5)
        m.bsdf(m.mix(n, (0.76, 0.755, 0.74), (0.83, 0.825, 0.81)), m.ramp(n, 0.26, 0.36), coat=0.4, coat_rough=0.08)
        white = m.done()
        oak = L.Mat("ev.oak")
        P = oak.coord()
        px, py, _ = oak.xyz(P)
        # A board sawn from the side of an oak: its yearly rings, cut at a shallow slant, run along it and close in
        # long arches where the trunk wandered; between them the pores, as short dark strokes.
        way = lambda s, at: oak.sub(oak.noise(1.0, 2, 0.5, vec=oak.scaled(P, s, at)), 0.5)
        v = oak.add(oak.add(py, 0.06), oak.mul(way((1.5, 1.2, 1.0), (3.1, 0.4, 0.0)), 0.16))
        h = oak.add(0.045, oak.mul(way((2.1, 1.6, 1.0), (7.7, 5.2, 1.0)), L.K("oakarch", 0.30)))
        r = oak.math("SQRT", oak.add(oak.mul(v, v), oak.mul(h, h)))
        fine = oak.noise(1.0, 4, 0.6, vec=oak.scaled(P, (7.0, 150, 150)))
        ring = oak.math("FRACT", oak.add(oak.math("DIVIDE", r, L.K("oakring", 0.0125)), oak.mul(fine, 0.35)))
        late = oak.mul(oak.ramp(ring, 0.0, 1.0, 0.30, 0.92, smooth=True), oak.ramp(ring, 1.0, 0.0, 0.92, 1.0, smooth=True))
        g = oak.noise(1.0, 6, 0.6, vec=oak.scaled(P, (3.0, 46, 46)))
        g2 = oak.noise(1.0, 3, 0.65, vec=oak.scaled(P, (14.0, 420, 420)))
        pore = oak.mul(oak.ramp(g2, 0.0, 1.0, 0.56, 0.70), oak.ramp(ring, 1.0, 0.35, 0.0, 0.5))
        tone = oak.add(oak.add(oak.mul(late, L.K("oaklate", 0.42)), oak.mul(oak.ramp(g, 0.0, 1.0, 0.34, 0.66), 0.34)), oak.mul(pore, 0.30))
        self.dry = [v.id_data.nodes["dry"] for v in [M.isle()[1]]] + [oak.node("ShaderNodeValue")]      # (mats.isle: bare oak for the evening)
        self.dry[1].outputs[0].default_value = 0.0
        d = self.dry[1].outputs[0]
        wet = oak.sub(1.0, d)
        oak.bsdf(oak.mix(d, oak.mix(tone, (0.66, 0.455, 0.27), (0.27, 0.15, 0.07)), oak.mix(tone, (0.40, 0.26, 0.145), (0.16, 0.085, 0.038))), oak.mixf(d, oak.add(oak.ramp(g, 0.30, 0.42), oak.mul(pore, 0.15)), 0.85), spec=oak.mul(wet, 0.5), normal=oak.bump(oak.sub(oak.mul(late, 0.3), pore), 0.25, 0.0004), coat=oak.mul(wet, 0.18), coat_rough=0.22)
        oak = oak.done()
        add = lambda nme, me, at=(0, 0, 0), rot=None: self.put(nme, me, at, rot, c)
        # The top: a disc of oak with a soft edge, on a turned white column.
        R = 0.43
        add("top", L.lathe("tt", [(1e-3, 0.74), (R - 0.012, 0.74), (R - 0.003, 0.737), (R, 0.729), (R - 0.004, 0.720), (R - 0.02, 0.712), (1e-3, 0.712)], 128, mats=[oak]))
        add("stem", L.lathe("ts", [(0.012, 0.712), (0.075, 0.712), (0.05, 0.70), (0.030, 0.66), (0.026, 0.50), (0.026, 0.10), (0.034, 0.045), (0.075, 0.024), (0.24, 0.016), (0.265, 0.010), (0.268, 0.0)], 96, mats=[white]))
        # The lamp: brass stem, opal shade, a small knob on the top.
        x, y = LX - TX, LY - TY
        br = M.brass("ev.brass", 0.95)
        add("lbase", L.lathe("lb", [(1e-3, 0.756), (0.070, 0.756), (0.076, 0.752), (0.078, 0.744), (0.078, 0.7405)], 96, mats=[br]), (x, y, 0))
        add("lstem", L.lathe("ls", [(0.0075, 0.755), (0.0075, 1.066)], 32, mats=[br]), (x, y, 0))
        dome = []
        r, h = 0.132, 0.098
        for a in np.linspace(math.radians(90), math.radians(-4), 28):
            dome.append((max(1e-3, r * math.cos(a)), 0.970 + h * math.sin(a)))
        inner = [(max(1e-3, q[0] - 0.004), q[1] - 0.004) for q in dome][::-1]
        op = L.Mat("ev.opal")
        self.opal = op.node("ShaderNodeValue")
        self.opal.outputs[0].default_value = 1.0
        # (Opal glass over a warm bulb, gold and not pink: brightest where one looks past the bulb itself, and
        # deeper towards its edge. `d`: how far from the bulb the line of sight goes by.)
        geo = op.node("ShaderNodeNewGeometry")
        to, by, d = (op.node("ShaderNodeVectorMath", operation=k) for k in ("SUBTRACT", "CROSS_PRODUCT", "LENGTH"))
        op.put(to.inputs[0], (LX, LY, FLOOR + 0.998))
        op.put(to.inputs[1], geo.outputs["Position"])
        op.put(by.inputs[0], to.outputs[0])
        op.put(by.inputs[1], geo.outputs["Incoming"])
        op.put(d.inputs[0], by.outputs[0])
        hot = op.math("EXPONENT", op.mul(-1.0, op.pow(op.math("DIVIDE", d.outputs["Value"], L.K("opalwide", 0.072)), 2.0)))
        op.bsdf((0.88, 0.86, 0.82), 0.22, coat=0.6, coat_rough=0.05, sss=0.0, emit=op.mix(hot, (1.0, 0.60, 0.27), (1.0, 0.80, 0.52)),
                emit_strength=op.mul(self.opal.outputs[0], op.add(L.K("opaledge", 1.0), op.mul(hot, L.K("opalhot", 3.3)))))
        add("ldome", L.lathe("ld", dome + inner, 128, mats=[op.done()]), (x, y, 0))
        self.knob = add("lknob", L.lathe("lk", [(0.011, 1.064), (0.0135, 1.067), (0.0145, 1.075), (0.0125, 1.083), (0.007, 1.087), (1e-3, 1.0875)], 40, mats=[br]), (x, y, 0))
        self.lampl = L.light("ev.lamp", "POINT", (x, y, 0.925), 26, (1.0, 0.68, 0.36), 0.05, coll=c)
        self.lampl.parent = e
        # So that the table, and whoever stands at it, asks this lamp. (Cycles chooses first between all that hangs in the hall and the
        # sun with the sky, by the hall's whole power. This small lamp, a hand's breadth over the wood, was asked once in ten times, so
        # each answer was worth ten, and died at the cut-off: the pool of light under it was a third too dark. The pull stands at the
        # same place and shines straight up into the shade, at nothing: it only weighs on the hall's side of the scales, for those
        # it is meant for (near), and is itself never asked. It costs no time.)
        self.pull = L.light("ev.lamp.pull", "AREA", (x, y, 0.925), 0.0, (1.0, 1.0, 1.0), 0.02, coll=c, spread=1)
        self.pull.rotation_euler = (math.pi, 0, 0)
        self.pull.parent = e
        self.pull.visible_camera = self.pull.visible_glossy = False
        # The laptop: two thin slabs of aluminium, hinged on the far side from them (byday.LAP; byday.lid says how far it
        # stands open). Keys, and a screen whose cool light goes out as it shuts.
        import byday as BD

        q = self.lap = BD.LAP
        w, d = q["w"], q["d"]
        al = M.steel("ev.alu", (0.72, 0.715, 0.71), 0.32)
        black = L.flat("ev.black", (0.012, 0.012, 0.014), 0.28)
        lx, ly, rz = q["x"] - TX, q["y"] - TY, Rz(q["turn"] + 90)
        add("lap", self.leaf("lap", w, d, 0.0072, al), (lx, ly, 0.7445), rz)
        far = self.far = bpy.data.objects.new("ev.hinge", None)
        L.link(far, c)
        far.parent = e
        a = math.radians(q["turn"])
        far.location = (lx + d / 2 * math.cos(a), ly + d / 2 * math.sin(a), 0.7445 + 0.0036 + 0.0005)
        far.rotation_mode = "XYZ"
        o = add("lid", self.leaf("lid", w, d, 0.0052, al), (-d / 2, 0, 0.0029), Rz(90))
        o.parent = far
        scr = L.Mat("ev.screen")
        self.screen = scr.node("ShaderNodeValue")
        self.screen.outputs[0].default_value = 0.0
        scr.bsdf((0.012, 0.012, 0.014), 0.10, emit=(0.80, 0.89, 1.0), emit_strength=self.screen.outputs[0])
        o = add("glass", self.leaf("glass", w - 0.012, d - 0.018, 0.0008, scr.done(), 0.008, 0.0002), (-d / 2, 0, 0.0002), Rz(90))
        o.parent = far
        o = add("well", self.leaf("well", w - 0.040, 0.104, 0.0006, black, 0.005, 0.0002), (lx + 0.030 * math.cos(a), ly + 0.030 * math.sin(a), 0.7445 + 0.0034), rz)
        # (four rows of keys and the one with the long bar; the pad under them)
        keys = L.flat("ev.key", (0.030, 0.030, 0.033), 0.45)
        K = []
        for i in range(4):
            for j in range(13):
                K.append((0.030 + 0.040 - 0.0195 * i, (j - 6) * 0.0196, 0.0162, 0.0166))
        for j, wide in ((-5, 1), (-4, 1), (-3, 1), (0, 5), (3, 1), (4, 1), (5, 1)):
            K.append((0.030 + 0.040 - 0.0195 * 4, j * 0.0196, 0.0162, 0.0166 * wide + 0.003 * (wide - 1)))
        for x0, y0, dx, dy in K:
            o = add("key", self.leaf("key", dy, dx, 0.0016, keys, 0.0022, 0.0004), (lx + x0 * math.cos(a) - y0 * math.sin(a), ly + x0 * math.sin(a) + y0 * math.cos(a), 0.7445 + 0.0043), rz)
        o = add("pad", self.leaf("pad", 0.105, 0.066, 0.0004, L.flat("ev.pad", (0.60, 0.595, 0.59), 0.42), 0.005, 0.0001), (lx - 0.063 * math.cos(a), ly - 0.063 * math.sin(a), 0.7445 + 0.0035), rz)
        # The cup: porcelain, a little coffee left.
        cup = [(1e-3, 0.7435), (0.026, 0.7415), (0.028, 0.744), (0.027, 0.747), (0.036, 0.762), (0.0405, 0.790), (0.0415, 0.822), (0.0405, 0.8235), (0.0392, 0.822), (0.038, 0.790), (0.033, 0.764), (0.022, 0.752), (1e-3, 0.751)]
        add("cup", L.lathe("cup", cup, 72, mats=[white]), (0.24, 0.12, 0))
        a = np.linspace(-1.35, 1.35, 22)
        add("cuph", L.tube("ch", np.stack([0.040 + 0.021 * np.cos(a), np.zeros(22), 0.791 + 0.020 * np.sin(a)], 1), 0.0040, 12, mats=[white]), (0.24, 0.12, 0), Rz(35))
        add("coffee", L.lathe("cf", [(1e-3, 0.772), (0.0345, 0.772)], 48, mats=[L.flat("ev.coffee", (0.016, 0.007, 0.003), 0.08)]), (0.24, 0.12, 0))
        self.near = bpy.data.collections.new("ev.near")
        self.pull.light_linking.receiver_collection = self.near
        self.at_table(o for o in c.objects if o.name not in ("ev.ldome", "ev.lknob"))
        # Where it comes up: the floor opens there like the shutter of a lens, with a porcelain lip and a porcelain well under it, wide
        # enough for the top. Then it draws in round the foot, and the lip that stays is a ring let into the floor.
        o = self.ring = L.obj("ev.ring", L.lathe("er", [(SHUT, 0.0), (0.274, 0.003), (0.292, 0.003), (0.296, 0.0)], 96, mats=[white]), c)
        w = self.well = L.obj("ev.well", L.lathe("ew", [(SHUT - 3e-4, 0.0015), (SHUT - 3e-4, -1.30), (1e-3, -1.30)], 96, mats=[white]), c)
        self.round = []
        for o in (o, w):
            o.location = (TX, TY, FLOOR)
            v = np.array([v.co[:] for v in o.data.vertices])
            self.round.append((o, v, np.hypot(v[:, 0], v[:, 1])))
        self.cut = self.wide = None

    def open_floor(self, r):
        """The opening is this wide (None: as it lies there for good, closed round the foot)."""
        for o, v, q in self.round:
            k = np.where(q > 0.1, np.maximum(q - SHUT + (r or SHUT), 1e-3) / np.maximum(q, 1e-9), 1.0)
            o.data.vertices.foreach_set("co", (v * np.stack([k, k, np.ones_like(k)], 1)).astype(np.float32).ravel())
            o.data.update()
        self.well.hide_render = r is None
        self.wide = r

    def cut_floor(self):
        """
        What the floor is made of (the tiles, the bed under each) is not there inside the circle. Their finish is touched for just these
        two seconds, and put back. (Called by look.py, once the finishes have gone from night to day: they are hung up anew there.)
        """
        r = self.wide
        if r is None and self.cut is None:
            return
        if self.cut is None:
            self.cut = []
            for mat in (M.china(), M.bed()):
                nt = mat.node_tree
                out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
                new = nt.nodes.new
                geo, d, lo, hi, a, b, tr, mix = (new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeVectorMath", *["ShaderNodeMath"] * 4, "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
                sub, sep = new("ShaderNodeVectorMath"), new("ShaderNodeSeparateXYZ")
                flat = new("ShaderNodeVectorMath")
                sub.operation, flat.operation, d.operation = "SUBTRACT", "MULTIPLY", "LENGTH"
                sub.inputs[1].default_value, flat.inputs[1].default_value = (TX, TY, FLOOR), (1, 1, 0)
                lo.operation, hi.operation, a.operation, b.operation = "GREATER_THAN", "LESS_THAN", "LESS_THAN", "MULTIPLY"
                c = new("ShaderNodeMath")
                c.operation = "MULTIPLY"
                link = nt.links.new
                link(geo.outputs["Position"], sub.inputs[0])
                link(sub.outputs[0], flat.inputs[0])
                link(flat.outputs[0], d.inputs[0])
                link(sub.outputs[0], sep.inputs[0])
                link(sep.outputs[2], lo.inputs[0])
                link(sep.outputs[2], hi.inputs[0])
                lo.inputs[1].default_value, hi.inputs[1].default_value = -0.075, 0.014
                link(d.outputs["Value"], a.inputs[0])
                link(lo.outputs[0], b.inputs[0])
                link(hi.outputs[0], b.inputs[1])
                link(a.outputs[0], c.inputs[0])
                link(b.outputs[0], c.inputs[1])
                link(c.outputs[0], mix.inputs[0])
                link(tr.outputs[0], mix.inputs[2])
                self.cut.append(dict(nt=nt, to=out.inputs["Surface"], mix=mix, r=a.inputs[1]))
        for e in self.cut:
            now, link = e["to"].links[0].from_socket, e["nt"].links.new
            if r is None:
                if now.node == e["mix"]:
                    link(e["mix"].inputs[1].links[0].from_socket, e["to"])
                continue
            if now.node != e["mix"]:
                link(now, e["mix"].inputs[1])
                link(e["mix"].outputs[0], e["to"])
            e["r"].default_value = r + 0.004

    def at_table(self, obs):
        """These ask the table's lamp first (from 142 s on, when the picture comes near)."""
        for o in obs:
            if o.type == "MESH":
                self.near.objects.link(o)

    def leaf(self, name, w, d, h, mat, r=0.013, bevel=0.0022):
        me = L.slab(name, w, d, h, r=r, bevel=bevel, seg=6 if r > 0.004 else 2, bseg=3 if bevel > 0.001 else 1, mats=[mat])
        me.transform(Rx(-90))
        return me

    def put(self, name, me, at, rot, c):
        o = L.obj("ev." + name, me, c)
        o.parent = self.e
        o.location = at
        if rot is not None:
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = rot.to_quaternion()
        return o

    # ------------------------------------------------------------------
    def outside(self):
        """Past the door: the same floor going on for a few steps, then the gulf, and the sun low over it."""
        import storm as ST
        import tile as TL

        c = self.oc = L.collection("outside")
        # A terrace of the floor's own tiles, in the floor's own rows, to its edge.
        nx, ny = int(26 / ST.PX) // 2 * 2 + int(114 / ST.PX) % 2, int((EDGE - H.WALL_Y) / ST.PY)
        X, Y = np.meshgrid((np.arange(nx) - nx / 2 + 0.5) * ST.PX, H.WALL_Y - 0.03 + (np.arange(ny) + 0.5) * ST.PY)
        n = nx * ny
        r = np.random.default_rng(41)
        askew = np.radians(0.50 * np.tanh(np.abs(r.normal(0, 0.42, n)) / 0.50))
        tilt = L.quat_axis(np.concatenate([r.normal(size=(n, 2)), np.zeros((n, 1))], 1), askew)
        g = L.Copies("terrace", TL.mesh("terrace", [M.china()]), n, c)
        g.set(pos=np.stack([X.ravel(), Y.ravel(), np.full(n, FLOOR - TL.D / 2) + r.normal(0, 0.0008, n)], 1),
              rot=L.quat_mul(tilt, np.tile(TL.FLAT_DOWN, (n, 1))), id=r.integers(0, 64, n), tone=r.random(n), glow=np.zeros(n))
        end = H.WALL_Y - 0.03 + ny * ST.PY
        b = L.obj("terrace.bed", L.box("tb", 27, end - H.WALL_Y + 0.30, 0.10, 0.004, 1, mats=[M.bed()]), c)
        b.location = (0, (end + H.WALL_Y - 0.30) / 2 + 0.006, FLOOR - 0.0045 - 0.05)
        # The gulf and the evening sky, with their real brightness: a photographed sky, and a sea that moves (gulf.py).
        import gulf as G

        self.G, self.view, self.seen = G, None, None
        f = FAR - VIEW[1]
        hw = f * math.tan(math.radians(G.HFOV / 2))
        up, down = 1589 / 3328 * 2 * hw, 407 / 3328 * 2 * hw          # (the sizes gulfmake.py keeps)
        s = L.Mat("ev.sky")
        x, _, z = s.xyz(s.coord("Position"))
        u = s.math("DIVIDE", s.add(x, hw), 2 * hw)
        h = s.sub(z, VIEW[2])
        blank = bpy.data.images.new("gulf.none", 4, 4, alpha=False, float_buffer=True)
        blank.colorspace_settings.name = "Non-Color"
        self.skyi, self.seai = (s.node("ShaderNodeTexImage", image=blank, interpolation="Cubic", extension="EXTEND") for _ in range(2))
        s.put(self.skyi.inputs[0], s.vec(u, s.math("DIVIDE", h, up), 0))
        s.put(self.seai.inputs[0], s.vec(u, s.math("DIVIDE", s.add(h, down), down), 0))
        em = s.node("ShaderNodeEmission")
        s.put(em.inputs[0], s.mix(s.math("GREATER_THAN", h, 0.0), self.seai.outputs[0], self.skyi.outputs[0]))
        self.skyk = s.node("ShaderNodeValue")
        self.skyk.outputs[0].default_value = 1.0
        s.put(em.inputs[1], self.skyk.outputs[0])
        s.surface(em.outputs[0])
        o = L.obj("ev.sky", L.box("es", 2 * hw, 0.5, up + down, mats=[s.done()]), c)
        o.location = (0, FAR + 0.25, VIEW[2] + (up - down) / 2)
        o.visible_shadow = False         # (it is a picture of the evening: the sun's light comes through it)
        # Its light, coming in at the door: low, warm, straight down the hall.
        self.sun = L.light("ev.sun", "SUN", (0, 60, 20), 1.0, L.kelvin(3300), 0.9, coll=c)
        self.sun_d = np.array(SUN) / np.linalg.norm(SUN)
        L.aim(self.sun, self.sun.location - __import__("mathutils").Vector(self.sun_d) * 10)
        self.fill = L.light("ev.fill", "AREA", (0, 17.2, FLOOR + H.DOOR_H / 2), 1.0, L.kelvin(4100), H.DOOR_W, H.DOOR_H, look=(0, 0, 3.0), coll=c, spread=150)
        self.fill.visible_camera = False
        self.fill.visible_glossy = False     # (else the polished floor shows a pale box; it is to mirror the sky)

    def look_out(self, t):
        """The sky once, the water for every picture."""
        if self.seen == t or (self.seen is not None and not L.K("gulf.sea", 1.0)):      # (gulf.sea 0: tools that look only at what moves need no new water)
            return
        self.seen = t

        def give(node, name, a):
            """(A picture of its own each time: Cycles keeps the ones it knows.)"""
            h, w = a.shape[:2]
            im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)
            im.colorspace_settings.name = "Non-Color"
            im.pixels.foreach_set(np.concatenate([a[::-1], np.ones((h, w, 1), np.float32)], -1).astype(np.float32).ravel())
            im.update()
            old, node.image = node.image, im
            if old and not old.users:
                bpy.data.images.remove(old)

        if self.view is None:
            self.view = self.G.View()
            assert self.view.pic.shape[:2] == (1589, 3328) and self.view.down == 407, (self.view.pic.shape, self.view.down)
            give(self.skyi, "gulf.sky", self.G.tone(self.view.pic))
        give(self.seai, f"gulf.sea.{t:.4f}", self.G.tone(self.G.sea(self.view, t)))

    # ------------------------------------------------------------------
    def door(self, t):
        """0 shut, 1 open: heavy leaves, slow to start and slow to stop."""
        return s5(t, *OPEN)

    def pose(self, t):
        k = s5(t, *RISE)
        self.e.location = (TX, TY, FLOOR - 1.16 * (1 - k))
        self.c.hide_render = t < RISE[0] - 0.5
        # (The lamp's tip comes through at 95.8, the top at 96.26, the foot at 97.1.)
        r = 0.001 + (WIDE - 0.001) * s5(t, RISE[0] - 0.5, RISE[0] + 0.33) - (WIDE - SHUT) * s5(t, RISE[0] + 0.95, RISE[0] + 1.80)
        self.open_floor(r if RISE[0] - 0.5 <= t < RISE[1] else None)
        press = math.exp(-((t - OFF) / 0.10) ** 2)
        self.knob.location.z = -0.004 * press
        on = ss(t, 97.6, 98.6) * (1 - ss(t, OFF, OFF + 0.10))
        self.opal.outputs[0].default_value = 0.012 + 0.988 * on
        self.lampl.data.energy = 24.0 * on
        self.lampl.hide_render = on < 1e-3
        # (It comes while neither the table nor the person is in the picture, and goes out with the lamp. Before 106.5 s, when the
        # table was last seen, it stood twenty metres off.)
        pull = L.K("pull", 30.0) * on * ss(t, 142.0, 143.0)
        self.pull.data.energy = 1000.0 * pull
        self.pull.hide_render = pull < 1e-3
        import byday as BD

        # (Until the day has begun it is shut.)
        a = BD.lid(t) if t > 110 else 0.0
        self.far.rotation_euler = (0, math.radians(a), math.radians(self.lap["turn"]))
        self.screen.outputs[0].default_value = L.K("screen", 3.0) * ss(a, 6.0, 40.0)
        for n in self.dry:
            n.outputs[0].default_value = L.K("oak.dry", 0.975) * ss(t, 150.2, 152.2)
        d = self.k = self.door(t)
        self.oc.hide_render = d <= 0
        w = ss(t, OPEN[0], OPEN[1] - 0.6)
        self.sun.data.energy = SUN_P * w
        self.fill.data.energy = 1000.0 * d
        self.skyk.outputs[0].default_value = L.K("gulf", 1.0) * (1.0 + 0.85 * ss(t, 156.5, 160.0))
        if d > 0:
            self.look_out(t)
        return d

    def gate(self):
        """For the air: the beam the door lets in."""
        d = self.sun_d.astype(np.float32)

        def g(P):
            u = np.maximum(H.WALL_Y - P[..., 1], 0.0) / d[1]
            x = P[..., 0] + d[0] * u
            z = P[..., 2] + d[2] * u
            k = self.k * H.DOOR_W / 2
            e = 0.05 + u * 0.016
            a = np.clip((k - np.abs(x)) / e + 0.5, 0, 1) * np.clip((FLOOR - 0.9 + H.DOOR_H - z) / e + 0.5, 0, 1)
            return np.where(P[..., 1] < H.WALL_Y, a, 0).astype(np.float32)

        return g
