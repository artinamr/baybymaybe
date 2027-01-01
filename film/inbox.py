"""
THE INBOX: an in-tray the height of a house. Sam's job falls to the bottom of
it; all night the others fall on top. A station clock hangs beside it.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import lib as L
import mats as M
import crowd as CR
import flow as FL
import sam as SM
import tile as TL
import timeline as TM
from lib import Rx, Ry, Rz, S, T

X, Y = TM.INBOX_X, TM.LINE_Y
FLOOR = FL.TRAY
DZ = FL.DZ
N = FL.N
G = FL.G
SLIDERS = FL.SLIDERS
GIVE = 0.40                    # how long they take to get going


class Pile:
    """No Blender: how each of the 128 lies in the morning, and how the whole stack moves (its way there: flow.Night)."""

    def __init__(self):
        rng = np.random.default_rng(71)
        n = self.n = N
        i = self.i = np.arange(n)
        self.z = FLOOR + TL.D / 2 + i * DZ
        # A stack never sits square: a slow wander, and each its own way.
        wx = np.cumsum(rng.normal(0, 1, n))
        wy = np.cumsum(rng.normal(0, 1, n))
        k = np.ones(9) / 9
        wx, wy = np.convolve(wx, k, "same"), np.convolve(wy, k, "same")
        wx, wy = (wx - wx[0]) / (np.abs(wx).max() + 1e-6), (wy - wy[0]) / (np.abs(wy).max() + 1e-6)
        self.x = X + 0.045 * wx + rng.normal(0, 0.010, n)
        self.y = Y + 0.040 * wy + rng.normal(0, 0.009, n)
        self.yaw = 0.05 * np.convolve(np.cumsum(rng.normal(0, 1, n)) / 6, k, "same") + rng.normal(0, 0.026, n)
        self.yaw = np.clip(self.yaw, -0.13, 0.13)
        self.x[0], self.y[0], self.yaw[0] = X, Y, 0
        self.night = FL.Night(self.x, self.y, self.yaw)
        self.land = self.night.land.copy()
        self.land[0] = SM.LAND
        self.id, self.tone = self.night.id, self.night.tone

    def lean(self, t):
        """The whole stack sways as it grows, and more when it is about to give."""
        c = TM._night(t) * (1 - float(TM._s5((t - TM.SLIDE - 0.4) / 1.0)))
        return 0.05 * float(c) * math.sin(1.9 * t) + 0.13 * float(TM._s5((t - (TM.SLIDE - 0.85)) / 0.85)) * (1 - float(TM._s5((t - TM.SLIDE - 0.1) / 1.2)))

    def at(self, t):
        """All 128 (Sam's is the first, and its own tile): pos, rot, seen."""
        nt = self.night
        p, q, on, down = nt.at(t)
        on[0] = t >= SM.LAND
        if on[0]:
            p[0], q[0] = (self.x[0], self.y[0], self.z[0]), FL.FLAT
        # The lean: sheared, more towards the top; towards us. (It takes each one in as it comes down.)
        u = np.clip((t - nt.go) / nt.T, 0, 1)
        k = self.lean(t) * np.where(np.arange(self.n) == 0, 1, u * u * (3 - 2 * u))
        h = np.clip((p[:, 2] - FLOOR) / (N * DZ), 0, 1)
        p[:, 1] -= k * h ** 2.2
        p[:, 0] += 0.35 * k * h ** 2.2
        # The bottom one is drawn out from under them, and they all come down by one.
        a = SM.OUT + FL.CLEAR
        d = DZ * float(np.clip((t - a) / 0.10, 0, 1)) ** 2
        b = max(0.0, t - a - 0.10)
        wob = 0.012 * math.exp(-b * 5) * math.sin(b * 26)
        i = np.arange(self.n) > 0
        p[:, 2] -= np.where(i & down, d, 0)
        p[:, 0] += np.where(i & down, wob * h, 0)
        return p, q, on


def clock_face():
    m = L.Mat("clockface")
    o = m.coord("Object")
    x, _, z = m.xyz(o)
    r = 0.86
    uv = m.vec(m.add(m.math("DIVIDE", x, 2 * r), 0.5), m.add(m.math("DIVIDE", z, 2 * r), 0.5), 0)
    ink = m.image(os.path.join(M.PRINT, "clock.png"), uv, data=True, interp="Cubic", ext="EXTEND")
    n = m.noise(3, 6, 0.6)
    c = m.mix(ink, m.mix(n, (0.78, 0.755, 0.70), (0.86, 0.845, 0.80)), (0.008, 0.008, 0.01))
    m.bsdf(c, m.ramp(n, 0.10, 0.24), coat=0.5, coat_rough=0.05, emit=m.mix(ink, (1.0, 0.86, 0.66), (0.0, 0.0, 0.0)), emit_strength=0.42)
    return m.done()


class Clock:
    """A railway clock on two thin wires (they cross the board behind), lit a little from inside."""

    def __init__(self, c, at=(-5.55, 6.0, 6.35), roof=16.6):
        self.at = at
        lac, br = M.lacquer(), M.brass()
        r = 0.86
        case = [(0.0001, 0.26), (r * 0.5, 0.25), (r * 0.92, 0.20), (r + 0.06, 0.12), (r + 0.085, 0.02), (r + 0.09, -0.10), (r + 0.075, -0.145), (r + 0.04, -0.16), (r + 0.01, -0.150), (r + 0.004, -0.11)]
        parts = [(L.lathe("case", case, 112, axis="Y"), T(), lac)]
        parts.append((L.lathe("bz", [(r + 0.004, -0.118), (r + 0.004, -0.128), (r - 0.022, -0.134), (r - 0.030, -0.122), (r - 0.030, -0.108)], 112, axis="Y"), T(), br))
        for s in (-1, 1):
            parts.append((L.lathe("rod", [(0.004, 0.0), (0.004, roof - at[2])], 8), T(s * 0.42, 0.05, r * 0.86), lac))
            parts.append((L.lathe("boss", [(0.0001, 0.16), (0.032, 0.155), (0.05, 0.12), (0.055, 0.0)], 24), T(s * 0.42, 0.05, r * 0.88), br))
        me = L.join("clock", parts)
        L.autosmooth(me, 40)
        L.obj("clock.case", me, c).location = at
        f = L.obj("clock.face", L.lathe("face", [(r, 0.0), (0.0001, 0.0)], 96, axis="Y", mats=[clock_face()]), c)
        f.location = (at[0], at[1] - 0.105, at[2])
        ink = L.flat("hands", (0.006, 0.006, 0.008), 0.3)

        def hand(name, ln, w0, w1, tail, y):
            o = [(-w0 / 2, -tail), (w0 / 2, -tail), (w1 / 2, ln), (-w1 / 2, ln)]
            ob = L.obj(name, L.extrude(name, o, 0.012, 0.003, 2, mats=[ink]), c)
            ob.location = (at[0], at[1] + y, at[2])
            return ob

        self.h = hand("clock.h", 0.46, 0.085, 0.060, 0.15, -0.120)
        self.m = hand("clock.m", 0.735, 0.062, 0.038, 0.19, -0.136)
        L.obj("clock.pin", L.lathe("pin", [(0.0001, -0.03), (0.035, -0.026), (0.045, -0.01), (0.045, 0.03)], 24, axis="Y", mats=[br]), c).location = (at[0], at[1] - 0.142, at[2])

    def pose(self, h):
        self.h.rotation_euler = (0, (h % 12) / 12 * 2 * math.pi, 0)
        self.m.rotation_euler = (0, (h % 1) * 2 * math.pi, 0)


class Inbox:
    def __init__(self):
        c = self.c = L.collection("inbox")
        lac, br, st = M.lacquer(), M.brass(), M.steel()
        px, py, top = 0.485, 0.375, 10.35
        # Four posts with ball ends, drawn in by hoops: a letter tray, drawn out to a tower.
        parts = []
        post = [(0.034, 0.0), (0.034, top - FLOOR), (0.050, top - FLOOR + 0.01), (0.050, top - FLOOR + 0.03), (0.030, top - FLOOR + 0.045)] + [(0.062 * math.sin(a), top - FLOOR + 0.095 - 0.062 * math.cos(a)) for a in np.linspace(0.45, math.pi - 0.001, 16)]
        pm = L.lathe("post", post, 24)
        for sx in (-1, 1):
            for sy in (-1, 1):
                parts.append((pm, T(sx * px, sy * py, FLOOR), br))
                for z in np.arange(FLOOR + 1.85, top, 1.85):
                    parts.append((L.lathe("col", [(0.034, -0.035), (0.050, -0.03), (0.050, 0.03), (0.034, 0.035)], 24), T(sx * px, sy * py, z), lac))
        hoop = []
        for z in np.arange(FLOOR + 1.85, top, 1.85):
            for sy in (-1, 1):
                if sy < 0:
                    continue  # (open to the front: you see every edge)
                parts.append((L.box("h", px * 2, 0.018, 0.045, 0.004, 2), T(0, sy * py, z), lac))
            for sx in (-1, 1):
                if sx < 0 and z > 9:
                    continue  # (and to the left at the top: they come in there)
                parts.append((L.box("h", 0.018, py * 2, 0.045, 0.004, 2), T(sx * px, 0, z), lac))
        # The tray itself: a shallow iron pan, its lip rolled, open where the bottom one leaves.
        parts.append((L.box("pan", px * 2 + 0.16, py * 2 + 0.16, 0.05, 0.014, 3), T(0, 0, FLOOR - 0.03), lac))
        parts.append((L.box("lip", px * 2 + 0.20, 0.035, 0.11, 0.012, 3), T(0, py + 0.085, FLOOR + 0.005), lac))
        parts.append((L.box("lip", 0.035, py * 2 + 0.16, 0.11, 0.012, 3), T(-px - 0.085, 0, FLOOR + 0.005), lac))
        # On a cast pedestal.
        ped = [(0.62, 0.0), (0.62, 0.05), (0.60, 0.07), (0.34, 0.12), (0.22, 0.22), (0.17, 0.42), (0.155, 0.70), (0.19, 0.80), (0.21, 0.84), (0.19, 0.88), (0.22, 0.98), (0.34, 1.12), (0.42, 1.20), (0.44, FLOOR - 0.05 - TM.DECK)]
        parts.append((L.lathe("ped", ped, 72), T(0, 0, TM.DECK), lac))
        for k in range(8):
            a = math.radians(45 * k + 22.5)
            parts.append((L.lathe("nut", [(1e-4, 0.035), (0.020, 0.035), (0.027, 0.028), (0.028, 0.0)], 6, smooth=False), T(0.52 * math.cos(a), 0.52 * math.sin(a), TM.DECK + 0.055), st))
        me = L.join("inbox", parts)
        L.autosmooth(me, 38)
        L.obj("inbox.frame", me, c).location = (X, Y, 0)
        # Its plate.
        pw, ph = 1.56, 0.38
        self.plate = L.obj("inbox.plate", L.slab("plate", pw, ph, 0.03, r=0.05, bevel=0.007, seg=6, bseg=3, mats=[self.plate_mat("plate-inbox.png", pw, ph), br], side_mat=1), c)
        self.plate.location = (X, Y - py - 0.20, FLOOR - 0.30)
        for sx in (-1, 1):
            L.obj("arm", L.box("arm", 0.05, 0.16, 0.05, 0.01, 2, [lac]), c).location = (X + sx * 0.36, Y - py - 0.11, FLOOR - 0.20)
        # The badge: red enamel, on a carriage that rides the front post as the pile grows.
        self.badge = L.obj("badge", L.lathe("badge", [(0.0001, -0.050), (0.36, -0.050), (0.425, -0.046), (0.452, -0.032), (0.460, -0.008), (0.460, 0.010), (0.450, 0.022), (0.0001, 0.022)], 112, axis="Y", mats=[self.badge_mat()]), c)
        self.ring = L.obj("badgering", L.lathe("br", [(0.455, -0.022), (0.478, -0.026), (0.492, -0.012), (0.492, 0.02), (0.478, 0.032), (0.44, 0.032)], 112, axis="Y", mats=[br]), c)
        car = L.join("carriage", [(L.lathe("cc", [(0.036, -0.14), (0.062, -0.13), (0.062, 0.13), (0.036, 0.14)], 28), T(), br), (L.box("ca", 0.30, 0.035, 0.07, 0.01, 2), T(0.16, -0.055, 0), lac)])
        self.car = L.obj("carriage", car, c)
        self.px, self.py = px, py
        self.pile = Pile()
        self.ntiles = N + sum(FL.WAITING) + (FL.DAY[1] - FL.DAY[0] + 1) + FL.EVE_MANY
        self.tiles = L.Copies("pile", TL.mesh("piletile", [M.china("china.new", old=0.10)]), self.ntiles, c)
        self.clock = Clock(c)
        z = os.path.join(L.HERE, "data", "slide.npz")
        self.sl = np.load(z) if os.path.exists(z) else None
        if self.sl is not None:
            self.sp, self.sr = self.sl["pos"].astype(float), self.sl["rot"].astype(float)

    def plate_mat(self, png, w, h):
        m = L.Mat("plate." + png)
        x, _, z = m.xyz(m.coord("Object"))
        uv = m.vec(m.add(m.math("DIVIDE", x, w), 0.5), m.add(m.math("DIVIDE", z, h), 0.5), 0)
        ink = m.image(os.path.join(M.PRINT, png), uv, data=True, interp="Cubic", ext="EXTEND")
        n = m.noise(4, 7, 0.6)
        m.bsdf(m.mix(ink, m.mix(n, (0.006, 0.0065, 0.008), (0.012, 0.0125, 0.014)), (0.80, 0.77, 0.70)), m.ramp(n, 0.10, 0.24), coat=0.7, coat_rough=0.05)
        return m.done()

    def badge_mat(self):
        m = L.Mat("badge")
        x, _, z = m.xyz(m.coord("Object"))
        v = m.node("ShaderNodeValue")
        v.name = "n"
        r = 0.46
        i = v.outputs[0]
        col = m.math("MODULO", i, 16)
        row = m.math("FLOOR", m.math("DIVIDE", i, 16))
        u = m.ramp(m.add(m.math("DIVIDE", x, 2 * r), 0.5), 0.01, 0.99)
        w = m.ramp(m.add(m.math("DIVIDE", z, 2 * r), 0.5), 0.01, 0.99)
        uv = m.vec(m.math("DIVIDE", m.add(col, u), 16), m.math("DIVIDE", m.add(m.sub(8, row), w), 9), 0)
        ink = m.image(os.path.join(M.PRINT, "badge.png"), uv, data=True, interp="Cubic", ext="EXTEND")
        n = m.noise(4, 7, 0.6)
        c = m.mix(ink, m.mix(n, (0.62, 0.018, 0.012), (0.72, 0.028, 0.018)), (0.86, 0.84, 0.80))
        m.bsdf(c, m.ramp(n, 0.07, 0.16), coat=1.0, coat_rough=0.03, emit=c, emit_strength=m.mixf(ink, 0.15, 0.55))
        self.bn = v
        return m.done()

    # ------------------------------------------------------------------
    def count(self, t):
        """What the badge says: how many are in the tray."""
        if t < SM.LAND:
            return len(FL.day_tray(t)[0])
        if t > FL.EVE:
            # (One lands as another leaves: that is no change, not one picture of 58.)
            return min(FL.eve_count(t), FL.eve_count(t + 0.1)) if t < 83.5 else FL.eve_count(t)
        n = int((self.pile.land <= t).sum())
        if t > TM.SLIDE + 0.55:
            n = N - int(np.clip((t - TM.SLIDE - 0.55) / 0.75, 0, 1) * SLIDERS)
        if t > SM.OUT + FL.CLEAR:
            n = N - SLIDERS - 1
        return n

    def top(self, t):
        """How high the pile is, in tiles, without a step: what the badge's carriage follows."""
        def f(t):
            if t < SM.LAND:
                k, h = FL.day_tray(t)
                return float(h.max()) + 1 if len(k) else 0.0
            if t > FL.EVE:
                return float(FL.EVE_N)
            # (Six land at once at the height of the night: each is taken in over half a second, or it would climb in steps.)
            n = float(TM._s5(np.clip((t - self.pile.land[1:]) / 0.5 + 0.5, 0, 1)).sum()) + 1
            n -= SLIDERS * float(TM._s5((t - TM.SLIDE - 0.3) / 0.9))
            return n - float(TM._s5((t - SM.OUT - FL.CLEAR) / 0.3))
        u = np.linspace(-0.96, 0.96, 25)
        k = np.cos(u * np.pi / 2) ** 2
        return float((k * [f(t + 0.24 * d) for d in u]).sum() / k.sum())

    def pose(self, t):
        self.clock.pose(TM.hours(t))
        t = min(t, 85.9)               # (then the wind has them)
        n = self.ntiles
        P, Q, O = np.zeros((n, 3)), np.tile([1.0, 0, 0, 0], (n, 1)), np.zeros(n)
        I, K = np.zeros(n), np.ones(n)
        day = t < 33.0
        eve = t > FL.EVE
        # The night's.
        if not day and not eve:
            p, q, on = self.pile.at(t)
            if t > TM.SLIDE - GIVE / 2 and self.sl is not None:
                # (They begin from nothing: for its first GIVE seconds the simulation's clock only gets going. What the pile still leans is added.)
                w = np.clip((t - TM.SLIDE) / GIVE + 0.5, 0, 1)
                f0 = (TM.SLIDE - float(self.sl["t0"])) * 60
                f = np.clip(f0 + (GIVE * (w ** 3 - w ** 4 / 2) if w < 1 else t - TM.SLIDE) * 60, 0, len(self.sp) - 1.001)
                i = int(f)
                u = f - i
                m = np.arange(N - SLIDERS, N)
                a, b = self.sp[i], self.sp[i + 1]
                p[m] = a + (b - a) * u + (p[m] - self.sp[int(round(f0))] if t < TM.SLIDE else 0)
                q[m] = L.slerp(self.sr[i], self.sr[i + 1], u)
            P[:N], Q[:N], O[:N] = p, q, on
            O[0] = 0                       # (Sam's is its own tile)
        elif eve and self.sl is not None:
            # (The eleven lie where they fell.)
            m = np.arange(N - SLIDERS, N)
            P[m], Q[m], O[m] = self.sp[-1], self.sr[-1], 1
        I[:N], K[:N] = self.pile.id, self.pile.tone
        # Still on the climbing belt when it stops in the morning.
        o = N
        p, q, i = FL.waiting(t)
        P[o + i], Q[o + i], O[o + i] = p, q, 1
        w = sum(FL.WAITING)
        I[o:o + w], K[o:o + w] = FL.prints(59, FL.LATE)[0][:w], FL.prints(59, FL.LATE)[1][:w]
        # The day's own.
        o += w
        if t < 34:
            k, h = FL.day_tray(t)
            p, a = FL.lies(k)
            i = o + k - FL.DAY[0]
            p[:, 2] += h * DZ
            P[i], Q[i], O[i] = p, L.quat_mul(CR.qz(a), np.tile(FL.FLAT, (len(k), 1))), 1
            I[i], K[i] = FL.face_second(k)
        # And another evening's, a year on: as many come as go.
        o += FL.DAY[1] - FL.DAY[0] + 1
        if eve:
            k, p, q = FL.evening(t)
            i = o + np.mod(k, FL.EVE_MANY)
            P[i], Q[i], O[i] = p, q, 1
            I[i], K[i] = FL.face_second(k)
        self.tiles.set(pos=P, rot=Q, size=np.repeat(O[:, None], 3, 1), id=I, tone=K, glow=np.zeros(n))
        self.bn.outputs[0].default_value = float(self.count(t))
        # The carriage follows the top of the pile.
        z = max(FLOOR + 0.42 + DZ * self.top(t), FLOOR + 0.62)
        self.car.location = (X + self.px, Y - self.py, z)
        for b in (self.badge, self.ring):
            b.location = (X + self.px + 0.50, Y - self.py - 0.10, z)

    def show(self, on):
        self.c.hide_render = not on


if __name__ == "__main__":
    # The eleven: what the simulation needs to know.
    pl = Pile()
    t = TM.SLIDE
    p, q, _ = pl.at(t)
    m = np.arange(N - SLIDERS, N)
    rng = np.random.default_rng(4)
    k = (m - m[0]) / (SLIDERS - 1)
    vel = np.stack([rng.normal(0.10, 0.10, SLIDERS), -(1.25 + 1.5 * k), np.zeros(SLIDERS)], 1)
    spin = np.stack([rng.normal(0.25, 0.1, SLIDERS), rng.normal(0, 0.12, SLIDERS), rng.normal(0, 0.5, SLIDERS)], 1)
    zt = p[m[0], 2] - TL.D / 2
    lean = pl.lean(t)
    boxes = np.array([[p[m[0] - 1, 0], p[m[0] - 1, 1], (zt + 2.0) / 2 + 0.0, 0.72, 0.50, zt - 2.0 - 0.004], [-16.75, -0.8, 0.45, 82.5, 6.8, 0.9], [X, Y, 1.55, 0.9, 0.9, 1.3]])
    np.savez(L.argv()[0], pos=p[m], rot=q[m], vel=vel, spin=spin, when=np.full(SLIDERS, t), t0=t - 0.1, t1=t + 4.0, boxes=boxes)
    print("slide in; top", p[:, 2].max().round(2), "lean", round(lean, 3))
