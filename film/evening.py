"""
SIX O'CLOCK: a small table where the wheel stood (a lamp, a closed laptop, a
cup), and what the great door opens on: the evening, low over the hills.

    e = Evening()
    e.pose(t)      the table comes up with the new line; the lamp; the door's light
"""
import math

import bpy
import numpy as np

import hall as H
import lib as L
import mats as M
from lib import Rx, Ry, Rz, S, T

FLOOR = 0.9
TX, TY = 1.25, -2.05                 # the table (0.05 m clear of the person's way out)
LX, LY = 1.075, -2.095               # the lamp on it (person.SWITCH: the knob on its top)
RISE = (95.4, 97.4)
OFF = 150.0                          # the lamp goes out
OPEN = (150.6, 154.4)                # the great door rolls back


def ss(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def s5(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * u * (u * (u * 6 - 15) + 10)


SUN = (0.10, 0.984, 0.150)            # towards the evening sun, through the door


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
        g = oak.noise(1.0, 6, 0.6, vec=oak.scaled(oak.coord(), (3.0, 46, 46)))
        g2 = oak.noise(1.0, 4, 0.6, vec=oak.scaled(oak.coord(), (9.0, 190, 190)))
        oak.bsdf(oak.mix(oak.add(oak.mul(g, 0.7), oak.mul(g2, 0.3)), (0.36, 0.215, 0.11), (0.62, 0.42, 0.24)), oak.ramp(g, 0.32, 0.46), normal=oak.bump(g2, 0.12, 0.0006), coat=0.25, coat_rough=0.2)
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
        self.opal.outputs[0].default_value = 4.0
        op.bsdf((0.88, 0.86, 0.82), 0.22, coat=0.6, coat_rough=0.05, sss=0.0, emit=L.kelvin(2750), emit_strength=self.opal.outputs[0])
        add("ldome", L.lathe("ld", dome + inner, 128, mats=[op.done()]), (x, y, 0))
        self.knob = add("lknob", L.lathe("lk", [(0.011, 1.064), (0.0135, 1.067), (0.0145, 1.075), (0.0125, 1.083), (0.007, 1.087), (1e-3, 1.0875)], 40, mats=[br]), (x, y, 0))
        self.lampl = L.light("ev.lamp", "POINT", (x, y, 0.925), 26, L.kelvin(2750), 0.05, coll=c)
        self.lampl.parent = e
        # The laptop, shut: two thin slabs of aluminium with the hairline between them.
        al = M.steel("ev.alu", (0.72, 0.715, 0.71), 0.32)
        for k, z in enumerate((0.7445, 0.7535)):
            add("lap", self.leaf("lap", 0.300, 0.212, 0.0072 if k == 0 else 0.0052, al), (0.03, -0.225, z + (0.0008 if k else 0)), Rz(-12))
        # The cup: porcelain, a little coffee left.
        cup = [(1e-3, 0.7435), (0.026, 0.7415), (0.028, 0.744), (0.027, 0.747), (0.036, 0.762), (0.0405, 0.790), (0.0415, 0.822), (0.0405, 0.8235), (0.0392, 0.822), (0.038, 0.790), (0.033, 0.764), (0.022, 0.752), (1e-3, 0.751)]
        add("cup", L.lathe("cup", cup, 72, mats=[white]), (0.24, 0.12, 0))
        a = np.linspace(-1.35, 1.35, 22)
        add("cuph", L.tube("ch", np.stack([0.040 + 0.021 * np.cos(a), np.zeros(22), 0.791 + 0.020 * np.sin(a)], 1), 0.0040, 12, mats=[white]), (0.24, 0.12, 0), Rz(35))
        add("coffee", L.lathe("cf", [(1e-3, 0.772), (0.0345, 0.772)], 48, mats=[L.flat("ev.coffee", (0.016, 0.007, 0.003), 0.08)]), (0.24, 0.12, 0))
        # Where it came up: a ring let into the floor.
        o = L.obj("ev.ring", L.lathe("er", [(0.270, 0.0), (0.274, 0.003), (0.292, 0.003), (0.296, 0.0)], 96, mats=[white]), c)
        o.location = (TX, TY, FLOOR)

    def leaf(self, name, w, d, h, mat):
        me = L.slab(name, w, d, h, r=0.013, bevel=0.0022, seg=6, bseg=3, mats=[mat])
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
        """Past the door: the same white floor going on, low hills, the sun nearly on them."""
        c = self.oc = L.collection("outside")
        m = L.Mat("ev.ground")
        P = m.coord("Position")
        n = m.noise(0.5, 6, 0.6, vec=P)
        m.bsdf(m.mix(n, (0.62, 0.575, 0.50), (0.74, 0.70, 0.62)), 0.55)
        g = L.obj("ev.ground", L.box("eg", 240, 190, 0.05, mats=[m.done()]), c)
        g.location = (0, 15.3 + 95, FLOOR - 0.03)
        # The hills, one behind another, each paler.
        from mathutils import Vector
        from mathutils import noise as Nz

        for q, (d, h, col, e) in enumerate(((70, 7.0, (0.20, 0.17, 0.12), 0.32), (120, 15.0, (0.30, 0.235, 0.18), 0.62), (190, 27.0, (0.42, 0.32, 0.25), 1.05))):
            xs = np.linspace(-150, 150, 500)
            hh = np.array([h * (0.50 + 0.62 * Nz.fractal(Vector((v / d * 1.7 + q * 7.7 + 1.3, q * 3.1, 0)), 0.9, 2.1, 7)) for v in xs])
            k = len(xs)
            V = np.concatenate([np.stack([xs, np.full(k, d), np.full(k, -5.0)], 1), np.stack([xs, np.full(k, float(d)), FLOOR + np.maximum(hh, 0.4)], 1)])
            hm = L.glow(f"ev.hill{q}", tuple(np.array(col) * 1.0), e)
            L.obj("ev.hill", L.mesh_from("eh", V, [[i, i + 1, k + i + 1, k + i] for i in range(k - 1)], None, False, [hm]), c)
        # The sky behind them, and the sun in it, where its light comes from.
        s = L.Mat("ev.sky")
        x, _, z = s.xyz(s.coord("Position"))
        up = s.ramp(z, 0, 1, 4.0, 86.0)
        sx, sz = 242 * SUN[0] / SUN[1], 3.0 + 242 * SUN[2] / SUN[1]
        r = s.math("SQRT", s.add(s.pow(s.sub(x, sx), 2.0), s.pow(s.sub(z, sz), 2.0)))
        wide = s.math("EXPONENT", s.mul(r, -1 / 30.0))
        near = s.math("EXPONENT", s.mul(r, -1 / 6.5))
        disc = s.ramp(r, 1, 0, 2.6, 3.4)
        base = s.mix(up, (1.0, 0.55, 0.25), (0.33, 0.50, 0.86))
        em = s.node("ShaderNodeEmission")
        s.put(em.inputs[0], s.mix(wide, base, (1.0, 0.68, 0.36)))
        self.skyk = s.node("ShaderNodeValue")
        self.skyk.outputs[0].default_value = 1.0
        s.put(em.inputs[1], s.mul(self.skyk.outputs[0], s.add(s.add(0.95, s.mul(wide, 1.5)), s.add(s.mul(near, 7.0), s.mul(disc, 60.0)))))
        s.surface(em.outputs[0])
        o = L.obj("ev.sky", L.box("es", 420, 0.5, 200, mats=[s.done()]), c)
        o.location = (0, 230, 80)
        # Its light, coming in at the door: low, warm, straight down the hall.
        self.sun = L.light("ev.sun", "SUN", (0, 60, 20), 1.0, L.kelvin(3300), 0.9, coll=c)
        self.sun_d = np.array(SUN) / np.linalg.norm(SUN)
        L.aim(self.sun, self.sun.location - __import__("mathutils").Vector(self.sun_d) * 10)
        self.fill = L.light("ev.fill", "AREA", (0, 17.2, FLOOR + H.DOOR_H / 2), 1.0, L.kelvin(4100), H.DOOR_W, H.DOOR_H, look=(0, 0, 3.0), coll=c, spread=150)
        self.fill.visible_camera = False

    # ------------------------------------------------------------------
    def door(self, t):
        """0 shut, 1 open: heavy leaves, slow to start and slow to stop."""
        return s5(t, *OPEN)

    def pose(self, t):
        k = s5(t, *RISE)
        self.e.location = (TX, TY, FLOOR - 1.16 * (1 - k))
        self.c.hide_render = t < RISE[0] - 0.5
        press = math.exp(-((t - OFF) / 0.10) ** 2)
        self.knob.location.z = -0.004 * press
        on = ss(t, 97.6, 98.6) * (1 - ss(t, OFF, OFF + 0.10))
        self.opal.outputs[0].default_value = 0.05 + 4.2 * on
        self.lampl.data.energy = 24.0 * on
        self.lampl.hide_render = on < 1e-3
        d = self.k = self.door(t)
        self.oc.hide_render = d <= 0
        w = ss(t, OPEN[0], OPEN[1] - 0.6)
        self.sun.data.energy = 13.0 * w
        self.fill.data.energy = 1000.0 * d
        self.skyk.outputs[0].default_value = 1.0 + 1.4 * ss(t, 155.5, 160.0)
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
