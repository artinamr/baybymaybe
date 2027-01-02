"""THE SLOW PHONE: cast iron and glass, the height of a house, a shutter where its button should be."""
import math
import os

import bpy
import numpy as np

import crowd as CR
import flow as FL
import lib as L
import mats as M
import tile as TL
import timeline as TM
from lib import Rx, Ry, Rz, S, T

PX, PY_ = TM.PHONE_X, TM.LINE_Y
W, H, D = 6.9, 13.2, 0.62
SW, SH = 6.2, 12.4
Z0 = TM.DECK
ZC = Z0 + H / 2
GATE = (2.55, 1.42, 2.12)  # width, height, sill (z)
TURN = Rz(-90)  # the page looks down the line at whoever is coming
COUNT = 16.2    # its seconds start here
OPENS = 25.9    # its door goes up: the page has loaded at last
DOORWAY = (28.34, 29.46)        # when only its doorway is in the picture, and nobody who still waits before it


def lit_page():
    """The glass: the page, lit from behind; a spinner that turns; the seconds counted under it."""
    m = L.Mat("oldpage")
    o = m.coord("Object")
    x, _, z = m.xyz(o)
    uv = m.vec(m.add(m.math("DIVIDE", x, SW), 0.5), m.add(m.math("DIVIDE", z, SH), 0.5), 0)
    page = m.image(os.path.join(M.PRINT, "phone-old.png"), uv, interp="Cubic", ext="EXTEND")
    # the spinner, turned by a number set each frame
    ang = m.node("ShaderNodeValue")
    ang.name = "spin"
    r = 1.05
    zs = -1.12       # (clear of the page's own shapes above it, and of the words below)
    dx, dz = m.math("DIVIDE", x, 2 * r), m.math("DIVIDE", m.sub(z, zs), 2 * r)
    rot = m.node("ShaderNodeVectorRotate", rotation_type="Z_AXIS")
    m.put(rot.inputs["Vector"], m.vec(dx, dz, 0))
    m.put(rot.inputs["Angle"], ang.outputs[0])
    off = m.node("ShaderNodeVectorMath", operation="ADD")
    m.put(off.inputs[0], rot.outputs[0])
    off.inputs[1].default_value = (0.5, 0.5, 0)
    sp = m.image(os.path.join(M.PRINT, "spinner.png"), off.outputs[0], data=True, interp="Cubic", ext="CLIP")
    # the seconds, in the middle of it
    dig = m.node("ShaderNodeValue")
    dig.name = "sec"
    sw, sh = 0.62, 0.93
    u = m.add(m.math("DIVIDE", x, sw), 0.5)
    v = m.add(m.math("DIVIDE", m.sub(z, zs - 0.02), sh), 0.5)
    inside = m.mul(m.mul(m.math("GREATER_THAN", u, 0), m.math("LESS_THAN", u, 1)), m.mul(m.math("GREATER_THAN", v, 0), m.math("LESS_THAN", v, 1)))
    d = m.image(os.path.join(M.PRINT, "seconds.png"), m.vec(m.math("DIVIDE", m.add(dig.outputs[0], m.ramp(u, 0.01, 0.99)), 10), v, 0), data=True, interp="Cubic", ext="EXTEND")
    c = m.mix(m.mul(sp, 0.93), page, (0.02, 0.02, 0.028))
    c = m.mix(m.mul(m.mul(d, inside), 0.95), c, (0.02, 0.02, 0.028))
    # It loads in the end: with the door going up the wheel and its words are gone (`open`, 0 or 1; nobody sees them go).
    op = m.node("ShaderNodeValue")
    op.name = "open"
    op.outputs[0].default_value = 0.0
    c = m.mix(m.mul(op.outputs[0], m.math("LESS_THAN", z, zs + 1.3)), c, (0.9047, 0.8963, 0.8714))       # (the page's own ground)
    # An old backlight: a little uneven, dimmer at the edges.
    n = m.noise(0.22, 3, 0.5)
    ex = m.ramp(m.math("ABSOLUTE", x), 1.0, 0.80, SW * 0.36, SW * 0.5)
    k = m.mul(m.ramp(n, 0.9, 1.08, 0.3, 0.7), ex)
    st = m.node("ShaderNodeValue")
    st.name = "light"
    st.outputs[0].default_value = 1.0
    m.bsdf((0.01, 0.01, 0.011), 0.08, coat=0.6, coat_rough=0.04, emit=c, emit_strength=m.mul(k, st.outputs[0]))
    return m.done()


class Phone:
    def __init__(self):
        c = self.c = L.collection("oldphone")
        lac, br, st = M.lacquer("phoneiron", (0.006, 0.0062, 0.0075), 0.25, 0.2), M.brass(), M.steel()
        gw, gh, gz = GATE
        gzc = gz + gh / 2 - ZC
        gate = [(x, z + gzc) for x, z in L.rounded_rect(gw, gh, 0.16, 8)][::-1]
        body = L.extrude("body", L.rounded_rect(W, H, 0.95, 28), D, 0.085, 6, [gate], [lac])
        base = T(PX, PY_, ZC) @ TURN
        parts = [(body, T())]
        # A raised iron bezel round the glass, bolted on.
        parts.append((L.extrude("bez", L.rounded_rect(W - 0.10, H - 0.10, 0.90, 28), 0.09, 0.02, 3, [[tuple(p) for p in L.rounded_rect(SW, SH, 0.62, 24)][::-1]], [lac]), T(0, -D / 2 - 0.03, 0)))
        parts.append((L.extrude("inl", L.rounded_rect(SW + 0.07, SH + 0.07, 0.65, 24), 0.05, 0.008, 2, [[tuple(p) for p in L.rounded_rect(SW - 0.02, SH - 0.02, 0.61, 24)][::-1]], [br]), T(0, -D / 2 - 0.055, 0)))
        frame = L.join("phoneframe", parts)
        o = L.obj("phone.frame", frame, c)
        o.matrix_world = base
        self.page = lit_page()
        glass = L.extrude("glass", L.rounded_rect(SW, SH, 0.62, 24), 0.03, 0.006, 2, [gate], [self.page])
        o = L.obj("phone.glass", glass, c)
        o.matrix_world = base @ T(0, -D / 2 - 0.022, 0)
        # Round the doorway: a brass threshold.
        gr = L.extrude("gr", L.rounded_rect(gw + 0.16, gh + 0.16, 0.22, 10), 0.10, 0.018, 3, [[tuple(p) for p in L.rounded_rect(gw, gh, 0.16, 8)][::-1]], [br])
        o = L.obj("phone.gatering", gr, c)
        o.matrix_world = base @ T(0, -D / 2 - 0.05, gzc)
        o = L.obj("phone.gatering2", gr, c)
        o.matrix_world = base @ T(0, D / 2 + 0.03, gzc)
        # Its back: ribs, like the bed of a machine, and a boss for the camera.
        ribs = []
        for x in (-2.1, 0.0, 2.1):
            z0 = -H / 2 + 0.55 if x else gzc + gh / 2 + 0.3
            ribs.append((L.box("rib", 0.12, 0.17, H / 2 - 0.55 - z0, 0.03, 3), T(x, D / 2 + 0.07, (H / 2 - 0.55 + z0) / 2)))
        for z in (-1.9, 1.0, 3.9):
            ribs.append((L.box("rib", W - 0.9, 0.17, 0.12, 0.03, 3), T(0, D / 2 + 0.07, z)))
        ribs.append((L.lathe("cam", [(0.001, 0.30), (0.30, 0.30), (0.34, 0.27), (0.36, 0.20), (0.50, 0.17), (0.56, 0.12), (0.58, 0.0)], 72), T(-2.1, D / 2, H / 2 - 1.55) @ Rx(-90)))
        rm = L.join("ribs", ribs)
        rm.materials.clear()
        rm.materials.append(lac)
        L.autosmooth(rm, 40)
        o = L.obj("phone.ribs", rm, c)
        o.matrix_world = base
        o = L.obj("phone.lens", L.lathe("lens", [(0.001, 0.315), (0.20, 0.31), (0.235, 0.29), (0.24, 0.25)], 64, mats=[L.flat("lensglass", (0.004, 0.005, 0.008), 0.04, spec=0.8, coat=1.0, coat_rough=0.02)]), c)
        o.matrix_world = base @ T(-2.1, D / 2, H / 2 - 1.55) @ Rx(-90)
        # Bolts all the way round.
        out = L.rounded_rect(W - 0.30, H - 0.30, 0.83, 28)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([out, out[:1]]), axis=0), axis=1))])
        s = np.linspace(0, d[-1], 84, endpoint=False)
        q = np.vstack([out, out[:1]])
        bx, bz = np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])
        for nme, y, ax in (("front", -D / 2 - 0.075, "-Y"), ("back", D / 2, "Y")):
            b = L.bolts("phone.bolts." + nme, [(x, y, z) for x, z in zip(bx, bz)], 0.038, 0.03, ax, st if y > 0 else br, c)
            b.ob.matrix_world = base
        # The shutter: curved steel slats in a slot, lifted by a chain.
        k = 15
        pitch = gh / (k - 1)
        a = np.linspace(0, math.pi, 9)
        prof = [(-0.012 - 0.022 * math.sin(q), pitch * (0.5 - q / math.pi)) for q in a] + [(0.004, -pitch / 2), (0.004, pitch / 2)]
        slat = L.extrude("slat", [(y, z) for y, z in prof], gw - 0.02, 0, 1, (), [self.shutter_mat()], axis="X")
        self.slats = L.Copies("phone.slats", slat, k + 1, c)
        self.slats.ob.matrix_world = base
        self.k, self.pitch, self.gzc, self.gh = k, pitch, gzc, gh
        bar = L.box("bar", gw - 0.02, 0.09, 0.09, 0.015, 3, [br])
        self.bar = L.obj("phone.bar", bar, c)
        self.base = base
        # What the page throws on the queue.
        l = L.light("phone.glow", "AREA", (PX - D / 2 - 0.12, PY_, ZC), 0.0, (1.0, 0.975, 0.93), SW * 0.95, SH * 0.95, coll=c, spread=170)
        l.rotation_mode = "XYZ"
        l.rotation_euler = (0, math.radians(90), 0)
        l.data.size, l.data.size_y = SH * 0.95, SW * 0.95
        l.visible_camera = False
        l.visible_glossy = False
        self.glow = l.data
        # In the doorway there is no page. While it is the doorway that is looked at, the light comes from the four pieces of the page
        # around it: a tile loses it little by little as it comes in. (It passes the light's plane with its whole face at once: under
        # the one sheet its mirror image in the jamb went dark from one picture to the next, tile after tile.)
        self.whole, self.pieces = l, []
        hw, hh, zs, zt = SW * 0.475, SH * 0.475, gz, gz + gh
        for nme, y0, y1, z0, z1 in (("under", -hw, hw, ZC - hh, zs), ("over", -hw, hw, zt, ZC + hh), ("near", -hw, -gw / 2, zs, zt), ("far", gw / 2, hw, zs, zt)):
            q = L.light("phone.glow." + nme, "AREA", (PX - D / 2 - 0.12, PY_ + (y0 + y1) / 2, (z0 + z1) / 2), 520.0 * (y1 - y0) * (z1 - z0) / (4 * hw * hh - gw * gh), (1.0, 0.975, 0.93), z1 - z0, y1 - y0, coll=c, spread=170)
            q.rotation_mode = "XYZ"
            q.rotation_euler = (0, math.radians(90), 0)
            q.visible_camera = q.visible_glossy = False
            q.hide_render = True
            self.pieces.append(q)
        # ... and what it throws on the edge they go over. Without it the one that leaves stands in a stripe of window light or in the
        # dark between two, as it happens. A long soft strip, narrow across: it finds the front row, is strongest just outside the lip,
        # where they tip, and half as strong a metre and a half below it: they fall out of the light.
        l = L.light("phone.lip", "AREA", (-24.6, PY_ - 7.15, 5.6), 0.0, (1.0, 0.975, 0.93), 9.0, 0.25, look=(-24.6, PY_ - 3.75, 1.9), coll=c, spread=36)
        l.visible_camera = l.visible_glossy = False
        self.lip = l
        self.platform(c)
        # The queue.
        self.q = FL.Q
        z = np.load(os.path.join(L.HERE, "data", "crowd.npz"))
        q = self.q
        self.gone = L.Taken(z["pos"].astype(float), z["rot"].astype(float), float(z["t0"]), q.off[q.go], lambda i, t: (lambda p, a: (p[q.go[i]], CR.qz(a[q.go[i]])))(*q.stand(t)))
        n = self.q.n
        self.sam = self.q.sam
        self.tiles = L.Copies("queue", TL.mesh("queuetile", [self.china_mat()]), n, c)

    def china_mat(self):
        """The china of all the jobs on the line, printed from the queue's own sheet of names (prints.QUEUE)."""
        m = M.china("china.queue", old=0.10)
        at = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and os.path.basename(n.image.filepath) == "jobs.png"]
        assert len(at) == 1
        im = bpy.data.images.load(os.path.join(M.PRINT, "jobs-queue.png"), check_existing=True)
        im.colorspace_settings.name = "Non-Color"
        at[0].image = im
        return m

    def shutter_mat(self):
        m = L.Mat("shutter")
        n = m.noise(3, 7, 0.6)
        s = m.noise(2, 4, 0.6, vec=m.scaled(m.coord(), (90, 2, 2)))
        c = m.mix(n, (0.20, 0.195, 0.19), (0.36, 0.35, 0.335))
        m.bsdf(c, m.add(m.ramp(n, 0.28, 0.5, 0.3, 0.7), m.mul(m.sub(s, 0.5), 0.15)), 0.9)
        return m.done()

    def platform(self, c):
        """Where they wait: eight strips of belt side by side, brass between them."""
        F0, F1 = TM.FORECOURT
        ln, w = F1 - F0 - 0.05, CR.EDGE * 2
        xc = (F0 + F1) / 2
        lac, br = M.lacquer(), M.brass()
        L.obj("pf.frame", L.box("pf", ln, w, 0.24, 0.02, 3, [lac]), c).location = (xc, PY_, TM.BELT - 0.135)
        for j in range(CR.LANES):
            y = PY_ + (j - (CR.LANES - 1) / 2) * CR.LP
            L.obj("pf.belt", L.box("pb", ln - 0.12, CR.LP - 0.07, 0.03, 0.006, 2, [M.leather("beltleather")]), c).location = (xc, y, TM.BELT - 0.015)
        for j in range(CR.LANES + 1):
            y = PY_ + (j - CR.LANES / 2) * CR.LP
            L.obj("pf.strip", L.box("ps", ln - 0.12, 0.022, 0.018, 0.004, 2, [br]), c).location = (xc, y, TM.BELT - 0.004)
        for s in (-1, 1):
            L.obj("pf.edge", L.box("pe", ln, 0.05, 0.30, 0.012, 3, [lac]), c).location = (xc, PY_ + s * (w / 2 - 0.02), TM.BELT - 0.16)
            pts = [(x, PY_ + s * (w / 2 + 0.006), TM.BELT - 0.13) for x in np.arange(F0 + 0.3, F1 - 0.1, 0.42)]
            L.bolts("pf.bolts", pts, 0.02, 0.016, "-Y" if s < 0 else "Y", br, c)
        import oldline as OL

        leg = OL.leg_mesh(TM.BELT - 0.25 - TM.DECK, 0.72, 0.42)
        for x in np.arange(F0 + 0.7, F1, 2.4):
            for y in (PY_ - 2.35, PY_ + 1.0):
                L.obj("pf.leg", leg, c).location = (x, y, TM.DECK)
        L.obj("pf.beam", L.box("pbm", ln - 0.3, 0.14, 0.2, 0.012, 2, [lac]), c).location = (xc, PY_ + 3.0, TM.BELT - 0.34)
        # From the platform through the doorway to the climbing belt: a worn steel plate, chequered, its edges brass.
        x0, x1 = F1 - 0.02, -19.455
        wd = GATE[0] - 0.36
        st = M.steel()
        L.obj("pf.sill", L.box("sill", x1 - x0, wd, 0.030, 0.006, 3, [M.tread("sill.tread")]), c).location = ((x0 + x1) / 2, PY_, TM.BELT - 0.016)
        for s in (-1, 1):
            L.obj("pf.sill.edge", L.box("sille", x1 - x0, 0.03, 0.042, 0.006, 2, [br]), c).location = ((x0 + x1) / 2, PY_ + s * (wd / 2 + 0.012), TM.BELT - 0.018)
        L.obj("pf.sill.lip", L.box("silll", 0.03, wd, 0.042, 0.010, 3, [br]), c).location = (x1 - 0.012, PY_, TM.BELT - 0.021)
        for x in (F1 + 0.10, x1 - 0.12):
            L.obj("pf.sill.beam", L.box("sillb", 0.07, wd, 0.10, 0.010, 2, [lac]), c).location = (x, PY_, TM.BELT - 0.082)

    # ------------------------------------------------------------------
    def lift(self, t):
        """How far the shutter is up (m)."""
        u = np.clip((t - OPENS) / 1.0, 0, 1)
        up = self.gh * 1.02 * float(L.ease(u, 0, 1, 2.6))
        jerk = 0.10 * float(np.clip((t - 25.5) / 0.12, 0, 1)) if t < OPENS else 0.10 * (1 - float(np.clip((t - OPENS) / 0.4, 0, 1)))
        return max(up, jerk) if t > 25.5 else 0.0

    def pose(self, t):
        nt = self.page.node_tree.nodes
        nt["spin"].outputs[0].default_value = (math.floor(t * 10) / 12) * 2 * math.pi   # it steps, as they do, and the way a clock goes (until 2 January it ran backwards)
        # (At three the first of them turns away. It gets to nine.)
        nt["sec"].outputs[0].default_value = math.floor(float(np.clip(t - COUNT + 1e-6, 0, 9)))
        nt["open"].outputs[0].default_value = 1.0 if t >= OPENS else 0.0
        nt["light"].outputs[0].default_value = 0.95
        self.glow.energy = 520.0
        door = DOORWAY[0] <= t < DOORWAY[1]
        self.whole.hide_render = door
        for o in self.pieces:
            o.hide_render = not door
        k = float(L.ease(np.clip((t - 19.9) / 1.1, 0, 1), 0, 1, 2) * (1 - L.ease(np.clip((t - 24.6) / 1.0, 0, 1), 0, 1, 2)))
        self.lip.data.energy = L.K("lip", 45.0) * k
        self.lip.hide_render = k < 1e-4
        up = self.lift(t)
        up += TM.BELT + 0.004 - GATE[2]            # (down on the plate, not through it)
        z = self.gzc - self.gh / 2 + (np.arange(self.k + 1) + 0.5) * self.pitch + up
        self.slats.set(pos=np.stack([np.zeros(self.k + 1), np.full(self.k + 1, -0.12), z], 1), rot=np.tile([1.0, 0, 0, 0], (self.k + 1, 1)), size=np.repeat((z < self.gzc + self.gh / 2 + 0.25).astype(float)[:, None], 3, 1))
        self.bar.matrix_basis = self.base @ T(0, -0.12, self.gzc - self.gh / 2 + 0.045 + up)
        self.queue(t)

    def queue(self, t):
        """All of them: coming off the single belt, standing, over the edge, or in through the doorway and up (flow.py)."""
        q = self.q
        p, r, see = FL.queue(t)
        g = q.go
        off = t >= q.off[g]
        if off.any():
            p[g[off]], r[g[off]] = self.gone.at(t, np.flatnonzero(off))
        self.tiles.set(pos=p, rot=r, size=np.repeat(see.astype(float)[:, None], 3, 1), id=q.id if FL.NAMED[0] <= t < FL.NAMED[1] else q.old, tone=q.tone, glow=np.zeros(q.n))

    def show(self, on):
        self.c.hide_render = not on
