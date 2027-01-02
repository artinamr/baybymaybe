"""
THE OLD LINE: leather belts on rollers in an iron frame, on cast legs, with a
brass shoe for every job. Each belt is a loop: round a drum at its end and
back underneath, its shoes with it. It climbs to the inbox, runs behind the
wheel and through the presses, and stops in mid-air.
"""
import math

import bpy
import numpy as np

import flow as FL
import lib as L
import mats as M
import oldpaths as OP
import tile as TL
import timeline as TM
from lib import Rx, Ry, Rz, S, T
from mathutils import Matrix

Y = TM.LINE_Y
Z = TM.BELT
W2 = 0.30          # half a belt's width
THICK = 0.012
RT = FL.RT


def leg_mesh(h, spread=0.62, w=0.34, slot=0.0):
    """
    A cast leg seen from the side of the line: two feet, an arched web, a head that carries the
    frame. `slot`: how far down the middle is left open, for the belt and its shoes to come back through.
    """
    lac = M.lacquer()
    n = 22
    z = np.linspace(0, h, n)
    u = z / h
    if slot:
        w = 0.435
    out_x = w + (spread - w) * (1 - u) ** 2.1
    arch_h = h * 0.42
    a = np.linspace(0, math.pi, 22)
    hw = spread - 0.13
    arch = np.concatenate([[[hw, -0.02]], np.stack([np.cos(a) * hw * (0.86 + 0.14 * np.cos(a) ** 2), 0.03 + np.sin(a) * arch_h], 1), [[-hw, -0.02]]])
    if slot:
        g, r = 0.352, 0.07
        q = np.linspace(0, math.pi / 2, 7)
        zb = h - slot
        notch = np.concatenate([[[g, h]], np.stack([g - r + r * np.cos(q), zb + r - r * np.sin(q)], 1), np.stack([-(g - r) - r * np.sin(q), zb + r - r * np.cos(q)], 1), [[-g, h]]])
        top = zb - 0.10
    else:
        notch = np.zeros((0, 2))
        top = h - 0.16
    base = np.concatenate([np.stack([out_x, z], 1), notch, np.stack([-out_x[::-1], z[::-1]], 1), arch[::-1]])
    zz = np.linspace(arch_h + 0.17, top, 14)
    holes = []
    if top - arch_h - 0.17 > 0.12:
        uu = zz / h
        xi = np.maximum(w + (spread - w) * (1 - uu) ** 2.1 - 0.11, 0.03) * np.sin(np.linspace(0.35, math.pi - 0.35, 14)) ** 0.35
        holes = [L.fillet(np.concatenate([np.stack([xi, zz], 1), np.stack([-xi[::-1], zz[::-1]], 1)])[::-1], 0.055)]
    web = L.extrude("web", base, 0.045, 0.010, 3, holes, [lac], axis="X")
    parts = [(web, T())]
    if slot:
        for s in (-1, 1):
            lip = np.concatenate([np.stack([s * out_x, z], 1), np.stack([s * (out_x - 0.03)[::-1], z[::-1]], 1)])
            parts.append((L.extrude("lip", lip if s > 0 else lip[::-1], 0.13, 0.008, 2, (), [lac], axis="X"), T()))
            parts.append((L.box("head", 0.2, 0.10, 0.05, 0.012, 2, [lac]), T(0, s * 0.394, h - 0.025)))
    else:
        lipo = L.extrude("lip", np.concatenate([np.stack([out_x, z], 1), np.stack([-(out_x[::-1]), z[::-1]], 1), np.stack([-(out_x - 0.03), np.maximum(z, 0.0)], 1), np.stack([(out_x - 0.03)[::-1], z[::-1]], 1)]), 0.13, 0.008, 2, (), [lac], axis="X")
        parts.append((lipo, T()))
        parts.append((L.box("head", 0.2, w * 2 + 0.1, 0.06, 0.012, 2, [lac]), T(0, 0, h - 0.03)))
    for s in (-1, 1):
        parts.append((L.box("pad", 0.24, 0.24, 0.04, 0.01, 2, [lac]), T(0, s * (spread - 0.02), 0.02)))
        parts.append((L.lathe("nut", [(1e-4, 0.032), (0.016, 0.032), (0.022, 0.026), (0.023, 0.0)], 6, mats=[M.steel()], smooth=False), T(0.07, s * (spread + 0.03), 0.04)))
    me = L.join("leg", parts)
    L.autosmooth(me, 40)
    return me


def moving_leather(name, length):
    """The belts' leather, laid along the loop: `run` moves it on. (Its picture meets itself where the loop closes.)"""
    k = max(1, round(length * 0.9)) / length
    m = L.Mat(name)
    n = m.node("ShaderNodeMapping")
    m.put(n.inputs["Vector"], m.coord("UV"))
    n.inputs["Scale"].default_value = (k, 0.9, 1)
    p = M.os.path.join(M.TEX, "brown_leather")
    v = n.outputs[0]
    c = m.image(M.os.path.join(p, "diff.jpg"), v)
    r = m.image(M.os.path.join(p, "rough.jpg"), v, data=True)
    nor = m.normal_map(m.image(M.os.path.join(p, "nor.jpg"), v, data=True), 0.7)
    c = m.mix(0.72, c, (0.030, 0.0185, 0.0115))
    # Polished down the middle by everything it has carried; dry and pale at its edges.
    _, y, _z = m.xyz(m.coord("UV"))
    e = m.math("ABSOLUTE", m.sub(y, 0.0))
    c = m.mix(m.ramp(e, 0.0, 0.35, W2 * 0.86, W2), c, (0.085, 0.058, 0.040))
    m.bsdf(c, m.add(m.ramp(r, 0.30, 0.58), m.ramp(e, 0.0, 0.10, 0.10, W2)), normal=nor, spec=0.4)
    return m.done(), n, k


def loop_mesh(name, lp, mat):
    """The belt: one closed band, thick enough to have an edge."""
    p = lp.p
    a = np.linspace(0, np.pi, 61)
    # as few rings as the bends need, on the way out; the same ones on the way back
    keep, last = [0], p.t[0]
    for i in range(1, len(p.s)):
        if np.dot(last, p.t[i]) < math.cos(math.radians(0.7)) or p.s[i] - p.s[keep[-1]] > 1.5 or i == len(p.s) - 1:
            keep.append(i)
            last = p.t[i]
    s = p.s[keep]
    u = np.concatenate([s, p.len + a[1:-1] * RT, p.len + lp.arc + (p.len - s[::-1]) * lp.back, lp.len - lp.arc + a[1:] * RT])
    u[-1] = lp.len
    q, ang = lp.at(np.minimum(u, lp.len - 1e-7))
    out = np.stack([np.sin(ang), np.cos(ang)], 1)        # (the way out of the loop, in x and z)
    n = len(u)
    ring = []
    for y, d in ((-W2, 0.0), (W2, 0.0), (W2, -THICK), (-W2, -THICK)):
        ring.append(np.stack([q[:, 0] + out[:, 0] * d, np.full(n, Y + y), q[:, 1] + out[:, 1] * d], 1))
    V = np.concatenate(ring)
    F, UV = [], []
    yy = (-W2, W2, W2, -W2)
    vv = (-W2, W2, W2 + THICK, W2 + THICK + 2 * W2)
    for k in range(4):
        k2 = (k + 1) % 4
        i = np.arange(n - 1)
        F.append(np.stack([k * n + i, k * n + i + 1, k2 * n + i + 1, k2 * n + i], 1))
        a0, a1 = (-W2, W2) if k == 0 else (W2, W2 + THICK) if k == 1 else (W2, -W2) if k == 2 else (-W2 - THICK, -W2)
        UV.append(np.stack([np.stack([u[i], np.full(n - 1, a0)], 1), np.stack([u[i + 1], np.full(n - 1, a0)], 1), np.stack([u[i + 1], np.full(n - 1, a1)], 1), np.stack([u[i], np.full(n - 1, a1)], 1)], 1))
    me = L.mesh_from(name, V, np.concatenate(F)[:, ::-1], np.concatenate(UV)[:, ::-1].reshape(-1, 2), True, [mat])
    me.set_sharp_from_angle(angle=math.radians(40))
    return me


class Cut:
    """A stretch of a path, for sweeping a profile along."""

    def __init__(self, p, a, b, n=1600):
        s = np.linspace(a, b, n)
        self.p, self.t, self.s, self.len, self.closed = p.at(s), p.dir(s), s - a, b - a, False


def cheek(kind):
    """The end of the frame, seen from the side, about the drum's middle: iron that carries its bearing."""
    a = np.radians(np.linspace(90, -90, 28))
    r = 0.158
    if kind == "lip":        # an arm goes on past the drum, to the last plate
        a = np.radians(np.linspace(-90, 24, 24))[::-1]
        x1 = FL.SHORT + 0.05
        arc = np.stack([r * np.cos(a), r * np.sin(a)], 1)
        o = [(x1 - 0.012, 0.118), (x1, 0.106), (x1 - 0.004, 0.090), (x1 - 0.06, 0.066)] + arc.tolist()
        top = [(-0.46, 0.112)]
    else:
        o = np.stack([r * np.cos(a), r * np.sin(a)], 1).tolist()
        top = [(-0.30, 0.118), (-0.46, 0.112)]
    return np.array(o + [(-0.30, -0.098), (-0.46, -0.069)] + top[::-1])


class Run:
    """One belt and all that carries it: frame, rollers, drums, legs, following a path in XZ."""

    def __init__(self, c, name, lp, legs=(), ends=("round", "round")):
        self.name, self.lp = name, lp
        self.path = p = lp.p
        lac, br, st = M.lacquer(), M.brass(), M.steel()
        w = W2
        # Side channels, their flanges outward, and a brass-topped guard.
        ch = [(0.0, -0.20), (0.075, -0.20), (0.075, -0.182), (0.016, -0.176), (0.016, -0.044), (0.075, -0.038), (0.075, -0.02), (0.0, -0.02)]
        parts = []
        inner, rail = Cut(p, 0.30, p.len - 0.30), Cut(p, 0.06, p.len - 0.06)
        for s in (-1, 1):
            prof = [(s * (w + 0.03 + a), b) for a, b in ch]
            parts.append((L.sweep("chan", inner, prof if s > 0 else prof[::-1], Y, 1.2, [lac], 40), T()))
            g = [(s * (w + 0.012 + a), b) for a, b in ((0, 0.0), (0.018, 0.0), (0.018, 0.036), (0.014, 0.040), (0.004, 0.040), (0.0, 0.036))]
            parts.append((L.sweep("guard", rail, g if s > 0 else g[::-1], Y, 1.2, [br], 40), T()))
        # The ends: a cheek each side with a bearing in it.
        self.drums = []
        for i, kind in enumerate(ends):
            s0 = p.len if i else 0.0
            q, d = p.at(np.array([s0]))[0], p.dir(np.array([s0]))[0]
            up = np.array([-d[1], d[0]])
            m = q - up * RT
            o = d if i else -d
            F = Matrix(((o[0], 0, up[0], m[0]), (0, 1, 0, Y), (o[1], 0, up[1], m[1]), (0, 0, 0, 1)))
            pl = L.extrude("cheek", cheek(kind), 0.022, 0.005, 2, mats=[lac])
            for sy in (-1, 1):
                parts.append((pl, F @ T(0, sy * (w + 0.041), 0)))
                parts.append((L.lathe("boss", [(0.0001, 0.040), (0.018, 0.040), (0.020, 0.036), (0.020, 0.026), (0.046, 0.024), (0.052, 0.018), (0.054, 0.0)], 32, axis="Y", mats=[br]), F @ T(0, sy * (w + 0.052), 0) @ (T() if sy > 0 else Rz(180))))
                for bx, bz in ((0.100, 0.045), (0.100, -0.045), (-0.36, 0.070), (-0.36, -0.030)):
                    parts.append((L.lathe("nut", [(1e-4, 0.013), (0.010, 0.013), (0.0135, 0.010), (0.014, 0.0)], 6, axis="Y", mats=[br], smooth=False), F @ T(bx, sy * (w + 0.052), bz) @ (T() if sy > 0 else Rz(180))))
            if kind == "lip":
                # The last plate: where the line should go on, and does not.
                x0, x1 = 0.215, FL.SHORT + 0.05
                parts.append((L.box("plate", x1 - x0, 2 * w + 0.06, 0.012, 0.0055, 3, [st]), F @ T((x0 + x1) / 2, 0, RT - 0.006)))
                parts.append((L.box("nose", 0.016, 2 * w + 0.06, 0.05, 0.006, 3, [st]), F @ T(x1 - 0.008, 0, RT - 0.026)))
                parts.append((L.box("tie", 0.05, 2 * w + 0.06, 0.03, 0.006, 2, [lac]), F @ T(x1 - 0.045, 0, RT - 0.030)))
            r = RT - THICK - 0.0005
            dm = L.obj(name + ".drum", L.join("drum", [
                (L.lathe("dr", [(0.020, -w - 0.004), (r * 0.80, -w - 0.004), (r * 0.80, -w + 0.012), (r * 0.94, -w + 0.012), (r * 0.94, -w - 0.004), (r - 0.003, -w - 0.004), (r, -w), (r, w), (r - 0.003, w + 0.004), (r * 0.94, w + 0.004), (r * 0.94, w - 0.012), (r * 0.80, w - 0.012), (r * 0.80, w + 0.004), (0.020, w + 0.004)], 48, axis="Y"), T(), st),
                (L.lathe("ax", [(0.0001, -w - 0.05), (0.019, -w - 0.05), (0.019, w + 0.05), (0.0001, w + 0.05)], 20, axis="Y"), T(), st)]), c)
            dm.location = (m[0], Y, m[1])
            self.drums.append(dm)
        me = L.join(name + ".frame", parts)
        L.obj(name + ".frame", me, c)
        mat, self.shift, self.k = moving_leather("belt." + name, lp.len)
        self.belt = L.obj(name + ".belt", loop_mesh(name + ".belt", lp, mat), c)
        # Rollers under it, with brass ends; and small ones that carry it back, clear of its shoes.
        k = max(2, int((p.len - 0.76) / 0.46))
        self.rs = 0.38 + (np.arange(k) + 0.5) / k * (p.len - 0.76)
        r = 0.052
        me = L.join("roller", [(L.lathe("ro", [(1e-3, -w - 0.005), (r * 0.94, -w - 0.005), (r, -w + 0.004), (r, w - 0.004), (r * 0.94, w + 0.005), (1e-3, w + 0.005)], 22, axis="Y"), T(), st),
                               (L.lathe("re", [(0.018, -w - 0.115), (0.026, -w - 0.115), (0.03, -w - 0.108), (0.03, w + 0.108), (0.026, w + 0.115), (0.001, w + 0.115)], 18, axis="Y"), T(), br)])
        self.roll = L.Copies(name + ".rollers", me, k, c)

        def under(s, h):
            q, d = p.at(s), p.dir(s)
            return np.stack([q[:, 0] + d[:, 1] * h, np.full(len(s), Y), q[:, 1] - d[:, 0] * h], 1)

        self.rp = under(self.rs, r + THICK + 0.001)
        bk = np.arange(1.3, p.len - 0.8, 1.84)
        r2 = 0.026
        parts2 = []
        for sy in (-1, 1):
            parts2.append((L.lathe("id", [(1e-3, 0.0), (r2 * 0.9, 0.0), (r2, 0.004), (r2, 0.085), (r2 * 0.6, 0.089), (r2 * 0.6, 0.150), (1e-3, 0.150)], 18, axis="Y"), T(0, sy * (w - 0.075), 0) @ (T() if sy > 0 else Rz(180)), st))
        self.idle = L.Copies(name + ".idlers", L.join("idler", parts2), len(bk), c)
        self.ip = under(bk, 2 * RT + r2 + 0.001)
        # Bolts along the frame.
        bs = np.arange(0.55, p.len - 0.45, 0.46)
        pts2 = under(bs, 0.11)
        pts2[:, 1] = Y - w - 0.046
        L.bolts(name + ".bolts", pts2, 0.016, 0.014, "-Y", br, c)
        for x in legs:
            s = np.interp(x, p.p[:, 0], p.s)
            z = float(p.at(s)[1])
            d = p.dir(np.array([s]))[0]
            h = z - 0.20 - TM.DECK
            slot = (2 * RT + 0.062 + 0.035) / d[0] + 0.07 * d[1] / d[0] - 0.20
            o = L.obj(name + ".leg", leg_mesh(h, 0.66 + 0.05 * max(0, h - 1.2), slot=slot), c)
            o.location = (x, Y, TM.DECK)

    def pose(self, run):
        k = len(self.rs)
        turn = L.quat_axis(np.array([0, 1.0, 0]), np.array(np.mod(run / 0.052, 2 * np.pi)))
        self.roll.set(pos=self.rp, rot=np.tile(turn, (k, 1)))
        back = L.quat_axis(np.array([0, 1.0, 0]), np.array(np.mod(run / 0.026, 2 * np.pi)))
        self.idle.set(pos=self.ip, rot=np.tile(back, (len(self.ip), 1)))
        for d in self.drums:
            d.rotation_euler = (0, (run / RT) % (2 * math.pi), 0)
        self.shift.inputs["Location"].default_value = (-(run * self.k) % 1.0, 0, 0)


# --------------------------------------------------------------------------
class OldLine:
    NA, NB = 40, FL.LOOPS["b"].n          # places for the jobs on the first belt, and on the second

    def __init__(self):
        c = self.c = L.collection("oldline")
        self.a = Run(c, "in", FL.LOOPS["a"], legs=np.arange(-56.0, FL.A1 - 0.8, 3.8))
        self.climb = Run(c, "climb", FL.LOOPS["climb"], legs=(-18.45, -15.9, -13.4, -11.2))
        self.b = Run(c, "mid", FL.LOOPS["b"], legs=(-6.6, -3.0, 3.0, 5.4, 10.25, 15.75, 20.4, 23.4), ends=("round", "lip"))
        self.runs = [self.a, self.climb, self.b]
        self.n = self.NA + self.NB
        self.tiles = L.Copies("riders", TL.mesh("rider", [M.china("china.new", old=0.10)]), self.n, c)
        self.shoes = L.Copies("shoes", TL.shoe(), sum(r.lp.n for r in self.runs), c)
        self.strut(c)

    def strut(self, c):
        """What holds up the part that hangs out past the last leg."""
        lac, br = M.lacquer(), M.brass()
        a = np.array([23.4, 1.62])
        s = np.interp(26.1, FL.PATH_B.p[:, 0], FL.PATH_B.s)
        q, d = FL.PATH_B.at(np.array([s]))[0], FL.PATH_B.dir(np.array([s]))[0]
        b = q + np.array([d[1], -d[0]]) * 0.19
        ln, ang = np.linalg.norm(b - a), math.atan2(b[1] - a[1], b[0] - a[0])
        parts = []
        for sy in (-1, 1):
            F = T(a[0], Y + sy * 0.44, a[1]) @ Matrix.Rotation(-ang, 4, "Y")
            parts.append((L.box("bar", ln + 0.10, 0.018, 0.075, 0.004, 2, [lac]), F @ T(ln / 2, 0, 0)))
            parts.append((L.box("rib", ln + 0.10, 0.05, 0.014, 0.004, 2, [lac]), F @ T(ln / 2, sy * 0.018, 0)))
            for x in (0.0, ln):
                parts.append((L.lathe("pin", [(0.0001, 0.030), (0.020, 0.030), (0.030, 0.022), (0.033, 0.0)], 24, axis="Y", mats=[br]), F @ T(x, sy * 0.042, 0) @ (T() if sy > 0 else Rz(180))))
        me = L.join("strut", parts)
        L.autosmooth(me, 40)
        L.obj("strut", me, c)

    # ------------------------------------------------------------------
    def pose(self, t):
        run = dict(a=float(FL.first(t)), climb=float(FL.climb(t)), b=float(FL.second(t)) + FL.ORIGIN - FL.B0)
        SP, SQ, SO = [], [], []
        for r, k in zip(self.runs, ("a", "climb", "b")):
            r.pose(run[k])
            p, q = r.lp.shoes(run[k])
            SP.append(p), SQ.append(q), SO.append(FL.shod(np.arange(r.lp.n)) if k == "b" else np.ones(r.lp.n, bool))
        self.shoes.set(pos=np.concatenate(SP), rot=np.concatenate(SQ), size=np.repeat(np.concatenate(SO).astype(float)[:, None], 3, 1))

        n = self.n
        pos, rot, on = np.zeros((n, 3)), np.tile([1.0, 0, 0, 0], (n, 1)), np.zeros(n)
        idx, tone = np.zeros(n), np.ones(n)
        # The first belt.
        k, p, q = FL.on_first(t)
        m = k != FL.SAM_A
        i = np.mod(k[m], self.NA)
        pos[i], rot[i], on[i] = p[m], q[m], 1
        idx[i], tone[i] = FL.face_first(k[m])
        # The second: coming out of the tray, along it, up the ramp, and over the end.
        self.now = None
        k, p, q = FL.on_second(t)
        i = self.NA + np.mod(k, self.NB)
        pos[i], rot[i], on[i] = p, q, 1
        idx[i], tone[i] = FL.face_second(k)
        self.now = (i, p, q)
        k, xb = FL.coming_out(t)
        if len(k):
            i = self.NA + np.mod(k, self.NB)
            pos[i], rot[i] = FL.out_of(xb, *FL.lies(k))
            for j in np.flatnonzero(k == FL.LAST_OUT):
                P, Y_ = FL.lies(k[j : j + 1])
                pos[i[j]], rot[i[j]] = FL.last_out(t, P, Y_)
            on[i] = 1
            idx[i], tone[i] = FL.face_second(k)
        if FL.ENDS_FROM < t:
            k, p, q = FL.ends().at(t)
            if len(k):
                i = self.NA + np.mod(k, self.NB)
                pos[i], rot[i], on[i] = p, q, 1
                idx[i], tone[i] = FL.face_second(k)
        self.pos, self.rot = pos, rot
        self.tiles.set(pos=pos, rot=rot, size=np.repeat(on[:, None], 3, 1), id=idx, tone=tone, glow=np.zeros(n))

    def nudge(self, dz, turn):
        """A blow goes through what stands on the second belt: up by dz, turned by `turn` (presses.py)."""
        i, p, q = self.now
        pos, rot = self.pos.copy(), self.rot.copy()
        pos[i] = p + np.stack([0 * dz, 0 * dz, dz], 1)
        rot[i] = L.quat_mul(turn, q)
        self.tiles.set(pos=pos, rot=rot)

    def show(self, on):
        self.c.hide_render = not on
