"""
STAND-INS, only until the line's own things are merged (branch farm/line): the glass tray that comes down with Aroha's
card and goes up again, and the button that sends the quote. Places and times as that branch has them; plain shapes.

    pose(world, t)    after the line has been posed
    sketch(t)         the same as flat outlines, for a sketch without Blender
"""
import math

import numpy as np

FLOOR = 0.9
HAND = FLOOR + 1.0875
TRAY, CARD, LIFT, SEND, SENT = (116.2, 117.4), 118.0, (118.35, 119.7), 125.55, 125.95
DOWN = 1.8645                               # how far the tray comes down
SHELF = (-6.92, 0.02, 3.352)                # its glass, at the line
AT = np.array([11.75, -0.85, HAND])         # where a finger comes down on the button


def _s5(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * u * (u * (6 * u - 15) + 10)


def tray(t):
    """How far the tray stands under its place at the line."""
    return DOWN * _s5(t, *TRAY) * (1 - _s5(t, *LIFT)) + 0.004 * math.exp(-(((t - CARD) / 0.10) ** 2))


def button():
    """The button: its right, its up, its out (towards the person, 38 degrees over), its middle."""
    yaw, tilt = math.radians(-10), math.radians(38)
    d, z = np.array([math.sin(yaw), -math.cos(yaw), 0.0]), np.array([0, 0, 1.0])
    out, up, right = d * math.sin(tilt) + z * math.cos(tilt), -d * math.cos(tilt) + z * math.sin(tilt), np.array([math.cos(yaw), math.sin(yaw), 0.0])
    return right, up, out, AT - right * 0.012 + up * 0.034 - out * 0.011


def there(t):
    """The button's post: up with the morning, down when the last sheet is done."""
    return _s5(t, 116.4, 117.6) * (1 - _s5(t, 132.0, 133.2))


# --------------------------------------------------------------------------
class Things:
    def __init__(self):
        import bpy
        import lib as L
        import mats as M

        c = self.c = L.collection("standins")
        r, u, o, m = button()
        e = self.e = bpy.data.objects.new("si.send", None)
        L.link(e, c)
        white = L.Mat("si.white")
        white.bsdf((0.84, 0.835, 0.82), 0.35, coat=0.4, coat_rough=0.08)
        white = white.done()
        glass = L.Mat("si.glass")
        self.glow = glass.node("ShaderNodeValue")
        self.glow.outputs[0].default_value = 0.9
        glass.bsdf((0.012, 0.003, 0.17), 0.3, coat=1.0, coat_rough=0.03, emit=(0.105, 0.047, 0.87), emit_strength=self.glow.outputs[0])
        glass = glass.done()
        from mathutils import Matrix

        F = Matrix([[r[i], u[i], o[i]] for i in range(3)])
        cup = [(0.0205, -0.062), (0.0245, -0.0435), (0.0560, -0.0270), (0.0970, -0.0085), (0.1050, 0.0022), (0.1002, 0.0038), (0.0966, -0.0020), (0.0962, -0.0130), (1e-4, -0.0150)]
        dome = [(q, 0.013 * (1 - (q / 0.0925) ** 2) ** 0.8) for q in np.linspace(1e-4, 0.0915, 24)] + [(0.0925, -0.003), (0.0925, -0.014)]
        self.top = []
        for n, prof, mat in (("si.cup", cup, white), ("si.dome", dome, glass)):
            ob = L.obj(n, L.lathe(n, prof, 96, mats=[mat]), c)
            ob.parent = e
            ob.rotation_mode = "XYZ"
            ob.rotation_euler = F.to_euler()
            ob.location = m
            self.top.append(ob)
        neck = m - o * 0.054
        ob = L.obj("si.stalk", L.tube("si.stalk", np.array([[neck[0], neck[1] - 0.045, FLOOR], [neck[0], neck[1] - 0.045, neck[2] - 0.14], [neck[0], neck[1] - 0.030, neck[2] - 0.06], neck]), 0.021, 32, mats=[white]), c)
        ob.parent = e
        self.m, self.o = m, o

    def pose(self, t):
        k = there(t)
        self.e.location = (0, 0, -1.25 * (1 - k))
        self.c.hide_render = k <= 0
        p = 0.0045 * math.exp(-(((t - SEND) / 0.10) ** 2))
        self.top[1].location = self.m - self.o * p
        self.glow.outputs[0].default_value = 0.9 + 0.5 * math.exp(-(((t - SEND - 0.12) / 0.16) ** 2))


_things = []


def pose(world, t):
    new = world.new
    if new is None:
        return
    if t < 114 or t > 134:
        for q in _things:
            q.c.hide_render = True
        return
    if not _things:
        _things.append(Things())
    _things[0].pose(t)
    # (the line has just put them where they were: at its own height)
    d = tray(t)
    e = new.up["shelf"][0]
    e.location.z = new.up["shelf"][1] - d
    new.aroha.location.z -= d


# --------------------------------------------------------------------------
def sketch(t):
    """[(points, fill, edge, text)]"""
    out = []
    if 113 < t < 134:
        x, y, z = SHELF
        z -= tray(t)
        a, b = x - 0.56, x + 0.56
        out.append(([(a, y - 0.33, z), (b, y - 0.33, z), (b, y + 0.33, z), (a, y + 0.33, z)], (214, 226, 232), (120, 150, 170), None))
        out.append(([(a, y - 0.33, z - 0.235), (b, y - 0.33, z - 0.235), (b, y - 0.33, z), (a, y - 0.33, z)], (200, 214, 224), (120, 150, 170), "For you"))
        out.append(([(x - 0.02, y + 0.03, FLOOR), (x + 0.02, y + 0.03, FLOOR), (x + 0.02, y + 0.03, z), (x - 0.02, y + 0.03, z)], (235, 235, 240), (150, 150, 160), None))
        if t > 115.6:
            c = np.array([x, y - 0.028, z + 0.25])
            out.append(([c + [-0.36, 0, -0.25], c + [0.36, 0, -0.25], c + [0.36, 0, 0.25], c + [-0.36, 0, 0.25]], (255, 236, 190) if t < 118 else (250, 250, 252), (90, 60, 200), "Aroha"))
        k = there(t)
        if k > 0:
            r, u, o, m = button()
            m = m - [0, 0, 1.25 * (1 - k)]
            th = np.linspace(0, 2 * math.pi, 28, endpoint=False)
            ring = lambda q: m + r * (q * np.cos(th))[:, None] + u * (q * np.sin(th))[:, None]
            f = m - o * 0.054
            out.append(([(f[0] - 0.02, f[1] - 0.04, max(FLOOR, FLOOR)), (f[0] + 0.02, f[1] - 0.04, FLOOR), (f[0] + 0.02, f[1], f[2]), (f[0] - 0.02, f[1], f[2])], (236, 236, 240), (150, 150, 160), None))
            out.append((ring(0.105) - o * 0.01, (240, 240, 244), (140, 140, 150), None))
            out.append((ring(0.092), (91, 61, 240), (50, 30, 160), None))
    return out
