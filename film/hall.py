"""
THE HALL: one room for the whole film. By night the roof is shut and a few
lamps hang over the line; at the turn its louvres open and it is evening
sunlight. A split-flap board hangs over a great door in the back wall; what
the door opens on is how the film ends.
"""
import math
import os

import bpy
import numpy as np

import lib as L
import mats as M
from lib import Rx, Ry, Rz, S, T

# --- where things are (metres) ----------------------------------------------
DECK = 0.9  # the raised deck the line stands on
DECK_Y = (-4.2, 2.6)
DECK_X1 = 24.5  # and where it ends: the broken end of the line hangs past it
LINE_Y = 0.75
BELT_Z = 2.2
WALL_Y = 15.0
ROOF = 19.0
X0, X1 = -58.0, 58.0
BAY = 7.6
DOOR_W, DOOR_H = 8.4, 8.6

SOUTH_Y = -29.4

LAMPS = [(-44.0, 6.6), (-36.5, 6.6), (-16.4, 6.6), (-10.9, 6.6), (-8.4, 12.0), (-5.4, 6.6), (0.0, 7.5), (5.4, 6.6), (10.9, 6.6), (16.4, 6.6), (22.0, 6.6), (28.5, 8.6)]


class Hall:
    def __init__(self):
        self.c = L.collection("hall")
        self.floor_and_deck()
        self.wall()
        self.columns()
        self.roof()
        self.door()
        self.lamps()

    # ------------------------------------------------------------------
    def floor_and_deck(self):
        c = self.c
        f = L.obj("floor", L.box("floor", X1 - X0, 60, 0.2, mats=[M.floor()]), L.collection("oldfloor", c))
        f.location = (0, -12, -0.1)
        self.floor = f
        d = L.collection("deck", c)
        self.deck = d
        y0, y1 = DECK_Y
        xl, xc = DECK_X1 - X0, (DECK_X1 + X0) / 2
        L.obj("deck.top", L.box("deck.top", xl, y1 - y0, 0.1, 0.012, 2, [M.planks()]), d).location = (xc, (y0 + y1) / 2, DECK - 0.05)
        lac, brass = M.lacquer(), M.brass()
        # The front: riveted plate between posts, an angle iron along the lip.
        for y, sgn in ((y0, -1), (y1, 1)):
            L.obj("deck.skirt", L.box("deck.skirt", xl, 0.05, DECK - 0.1, 0, 1, [M.plate()]), d).location = (xc, y + 0.03 * -sgn, (DECK - 0.1) / 2)
            L.obj("deck.lip", L.box("deck.lip", xl, 0.09, 0.15, 0.012, 2, [lac]), d).location = (xc, y, DECK - 0.055)
            L.obj("deck.foot", L.box("deck.foot", xl, 0.14, 0.12, 0.012, 2, [lac]), d).location = (xc, y, 0.06)
        L.obj("deck.end", L.box("deck.end", 0.09, y1 - y0, DECK, 0.012, 2, [lac]), d).location = (DECK_X1, (y0 + y1) / 2, DECK / 2)
        n = int(xl / 1.9)
        xs = X0 + 0.95 + np.arange(n) * 1.9
        post = L.join("post", [(L.box("p", 0.16, 0.06, DECK - 0.2, 0.012, 2), T(0, 0, 0)), (L.box("r", 0.05, 0.12, DECK - 0.26, 0.01, 2), T(0, -0.05, 0))])
        post.materials.append(lac)
        cp = L.Copies("deck.posts", post, n, d)
        cp.set(pos=np.stack([xs, np.full(n, y0 - 0.04), np.full(n, (DECK - 0.1) / 2)], 1), rot=np.tile([1.0, 0, 0, 0], (n, 1)))
        riv = [(x + s, y0 - 0.075, z) for x in xs for s in (-0.055, 0.055) for z in (0.2, 0.36, 0.52, 0.68)]
        riv += [(x, y0 - 0.047, DECK - 0.055) for x in np.arange(X0 + 0.3, DECK_X1, 0.38)]
        L.bolts("deck.rivets", riv, 0.017, 0.012, "-Y", lac, d, hexed=False)

    def fog(self, k, rgb, e):
        """How far the shade has closed over the pit (0..1), its colour and strength."""
        c, s, f = self.mist
        c.default_value, s.default_value, f.default_value = (*rgb, 1), float(e), float(k)

    # ------------------------------------------------------------------
    def wall(self):
        c = self.c
        m = M.wall()
        h = ROOF + 1
        side = (X1 - X0 - DOOR_W) / 2
        o = L.obj("wall.south", L.box("wall.south", X1 - X0, 0.5, h, mats=[m]), c)
        o.location = (0, SOUTH_Y - 0.25, h / 2)
        # Under the old floor: the pit it goes down into (built, but never seen, until it does).
        p = L.collection("pit", c)
        self.pit = p
        pm = M.wall("pitwall", 0.86, False)
        for nme, sx, sy, x, y in (("n", X1 - X0, 0.5, 0, WALL_Y + 0.25), ("s", X1 - X0, 0.5, 0, SOUTH_Y - 0.25), ("e", 0.5, 46, X1, -7), ("w", 0.5, 46, X0, -7)):
            L.obj("pit." + nme, L.box("pit." + nme, sx, sy, 20, mats=[pm]), p).location = (x, y, -10.02)
        # What the person stands on: a round of the old deck, on one column. It stays, when
        # everything else has gone: a plate of its wood with a brass edge, in the white floor.
        import storm as ST

        ix, iy, ir = ST.ISLE
        im, self.oak = M.isle()
        q = self.isle = L.collection("isle", c)
        isl = L.lathe("island", [(1e-3, 0.0), (ir - 0.012, 0.0), (ir - 0.012, -0.005), (1e-3, -0.005)], 128, mats=[im], smooth=False)
        rim = L.lathe("islerim", [(ir - 0.012, -0.005), (ir - 0.012, 0.0008), (ir - 0.0105, 0.0018), (ir - 0.0015, 0.0018), (ir, 0.0004), (ir, -0.005), (ir - 0.012, -0.005)], 160, mats=[M.brass("islebrass", 0.9)])
        for me in (isl, rim):
            o = L.obj(me.name, me, q)
            o.location = (ix, iy, DECK)
        drum = L.lathe("islanddrum", [(ir - 0.03, -0.012), (ir - 0.03, -0.05), (ir - 0.10, -0.09), (0.42, -0.20), (0.30, -0.42), (0.30, -20.0)], 96, mats=[M.lacquer()])
        L.obj("islanddrum", drum, p).location = (ix, iy, DECK)
        # What the pit fills with once everything is down in it: a soft shade, wall to wall, so
        # the gaps between the tiles go from night to evening with everything else.
        fm = L.Mat("mist")
        em, tr, mx = fm.node("ShaderNodeEmission"), fm.node("ShaderNodeBsdfTransparent"), fm.node("ShaderNodeMixShader")
        self.mist = em.inputs[0], em.inputs[1], mx.inputs[0]
        fm.nt.links.new(tr.outputs[0], mx.inputs[1])
        fm.nt.links.new(em.outputs[0], mx.inputs[2])
        fm.surface(mx.outputs[0])
        L.obj("mist", L.box("mist", X1 - X0, WALL_Y - SOUTH_Y, 0.02, 0, 1, [fm.done()]), p).location = (0, (WALL_Y + SOUTH_Y) / 2, -5.6)
        q.hide_render = True
        p.hide_render = True
        for s in (-1, 1):
            o = L.obj("wall", L.box("wall", side, 0.5, h, mats=[m]), c)
            o.location = (s * (DOOR_W / 2 + side / 2), WALL_Y + 0.25, h / 2)
        o = L.obj("wall.over", L.box("wall.over", DOOR_W, 0.5, h - DOOR_H, mats=[m]), c)
        o.location = (0, WALL_Y + 0.25, DOOR_H + (h - DOOR_H) / 2)
        for x in (X0, X1):
            o = L.obj("wall.end", L.box("wall.end", 0.5, 60, h, mats=[m]), c)
            o.location = (x, -12, h / 2)

    # ------------------------------------------------------------------
    def columns(self):
        """Laced steel columns: two channels held together by riveted diagonals."""
        c = L.collection("columns", self.c)
        self.cols = c
        lac = M.lacquer("column", (0.010, 0.0105, 0.012), 0.22, 0.3, False, True)
        H = 13.6
        ch = [(-0.05, -0.17), (0.05, -0.17), (0.05, -0.145), (-0.026, -0.145), (-0.026, 0.145), (0.05, 0.145), (0.05, 0.17), (-0.05, 0.17)]
        chan = L.extrude("chan", ch, H, 0.004, 1, axis="Z")
        parts = [(chan, T(-0.24, 0, H / 2)), (chan, T(0.24, 0, H / 2) @ Rz(180))]
        step = 0.52
        k = int((H - 1.6) / step)
        bar = L.box("bar", 0.075, 0.014, math.hypot(0.44, step) + 0.07, 0.004, 1)
        a = math.degrees(math.atan2(0.44, step))
        for i in range(k):
            z = 0.9 + (i + 0.5) * step
            for y, q in ((-0.178, 1), (0.178, -1)):
                parts.append((bar, T(0, y, z) @ Ry(a if (i % 2 == 0) == (q > 0) else -a)))
        parts += [(L.box("base", 0.95, 0.75, 0.09, 0.012, 2), T(0, 0, 0.045)), (L.box("gus", 0.62, 0.42, 0.7, 0.01, 2), T(0, 0, 0.42)), (L.box("cap", 0.95, 0.7, 0.12, 0.012, 2), T(0, 0, H + 0.06)),
                  (L.box("gus2", 0.62, 0.42, 0.6, 0.01, 2), T(0, 0, H - 0.3))]
        col = L.join("column", parts)
        col.materials.clear()
        col.materials.append(lac)
        xs = [s * (BAY * (i + 0.5) + 0.9) for i in range(7) for s in (-1, 1)]
        n = len(xs)
        cp = L.Copies("cols", col, n, c)
        cp.set(pos=np.stack([xs, np.full(n, WALL_Y - 1.1), np.zeros(n)], 1), rot=np.tile([1.0, 0, 0, 0], (n, 1)))
        riv = [(x + sx, WALL_Y - 1.1 - 0.187, 0.9 + i * step) for x in xs for i in range(k + 1) for sx in (-0.24, 0.24)]
        L.bolts("cols.rivets", riv, 0.02, 0.014, "-Y", lac, c, hexed=False)
        # The crane's runway along the top of them.
        I = [(-0.2, -0.45), (0.2, -0.45), (0.2, -0.41), (0.02, -0.39), (0.02, 0.39), (0.2, 0.41), (0.2, 0.45), (-0.2, 0.45), (-0.2, 0.41), (-0.02, 0.39), (-0.02, -0.39), (-0.2, -0.41)]
        beam = L.extrude("beam", I, X1 - X0, 0.004, 1, axis="X", mats=[lac])
        L.obj("runway", beam, c).location = (0, WALL_Y - 1.1, H + 0.57)
        L.obj("rail", L.box("rail", X1 - X0, 0.07, 0.09, 0.01, 2, [M.steel()]), c).location = (0, WALL_Y - 1.1, H + 1.07)

    # ------------------------------------------------------------------
    def roof(self):
        """Trusses across, and between them long louvres that turn to let the evening in."""
        c = L.collection("roof", self.c)
        lac = M.lacquer("column", (0.010, 0.0105, 0.012), 0.22, 0.3, False, True)
        depth = 44.0
        yc = WALL_Y - depth / 2
        z0, z1 = ROOF - 2.4, ROOF - 0.5
        parts = [(L.box("ch", 0.16, depth, 0.2, 0.012, 1), T(0, yc, z0)), (L.box("ch", 0.16, depth, 0.2, 0.012, 1), T(0, yc, z1))]
        k = 14
        for i in range(k):
            y = WALL_Y - depth * (i + 0.5) / k
            hy = depth / k / 2
            ln = math.hypot(hy * 2, z1 - z0)
            a = math.degrees(math.atan2(hy * 2, z1 - z0))
            parts.append((L.box("d", 0.09, 0.1, ln, 0.008, 1), T(0, y, (z0 + z1) / 2) @ Rx(a if i % 2 else -a)))
        tr = L.join("truss", parts)
        tr.materials.clear()
        tr.materials.append(lac)
        xs = np.array([s * (BAY * (i + 0.5) + 0.9) for i in range(7) for s in (-1, 1)])  # over the columns
        cp = L.Copies("trusses", tr, len(xs), c)
        cp.set(pos=np.stack([xs, np.zeros(len(xs)), np.zeros(len(xs))], 1), rot=np.tile([1.0, 0, 0, 0], (len(xs), 1)))
        # The louvres: five blades a bay, each the depth of the hall.
        self.blade_w = BAY / 5
        prof = [(-0.5, 0.0), (-0.42, 0.05), (0.0, 0.085), (0.42, 0.05), (0.5, 0.0), (0.42, -0.012), (-0.42, -0.012)]
        prof = [(x * self.blade_w * 1.05, z) for x, z in prof]
        blade = L.extrude("blade", prof, depth, 0.004, 1, axis="Y", mats=[M.lacquer("blade", (0.02, 0.02, 0.022), 0.2, 0.7, True, "timber")])
        xs = np.arange(-7 * 5, 7 * 5) * self.blade_w + self.blade_w / 2
        self.blade_x = xs
        self.blades = L.Copies("louvres", blade, len(xs), c)
        self.blades.set(id=np.arange(len(xs)))
        self.blade_y = yc
        self.open_roof(np.zeros(len(xs)))

    def open_roof(self, deg):
        """Turn the louvres: degrees for each blade (0 shut, 90 on edge)."""
        n = len(self.blade_x)
        self.blade_deg = np.broadcast_to(np.asarray(deg, float), (n,)).copy()
        a = np.radians(np.broadcast_to(np.asarray(deg, float), (n,)))
        q = np.stack([np.cos(a / 2), np.zeros(n), np.sin(a / 2), np.zeros(n)], 1)
        self.blades.set(pos=np.stack([self.blade_x, np.full(n, self.blade_y), np.full(n, ROOF)], 1), rot=q)

    # ------------------------------------------------------------------
    def door(self):
        """Two leaves of riveted plate, taller than a house, on rollers."""
        c = L.collection("door", self.c)
        lac = M.lacquer("doorframe", (0.010, 0.010, 0.012), 0.5, 0.5, True, "upright" if L.K("door.frame", 0.0) else True)
        w, h = DOOR_W / 2, DOOR_H
        parts = [(L.box("p", w, 0.06, h, 0.006, 1, [M.plate("doorplate", day={0: True, 1: "upright", 2: "limed"}[int(L.K("door.wood", 2.0))])]), T(0, 0, h / 2))]
        for x in (-w / 2 + 0.14, 0.0, w / 2 - 0.14):
            parts.append((L.box("st", 0.24, 0.12, h, 0.014, 2, [lac]), T(x, -0.05, h / 2)))
        for z in (0.16, h * 0.27, h * 0.5, h * 0.75, h - 0.16):
            parts.append((L.box("rl", w, 0.1, 0.22, 0.014, 2, [lac]), T(0, -0.045, z)))
        leaf = L.join("leaf", parts)
        riv = []
        for x in (-w / 2 + 0.07, -w / 2 + 0.21, -0.07, 0.07, w / 2 - 0.21, w / 2 - 0.07):
            for z in np.arange(0.12, h, 0.24):
                riv.append((x, -0.112, z))
        rv = L.lathe("rivet", [(1e-4, 0.018), (0.012, 0.016), (0.022, 0.008), (0.025, 0)], 12)
        rv.transform(Rx(90))
        rv.materials.append(lac)
        self.leaves = []
        for s in (-1, 1):
            o = L.obj("leaf", leaf, c)
            r = L.Copies("leaf.rivets", rv, len(riv), c)
            r.set(pos=riv, rot=np.tile([1.0, 0, 0, 0], (len(riv), 1)))
            r.ob.parent = o
            self.leaves.append(o)
        # The surround: a heavy frame and the track it hangs from.
        for s in (-1, 1):
            L.obj("jamb", L.box("jamb", 0.42, 0.5, h + 0.3, 0.02, 2, [lac]), c).location = (s * (DOOR_W / 2 + 0.2), WALL_Y - 0.05, (h + 0.3) / 2)
        L.obj("head", L.box("head", DOOR_W + 0.84, 0.55, 0.5, 0.02, 2, [lac]), c).location = (0, WALL_Y - 0.06, h + 0.23)      # (2 cm lower than the wall over it: two faces in one place come out black)
        self.open_door(0)

    def open_door(self, k):
        """0 shut, 1 the leaves rolled back into the wall."""
        for s, o in zip((-1, 1), self.leaves):
            o.location = (s * (DOOR_W / 4 + k * (DOOR_W / 2 + 0.1)), WALL_Y - 0.02 + (0.12 if k else 0) * 0, 0.02)

    # ------------------------------------------------------------------
    def lamps(self):
        """Deep enamelled shades, black outside and white within, on long flex."""
        c = L.collection("lamps", self.c)
        self.lampc = c
        out = [(0.05, 0.56), (0.075, 0.56), (0.085, 0.54), (0.085, 0.46), (0.115, 0.44), (0.125, 0.40), (0.125, 0.33), (0.16, 0.30), (0.26, 0.265), (0.42, 0.18), (0.545, 0.06), (0.60, -0.06), (0.615, -0.075), (0.61, -0.085)]
        ins = [(0.61, -0.085), (0.59, -0.075), (0.533, 0.05), (0.41, 0.165), (0.25, 0.25), (0.12, 0.285), (1e-3, 0.29)]
        shade = L.join("shade", [(L.lathe("so", out, 72, mats=[M.lacquer("shade", (0.006, 0.009, 0.010), 0.3, 0.7)]), T()), (L.lathe("si", ins, 72, mats=[M.white_enamel()]), T())])
        L.autosmooth(shade, 40)
        collar = L.lathe("collar", [(0.09, 0.47), (0.098, 0.465), (0.098, 0.45), (0.09, 0.445)], 40, mats=[M.brass()])
        bulb = L.lathe("bulb", [(1e-3, -0.055), (0.05, -0.045), (0.085, -0.01), (0.092, 0.03), (0.07, 0.08), (0.036, 0.13), (0.034, 0.2)], 32)
        flex = L.lathe("flex", [(0.008, 0.55), (0.008, 14.0)], 8, mats=[M.lacquer()])
        self.lampo = []
        warm = L.kelvin(3550)
        for i, (x, z) in enumerate(LAMPS):
            e = bpy.data.objects.new(f"lamp{i}", None)
            L.link(e, c)
            e.location = (x, -2.3 if x == 0 else -0.9, z)
            bm = L.glow(f"bulb{i}", L.kelvin(2600), 55.0)
            b = bulb.copy()
            b.materials.append(bm)
            for me in (shade, collar, b, flex):
                o = L.obj(f"lamp{i}.{me.name}", me, c)
                o.parent = e
                if me is b:
                    o.visible_shadow = False
            s = L.light(f"lamp{i}.pool", "SPOT", (0, 0, 0.02), 1900, warm, 0.10, spot=112, blend=0.55, coll=c)
            s.parent = e
            e["z0"] = z
            # (What the shade throws back up on itself and the air round it.)
            g = L.light(f"lamp{i}.fill", "POINT", (0, 0, -0.06), 60, warm, 0.09, coll=c)
            g.parent = e
            self.lampo.append(dict(e=e, bulb=bm, pool=s.data, fill=g.data, x=x, z=z, swing=0.0))

    def light_lamps(self, k):
        """How bright each lamp is (a number, or one for each)."""
        k = np.broadcast_to(np.asarray(k, float), (len(self.lampo),))
        for l, v in zip(self.lampo, k):
            l["pool"].energy = float(1900 * v)
            l["fill"].energy = float(60 * v)
            l["bulb"].node_tree.nodes["Emission"].inputs[1].default_value = float(0.02 + 55 * v)
            hidden = bool(v < 1e-3)
            for o in l["e"].children:
                if o.type == "LIGHT":
                    o.hide_render = hidden

    def raise_lamps(self, up):
        """Drawn up on their flexes, metres each; past the roof they are gone."""
        up = np.broadcast_to(np.asarray(up, float), (len(self.lampo),))
        for l, u in zip(self.lampo, up):
            z = l["z"] + float(u)
            l["e"].location[2] = z
            gone = z > ROOF - 0.8
            for o in l["e"].children:
                if o.type != "LIGHT":
                    o.hide_render = gone

    def flex(self, i, k):
        """How thick one lamp's flex is drawn (0 not at all): out of the way while it would cross a name."""
        o = next(o for o in self.lampo[i]["e"].children if ".flex" in o.name)
        o.scale = (max(k, 1e-3), max(k, 1e-3), 1.0)

    def swing_lamps(self, deg):
        """Swing each on its flex (degrees, along the line)."""
        deg = np.broadcast_to(np.asarray(deg, float), (len(self.lampo),))
        for l, a in zip(self.lampo, deg):
            r = math.radians(a)
            h = ROOF - l["z"]
            l["e"].location = (l["x"] + h * math.sin(r), l["e"].location[1], l["z"] + h * (1 - math.cos(r)))
            l["e"].rotation_euler = (0, -r, 0)


# --------------------------------------------------------------------------
# the board
# --------------------------------------------------------------------------
GLYPHS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:%.',&+-/£$?!"
GI = {g: i for i, g in enumerate(GLYPHS)}


class Board:
    """
    A split-flap board: fourteen letters by three rows, each a drum of hinged
    flaps. `show` takes what it is told to say and when; every flap between
    falls on its hinge.
    """

    COLS, ROWS = 14, 3
    CW, CH = 1.20, 1.96  # the pitch of the letters
    FW, FH = 1.06, 0.853  # one flap
    FLIP = 0.085  # seconds a flap takes to fall

    def __init__(self, z=9.75, y=WALL_Y - 2.3):
        c = self.c = L.collection("board")
        self.y = y
        W, H = self.COLS * self.CW, self.ROWS * self.CH
        self.z0 = z
        lac = M.lacquer("boardcase", (0.008, 0.008, 0.009), 0.35, 0.5, True, (0.62, 0.615, 0.60))     # (by day it is as pale as the hall: it hangs behind the words)
        holes = []
        self.cx = (np.arange(self.COLS) - (self.COLS - 1) / 2) * self.CW
        self.cz = z + H - (np.arange(self.ROWS) + 0.5) * self.CH
        for zc in self.cz:
            for xc in self.cx:
                r = L.rounded_rect(self.FW + 0.05, self.FH * 2 + 0.075, 0.05, 4)
                holes.append([(xc + a, zc - (z + H / 2) + b) for a, b in r][::-1])
        face = L.extrude("face", L.rounded_rect(W + 0.5, H + 0.5, 0.08, 5), 0.05, 0.006, 2, holes, [lac])
        L.obj("board.face", face, c).location = (0, y - 0.14, z + H / 2)
        L.obj("board.back", L.box("back", W + 0.5, 0.05, H + 0.5, 0.01, 2, [lac]), c).location = (0, y + 0.42, z + H / 2)
        for s, (sx, sz) in (("t", (0, 1)), ("b", (0, -1))):
            L.obj("board.rim", L.box("rim", W + 0.6, 0.66, 0.09, 0.012, 2, [lac]), c).location = (0, y + 0.14, z + H / 2 + sz * (H / 2 + 0.27))
        for s in (-1, 1):
            L.obj("board.side", L.box("side", 0.09, 0.645, H + 0.46, 0.012, 2, [lac]), c).location = (s * (W / 2 + 0.27), y + 0.14, z + H / 2)
        # Hung on chains from the roof, stayed back to the wall.
        for x in (-W / 2 + 0.6, -W / 6, W / 6, W / 2 - 0.6):
            L.obj("board.rod", L.lathe("rod", [(0.03, z + H + 0.3), (0.03, ROOF)], 10, mats=[M.steel()]), c).location = (x, y + 0.14, 0)
        n = self.COLS * self.ROWS
        self.n = n
        gx, gz = np.meshgrid(self.cx, self.cz)
        self.px, self.pz = gx.ravel(), gz.ravel()
        mtop, mbot = self.paint("flap.top", "id", 1), self.paint("flap.bot", "id", 0)
        mback = self.paint("flap.back", "glow", 0, back=True)
        fl = lambda nme, mats: L.slab(nme, self.FW, self.FH, 0.014, 0.035, 0.004, seg=4, bseg=2, mats=mats)
        self.top = L.Copies("flap.tops", fl("ft", [mtop]), n, c)
        self.bot = L.Copies("flap.bots", fl("fb", [mbot]), n, c)
        mv = fl("fm", [mtop, mback])
        # (The back of a falling flap carries the lower half of the letter to come.)
        N = np.zeros(len(mv.polygons) * 3, dtype=np.float32)
        mv.polygons.foreach_get("normal", N)
        mv.polygons.foreach_set("material_index", (N.reshape(-1, 3)[:, 1] > 0.3).astype(np.int32))
        self.mov = L.Copies("flap.moving", mv, n * 2, c)
        # The edges of the waiting flaps, seen above and below.
        edge = L.box("edge", self.FW * 0.985, 0.010, 0.05, 0, 1, [L.flat("flapedge", (0.012, 0.012, 0.013), 0.5)])
        k = 9
        pe = [(x, y + 0.03 + 0.026 * i, zc + s * (self.FH + 0.018 - 0.012 * i)) for x, zc in zip(self.px, self.pz) for s in (-1, 1) for i in range(k)]
        ed = L.Copies("flap.edges", edge, len(pe), c)
        ed.set(pos=pe, rot=np.tile([1.0, 0, 0, 0], (len(pe), 1)))
        # The axle's ends.
        ax = L.lathe("axle", [(0.045, -0.02), (0.045, 0.03), (0.03, 0.04), (0.001, 0.042)], 18, mats=[M.brass()])
        pa = [(x + s * (self.FW / 2 - 0.012), y - 0.012, zc) for x, zc in zip(self.px, self.pz) for s in (-1, 1)]
        a = L.Copies("axles", ax, len(pa), c)
        a.set(pos=pa, rot=np.tile(L.quat_axis([1.0, 0, 0], math.pi / 2), (len(pa), 1)), size=np.tile([0.55, 0.55, 0.6], (len(pa), 1)))
        # Washed with light from a trough below and one above.
        self.wash = []
        for zz, yy, p in ((z - 0.75, y - 2.1, 900.0), (z + H + 0.8, y - 2.0, 380.0)):
            l = L.light("board.wash", "AREA", (0, yy, zz), p, L.kelvin(4000), W * 0.96, 0.16, look=(0, y, z + H * (0.62 if zz < z else 0.35)), coll=c, spread=120)
            self.wash.append((l.data, p))
        L.obj("board.trough", L.box("trough", W, 0.24, 0.1, 0.01, 2, [lac]), c).location = (0, y - 2.18, z - 0.84)
        self.say = []

    def paint(self, name, attr, half, back=False):
        m = L.Mat(name)
        uv = m.coord("UV")
        u, v, _ = m.xyz(uv)
        if back:
            # The flap has turned over: what was its top is its bottom.
            v = m.sub(1.0, v)
        i = m.math("FLOOR", m.add(m.attr(attr), 0.5))
        col = m.math("MODULO", i, 10)
        row = m.math("FLOOR", m.math("DIVIDE", i, 10))
        uu = m.math("DIVIDE", m.add(col, u), 10)
        vv = m.sub(1.0, m.math("DIVIDE", m.add(row, m.sub(1.0, m.mul(m.add(v, half), 0.5))), 5))
        ink = m.image(os.path.join(M.PRINT, "flaps.png"), m.vec(uu, vv, 0), data=True, interp="Cubic", ext="EXTEND")
        day = m.attr("tone")
        n = m.noise(6, 6)
        g = m.node("ShaderNodeTexCoord")
        black = m.mix(n, (0.0045, 0.0045, 0.005), (0.009, 0.009, 0.0095))
        night = m.mix(m.mul(ink, m.ramp(n, 0.9, 1.0)), black, (0.86, 0.82, 0.74))
        light = m.mix(m.mul(ink, 0.97), (0.80, 0.79, 0.765), (0.014, 0.015, 0.022))
        m.bsdf(m.mix(day, night, light), m.ramp(n, 0.42, 0.55), spec=0.25, normal=m.bump(m.add(ink, m.mul(m.noise(90, 2), 0.05)), 0.12, 0.002))
        return m.done()

    # ------------------------------------------------------------------
    def script(self, says):
        """
        says: [(when, text for the middle row or a list of rows, day, how)]. Works out every flap
        that falls. how: "words", each letter runs through a few others first; "clock", each one
        that changes turns straight over to the next; "ripple", a wave of flaps runs across the
        empty board, from the left, and leaves it empty.
        """
        rng = np.random.default_rng(4)
        lag = np.random.default_rng(6).uniform(0, 0.030, self.n)
        self.ev = [[(-1e9, 0, 0.0)] for _ in range(self.n)]  # (when it starts to fall, the glyph it shows, day)
        for when, text, day, *how in says:
            clock = bool(how) and how[0] == "clock"
            if how and how[0] == "ripple":
                run = np.random.default_rng(11)
                for k in range(self.n):
                    r, cidx = divmod(k, self.COLS)
                    t0 = when + 0.056 * cidx + 0.085 * r + run.uniform(0, 0.10)
                    last = 0
                    for q in range(int(run.integers(3, 6))):
                        last = (last + int(run.integers(5, 30))) % 36 + 1
                        self.ev[k].append((t0, last, day))
                        t0 += self.FLIP * (1.0 + 0.08 * q)
                    self.ev[k].append((t0, 0, day))
                continue
            rows = text if isinstance(text, (list, tuple)) else ["", text, ""]
            for r, s in enumerate(rows):
                s = s.upper()
                pad = (self.COLS - len(s)) / 2
                line = " " * int(math.floor(pad)) + s
                line = line.ljust(self.COLS)[: self.COLS]
                for cidx, ch in enumerate(line):
                    k = r * self.COLS + cidx
                    g = GI[ch]
                    t, cur, cd = self.ev[k][-1]
                    if g == cur and cd == day:
                        continue
                    if clock:
                        self.ev[k].append((max(when + float(lag[k]), t + self.FLIP * 1.05), g, day))
                        continue
                    steps = int(rng.integers(3, 8)) if (g or cur) else int(rng.integers(1, 3))
                    t0 = when + 0.028 * abs(cidx - 6.5) * 2 + 0.05 * abs(r - 1) + rng.uniform(0, 0.16)
                    t0 = max(t0, t + self.FLIP * 1.05)
                    for q in range(steps):
                        nxt = g if q == steps - 1 else int(rng.integers(1, 37))
                        # (No flap falls to show the letter that was there already.)
                        while q < steps - 1 and (nxt == self.ev[k][-1][1] or (q == steps - 2 and nxt == g)):
                            nxt = nxt % 36 + 1
                        self.ev[k].append((t0, nxt, day))
                        t0 += self.FLIP * (1.0 + 0.10 * q)

    def pose(self, t):
        """Set every flap for the moment t."""
        n = self.n
        idt, idb = np.zeros(n), np.zeros(n)
        dt_, db_ = np.zeros(n), np.zeros(n)
        mp = np.zeros((n * 2, 3))
        mq = np.tile([1.0, 0, 0, 0], (n * 2, 1))
        mi, mb, md, ms = np.zeros(n * 2), np.zeros(n * 2), np.zeros(n * 2), np.zeros((n * 2, 3))
        hf = self.FH / 2 + 0.006
        y = self.y
        for k in range(n):
            E = self.ev[k]
            j = 0
            for q, e in enumerate(E):
                if e[0] <= t:
                    j = q
                else:
                    break
            t0, g, day = E[j]
            idt[k], dt_[k] = g, day
            u = (t - t0) / self.FLIP
            prev = E[j - 1] if j else E[0]
            if 0 <= u < 1.0:
                idb[k], db_[k] = prev[1], prev[2]
                th = math.pi * (u * u * 0.75 + 0.25 * u)
            else:
                idb[k], db_[k] = g, day
                th = math.pi
                if 1.0 <= u < 2.2:  # it slaps, and gives a little
                    v = (u - 1.0) / 1.2
                    th = math.pi * (1 - 0.055 * math.sin(math.pi * v) * (1 - v))
            if 0 <= u < 2.2 and j:
                mi[k], mb[k], md[k] = prev[1], g, day
                ms[k] = 1
                # Falls towards us about its hinge.
                mp[k] = (self.px[k], y - 0.012 - hf * math.sin(th), self.pz[k] + hf * math.cos(th))
                mq[k] = L.quat_axis([1.0, 0, 0], th)
        P = lambda s, dy: np.stack([self.px, np.full(n, y + dy), self.pz + s * hf], 1)
        I = np.tile([1.0, 0, 0, 0], (n, 1))
        self.top.set(pos=P(1, 0), rot=I, id=idt, tone=dt_)
        self.bot.set(pos=P(-1, 0), rot=I, id=idb, tone=db_)
        self.mov.set(pos=mp, rot=mq, id=mi, glow=mb, tone=md, size=ms)

    def lit(self, k):
        for l, p in self.wash:
            l.energy = p * k
