"""THE LIGHT: night, the turn, the evening. at(t, world) sets every lamp, the moon, the sun, the sky and the louvres."""
import math
import os
import time

import bpy
import numpy as np

import comp as C
import hall as H
import lib as L
import mats as M
import timeline as TM

MOON = (-0.52, -0.40, 0.75)  # towards the moon


def ss(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def s5(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * u * (u * (u * 6 - 15) + 10)


def lerp(a, b, k):
    return a + (b - a) * k


# After that night the day has to feel like a relief: white is white, the shade is the sky's, the sun is gold.
_DAY = dict(cev=0.00, ccontrast=1.36, csat=1.15, shade=(0.880, 0.978, 1.142), sun=(1.012, 1.0, 0.974), knee=0.50, white=5.5)
# And at the end of it, with the great door open, the hall sinks into its own dusk and the evening is outside.
_LATE = dict(cev=-0.38, ccontrast=1.42, csat=1.18, shade=(0.804, 0.966, 1.280), sun=(1.020, 1.0, 0.970), knee=0.58, white=5.0)
GRADES = {
    "night": dict(ev=1.50, contrast=1.68, sat=1.14, tint=(0.95, 1.0, 1.08), clean=0.0, **_DAY),
    "day": dict(ev=0.40, contrast=1.60, sat=1.14, tint=(1.0, 1.0, 1.0), clean=1.0, **_DAY),
    # Twelve past three in the morning, in the white hall: moonlight on china.
    "small": dict(ev=0.0, contrast=2.0, sat=1.18, tint=(0.84, 0.97, 1.20), clean=0.0, **_DAY),
    "late": dict(ev=0.40, contrast=1.60, sat=1.14, tint=(1.0, 1.0, 1.0), clean=1.0, **_LATE),
}
SUN_E = 8.25      # the evening sun at full strength


def grade(k, dark=0.0, late=0.0):
    mix = lambda a, b, k: {q: tuple(lerp(x, y, k) for x, y in zip(a[q], b[q])) if isinstance(a[q], tuple) else lerp(a[q], b[q], k) for q in a}
    g = mix(GRADES["night"], GRADES["day"], k)
    if late > 0:
        g = mix(g, GRADES["late"], late)
    return mix(g, GRADES["small"], dark) if dark > 0 else g


def morning(t):
    """The one working day in the old hall: from 9:13 on the board until the invoice is paid (0..1)."""
    return s5(t, 38.6, 40.4) * (1 - s5(t, 57.6, 61.4))


def grade_at(t):
    """The colours of the picture at t: the same for the laptop, the farm and the pictures developed later."""
    g = grade(s5(t, 88.8, 93.6), night_at(t), s5(t, 150.0, 155.0))
    am = morning(t)
    if am > 0:
        for k, v in dict(tint=(0.900, 1.0, 1.185), sat=1.07, contrast=1.67, ev=1.67).items():
            g[k] = tuple(lerp(a, b, am) for a, b in zip(g[k], v)) if isinstance(v, tuple) else lerp(g[k], v, am)
    g["ev"] += 0.45 * ss(t, 88.9, 89.9) * (1 - ss(t, 90.8, 91.9))      # (in the eye of it there is only the moon: the lens opens a little)
    if 33.0 < t < 41.4:
        # (The inbox's badge comes up to its lamp: it stays red. In the picture from 33.35 to 40.9 s.)
        g["red"] = ss(t, 33.0, 33.3) * (1 - ss(t, 40.9, 41.4))
    if 96.0 < t < 149.0:
        g["amber"] = ss(t, 96.0, 99.0) * (1 - ss(t, 146.0, 149.0))     # (Sam's tile: in the picture from 100.0 to 143.9 s)
    return g


# --------------------------------------------------------------------------
# the lights that are always there, whatever their strength
# --------------------------------------------------------------------------
class Rig:
    def __init__(self, hall):
        c = self.c = L.collection("light")
        self.hall = hall
        self.moon = L.light("moon", "SUN", (0, 0, 40), 2.6, L.kelvin(7800), 0.55, look=(0, 0, 0), coll=c)
        self.mwall = L.light("moon.wall", "AREA", (0, 8.5, 17.6), 700, L.kelvin(8600), 60, 4, look=(0, 15, 5), coll=c, spread=140)
        self.mback = L.light("moon.back", "AREA", (6, 10.5, 17.8), 900, L.kelvin(8200), 60, 3, look=(0, -8, 0), coll=c, spread=110)
        self.sun = L.light("sun", "SUN", (0, 0, 40), 1.0, (1, 1, 1), 1.0, look=(0, 0, 0), coll=c)
        # In the storm, one light finds the person.
        self.key = L.light("eye.key", "SPOT", (0.0, -2.33, 18.0), 1.0, L.kelvin(4700), 0.3, look=(0.04, -2.30, 0.9), spot=8.4, blend=0.75, coll=c)
        # (The lamp over the person is drawn up right through this light. It used to take all of it, for almost a second,
        # until it was out of the roof: then the person stood in full light from one picture to the next. Now it neither
        # shades it nor shows it, and the light comes as it was meant to, slowly, between the tiles that pass.)
        g = bpy.data.collections.new("eye.key.past")
        for l in hall.lampo:
            if abs(l["x"]) < 1e-6:
                for o in l["e"].children:
                    if o.type == "MESH":
                        g.objects.link(o)
        for o in g.collection_objects:
            o.light_linking.link_state = "EXCLUDE"
        g.use_fake_user = True
        self.key.light_linking.blocker_collection = g
        self.key.light_linking.receiver_collection = g
        # Up the climb Sam's tile passes above the lamps, into the dark: a little light goes with it.
        self.fill = L.light("sam.fill", "AREA", (0, 0, 0), 1.0, L.kelvin(3900), 1.3, coll=c)
        # The evening sky, through the roof.
        self.sky = L.light("sky.top", "AREA", (0, -7, 18.3), 1.0, (1, 1, 1), 112, 42, look=(0, -7, 0), coll=c, spread=150)
        for o in (self.mwall, self.mback, self.sky):
            o.visible_camera = False
            o.visible_glossy = False
        self.panes = None
        if L.K("panes", 0.0) > 0:
            self.panes = panes(c)
        self.world()

    def world(self):
        w = L.sky_color((1, 1, 1), 1.0)
        nt = w.node_tree
        self.bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
        tc, sx = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        cr = nt.nodes.new("ShaderNodeValToRGB")
        nt.links.new(tc.outputs["Generated"], sx.inputs[0])
        nt.links.new(sx.outputs[2], cr.inputs[0])
        nt.links.new(cr.outputs[0], self.bg.inputs[0])
        self.ramp = cr.color_ramp.elements

    def sky_is(self, low, high, strength):
        self.ramp[0].position, self.ramp[0].color = 0.05, (*low, 1)
        self.ramp[1].position, self.ramp[1].color = 0.70, (*high, 1)
        self.bg.inputs[1].default_value = float(strength)

    def aim(self, o, d):
        from mathutils import Vector

        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = Vector(d).to_track_quat("Z", "Y")


def panes(c):
    """
    What the glaze of the white tiles shines with: a shaded white tile has nothing to shine with if everything
    it looks at is as white as itself. So the wall behind the lens has soft tall lights in it, broad ones, one to a
    bay, and only the tiles see them (light linking: on the boards they would lie over the words). Each tile, set by
    hand and so a little askew, shows another piece of them: every one of them has its own tone, and no edge.
    """
    m = L.Mat("panes")
    x, _y, z = m.xyz(m.node("ShaderNodeNewGeometry").outputs["Position"])
    bay = m.math("COSINE", m.mul(x, 2 * math.pi / L.K("panes.bay", 17.0)))
    bay = m.ramp(bay, 0.04, 1.0, -0.75, 0.95, smooth=True)
    high = m.mul(m.ramp(z, 0, 1, 0.5, 4.5, smooth=True), m.ramp(z, 1, 0.25, 8.0, 16.5, smooth=True))
    wob = m.ramp(m.noise(0.11, 3, 0.55, vec=m.vec(x, 3.0, z)), 0.45, 1.25, 0.3, 0.7)
    on = m.node("ShaderNodeValue", name="on", label="on")
    on.outputs[0].default_value = 0.0
    e = m.node("ShaderNodeEmission")
    m.put(e.inputs[0], (0.84, 0.93, 1.0))
    m.put(e.inputs[1], m.mul(m.mul(m.mul(bay, high), wob), on.outputs[0]))
    m.surface(e.outputs[0])
    mat = m.done()
    mat.cycles.emission_sampling = "NONE"
    me = L.mesh_from("panes", [(-52, 0, 0.4), (-52, 0, 17.0), (52, 0, 17.0), (52, 0, 0.4)], [(0, 1, 2, 3)], None, False, [mat])
    o = L.obj("panes", me, c)
    o.location = (0, H.SOUTH_Y + 0.06, 0)
    o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = o.visible_volume_scatter = False
    return o


def glazed(o):
    """Only the tiles of the white hall see it."""
    g = bpy.data.collections.new("glazed")
    for n in ("storm", "storm.src"):
        q = bpy.data.objects.get(n)
        if q is not None:
            g.objects.link(q)
    o.light_linking.receiver_collection = g


_rig = None


def rig(hall):
    global _rig
    if _rig is None or _rig.hall is not hall:
        _rig = Rig(hall)
    return _rig


# --------------------------------------------------------------------------
# where the light gets in: exact, for the shafts in the air
# --------------------------------------------------------------------------
def gate(hall, d, soft=0.6):
    """P -> 0..1: does light from direction d reach P between the louvres? (soft: degrees across the disc)"""
    d = np.asarray(d, np.float32)
    a = np.radians(hall.blade_deg)
    h = 0.525 * hall.blade_w
    half = np.abs(h * (np.cos(a) + np.sin(a) * d[0] / d[2])).astype(np.float32)
    x0, w, n = hall.blade_x[0], hall.blade_w, len(a)
    pen = math.radians(soft)

    def g(P):
        u = np.maximum(H.ROOF - P[..., 2], 0.0) / d[2]
        x = P[..., 0] + d[0] * u
        y = P[..., 1] + d[1] * u
        i = np.clip(np.round((x - x0) / w).astype(np.int32), 0, n - 1)
        out = np.ones_like(x)
        e = 0.03 + u * pen
        for j in (-1, 0, 1):
            k = np.clip(i + j, 0, n - 1)
            f = np.abs(x - (x0 + k * w)) - half[k]
            v = np.clip(f / e + 0.5, 0, 1)
            out = out * v * v * (3 - 2 * v)
        out = np.where((y > H.WALL_Y - 44) & (y < H.WALL_Y) & (np.abs(x) < 53), out, 0)
        return np.where(P[..., 2] < H.ROOF, out, 0).astype(np.float32)

    return g


# --------------------------------------------------------------------------
# the sun, through the evening: it comes back up as the clock goes back
# --------------------------------------------------------------------------
WARM = [(88.8, (1.0, 0.62, 0.34)), (92.6, (1.0, 0.80, 0.58)), (97.4, (1.0, 0.85, 0.67)), (131.0, (1.0, 0.87, 0.71)), (141.0, (1.0, 0.87, 0.71)), (149.0, (1.0, 0.79, 0.54)), (154.0, (1.0, 0.70, 0.40))]


def sun_rgb(t):
    T = [k[0] for k in WARM]
    return tuple(float(np.interp(t, T, [k[1][i] for k in WARM])) for i in range(3))


OPEN = (1, 1, 1, 1, 1, 0, 0, 0, 0, 0)     # which louvres stand open, out from the middle


SWING = L.K("yswing", 0.30)       # how much the lean of the light changes in the year (0.98 of its height across, in December)


def year_span():
    import newline as NL

    return NL.B["year"][0] - 0.35, NL.B["year"][1] + 0.40


def year_at(t):
    """The year in the new hall: (how far the sun has gone, 0 December .. 1 June .. 0 December; how fast time runs, 0..1)."""
    a, b = year_span()
    if not a < t < b:
        return 0.0, 0.0
    # (While days go by in every frame, the sun is not in one place but in many: its light is soft.)
    return 0.5 - 0.5 * math.cos(2 * math.pi * (t - a) / (b - a)), s5(t, a, a + 1.0) * (1 - s5(t, b - 1.15, b))


def _from(d):
    """The same light, seen from the side across the hall, but come over the wall (sunp > 0) or along it (about 0) instead of over the lens."""
    p = L.K("sunp", -9.0)
    if p <= -9:
        return d
    q = d[0] / d[2] * L.K("sunq", 1.0)
    n = math.sqrt(q * q + p * p + 1)
    return (q / n, p / n, 1 / n)


# The night in the new hall (3:12 in the morning) and the day after it. The sun goes down as it gets dark and comes up as it gets
# light: slowly where it can be seen, quickly in the dark, redder the lower it stands. (Before, every shadow stood still while the
# light was turned down and up; and the next day's sun, six degrees further round, was there from one picture to the next.)
FALL, RISE = (113.6, 114.7), (118.0, 116.9)      # where it stands as by day, and where it is as low as it goes


def low_at(t):
    """0..1: how far down the sun is, that night."""
    a, b = FALL if t < 115.8 else RISE
    return min(max((t - a) / (b - a), 0.0), 1.0) ** L.K("low.p", 2.0)


def day_sun(t):
    """Where the sun stands in the new hall's days: degrees round, degrees up. (Without that night, and the year.)"""
    if t < 115.8:
        return 60.0, 31.0
    k = s5(t, 117.0, 131.0)                  # the days that follow: a little higher, further round
    return lerp(66, 50, k), lerp(33, 38, k)


def sun_at(t):
    """(towards the sun, its colour, strength)"""
    if t < 98:
        k = s5(t, 88.8, 97.4)
        az, el, kel, e = lerp(80, 60, k), lerp(22, 31, k), lerp(2700, 4300, k), SUN_E * s5(t, 89.2, 92.2)
    elif t < 118:
        (az, el), e, u = day_sun(t), SUN_E, low_at(t)
        if u > 0:
            a, b = math.radians(az + L.K("low.az", 8.0) * u), math.radians(el - L.K("low.el", 15.0) * u)
            red = tuple(lerp(np.array(sun_rgb(t)), np.array((1.0, 0.62, 0.34)), L.K("low.red", 0.8) * u))
            return _from((-math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))), red, e
    elif t < 142.0:
        (az, el), e = day_sun(t), SUN_E
        # And the year (tree.py): over and back once, as the sun really goes. High in December; low, gold and
        # straight on in June. (The light goes over the wall evenly, and is soft while it goes.)
        u, _ = year_at(t)
        if u > 0:
            el = 38 - 11 * u
            az = math.degrees(math.asin((0.980 - SWING * u) * math.tan(math.radians(el))))
            e = SUN_E * (1 - 0.05 * u)
            gold = tuple(lerp(np.array(sun_rgb(t)), np.array((1.0, 0.80, 0.55)), u))
            a, b = math.radians(az), math.radians(el)
            return _from((-math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))), gold, e
    else:
        k = s5(t, 141.85, 151.85)            # (its edge is at the person's feet at 148.8, at their head as they press the lamp)
        az, el, kel, e = lerp(50, 64, k), lerp(38, 24, k), lerp(4700, 3500, k), SUN_E * (1 - 0.27 * k) * (1 - s5(t, 150.0, L.K("sun.out", 150.78)))      # (it goes with the lamp, and is gone before the door shows a line of light: never two)
    a, b = math.radians(az), math.radians(el)
    return _from((-math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))), sun_rgb(t), e


# By night a few louvres hang open and the rest are shut: the moon comes in as a dozen
# bold blades, each on something that matters. (roof x, half its width, how wide it stands open)
BLADES = [(-46.0, 1.6, 1.0), (-37.6, 2.4, 1.0), (-28.0, 0.8, 0.8), (-18.2, 1.6, 1.0), (-10.4, 2.4, 1.0), (-3.8, 0.8, 0.9), (1.7, 0.8, 0.9), (7.2, 0.8, 0.9), (16.6, 1.7, 1.0), (26.5, 0.8, 0.8), (35.0, 1.6, 1.0), (46.0, 1.6, 0.9)]


def night_blades(x):
    """Degrees each louvre stands open by night."""
    k = np.zeros(len(x))
    for c, h, o in BLADES:
        k = np.maximum(k, o * np.clip((h + 0.76 - np.abs(x - c)) / 0.4, 0, 1))
    rng = np.random.default_rng(6)
    return 3.0 + 11.0 * (rng.random(len(x)) < 0.22) * (k <= 0) + 52.0 * k


LAMP_K = np.ones(len(H.LAMPS))
LAMP_K[-1] = 0.42        # (the one over the heap hangs close)


WANDER = (129.85, 132.0)        # when the bands of sun go over from the sheets to the tree


def roof_at(t, bx, sd, dark=0.0):
    """How far each louvre is turned, in degrees: 0 shut; `edge` is on edge to the sun, wide open."""
    n = len(bx)
    pat = np.array(OPEN, float)[np.arange(n) % len(OPEN)]
    edge = math.degrees(math.atan2(sd[2], -sd[0]))
    # Over the tree the roof goes with the sun: whichever louvres it has to be, it stands in the
    # light. While the story is there, the wall to its left (the bubble, the words) is in the shade.
    # (In the year the louvres keep still, or every edge of the light would go in jumps: the light
    # wanders, and over the tree they stand open as far as it goes.)
    # (And after it they stay as they are: the sun goes down, and one edge of its light climbs up over the person,
    # from the feet to the head, as they turn to the lamp.)
    q = -0.980 if t > 131 else sd[0] / sd[2]
    if FALL[0] < t < RISE[0]:
        # (That night it goes without them: which of them stand open stays as it is, and is the next day's by the time it is up.)
        q0, q1 = (-math.sin(math.radians(a)) / math.tan(math.radians(b)) for a, b in (day_sun(FALL[0]), day_sun(RISE[0])))
        q = lerp(q0, q1, s5(t, RISE[1], RISE[0]))
    x = bx - (28.5 + q * (H.ROOF - 8.6))            # (from the middle of the crown, along the light)
    gap = lambda a, b: np.clip((np.minimum(x - a, b - x) + 0.76) / 1.3, 0, 1)
    pat = np.maximum(pat, gap(-8.6, 6.0))
    # (The new hall's first light goes to the person: two louvres more stand open. The sun is still coming
    # round as they get up, so the edge of the light runs down over them, from the head to the feet, and
    # comes to rest on the floor where they stand: their lit side before shade, their shaded side before light.)
    k = 1 - s5(t, 99.6, 101.8)
    if k > 0:
        a, b = L.K("first", (-25.9, -21.0))
        pat = np.maximum(pat, k * np.clip((np.minimum(bx - a, b - bx) + 0.76) / 1.3, 0, 1))
    # (Between the sheets and the tree the bands of sun go over to the right with the lens: every edge of light wanders, louvre
    # after louvre, once "Paid online" has been read. All of them turned at once before, and for a second light came through every gap.)
    k = s5(t, *WANDER)
    if 0 < k < 1:
        c = 28.5 + q * (H.ROOF - 8.6)
        pat = np.zeros(n)
        for a0, b0, a1, b1 in ((-53.2, -45.6, -71.3, -61.3), (-38.0, -30.4, -55.5, -50.3), (-22.8, -15.2, -34.0, -26.0), (-7.6, 0.0, -15.0, -12.6), (7.6, 30.4, -8.6, 6.0), (38.0, 45.6, 22.0, 40.0), (14.26 + c, 12.74 + c, 12.0, 15.0)):
            pat = np.maximum(pat, gap(lerp(a0 - c, a1, k), lerp(b0 - c, b1, k)))
    elif k >= 1:
        want = np.zeros(n)
        a, b = (year_span()[i] for i in (0, 1))
        # (The narrow one, a blade of sun on the wall beside the review, goes with the year: on the way back to the
        # person the camera swings past that wall, and there should be one edge of light on it, not four.)
        blade = ((-15.0, -12.6),) if t < (a + b) / 2 else ()
        for q0, q1 in ((-71.3, -61.3), (-55.5, -50.3), (-34.0, -26.0), (-8.6, 6.0), (12.0, 15.0), (22.0, 40.0)) + blade:
            want = np.maximum(want, gap(q0, q1))
        w = s5(t, a, a + 1.3) * (1 - s5(t, b - 1.3, b))
        far = SWING * (H.ROOF - 8.6)
        want = lerp(want, np.maximum(np.where((np.abs(x - 6 - far / 2) < 9) | (np.abs(x + 13.8) < 3), 0, want), np.maximum(gap(-8.6, 6.0 + far), gap(22.0, 40.0))), w)
        pat = want
    go = np.clip((t - (87.7 + 0.030 * np.abs(bx))) / 1.5, 0, 1)
    go = go * go * (3 - 2 * go)
    if dark > 0:
        edge = lerp(edge, 24.0, dark)
    return night_blades(bx) * (1 - go) + go * (2.0 + (edge - 2.0) * pat * pat * (3 - 2 * pat))


def lamps_at(t):
    """Each lamp's brightness, and how far it has been drawn up."""
    v, up = _lamps(t)
    v, up = v * LAMP_K, up.copy()
    # (The second one, by the way in, would hang behind the words about the slow page: it goes up
    # while it is out of the picture, and burns brighter by what it is further away.)
    k = s5(t, 13.0, 15.2)
    up[1] = max(up[1], 3.6 * k)
    v[1] *= 1 + 1.9 * k
    # (And the two that would pass behind the words about the night: up while the camera looks at the phone,
    # down again while it is at the tray.)
    k = s5(t, 27.1, 29.7) * (1 - s5(t, 41.6, 44.6))
    up[2] = max(up[2], 3.0 * k)
    v[2] *= 1 + 1.1 * k
    up[3] = max(up[3], 7.6 * k)
    v[3] *= 1 + 2.4 * k
    return v, up


def _lamps(t):
    X = np.array([l[0] for l in H.LAMPS])
    n = len(X)
    if t < 82.0:
        return np.ones(n), np.zeros(n)
    # From the far ends in, one by one.
    order = np.argsort(np.argsort(-np.abs(X)))
    off = 82.0 + 2.5 * (order / (n - 1)) ** 0.9
    k = np.clip((t - off) / 0.30, 0, 1)
    v = np.where(k <= 0, 1.0, (1 - k) ** 2.2)        # (a filament: most of it at once, then the last)
    far = np.abs(X) / 45.0
    up = np.array([13.5 * s5(t, max(o + 0.5, 86.6 + 0.5 * f), max(o + 0.5, 86.6 + 0.5 * f) + 2.4) for o, f in zip(off, far)])
    # The one over the person stays with them; then it is drawn up through the storm, still lit.
    i = int(np.argmin(np.abs(X)))
    v[i] = (1.0 + 0.6 * ss(t, 87.4, 88.6)) * (1 - ss(t, 89.7, 90.35))
    up[i] = 13.5 * s5(t, 87.9, 90.7)
    return v, up


def night_at(t):
    """0..1: 3:12 in the morning, in the new hall."""
    return s5(t, 113.6, 114.7) * (1 - s5(t, 116.9, 118.2))


def at(t, w):
    """The light at t: (grade, sun for the air, air)."""
    h = w.hall
    r = rig(h)
    day = s5(t, 88.8, 93.6)                     # how far it has gone from night to day
    dark = night_at(t)
    # --- lamps -----------------------------------------------------------------
    v, up = lamps_at(t)
    h.light_lamps(v)
    h.raise_lamps(up)
    h.lampc.hide_render = t > 92
    w.board.lit(1.0 if t < 88 else lerp(1.0, 0.16, day) + 0.20 * dark)
    # --- the moon: through the one long night it goes over ----------------------
    k = float(TM._night(t)) if t < 44 else (1.0 - min(1.0, max(0.0, (t - 58) / 8.0)))
    a = math.radians(-34 * math.sin(math.pi * k) * (1 if t < 44 else 0))
    d = MOON
    m = (d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2])
    moon = 1.0 - ss(t, 90.2, 92.4) if t < 100 else 0.62 * dark
    r.aim(r.moon, m)
    # (With the lamps out the eye opens up: the moonlight is all there is.)
    wide = ss(t, 82.4, 85.4) * (1 - ss(t, 90.6, 92.4))
    storm = ss(t, 87.4, 88.6) * (1 - ss(t, 91.0, 92.6))
    # (From nine in the morning until the deck is paid for it is a pale, dusty day outside: the same thin blades, white.)
    am = morning(t)
    mc = np.array(L.kelvin(7800)) * (1 - am) + np.array(L.kelvin(L.K("am.k", 6200.0))) * am
    r.moon.data.color = tuple(mc * (1 - dark) + np.array((0.40, 0.58, 1.0)) * dark)
    r.moon.data.energy = 2.6 * moon * (1 + 0.9 * wide + 1.6 * storm) * (1 + L.K("am.sun", 1.1) * am)
    r.mwall.data.energy = 700 * moon * (1 + 0.5 * wide + 2.0 * storm) * (1 + L.K("am.fill", 0.9) * am)
    r.mback.data.energy = 900 * moon * (1 + 1.2 * wide + 2.0 * storm) * (1 + L.K("am.fill", 0.9) * am)
    for o, kel in ((r.mwall, 8600), (r.mback, 8200)):
        o.data.color = tuple(np.array(L.kelvin(kel)) * (1 - am) + np.array(L.kelvin(6400)) * am)
    for o in (r.moon, r.mwall, r.mback):
        o.hide_render = moon < 1e-3
    k = ss(t, 29.7, 30.4) * (1 - ss(t, 31.7, 32.5))
    r.fill.hide_render = k < 1e-3
    if k >= 1e-3:
        import sam

        p = np.asarray(sam.at(t)[0], float)
        r.fill.location = p + (-0.8, -2.7, 1.1)
        L.aim(r.fill, p)
        r.fill.data.energy = 60.0 * k
    k = ss(t, 88.8, 89.6) * (1 - ss(t, 90.5, 91.15))       # (gone before the new floor comes round them)
    r.key.data.energy = 30000.0 * k
    r.key.hide_render = k < 1e-3
    # --- the louvres: night, a crack; then they open, from the middle out --------------
    sd, warm, e = sun_at(t)
    h.open_roof(roof_at(t, h.blade_x, sd, dark))
    # --- the sun -------------------------------------------------------------------------
    e = e * (1 - dark)
    r.aim(r.sun, sd)
    r.sun.data.energy = e
    r.sun.data.color = warm
    disc = L.K("sunang", 0.75) + 4.0 * year_at(t)[1]
    r.sun.data.angle = math.radians(disc)
    r.sun.hide_render = e < 0.01
    late = s5(t, 149.0, 155.0)
    r.sky.data.energy = L.K("sky", 5400.0) * day * (1 - dark) * (1 - 0.58 * late) + 60.0 * dark
    r.sky.data.color = tuple(lerp(np.array((0.54, 0.76, 1.0)), np.array((0.42, 0.62, 1.0)), dark))
    r.sky.hide_render = r.sky.data.energy < 0.5
    r.sky.visible_glossy = bool(L.K("skygl", 0.0))
    if r.panes is not None:
        if r.panes.light_linking.receiver_collection is None:
            glazed(r.panes)
        k = L.K("panes", 0.0) * ss(t, 95.0, 98.5) * (1 - dark) * (1 - 0.82 * late)
        r.panes.hide_render = k < 1e-3
        r.panes.data.materials[0].node_tree.nodes["on"].outputs[0].default_value = k
    q = day * (1 - dark)
    lo = np.array((0.035, 0.05, 0.085)) * (1 - q) + np.array((0.60, 0.50, 0.42)) * q
    hi = np.array((0.035, 0.05, 0.085)) * (1 - q) + np.array((0.50, 0.68, 1.0)) * q
    r.sky_is(tuple(lo * (1 - am) + np.array((0.075, 0.080, 0.088)) * am), tuple(hi * (1 - am) + np.array((0.075, 0.082, 0.094)) * am), lerp(0.10, L.K("bg", 1.4) * (1 - 0.45 * late), q))
    if 88 < t < 97:
        h.fog(s5(t, 90.7, 91.9), (0.62, 0.78, 1.0), 0.012 + 0.20 * q)
    # --- the finishes ------------------------------------------------------------------------
    M.turn(ss(t, 89.6, 95.2) if t < 100 else 1.0)
    M.shed(ss(t, 87.2, 89.4))
    if w.evening:
        w.evening.cut_floor()
    # --- the air ------------------------------------------------------------------------------
    g = grade_at(t)
    air = dict(sigma=lerp(0.010, L.K("dair", 0.0032), day), ambient=tuple(lerp(np.array((0.006, 0.009, 0.015)), np.array((0.0055, 0.006, 0.0078)), q)))
    # (The sun's and the moon's, each as strong as it is: one goes as the other comes.)
    shaft = []
    if e > 0.02:
        shaft.append(dict(dir=tuple(sd), rgb=warm, power=e / SUN_E * lerp(0.50, L.K("dshaft", 0.11), ss(t, 93.0, 98.0)), gate=gate(h, sd, disc)))
    if r.moon.data.energy > 0.02:
        shaft.append(dict(dir=tuple(m), rgb=tuple(mc), power=0.014 * r.moon.data.energy * (1 + 1.6 * wide), gate=gate(h, m, 0.55)))
    ev = w.evening
    if ev.k > 0.001:
        beam = dict(dir=tuple(ev.sun_d), rgb=(1.0, 0.72, 0.42), power=0.40 * ev.sun.data.energy / 19.0, gate=ev.gate())
        shaft.append(beam)
    return g, shaft, air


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
            ax = l["e"].matrix_world.to_3x3() @ bpy_vec((0, 0, -1))
            out.append(dict(pos=tuple(m), axis=tuple(ax), rgb=l["pool"].color[:], power=p / 1900 * 3.0, half=57, soft=3.2))
    return out


def bpy_vec(v):
    from mathutils import Vector

    return Vector(v)


# --------------------------------------------------------------------------
# single stills, for the tests
# --------------------------------------------------------------------------
def night(hall, board, lamps=1.0, moon=1.0):
    r = rig(hall)
    hall.light_lamps(lamps)
    board.lit(1.0)
    r.sky_is((0.035, 0.05, 0.085), (0.035, 0.05, 0.085), 0.10 * moon)
    hall.open_roof(night_blades(hall.blade_x))
    r.aim(r.moon, MOON)
    r.moon.data.energy = 2.6 * moon
    r.sun.hide_render = r.sky.hide_render = True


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
