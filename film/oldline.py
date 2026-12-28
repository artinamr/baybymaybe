"""
THE OLD LINE: a leather belt on rollers in an iron frame, on cast legs, with a
brass shoe for every job. It climbs to the inbox, runs behind the wheel and
through the presses, and stops in mid-air.
"""
import math

import bpy
import numpy as np

import lib as L
import mats as M
import oldpaths as OP
import tile as TL
import timeline as TM
from lib import Rx, Ry, Rz, S, T

Y = TM.LINE_Y
Z = TM.BELT
XIN = TM.INBOX_X


def leg_mesh(h, spread=0.62, w=0.34):
    """A cast leg seen from the side of the line: two feet, an arched web, a head that carries the frame."""
    lac = M.lacquer()
    n = 22
    z = np.linspace(0, h, n)
    u = z / h
    out_x = w + (spread - w) * (1 - u) ** 2.1
    in_x = np.maximum(out_x - 0.105 - 0.03 * u, 0.0)
    # Between the feet an arch, above it a waist with an oval window.
    arch_h = h * 0.42
    a = np.linspace(0, math.pi, 22)
    outer = np.concatenate([np.stack([out_x, z], 1), np.stack([-out_x[::-1], z[::-1]], 1)])
    hw = spread - 0.13
    arch = np.concatenate([[[hw, -0.02]], np.stack([np.cos(a) * hw * (0.86 + 0.14 * np.cos(a) ** 2), 0.03 + np.sin(a) * arch_h], 1), [[-hw, -0.02]]])
    base = np.concatenate([np.stack([out_x, z], 1), np.stack([-out_x[::-1], z[::-1]], 1), arch[::-1]])
    zz = np.linspace(arch_h + 0.17, h - 0.16, 14)
    uu = zz / h
    xi = np.maximum(w + (spread - w) * (1 - uu) ** 2.1 - 0.11, 0.03) * np.sin(np.linspace(0.35, math.pi - 0.35, 14)) ** 0.35
    win = np.concatenate([np.stack([xi, zz], 1), np.stack([-xi[::-1], zz[::-1]], 1)])[::-1]
    web = L.extrude("web", base, 0.045, 0.010, 3, [win], [lac], axis="X")
    lipo = L.extrude("lip", np.concatenate([np.stack([out_x, z], 1), np.stack([-(out_x[::-1]), z[::-1]], 1), np.stack([-(out_x - 0.03), np.maximum(z, 0.0)], 1), np.stack([(out_x - 0.03)[::-1], z[::-1]], 1)]), 0.13, 0.008, 2, (), [lac], axis="X")
    parts = [(web, T()), (lipo, T())]
    for s in (-1, 1):
        parts.append((L.box("pad", 0.24, 0.24, 0.04, 0.01, 2, [lac]), T(0, s * (spread - 0.02), 0.02)))
        parts.append((L.lathe("nut", [(1e-4, 0.032), (0.016, 0.032), (0.022, 0.026), (0.023, 0.0)], 6, mats=[M.steel()], smooth=False), T(0.07, s * (spread + 0.03), 0.04)))
    parts.append((L.box("head", 0.2, w * 2 + 0.1, 0.06, 0.012, 2, [lac]), T(0, 0, h - 0.03)))
    me = L.join("leg", parts)
    L.autosmooth(me, 40)
    return me


class Run:
    """One stretch of the line: frame, rollers, belt, all following a path in XZ."""

    def __init__(self, c, name, pts, legs=(), width=0.60, cap=(True, True), broken=False):
        self.path = p = L.Path(pts, 900) if len(pts) > 2 else L.Path([pts[0], ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2), pts[1]], 400)
        lac = M.lacquer()
        w = width / 2
        # Side channels, their flanges outward, and a brass-topped guard.
        ch = [(0.0, -0.20), (0.075, -0.20), (0.075, -0.182), (0.016, -0.176), (0.016, -0.044), (0.075, -0.038), (0.075, -0.02), (0.0, -0.02)]
        parts = []
        for s in (-1, 1):
            prof = [(s * (w + 0.03 + a), b) for a, b in ch]
            parts.append((L.sweep("chan", p, prof if s > 0 else prof[::-1], Y, 1.2, [lac], 40), T()))
            g = [(s * (w + 0.012 + a), b) for a, b in ((0, 0.0), (0.018, 0.0), (0.018, 0.040), (0.0, 0.040))]
            parts.append((L.sweep("guard", p, g if s > 0 else g[::-1], Y, 1.2, [M.brass()], 40), T()))
        L.obj(name + ".frame", L.join(name + ".frame", parts), c)
        # The belt: leather, its top at the path; its return under the rollers.
        bp = [(-w, -0.012), (w, -0.012), (w, -0.001), (w - 0.004, 0.0), (-w + 0.004, 0.0), (-w, -0.001)]
        self.belt = L.obj(name + ".belt", L.sweep("belt", p, bp, Y, 0.5, [M.leather("beltleather")], 60), c)
        rp = [(-w, -0.262), (w, -0.262), (w, -0.250), (-w, -0.250)]
        L.obj(name + ".return", L.sweep("return", p, rp, Y, 0.8, [M.leather("beltleather")], 60), c)
        # Rollers under it, with brass ends.
        k = max(2, int(p.len / 0.46))
        self.rs = (np.arange(k) + 0.5) / k * p.len
        r = 0.052
        me = L.join("roller", [(L.lathe("ro", [(1e-3, -w - 0.005), (r * 0.94, -w - 0.005), (r, -w + 0.004), (r, w - 0.004), (r * 0.94, w + 0.005), (1e-3, w + 0.005)], 22, axis="Y"), T(), M.steel()),
                               (L.lathe("re", [(0.018, -w - 0.115), (0.026, -w - 0.115), (0.03, -w - 0.108), (0.03, w + 0.108), (0.026, w + 0.115), (0.001, w + 0.115)], 18, axis="Y"), T(), M.brass())])
        self.roll = L.Copies(name + ".rollers", me, k, c)
        q, d = p.at(self.rs), p.dir(self.rs)
        up = np.stack([-d[:, 1], d[:, 0]], 1)
        self.rp = np.stack([q[:, 0] - up[:, 0] * (r + 0.013), np.full(k, Y), q[:, 1] - up[:, 1] * (r + 0.013)], 1)
        # Bolts along the frame.
        bs = np.arange(0.25, p.len, 0.46)
        q, d = p.at(bs), p.dir(bs)
        up = np.stack([-d[:, 1], d[:, 0]], 1)
        pts2 = np.stack([q[:, 0] - up[:, 0] * 0.11, np.full(len(bs), Y - w - 0.046), q[:, 1] - up[:, 1] * 0.11], 1)
        L.bolts(name + ".bolts", pts2, 0.016, 0.014, "-Y", M.brass(), c)
        for x in legs:
            s = np.interp(x, p.p[:, 0], p.s)
            z = float(p.at(s)[1])
            h = z - 0.20 - TM.DECK
            o = L.obj(name + ".leg", leg_mesh(h, 0.62 + 0.05 * max(0, h - 1.2), 0.34), c)
            o.location = (x, Y, TM.DECK)

    def pose(self, ph):
        k = len(self.rs)
        a = np.full(k, ph / 0.052)
        self.roll.set(pos=self.rp, rot=L.quat_axis(np.tile([0, 1.0, 0], (k, 1)), np.mod(a, 2 * np.pi)))


# --------------------------------------------------------------------------
class Riders:
    """The jobs on the belt, each in its brass shoe."""

    def __init__(self, c, n=170):
        self.n = n
        rng = np.random.default_rng(8)
        self.tiles = L.Copies("riders", TL.mesh("rider", [M.china("china.new", old=0.10)]), n, c)
        self.shoes = L.Copies("shoes", TL.shoe(), n, c)
        self.idx = rng.integers(0, 32, 4096)
        self.tone = 0.55 + 0.45 * rng.random(4096)

    def set(self, P, Q, ids, on, shoes=None, rock=None):
        n = self.n
        m = len(P)
        pos = np.zeros((n, 3))
        rot = np.tile([1.0, 0, 0, 0], (n, 1))
        size = np.zeros((n, 3))
        pos[:m], rot[:m] = P, Q
        size[:m] = np.asarray(on, float)[:, None]
        i = np.zeros(n, int)
        i[:m] = np.mod(ids, 4096)
        self.tiles.set(pos=pos, rot=rot, size=size, id=self.idx[i], tone=self.tone[i], glow=np.zeros(n))
        if shoes is not None:
            sp, sq, so = shoes
            pos2, rot2, size2 = np.zeros((n, 3)), np.tile([1.0, 0, 0, 0], (n, 1)), np.zeros((n, 3))
            k = min(n, len(sp))
            pos2[:k], rot2[:k], size2[:k] = sp[:k], sq[:k], np.asarray(so, float)[:k, None]
            self.shoes.set(pos=pos2, rot=rot2, size=size2)


def heading(d):
    """The turn that leans a tile with the slope of the belt (d = direction in XZ)."""
    a = np.arctan2(d[:, 1], d[:, 0])
    return L.quat_axis(np.tile([0, 1.0, 0], (len(d), 1)), -a)


def climb_offset(t):
    """The climbing belt: Sam's shoe is on it at s = 0.6 when the tile gets there; by night it runs far faster."""
    import sam as SM

    base = 0.6 + OP.climb_speed * (t - SM.THROUGH)
    fast = 9.0 * (float(TM._ramp(t, 33.6, 34.6)) - float(TM._ramp(t, 38.4, 39.6)))
    return base + fast


class OldLine:
    def __init__(self):
        c = self.c = L.collection("oldline")
        F0, F1 = TM.FORECOURT
        self.a = Run(c, "in", [(-58.0, Z), (F0 + 0.2, Z)], legs=np.arange(-56.0, F0 - 1, 3.8))
        self.climb = Run(c, "climb", OP.CLIMB_PTS, legs=(-18.6, -15.9, -13.4, -11.2))
        self.b = Run(c, "mid", [(-7.6, Z), (OP.RAMP_PTS[0][0], Z)], legs=(-6.6, -3.0, 3.0, 5.4, 10.25, 15.75))
        self.r = Run(c, "ramp", OP.RAMP_PTS, legs=(20.4, 23.4))
        self.runs = [self.a, self.climb, self.b, self.r]
        self.riders = Riders(c)
        self.end(c)

    def end(self, c):
        """Where it stops: the last roller, bent rails, the belt's torn tongue."""
        x, z = TM.RAMP[1], TM.RAMP[2]
        r = L.lathe("er", [(1e-3, -0.30), (0.10, -0.30), (0.106, -0.29), (0.106, 0.29), (0.10, 0.30), (1e-3, 0.30)], 36, axis="Y", mats=[M.steel()])
        self.er = L.obj("endroller", r, c)
        self.er.location = (x + 0.02, Y, z - 0.118)
        # A stay that never found its other half.
        for s in (-1, 1):
            pts = [(x - 1.9, Y + s * 0.36, z - 0.62), (x - 1.2, Y + s * 0.36, z - 1.05), (x - 0.4, Y + s * 0.37, z - 1.30), (x + 0.15, Y + s * 0.40, z - 1.34)]
            q = L.Path([(p[0], p[2]) for p in pts], 60)
            L.obj("stay", L.tube("stay", np.stack([q.p[:, 0], np.full(60, Y + s * 0.37), q.p[:, 1]], 1), 0.028, 14, mats=[M.lacquer()]), c)

    # ------------------------------------------------------------------
    def pose(self, t, hide=()):
        ph = float(TM.phase(t))
        for r in self.runs:
            r.pose(ph)
        self.er.rotation_euler = (0, ph / 0.106, 0)
        P, Q, I, O = [], [], [], []
        SP, SQ, SO = [], [], []
        # Every tile has a number; it passes x at phase = x + 58 + n * PITCH
        def lay(run, s0, tiles=True, lo=0.0, hi=None, off=None):
            p = run.path
            hi = p.len if hi is None else hi
            num0 = None
            if off is None:
                off = (ph - s0) % TM.PITCH
            else:
                num0 = np.floor(off / TM.PITCH)
                off = off % TM.PITCH
            s = np.arange(off, p.len, TM.PITCH)
            s = s[(s >= lo) & (s <= hi)]
            num = np.round((ph - s0 - s) / TM.PITCH).astype(int) if num0 is None else (1000 + num0 - np.floor(s / TM.PITCH)).astype(int)
            q, d = p.at(s), p.dir(s)
            up = np.stack([-d[:, 1], d[:, 0]], 1)
            h = heading(d)
            z0 = np.zeros(len(s))
            SP.append(np.stack([q[:, 0], np.full(len(s), Y), q[:, 1]], 1))
            SQ.append(h)
            SO.append(np.ones(len(s)))
            if tiles:
                P.append(np.stack([q[:, 0] + up[:, 0] * 0.275, np.full(len(s), Y), q[:, 1] + up[:, 1] * 0.275], 1))
                Q.append(h)
                I.append(num)
                O.append(np.ones(len(s)))

        lay(self.a, 0.0)
        lay(self.climb, 0, lo=0.4, hi=self.climb.path.len - 0.15, off=climb_offset(t))
        lay(self.b, 0.85)
        lay(self.r, 0.85 + self.b.path.len, hi=self.r.path.len - 0.02)
        P, Q, I, O = np.concatenate(P), np.concatenate(Q), np.concatenate(I), np.concatenate(O)
        self.at = (P, Q, I)
        for n in hide:
            O[I == n] = 0
        self.riders.set(P, Q, I, O, (np.concatenate(SP), np.concatenate(SQ), np.concatenate(SO)))

    def show(self, on):
        self.c.hide_render = not on
