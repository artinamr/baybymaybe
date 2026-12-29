"""
THE DRIVE: one wheel, turned by hand, and everything that hangs on it. The
helm's pinion turns a great cast gear twice the person's height; its axle
turns an upright shaft, and that the line shaft overhead, from which leather
belts run down to every machine. One turn at the helm, and all of it moves.
"""
import math

import bpy
import numpy as np

import lib as L
import mats as M
import timeline as TM
from lib import Rx, Ry, Rz, S, T

HX, HY, HZ = TM.WHEEL
SHAFT_Y, SHAFT_Z = 2.2, 7.2
GEAR_Y = -0.55
PIN_T, GEAR_T = 18, 108  # teeth
MOD = 0.0385  # pitch radius for one tooth
PIN_R, GEAR_R = PIN_T * MOD / 2, GEAR_T * MOD / 2  # 0.35 and 2.08
GEAR_Z = HZ + PIN_R + GEAR_R


def helm_mesh():
    """A ship's wheel: laminated rim, eight turned spokes that end in handles, a brass hub."""
    wood = M.planks("helmwood", 1.4, 0.55)
    brass, lac = M.brass(), M.lacquer()
    parts = []
    # the rim: a rounded square section with a brass band let into each face
    rim = [(0.465, -0.036), (0.473, -0.045), (0.487, -0.049), (0.583, -0.049), (0.597, -0.045), (0.605, -0.036), (0.605, 0.036), (0.597, 0.045), (0.583, 0.049), (0.487, 0.049), (0.473, 0.045), (0.465, 0.036), (0.465, -0.036)]
    parts.append((L.lathe("rim", rim, 144, axis="Y"), T(), wood))
    for s in (-1, 1):
        band = [(0.509, s * 0.047), (0.509, s * 0.0535), (0.513, s * 0.0550), (0.557, s * 0.0550), (0.561, s * 0.0535), (0.561, s * 0.047)]
        parts.append((L.lathe("band", band, 144, axis="Y"), T(), brass))
    # one turned spoke and its handle, along +Z (the grips' middle at r = 0.72)
    sp = [(0.030, 0.12), (0.033, 0.14), (0.025, 0.158), (0.022, 0.18), (0.028, 0.235), (0.034, 0.295), (0.029, 0.365), (0.023, 0.405), (0.026, 0.42), (0.033, 0.432), (0.033, 0.448), (0.028, 0.468)]
    ha = [(0.030, 0.595), (0.030, 0.612), (0.034, 0.618), (0.034, 0.626), (0.022, 0.636), (0.0160, 0.645), (0.0172, 0.672), (0.0190, 0.710), (0.0190, 0.738), (0.0180, 0.764), (0.0160, 0.780), (0.0175, 0.791), (0.0195, 0.800), (0.0180, 0.813), (0.0120, 0.822), (0.001, 0.826)]
    for i in range(8):
        R = Ry(45 * i)
        parts.append((L.lathe("spoke", sp, 28), R, wood))
        parts.append((L.lathe("handle", ha, 28), R, wood))
        parts.append((L.lathe("ferrule", [(0.0355, 0.606), (0.0365, 0.610), (0.0365, 0.632), (0.0355, 0.636)], 28), R, brass))
        for r in (0.494, 0.576):
            parts.append((L.lathe("pin", [(1e-4, 0.006), (0.008, 0.005), (0.011, 0.0)], 14), R @ T(0, -0.0495, r) @ Rx(90), brass))
    hub = [(0.001, -0.115), (0.022, -0.114), (0.040, -0.104), (0.046, -0.088), (0.046, -0.080), (0.070, -0.076), (0.112, -0.070), (0.128, -0.060), (0.134, -0.046), (0.134, 0.046), (0.128, 0.06), (0.06, 0.075), (0.06, 0.12)]
    parts.append((L.lathe("hub", hub, 64, axis="Y"), T(), brass))
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        parts.append((L.lathe("hb", [(1e-4, 0.012), (0.008, 0.012), (0.0105, 0.009), (0.0105, 0)], 6, smooth=False), T(0.098 * math.cos(a), -0.072, 0.098 * math.sin(a)) @ Rx(90), M.steel()))
    me = L.join("helm", parts)
    L.autosmooth(me, 38)
    return me


def gear_wheel(name, teeth, mod, width, rim=0.16, spokes=8, hub=0.30, toothmat=None, bodymat=None, web=True, bore=0.09):
    """A cast spoked gear, axis along Y: machined teeth, a deep rim, tapering spokes with ribs."""
    R = teeth * mod / 2
    body, tm = bodymat or M.iron(), toothmat or M.steel("teeth", (0.42, 0.38, 0.33), 0.3)
    parts = []
    ring = L.gear(teeth, R, mod * 2.1)
    hole = L.circle(R - mod * 1.1 - rim * 0.32, 180)[::-1]
    parts.append((L.extrude("teeth", ring, width, 0.0025, 1, [hole], smooth=True), T(), tm))
    r1, r0, w = R - mod * 1.25, R - rim, width / 2
    sec = [(r0, -w * 0.80), (r0 + 0.012, -w * 0.95), (r1 - 0.012, -w * 0.95), (r1, -w * 0.88), (r1, w * 0.88), (r1 - 0.012, w * 0.95), (r0 + 0.012, w * 0.95), (r0, w * 0.80), (r0 - 0.03, w * 0.25), (r0 - 0.03, -w * 0.25), (r0, -w * 0.80)]
    parts.append((L.lathe("rim", sec, 200, axis="Y"), T(), body))
    # Spokes: an I-section that widens into the hub and the rim.
    n = 26
    z = np.linspace(hub * 0.82, r0 + 0.01, n)
    u = (z - z[0]) / (z[-1] - z[0])
    half = 0.052 + 0.075 * (1 - u) ** 2.6 * (R / 2.0) ** 0.5 + 0.055 * u ** 7 + 0.018 * (1 - u)
    half *= min(1.0, R / 1.1) ** 0.6
    out = np.concatenate([np.stack([half, z], 1), np.stack([-half[::-1], z[::-1]], 1)])
    flat = L.extrude("spf", out, width * 0.30, 0.010, 3)
    rib = np.concatenate([np.stack([half * 0.26, z], 1), np.stack([-half[::-1] * 0.26, z[::-1]], 1)])
    ribm = L.extrude("spr", rib, width * 0.86, 0.012, 3)
    for i in range(spokes):
        A = Ry(360 / spokes * i)
        parts += [(flat, A, body), (ribm, A, body)]
    hs = [(bore, -w * 1.5), (hub * 0.62, -w * 1.5), (hub * 0.70, -w * 1.42), (hub * 0.72, -w * 1.05), (hub * 0.98, -w * 0.85), (hub, -w * 0.72), (hub, w * 0.72), (hub * 0.98, w * 0.85), (hub * 0.72, w * 1.05), (hub * 0.70, w * 1.42), (hub * 0.62, w * 1.5), (bore, w * 1.5)]
    parts.append((L.lathe("hub", hs, 72, axis="Y"), T(), body))
    me = L.join(name, parts)
    L.autosmooth(me, 34)
    return me


def bevel_gear(name, teeth, r, ang=45, face=0.16):
    """A bevel gear, axis along +Z, its small end up."""
    V, F = [], []
    prof = L.gear(teeth, 1.0, 2.2 / teeth * 2.0)
    k = len(prof)
    s = [(r, 0.0), (r - face * math.sin(math.radians(ang)), face * math.cos(math.radians(ang)))]
    for q, h in s:
        for x, y in prof:
            V.append((x * q, y * q, h))
    for j in range(k):
        F.append((j, (j + 1) % k, k + (j + 1) % k, k + j))
    F.append(list(range(k))[::-1])
    F.append([k + j for j in range(k)])
    g = L.mesh_from(name, V, F, None, True, [M.steel("teeth", (0.42, 0.38, 0.33), 0.3)])
    b = L.lathe("bh", [(r * 0.9, -0.045), (r * 0.45, -0.06), (r * 0.42, -0.14), (0.05, -0.145)], 40, mats=[M.iron()])
    me = L.join(name, [(g, T()), (b, T())])
    L.autosmooth(me, 30)
    return me


def pulley(name, r, w=0.24, spokes=5, bore=0.06):
    """A flat-belt pulley, axis along X, its face crowned a little."""
    body = M.iron("pulleyiron", 0.8)
    sec = [(r - 0.035, -w / 2), (r - 0.004, -w / 2), (r, -w / 2 + 0.006), (r + 0.006, 0), (r, w / 2 - 0.006), (r - 0.004, w / 2), (r - 0.035, w / 2), (r - 0.045, 0.02), (r - 0.045, -0.02), (r - 0.035, -w / 2)]
    parts = [(L.lathe("prim", sec, 96, axis="X"), T(), M.steel("pface", (0.45, 0.42, 0.38), 0.3))]
    hb = min(0.13, r * 0.42)
    n = 14
    u = np.linspace(0, 1, n)
    z = hb * 0.8 + (r - 0.04 - hb * 0.8) * u
    half = 0.022 + 0.026 * (1 - u) ** 2 + 0.018 * u ** 6
    # A gentle S to each spoke, as they were cast so they would not crack in cooling.
    bend = 0.07 * r * np.sin(u * math.pi)
    out = np.concatenate([np.stack([bend + half, z], 1), np.stack([bend[::-1] - half[::-1], z[::-1]], 1)])
    sp = L.extrude("ps", out, 0.045, 0.012, 3, axis="X")
    # (extrude's X axis lays the outline in YZ)
    for i in range(spokes):
        parts.append((sp, Rx(360 / spokes * i), body))
    parts.append((L.lathe("ph", [(bore, -w * 0.62), (hb * 0.8, -w * 0.62), (hb, -w * 0.5), (hb, w * 0.5), (hb * 0.8, w * 0.62), (bore, w * 0.62)], 40, axis="X"), T(), body))
    me = L.join(name, parts)
    L.autosmooth(me, 34)
    return me


def belt_loop(name, c1, r1, c2, r2, x, w=0.17, th=0.009, mat=None):
    """A flat leather belt round two pulleys whose axes run along X: centres (y, z)."""
    c1, c2 = np.asarray(c1, float), np.asarray(c2, float)
    d = c2 - c1
    D = np.linalg.norm(d)
    base = math.atan2(d[1], d[0])
    off = math.acos((r1 - r2) / D)
    pts = []
    a = np.linspace(base + off, base + 2 * math.pi - off, 40)
    pts += [c1 + (r1 + 0.008) * np.array([math.cos(q), math.sin(q)]) for q in a]
    a = np.linspace(base - off, base + off, 40)
    pts += [c2 + (r2 + 0.008) * np.array([math.cos(q), math.sin(q)]) for q in a]
    P = np.array(pts)
    # Straight runs hang a little.
    n = len(P)
    T_ = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T_ /= np.linalg.norm(T_, axis=1, keepdims=True)
    N = np.stack([T_[:, 1], -T_[:, 0]], 1)
    V = []
    for s, o in ((-w / 2, 0), (w / 2, 0), (w / 2, th), (-w / 2, th)):
        q = P + N * o
        V.append(np.stack([np.full(n, x + s), q[:, 0], q[:, 1]], 1))
    V = np.stack(V, 1).reshape(-1, 3)
    F = []
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(4):
            F.append((i * 4 + j, i * 4 + (j + 1) % 4, i2 * 4 + (j + 1) % 4, i2 * 4 + j))
    me = L.mesh_from(name, V, F, None, True, [mat or M.leather()])
    L.autosmooth(me, 40)
    return me


def pillow(name="pillow"):
    """A bearing block for the line shaft (axis X), with its oil cup."""
    lac, br = M.lacquer(), M.brass()
    o = [(-0.24, -0.16), (0.24, -0.16), (0.24, -0.11), (0.15, -0.09), (0.125, 0.0)] + [(0.125 * math.cos(a), 0.125 * math.sin(a)) for a in np.linspace(0.05, math.pi - 0.05, 18)] + [(-0.125, 0.0), (-0.15, -0.09), (-0.24, -0.11)]
    body = L.extrude("pb", o, 0.17, 0.012, 3, axis="X")
    parts = [(body, T(), lac), (L.lathe("bush", [(0.062, -0.105), (0.088, -0.105), (0.092, -0.1), (0.092, 0.1), (0.088, 0.105), (0.062, 0.105)], 40, axis="X"), T(), br)]
    cup = [(0.012, 0.0), (0.012, 0.03), (0.03, 0.036), (0.034, 0.045), (0.034, 0.085), (0.03, 0.093), (0.012, 0.1), (0.001, 0.101)]
    parts.append((L.lathe("cup", cup, 24), T(0, 0, 0.12), br))
    for y in (-0.19, 0.19):
        parts.append((L.lathe("nut", [(1e-4, 0.035), (0.018, 0.035), (0.024, 0.03), (0.026, 0.02), (0.026, 0)], 6, smooth=False), T(0, y, -0.11), M.steel()))
    return L.join(name, parts)


def post_mesh(h):
    """A slender cast column with a fluted shaft, a spread foot and an arm for the bearing."""
    lac = M.lacquer()
    n = 288
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    zs = [0, 0.03, 0.05, 0.10, 0.16, 0.24, 0.34, 0.37, 0.40, 0.46, 0.52, h * 0.5, h - 0.62, h - 0.56, h - 0.52, h - 0.46, h - 0.40, h - 0.30, h - 0.24, h - 0.16]
    rs = [0.25, 0.25, 0.245, 0.17, 0.135, 0.118, 0.112, 0.128, 0.128, 0.105, 0.098, 0.090, 0.082, 0.092, 0.104, 0.092, 0.082, 0.095, 0.16, 0.18]
    V, F = [], []
    rs, zs = L.fair(np.stack([rs, zs], 1), False).T
    # (The flutes run out into the plain shaft at both ends.)
    for z, r, fl in zip(zs, rs, 0.0055 * L.smoothstep(zs, 0.46, 0.53) * (1 - L.smoothstep(zs, h - 0.63, h - 0.56))):
        rr = r - fl * (0.5 + 0.5 * np.cos(a * 16)) ** 0.6 * 1.6
        V.append(np.stack([rr * np.cos(a), rr * np.sin(a), np.full(n, z)], 1))
    V = np.concatenate(V)
    for i in range(len(zs) - 1):
        for j in range(n):
            F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    col = L.mesh_from("pc", V, F, None, True, [lac])
    foot = L.box("pf", 0.62, 0.62, 0.05, 0.012, 3, [lac])
    parts = [(col, T(0, 0, 0.05)), (foot, T(0, 0, 0.025)), (L.box("ph", 0.24, 0.62, 0.06, 0.014, 3, [lac]), T(0, 0, h - 0.10))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append((L.lathe("fb", [(1e-4, 0.03), (0.018, 0.03), (0.024, 0.024), (0.026, 0.0)], 6, smooth=False), T(sx * 0.25, sy * 0.25, 0.05), M.steel()))
    me = L.join("post", parts)
    L.autosmooth(me, 40)
    return me


class Drive:
    def __init__(self):
        c = self.c = L.collection("drive")
        lac, iron, br, st = M.lacquer(), M.iron(), M.brass(), M.steel()
        self.helm = L.obj("helm", helm_mesh(), c)
        self.helm.location = (HX, HY, HZ)
        # Its shaft, back to the pinion, in two bearings on a cast stand.
        sh = L.lathe("hs", [(1e-3, -1.05), (0.045, -1.05), (0.045, 1.05), (1e-3, 1.05)], 32, axis="Y", mats=[st])
        self.hs = L.obj("helm.shaft", sh, c)
        self.hs.location = (0, HY + 0.95, HZ)
        self.pin = L.obj("pinion", self.pinion(), c)
        self.pin.location = (0, GEAR_Y, HZ)
        self.gear = L.obj("greatgear", gear_wheel("greatgear", GEAR_T, MOD, 0.20, 0.20, 8, 0.36), c)
        self.gear.location = (0, GEAR_Y, GEAR_Z)
        # The gear's axle runs back over the line to the upright shaft.
        ax = L.lathe("ax", [(1e-3, -1.0), (0.07, -1.0), (0.075, -0.99), (0.075, 2.30), (1e-3, 2.30)], 36, axis="Y", mats=[st])
        self.ax = L.obj("gear.axle", ax, c)
        self.ax.location = (0, GEAR_Y + 0.45, GEAR_Z)
        self.stand()
        by = SHAFT_Y
        bv = bevel_gear("bevel", 26, 0.34)
        self.b1 = L.obj("bev1", bv, c)  # on the axle, small end towards the upright (+Y)
        self.b2 = L.obj("bev2", bv, c)  # on the upright, small end down
        self.b3 = L.obj("bev3", bv, c)
        self.b4 = L.obj("bev4", bv, c)
        self.up = L.obj("upright", L.lathe("up", [(1e-3, GEAR_Z + 0.02), (0.055, GEAR_Z + 0.02), (0.055, SHAFT_Z - 0.1), (1e-3, SHAFT_Z - 0.1)], 28, mats=[st]), c)
        self.up.location = (0, by, 0)
        x0, x1 = -19.4, 21.4
        self.sh = L.obj("lineshaft", L.lathe("ls", [(1e-3, x0), (0.058, x0), (0.06, x0 + 0.01), (0.06, x1 - 0.01), (0.058, x1), (1e-3, x1)], 28, axis="X", mats=[st]), c)
        self.sh.location = (0, by, SHAFT_Z)
        # Couplings, collars.
        cp = L.join("coup", [(L.lathe("cp", [(0.06, -0.14), (0.10, -0.14), (0.105, -0.13), (0.105, -0.03), (0.17, -0.025), (0.17, 0.025), (0.105, 0.03), (0.105, 0.13), (0.10, 0.14), (0.06, 0.14)], 40, axis="X"), T(), iron)]
                    + [(L.lathe("cb", [(1e-4, 0.05), (0.014, 0.05), (0.018, 0.045), (0.018, 0.0)], 6, smooth=False), Rx(60 * i) @ T(0.02, 0, 0.138) @ Ry(90), st) for i in range(6)])
        self.spin = [self.sh]
        for x in (-7.2, 9.4, -15.8, 16.0):
            o = L.obj("coupling", cp, c)
            o.location = (x, by, SHAFT_Z)
            self.spin.append(o)
        # Columns to carry it, each with its bearing.
        h = SHAFT_Z - 0.16 - TM.DECK
        pm, pl = post_mesh(h + 0.071), pillow()         # (its head comes right up under the bearing's foot)
        self.posts = []
        for x in (-19.0, -12.6, -5.2, 5.2, 10.25, 15.75, 21.0):
            o = L.obj("post", pm, c)
            o.location = (x, by, TM.DECK)
            q = L.obj("pillow", pl, c)
            q.location = (x, by, SHAFT_Z)
            self.posts += [o, q]
        # What it drives besides the presses: the climbing belt and the line.
        self.pulleys = []
        for x, r1, c2, r2 in ((-17.2, 0.42, (by, 2.02), 0.30), (3.4, 0.36, (by, 2.02), 0.36)):
            a = L.obj("pulley", pulley("pul", r1), c)
            a.location = (x, by, SHAFT_Z)
            b = L.obj("pulley", pulley("pul", r2), c)
            b.location = (x, c2[0], c2[1])
            L.obj("belt", belt_loop("belt", (by, SHAFT_Z), r1, c2, r2, x), c)
            L.obj("counter", L.lathe("cs", [(1e-3, -1.55), (0.045, -1.55), (0.045, 0.22), (1e-3, 0.22)], 24, axis="Y", mats=[st]), c).location = (x, by, 2.02)
            self.pulleys += [(a, 1.0), (b, r1 / r2)]

    def pinion(self):
        g = gear_wheel("pin", PIN_T, MOD, 0.24, 0.10, 4, 0.16, bore=0.045)
        return g

    def stand(self):
        """The helm's stand: two cast A-frames, front and back of the gear, tied by turned stretchers."""
        lac, br, st = M.lacquer(), M.brass(), M.steel()
        c = self.c
        zt = HZ - TM.DECK  # the helm's shaft above the deck
        zg = GEAR_Z - TM.DECK

        def frame(y, tall):
            top = zg if tall else zt
            w0, w1 = (0.92, 0.17) if tall else (0.46, 0.13)
            n = 18
            z = np.linspace(0, top, n)
            u = z / top
            x = w1 + (w0 - w1) * (1 - u) ** 1.75
            cap = [(w1 * 1.02 * math.cos(a), top + w1 * 1.02 * math.sin(a)) for a in np.linspace(0.05, math.pi - 0.05, 20)]
            out = np.concatenate([np.stack([x, z], 1), cap, np.stack([-x[::-1], z[::-1]], 1)])
            hole = []
            z0, z1 = 0.16, top - (0.62 if tall else 0.36)
            zz = np.linspace(z0, z1, 16)
            uu = zz / top
            xi = np.maximum(w1 + (w0 - w1) * (1 - uu) ** 1.75 - (0.15 if tall else 0.10), 0.03)
            hole = np.concatenate([np.stack([xi, zz], 1), np.stack([-xi[::-1], zz[::-1]], 1)])[::-1]
            holes = [hole]
            fr = L.extrude("frame", out, 0.10, 0.016, 4, holes, [lac])
            lip = L.extrude("lip", out, 0.17, 0.010, 3, [np.concatenate([np.stack([x - 0.035, np.maximum(z, 0.035)], 1), [(q[0] * 0.75, top + (q[1] - top) * 0.75) for q in cap], np.stack([-(x[::-1] - 0.035), np.maximum(z[::-1], 0.035)], 1)])[::-1]], [lac])
            o = L.obj("stand", L.join("stand", [(fr, T()), (lip, T())]), c)
            o.location = (0, y, TM.DECK)
            foot = L.obj("standfoot", L.box("foot", w0 * 2 + 0.22, 0.34, 0.07, 0.016, 3, [lac]), c)
            foot.location = (0, y, TM.DECK + 0.035)
            zc = top + TM.DECK
            r = 0.075 if tall else 0.045
            bush = L.obj("bush", L.lathe("bush", [(r, -0.13), (r + 0.045, -0.13), (r + 0.052, -0.12), (r + 0.052, 0.12), (r + 0.045, 0.13), (r, 0.13)], 44, axis="Y", mats=[br]), c)
            bush.location = (0, y, zc)
            for sx in (-1, 1):
                b = L.obj("standbolt", L.lathe("nut", [(1e-4, 0.05), (0.022, 0.05), (0.03, 0.042), (0.032, 0.0)], 6, mats=[st], smooth=False), c)
                b.location = (sx * (w0 + 0.04), y - 0.05, TM.DECK + 0.07)
            return o

        frame(HY + 0.42, False)
        frame(GEAR_Y - 0.36, True)
        frame(GEAR_Y + 0.42, True)
        for x, z in ((-0.62, 0.75), (0.62, 0.75), (0.0, zg - 0.55), (-0.33, 2.0), (0.33, 2.0)):
            r = [(0.03, -0.42), (0.045, -0.40), (0.045, -0.36), (0.03, -0.34), (0.036, 0), (0.03, 0.34), (0.045, 0.36), (0.045, 0.40), (0.03, 0.42)]
            o = L.obj("stretcher", L.lathe("str", r, 24, axis="Y", mats=[br]), c)
            o.location = (x, GEAR_Y + 0.03, TM.DECK + z)

    def pose(self, t):
        th = float(TM.wheel(t))
        self.helm.rotation_euler = (0, th, 0)
        self.hs.rotation_euler = (0, th, 0)
        self.pin.rotation_euler = (0, th + math.pi / PIN_T, 0)
        g = -th * PIN_T / GEAR_T
        self.gear.rotation_euler = (0, g, 0)
        self.ax.rotation_euler = (0, g, 0)
        k = 4.0  # (the upright and the line shaft are geared up)
        by = SHAFT_Y
        a = th * 0.9
        # (matrix_basis: they hang on the frame that takes the old works down.)
        self.b1.matrix_basis = T(0, by - 0.34, GEAR_Z) @ Rx(-90) @ Rz(math.degrees(g))
        self.b2.matrix_basis = T(0, by, GEAR_Z + 0.34) @ Rx(180) @ Rz(math.degrees(-g) + 180 / 26)
        self.b3.matrix_basis = T(0, by, SHAFT_Z - 0.34) @ Rz(math.degrees(g))
        self.b4.matrix_basis = T(0.34, by, SHAFT_Z) @ Ry(-90) @ Rz(math.degrees(-g) + 180 / 26)
        self.up.rotation_euler = (0, 0, g)
        for o in self.spin:
            o.rotation_euler = (a, 0, 0)
        for o, q in self.pulleys:
            o.rotation_euler = (a * q, 0, 0)

    def show(self, on):
        self.c.hide_render = not on
