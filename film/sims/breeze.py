"""
THE BREEZE: the great door opens on the sea, and the evening's wind comes in along the floor. What the
tree has let fall over there on the right is drawn into it, goes over the golden floor and past us.

    python film/sims/breeze.py [picture.jpg]        -> film/data/breeze.npz (a minute of work), and the ways seen from above

The air: a stream in at the door, as wide as the leaves stand open, wider and slower the further it has
come; it draws in the still air on both sides of it (that is what brings the blossom over); and in all of it
eddies that go along with it. Close to the floor the air is slow.
A blossom: it weighs next to nothing and falls at about a metre a second, so the air takes it along; it
lies until a gust is strong enough, then goes in low hops, turning over; a gust from below lifts it.
The one who walks out and the little table stand in the wind, and it goes round them (where they are is read
from person.py). What a foot or a hand meets on its way it pushes along.
"""
import os
import sys
from unittest.mock import MagicMock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(k, MagicMock())
import numpy as np

import lib as L

FLOOR, DOOR_Y, DOOR_W = 0.9, 15.0, 8.4
T0, T1, FPS, SUB = 151.0, 160.4, 60, 8
N = 150
FALL = 1.05            # how fast one comes down in still air
LIE = 0.018            # its middle above the floor when it lies


def s5(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * x * (x * (x * 6 - 15) + 10)


def opening():
    """When the leaves move (evening.py), read there."""
    import re

    s = open(os.path.join(HERE, "..", "evening.py"), encoding="utf8").read()
    m = re.search(r"^OPEN\s*=\s*\(([\d.]+),\s*([\d.]+)\)", s, re.M)
    return float(m[1]), float(m[2])


class Air:
    def __init__(self, seed=5):
        r = np.random.default_rng(seed)
        self.open = opening()
        m = 34
        k = r.normal(size=(m, 3)) * [1, 1, 0.8]
        k /= np.linalg.norm(k, axis=1, keepdims=True)
        lam = np.exp(r.uniform(np.log(1.3), np.log(7.0), m))
        a = r.normal(size=(m, 3))
        a -= (a * k).sum(1, keepdims=True) * k                      # (nothing is made or lost in an eddy)
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        self.k = k * (2 * np.pi / lam)[:, None]
        self.a = a * (lam ** 0.33)[:, None]
        self.a *= 1 / np.sqrt(0.5 * (self.a ** 2).sum(1).sum() / 3)  # (1 m/s each way, on average)
        self.ph = r.random(m) * 6.283
        self.om = r.normal(size=m) * 0.9

    def strength(self, t):
        a, b = self.open
        breath = 1 + 0.10 * np.sin(1.9 * (t - 151)) + 0.06 * np.sin(4.3 * t + 1.0)
        return 3.5 * s5(t, a - 0.1, b - 0.5) * breath

    def at(self, P, t):
        U = self.strength(t)
        a, b = self.open
        half = max(DOOR_W / 2 * s5(t, a, b), 0.05)
        x, y, z = P[:, 0], P[:, 1], P[:, 2] - FLOOR
        d = np.clip(DOOR_Y - y, 0, 60)
        w = half + 0.12 * d                                         # the stream grows wider
        c = U * np.sqrt(half / w)
        g = 1 / (1 + (np.abs(x) / w) ** 6)
        v = np.zeros_like(P)
        v[:, 1] = -c * g
        # What it draws in from the sides, the more the nearer to it.
        v[:, 0] = -np.tanh((x + 0.5) / 2.4) * U * (0.26 + 0.54 * (1 - g)) * np.exp(-np.clip(np.abs(x) - w, 0, 40) / 12.0)
        v[:, 1] += -0.32 * U * (1 - g) * np.exp(-np.clip(np.abs(x) - w, 0, 40) / 9.0)
        # The eddies go along with it.
        q = P - np.array([0, -0.55, 0]) * (U * (t - self.open[0]))
        e = np.cos(q @ self.k.T + self.ph + self.om * t) @ self.a
        s = np.clip(np.hypot(v[:, 0], v[:, 1]), 0, 3)[:, None]
        e = e * [1, 1, 0.9] * 0.52 * s
        e[:, 2] += 0.10 * s[:, 0]
        e[:, 2] = np.where(e[:, 2] > 0, e[:, 2] * np.exp(-(np.clip(z, 0, 9) / 0.9) ** 2), e[:, 2])        # (it stays low: the stream runs along the floor)
        v += e
        # Slow close to the floor.
        v *= (np.clip(z, 0.004, 0.45) / 0.45)[:, None] ** 0.20
        v[:, 2] *= np.clip(z / 0.15, 0, 1) ** 0.5
        return v


class Walker:
    """The person on their way out: the middle of their hips, and arms, legs and body as round bars, 60 times a second."""
    BARS = [("leg1", "leg2", 0.095), ("shin1", "shin2", 0.080), ("foot", "toe", 0.055), ("arm1", "arm2", 0.075), ("fore1", "fore2", 0.055), ("hand", "hand", 0.045)]

    def __init__(self):
        import person as PE

        self.t = np.arange(T0 - 2 / FPS, T1 + 3 / FPS, 1 / FPS)
        self.hips, A, B = [], [], []
        for t in self.t:
            q = PE.act(float(t))
            self.hips.append(PE.joint(q, "pelvis"))
            a, b = [PE.joint(q, "pelvis"), PE.joint(q, "neck1")], [PE.joint(q, "spine5", True), PE.joint(q, "head", True)]
            for s in "lr":
                for u, v, _ in self.BARS:
                    a.append(PE.joint(q, f"{u}_{s}"))
                    b.append(PE.joint(q, f"{v}_{s}", True))
            A.append(a)
            B.append(b)
        self.hips, self.A, self.B = (np.array(v, float) for v in (self.hips, A, B))
        self.r = np.array([0.18, 0.12] + [b[2] for b in self.BARS] * 2)

    def at(self, t):
        f = float(np.clip((t - self.t[0]) * FPS, 0, len(self.t) - 1.001))
        i, k = int(f), f - int(f)
        mix = lambda v: v[i] * (1 - k) + v[i + 1] * k
        return mix(self.hips), mix(self.A), mix(self.B), (self.A[i + 1] - self.A[i]) * FPS, (self.B[i + 1] - self.B[i]) * FPS

    def push(self, P, V, t, own=0.022):
        """Out of the way of what comes along."""
        h, A, B, vA, vB = self.at(t)
        near = np.nonzero(np.hypot(P[:, 0] - h[0], P[:, 1] - h[1]) < 1.3)[0]
        for i in near:
            for a, b, va, vb, r in zip(A, B, vA, vB, self.r):
                e = b - a
                k = float(np.clip((P[i] - a) @ e / max(e @ e, 1e-9), 0, 1))
                n = P[i] - (a + e * k)
                d = float(np.linalg.norm(n))
                if d >= r + own or d < 1e-6:
                    continue
                n = n / d
                if P[i, 2] < FLOOR + 0.05 and n[2] < 0:             # (never down into the floor: out to the side)
                    n[2] = 0
                    n /= max(np.linalg.norm(n), 1e-6)
                P[i] += n * (r + own - d)
                w = va * (1 - k) + vb * k
                V[i] -= min(float((V[i] - w) @ n), 0) * n
        return P, V


def round_things(v, P, things):
    """The air goes round what stands in it: (x, y, radius, top)."""
    for (x, y, r, top) in things:
        d = P[:, :2] - [x, y]
        n = np.linalg.norm(d, axis=1)
        near = (n < r * 3.2) & (P[:, 2] < top)
        if near.any():
            e = d[near] / np.maximum(n[near], 1e-4)[:, None]
            k = np.clip((r / np.maximum(n[near], r * 0.7)) ** 2, 0, 1)
            inw = np.minimum((v[near, :2] * e).sum(1), 0)
            side = np.stack([-e[:, 1], e[:, 0]], 1)
            along = (v[near, :2] * side).sum(1)
            v[near, :2] += -(inw * k)[:, None] * e + (along * 0.55 * k)[:, None] * side
            v[near, :2] += np.clip(1.25 - n[near] / r, 0, 1)[:, None] * e * 2.2
    return v


def past(OP, size):
    """
    The large ones, close to us, go by on the left or on the right of the one who walks out, never across
    them, and never right at the lens: a blossom that would is held, gently, on the side it comes by on.
    """
    import camera
    import person as PE

    n = len(OP)
    a, b = int((154.5 - T0) * FPS), min(n, int((160.3 - T0) * FPS))
    look = []
    for i in range(a, b):
        t = T0 + i / FPS
        e, l, f = camera.at(t)
        e, l = np.array(e, float), np.array(l, float)
        fw = (l - e) / np.linalg.norm(l - e)
        r = np.cross(fw, [0, 0, 1.0])
        r /= np.linalg.norm(r)
        q = PE.act(float(t))
        J = np.array([PE.joint(q, j) for j in ("neck1", "head", "leg2_l", "leg2_r", "foot_l", "foot_r", "hand_l", "hand_r")]) - e
        z = J @ fw
        look.append((e, fw, r, 0.5 / np.tan(np.radians(f) / 2), (J @ r / z).min(), (J @ r / z).max(), z.mean()))
    E, F, R, K = (np.array([v[j] for v in look]) for j in range(4))
    lo, hi, D = (np.array([v[j] for v in look]) for j in range(4, 7))
    W = int(0.50 * FPS)
    hann = 0.5 + 0.5 * np.cos(np.linspace(-np.pi, np.pi, 2 * W + 3))[1:-1]
    hann /= hann.sum()
    led, room = [], 0.03 + 0.15 * np.random.default_rng(3).random(OP.shape[1])
    for k in range(OP.shape[1]):
        own = 0.066 * size[k] * 1.45                            # (half of it, and a little)
        side, all_ = 0, 0.0
        for turn in range(4):
            q = OP[a:b, k] - E
            z, x = (q * F).sum(1), (q * R).sum(1)
            front = (z > -0.3) & (z < D * 0.96)
            if not front.any():
                break
            zz = np.maximum(z, 0.0)
            lens = 0.34 * np.exp(-(zz / 0.8) ** 2)
            wide = 2 * own * K / np.maximum(z, 0.05)
            big = front * L.smoothstep(wide, 0.038, 0.062)
            to = {1: np.clip((hi + room[k]) * zz + lens + own - x, 0, None) * big, -1: np.clip(x + own - (lo - room[k]) * zz + lens, 0, None) * big}
            side = side or min((1, -1), key=lambda v: to[v].max())     # (whichever way is less far)
            need = to[side]
            if need.max() < 0.004:
                break
            top = np.array([need[max(0, i - W):i + W + 1].max() for i in range(len(need))])
            top = np.convolve(np.pad(top, W, mode="edge"), hann, "valid")
            OP[a:b, k] += (side * top)[:, None] * R
            OP[b:, k] += side * top[-1] * R[-1]
            all_ += float(top.max())
        if all_ > 0.004:
            led.append((k, side, round(all_, 2)))
    print("led past the one who walks:", led)
    return OP


def main():
    rng = np.random.default_rng(11)
    air = Air()
    # Where they lie before: over on the right, on the tree's side, and a few on the left.
    P = np.zeros((N, 3))
    k = int(N * 0.84)
    P[:k, 0] = 5.6 + 8.0 * rng.beta(1.15, 1.9, k)
    P[:k, 1] = rng.uniform(-9.5, 12.5, k)
    P[k:, 0] = -5.8 - 5.0 * rng.beta(1.2, 2.0, N - k)
    P[k:, 1] = rng.uniform(-6, 12, N - k)
    P[:, 2] = FLOOR + LIE
    V = np.zeros_like(P)
    Q = L.quat_mul(L.quat_axis(np.tile([0, 0, 1.0], (N, 1)), rng.random(N) * 6.283), L.quat_axis(np.tile([0, 1.0, 0], (N, 1)), np.radians(rng.normal(size=N) * 12 + 84)))
    W = np.zeros_like(P)
    size = 0.95 + 0.40 * rng.random(N)
    fall = FALL * (0.85 + 0.35 * rng.random(N))
    loose = 0.20 + 0.60 * rng.random(N)                              # the wind that gets it off the floor
    spin = rng.normal(size=(N, 3))
    spin /= np.linalg.norm(spin, axis=1, keepdims=True)
    flut = rng.uniform(5.5, 9.5, N)
    ph = rng.random(N) * 6.283
    n = int(round((T1 - T0) * FPS)) + 1
    dt = 1 / FPS / SUB
    OP, OQ = np.zeros((n, N, 3), np.float32), np.zeros((n, N, 4), np.float32)
    import camera

    cam_t = np.arange(150, 161, 0.1)
    cam_p = np.array([camera.at(float(q))[0] for q in cam_t])
    walker = Walker()
    for i in range(n):
        OP[i], OQ[i] = P, Q
        for j in range(SUB):
            t = T0 + (i + j / SUB) / FPS
            lens = np.array([np.interp(t, cam_t, c) for c in cam_p.T])
            hips = walker.at(t)[0]
            things = [(float(hips[0]), float(hips[1]), 0.34, FLOOR + 1.8), (1.25, -2.05, 0.30, FLOOR + 1.1)]
            u = round_things(air.at(P, t), P, things)
            e = P - lens
            far = np.linalg.norm(e, axis=1, keepdims=True)
            u += e / np.maximum(far, 0.2) * 5.0 * np.clip(1.7 - far, 0, 1)              # (none of them into the lens)
            rel = u - V
            sp = np.linalg.norm(rel, axis=1, keepdims=True)
            a = rel * np.maximum(sp, 0.25) * (9.81 / fall[:, None] ** 2) * [1, 1, 1]
            a[:, 2] -= 9.81
            low = P[:, 2] < FLOOR + LIE + 0.004
            gust = np.hypot(u[:, 0], u[:, 1])
            lies = low & (gust < loose)
            # In the air it flutters from side to side.
            f = np.sin(flut * t + ph) * np.clip(sp[:, 0], 0, 1.5) * 2.2 * (~low)
            a[:, 0] += f * np.cos(ph)
            a[:, 1] += f * np.sin(ph)
            V += a * dt
            # On the floor: it holds, or goes in hops.
            V[low, 2] = np.maximum(V[low, 2], 0)
            V[low, :2] *= np.exp(-dt * np.where(lies[low], 26.0, 3.2))[:, None]
            hop = low & ~lies & (rng.random(N) < dt * 7.0 * np.clip(gust - loose, 0, 1.6))
            V[hop, 2] = rng.uniform(0.8, 2.5, hop.sum()) * np.clip(gust[hop], 0.6, 1.8)
            P += V * dt
            P, V = walker.push(P, V, t)
            under = P[:, 2] < FLOOR + LIE
            P[under, 2] = FLOOR + LIE
            V[under, 2] = np.abs(V[under, 2]) * 0.18
            # How it turns: over and over in the air, along the floor like something light that is pushed.
            h = np.hypot(V[:, 0], V[:, 1])
            roll = np.stack([-V[:, 1], V[:, 0], 0 * h], 1) / np.maximum(h, 1e-3)[:, None]
            up = np.clip((P[:, 2] - FLOOR - LIE) / 0.10, 0, 1)[:, None]
            want = roll * np.clip(h / 0.11, 0, 8.5)[:, None] * (1 - up) + (spin * 3.4 + roll * 1.6) * np.clip(sp * 1.2 + h[:, None] * 0.6, 0, 1.9) * up
            W += (want - W) * (1 - np.exp(-dt * np.where(low, 16.0, 5.0)))[:, None]
            w = np.linalg.norm(W, axis=1)
            Q = L.quat_mul(L.quat_axis(np.where(w[:, None] > 1e-5, W, [0, 0, 1.0]), w * dt), Q)
            Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    OP = past(OP, size)
    np.savez_compressed(os.path.join(HERE, "..", "data", "breeze.npz"), P=OP.astype(np.float32), Q=OQ.astype(np.float32), size=size.astype(np.float32), tone=np.clip(0.5 + rng.normal(size=N) * 0.2, 0, 1).astype(np.float32), t0=T0, fps=FPS)
    v = np.linalg.norm(np.diff(OP, axis=0), axis=2) * FPS
    T = T0 + np.arange(n) / FPS
    print("door", air.open, " in the stream (|x|<4) at 154/156/158:", [int((np.abs(OP[int((q - T0) * FPS), :, 0]) < 4).sum()) for q in (154, 156, 158)], " fastest %.1f m/s" % v.max(), " highest %.2f m" % (OP[..., 2].max() - FLOOR), " nearest to the lens %.2f m" % min(np.linalg.norm(OP[i] - [np.interp(T[i], cam_t, c) for c in cam_p.T], axis=1).min() for i in range(n)))
    for q in (152, 153, 154, 155, 156, 157, 158, 159, 160):
        i = int((q - T0) * FPS)
        print(q, "speed mean %.2f max %.2f" % (v[i].mean(), v[i].max()), "off the floor", int((OP[i, :, 2] > FLOOR + 0.05).sum()), "x", np.round(np.percentile(OP[i, :, 0], [5, 50, 95]), 1), "y", np.round(np.percentile(OP[i, :, 1], [5, 50, 95]), 1))
    if len(sys.argv) > 1:
        from PIL import Image, ImageDraw

        im = Image.new("RGB", (1400, 1400), (245, 243, 238))
        d = ImageDraw.Draw(im)
        f = lambda p: (700 + p[0] * 38, 700 - p[1] * 38 + 60)
        for k in range(N):
            for i in range(0, n - 6, 6):
                g = (T[i] - T0) / (T1 - T0)
                d.line([f(OP[i, k]), f(OP[i + 6, k])], fill=(int(90 + 120 * g), int(60 + 60 * g), int(240 - 150 * g)), width=1 + int((OP[i, k, 2] - FLOOR) * 3))
            d.ellipse([f(OP[0, k])[0] - 3, f(OP[0, k])[1] - 3, f(OP[0, k])[0] + 3, f(OP[0, k])[1] + 3], fill=(60, 30, 200))
        d.rectangle([f((-4.2, 15))[0], f((0, 15.2))[1], f((4.2, 15))[0], f((0, 14.8))[1]], outline=(200, 90, 0))
        im.save(sys.argv[1], quality=92)


if __name__ == "__main__":
    main()
