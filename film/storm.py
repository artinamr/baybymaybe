"""
THE STORM. Every job the line ever dropped lifts off the floor, goes round the
person once in a slow hurricane, and comes down in order: the floor of the new
hall, laid from their feet outward, and then its back wall.

Pure numpy, a pure function of t. Each tile knows where it lay and which place
it will take; its way between them is worked out backwards from that place, so
it arrives over it already moving with the wind and settles without a turn.

    s = Storm(pos, rot, id, tone)
    p, q = s.at(t)
"""
import math
import os

import numpy as np

import lib as L
import tile as TL

CX, CY = 0.0, -2.35          # the person: the eye of it
FLOOR = 0.9
WALL_Y = 15.0
DOOR = (4.75, 9.2)           # half its width and its height, with the frame
SHAKE = 85.9                 # they start to tremble
LIFT = 87.0                  # and to rise
LAY = 90.9                   # the first is laid at the person's feet
PX, PY = TL.W + 0.003, TL.H + 0.003
ISLE = (0.04, -2.30, 0.74)   # the round of the old deck that stays under the person: x, y, radius
SPIN = 5.2                   # metres a second, everywhere: the arms wind up by themselves
UP, DOWN = (0.04, 0.85), (0.30, 0.90)      # the part of its rise in which a tile turns into the wind, and of its way down in which it turns into its place


def s5(u):
    u = np.clip(u, 0, 1)
    return u * u * u * (u * (u * 6 - 15) + 10)


def ss(u, a=0.0, b=1.0):
    u = np.clip((u - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


# --------------------------------------------------------------------------
# the wind's own coordinates: rings that are round near the person and stretch
# to the shape of the hall further out
# --------------------------------------------------------------------------
def _ry(q, up):
    a = np.where(up, 12.3, 25.0)
    return a * np.tanh(q / a)


def ring(q, th, up=None):
    s = np.sin(th)
    return CX + q * np.cos(th), CY + _ry(q, s > 0) * s


def unring(x, y):
    """The ring a place is on, and the angle."""
    dx, dy = x - CX, y - CY
    lo, hi = np.full(np.shape(dx), 1e-3), np.full(np.shape(dx), 400.0)
    up = dy > 0
    for _ in range(44):
        m = (lo + hi) / 2
        f = (dx / m) ** 2 + (dy / np.maximum(_ry(m, up), 1e-6)) ** 2
        lo, hi = np.where(f > 1, m, lo), np.where(f > 1, hi, m)
    q = (lo + hi) / 2
    # (Past the last ring that fits, the hall's edge: held there.)
    q = np.minimum(q, 75.0)
    return q, np.arctan2(dy / _ry(q, up), dx / q)


def front(q):
    """When the floor is laid at ring q: slowly round the feet, then away to the walls."""
    return LAY + 2.35 * (1 - np.exp(-q / 9.0)) + 1.75 * q / 56.0


def pair(A, B):
    """
    One of B for each of A, near it: both clouds halved again and again along
    their longer side, and the halves matched. (Close to the least total way.)
    """
    out = np.empty(len(A), int)
    todo = [(np.arange(len(A)), np.arange(len(B)))]
    while todo:
        a, b = todo.pop()
        if len(a) <= 2:
            out[a] = b
            continue
        k = int(np.argmax(np.ptp(A[a], axis=0) + np.ptp(B[b], axis=0)))
        h = len(a) // 2
        a, b = a[np.argpartition(A[a, k], h)], b[np.argpartition(B[b, k], h)]
        todo += [(a[:h], b[:h]), (a[h:], b[h:])]
    return out


def axes(q):
    """The three axes of each quaternion (n,3,3): rows x, y, z."""
    w, x, y, z = q.T
    return np.stack([
        np.stack([1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)], 1),
        np.stack([2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)], 1),
        np.stack([2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)], 1)], 1)


def near(p, r):
    """Every pair closer to one another than r: two lists of numbers."""
    c = np.floor((p - p.min(0)) / r).astype(np.int64) + 1
    D = c.max(0) + 2
    key = (c[:, 0] * D[1] + c[:, 1]) * D[2] + c[:, 2]
    o = np.argsort(key, kind="stable")
    k = key[o]
    I, J = [], []
    for dx in (0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                s = (dx * D[1] + dy) * D[2] + dz
                if s < 0:
                    continue
                a, n = np.searchsorted(k, key + s, "left"), np.searchsorted(k, key + s, "right")
                n = n - a
                i = np.repeat(np.arange(len(p)), n)
                j = o[np.repeat(a, n) + np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)]
                if s == 0:
                    one = i < j
                    i, j = i[one], j[one]
                I.append(i)
                J.append(j)
    I, J = np.concatenate(I), np.concatenate(J)
    m = ((p[I] - p[J]) ** 2).sum(1) < r * r
    return I[m], J[m]


def stamp(p0):
    """To tell whether the making way was worked out for these heaps."""
    return np.round(np.array([len(p0), np.abs(p0).sum(), (p0[:, 0] * np.arange(len(p0)) % 7.0).sum()]), 2)


HERE = os.path.dirname(os.path.abspath(__file__))
KEPT = ("p0", "q0", "id", "tone", "kind", "b", "p1", "q1", "side", "under", "qo", "tc", "w", "wr", "a", "up_t", "h", "sway", "jit", "ph", "dn")


def room(p0):
    f = os.path.join(HERE, "data", "jostle.npz")
    if os.path.exists(f):
        z = np.load(f)
        if np.allclose(z["check"], stamp(p0), atol=0.6):
            return dict(ids=z["ids"], t0=float(z["t0"]), fps=float(z["fps"]), off=z["off"])
        print("STORM: the making way was worked out for other heaps (run sims/jostle.py again)", flush=True)
        if os.environ.get("FILM_STRICT"):
            raise SystemExit("storm: jostle.npz does not fit")
    return None


def kept(p0, q0):
    """
    Which tile takes which place, and when, as it was worked out once (tools/stormkeep.py): the film is drawn on
    hundreds of machines, and where two tiles are as good as one another, another make of processor may choose
    the other one, and a tile would jump from one picture to the next. So nobody chooses again.
    """
    f = os.path.join(HERE, "data", "storm.npz")
    if os.environ.get("STORM_FRESH") or not os.path.exists(f):
        return None
    z = np.load(f)
    if len(z["p0"]) == len(p0) and np.abs(z["p0"] - p0).max() < 0.003 and np.abs(np.abs((z["q0"] * q0).sum(1)) - 1).max() < 1e-3:
        return z
    print("STORM: the heaps are not the ones it was worked out for (run tools/stormkeep.py again)", flush=True)
    if os.environ.get("FILM_STRICT"):
        raise SystemExit("storm: storm.npz does not fit")
    return None


def dealt(id):
    """
    Who flies past, as it was dealt (tools/deal.py): the heaps have 32 names among them, and one could stand in a picture ten times. From `at` on, when hardly
    a name can be read yet, all whose names come to be read have one of all 64, as different as can be from those they are seen with.
    """
    f = os.path.join(HERE, "data", "dealt.npz")
    if not os.path.exists(f):
        return None
    z = np.load(f)
    i = z["i"]
    if i.max() < len(id) and np.array_equal(np.floor(id[i] + 0.5).astype(int), z["was"]):
        now = np.array(id, float)
        now[i] = z["now"]
        return float(z["at"]), now
    print("STORM: the names were dealt for other heaps (run tools/deal.py again)", flush=True)
    if os.environ.get("FILM_STRICT"):
        raise SystemExit("storm: dealt.npz does not fit")
    return None


# --------------------------------------------------------------------------
class Storm:
    def __init__(self, pos, rot, id=None, tone=None, seed=5):
        n = self.n = len(pos)
        rng = np.random.default_rng(seed)
        self.p0, self.q0 = np.asarray(pos, float), np.asarray(rot, float)
        self.id = rng.integers(0, 32, n) if id is None else np.asarray(id)
        self.tone = rng.random(n) if tone is None else np.asarray(tone, float)
        self.dealt = dealt(self.id)
        z = kept(self.p0, self.q0)
        if z is not None:
            for k in KEPT:
                if k in ("id", "tone"):          # (whose they are and how light is asked of the heaps themselves: it changes nothing of the way they take)
                    continue
                v = z[k]
                setattr(self, k, v.astype(float) if v.dtype.kind == "f" else v)
            self.floor_n = int(z["floor_n"])
            self.room = room(self.p0)
            self.when()
            return
        # --- the places --------------------------------------------------------
        nx, ny = int(114 / PX), int(43.0 / PY)
        X, Y = np.meshgrid((np.arange(nx) - nx / 2 + 0.5) * PX, WALL_Y - 0.03 - (np.arange(ny) + 0.5) * PY)
        fx, fy = X.ravel(), Y.ravel()
        # (None where the round of old deck covers all of it.)
        ax, ay = np.abs(fx - ISLE[0]), np.abs(fy - ISLE[1])
        ok = np.hypot(ax + PX / 2, ay + PY / 2) > ISLE[2] - 0.01
        fx, fy = fx[ok], fy[ok]
        nf = len(fx)
        # The wall: laid like the floor, up to the roof, round the door.
        wx = (np.arange(nx) - nx / 2 + 0.5) * PX
        wz = FLOOR + (np.arange(int(17.7 / PY)) + 0.5) * PY
        WX, WZ = np.meshgrid(wx, wz)
        WX, WZ = WX.ravel(), WZ.ravel()
        ok = ~((np.abs(WX) < DOOR[0] + PX / 2) & (WZ < DOOR[1] + PY / 2))
        WX, WZ = WX[ok], WZ[ok]
        nw = len(WX)
        # What is over lies under the floor, a second layer (the first to be laid).
        nu = max(0, n - nf - nw)
        # (None by the round the person stands on: they would come down through them.)
        off = np.flatnonzero(np.hypot(fx - ISLE[0], fy - ISLE[1]) > ISLE[2] + 1.45)
        k = off[rng.choice(len(off), nu, replace=nu > len(off))]
        ux, uy = fx[k] + PX * 0.5 * (1 - 2 * (rng.random(nu) < 0.5)), fy[k] + PY * 0.5
        self.kind = np.concatenate([np.zeros(nf, int), np.ones(nw, int), np.full(nu, 2)])[:n]
        cx = np.concatenate([fx, WX, ux])[:n]
        cy = np.concatenate([fy, np.full(nw, WALL_Y - TL.D / 2 - 0.004), uy])[:n]
        cz = np.concatenate([np.full(nf, FLOOR - TL.D / 2), WZ, np.full(nu, FLOOR - 0.10 - 0.05 * rng.random(nu))])[:n]
        m = len(cx)
        # (By hand, but never so far askew that an edge goes down under the joint beside it.)
        askew = lambda v: 0.50 * np.tanh(np.abs(v) / 0.50)
        tilt = L.quat_axis(np.concatenate([rng.normal(size=(m, 2)), np.zeros((m, 1))], 1), np.radians(askew(rng.normal(0, 0.42, m))))
        flat = np.tile(TL.FLAT_DOWN, (m, 1))
        # (Blank side out: the back of a tile is +Y; turned round it faces the room.)
        turned = L.quat_mul(L.quat_axis(np.concatenate([rng.normal(size=(m, 1)), np.zeros((m, 1)), rng.normal(size=(m, 1))], 1), np.radians(askew(rng.normal(0, 0.42, m)))), np.tile(L.quat_axis([0, 0, 1.0], math.pi), (m, 1)))
        self.floor_n = nf
        cq = np.where((self.kind == 1)[:, None], turned, L.quat_mul(tilt, flat))
        # Those the round of deck lies over go in under it, from the side.
        ir = np.hypot(cx - ISLE[0], cy - ISLE[1])
        near = np.where(self.kind == 0, ss(ir, ISLE[2] + 0.35, ISLE[2] + 1.9), 1.0)      # (by the round they lie true)
        cz = cz + np.where(self.kind == 0, rng.normal(0, 0.0008, m) * near, 0)
        less = tilt * near[:, None] + np.array([1.0, 0, 0, 0]) * (1 - near[:, None])
        less /= np.linalg.norm(less, axis=1, keepdims=True)
        cq = np.where((self.kind == 0)[:, None], L.quat_mul(less, flat), cq)
        # (A long, shallow way down: neighbours a few millimetres apart in height leave a black joint.)
        cz = cz - np.where(self.kind == 0, 0.0070 * (1 - ss(ir, ISLE[2] + 0.45, ISLE[2] + 2.6)), 0)
        under = (self.kind == 0) & (ir < ISLE[2] + 0.55)
        out = np.stack([cx - ISLE[0], cy - ISLE[1]], 1) / np.maximum(ir, 1e-3)[:, None] * 1.25 * under[:, None]
        # --- when each is laid -----------------------------------------------------
        dy = cy - CY
        q, th = unring(cx, CY + np.where(dy > 0, 11.0 * np.tanh(dy / 11.0), 21.0 * np.tanh(dy / 21.0)))
        far, an = np.hypot(cx - CX, dy), np.arctan2(dy, cx - CX)
        sw = np.mod(3 * an / (2 * np.pi) + 1.15 * np.log1p(far), 1.0)     # the front comes round in three tongues
        b = front(far) + 0.42 * sw * ss(far, 0.6, 4.0) + rng.uniform(0, 0.10, m)
        b = np.where(self.kind == 2, b - 0.32, b)
        wr = np.hypot(cx * 0.8, (cz - 4.0) * 1.0)
        b = np.where(self.kind == 1, 93.5 + 3.0 * (wr / 48.0) ** 0.75 + 0.35 * np.mod(2 * np.arctan2(cz - 4.0, cx) / (2 * np.pi) + 0.6 * np.log1p(wr), 1.0) + rng.uniform(0, 0.12, m), b)
        # --- which tile takes which place: the one that lies where the wind will want it --
        qc, tc = q, th
        eye = 7.4
        qo = np.sqrt(eye ** 2 + (0.92 * qc) ** 2)
        # (A wall tile's ring is the one that passes in front of its place.)
        qw = np.sqrt(eye ** 2 + 1.05 * cx ** 2) + 1.5
        qo = np.where(self.kind == 1, qw, qo)
        tc = np.where(self.kind == 1, np.arccos(np.clip((cx - CX) / qw, -1, 1)), tc)
        w = SPIN / (qo + 1.5)
        # Where the wind has it as it lifts: each tile takes the nearest of those.
        ox, oy = ring(qo, tc - w * (b - (LIFT + 1.9)))
        pick = pair(self.p0[:, :2] * (1.0, 1.3), np.stack([ox, oy * 1.3], 1))
        g = lambda v: v[pick]
        self.kind, self.b = g(self.kind), g(b)
        self.p1, self.q1 = np.stack([g(cx), g(cy), g(cz)], 1), g(cq)
        self.side, self.under = g(out), g(under)
        self.qo, self.tc, self.w = g(qo), g(tc), g(w)
        self.wr = g(wr)
        # --- when each rises: from the person outward, the top ones first ------------------
        gx, gy = np.round(self.p0[:, 0] / 1.2).astype(int), np.round(self.p0[:, 1] / 1.2).astype(int)
        cell = (gx - gx.min()) * 4096 + (gy - gy.min())
        top = np.zeros(cell.max() + 1)
        np.maximum.at(top, cell, self.p0[:, 2])
        deep = np.clip((top[cell] - self.p0[:, 2]) / 0.9, 0, 1.6)
        d0 = np.hypot(self.p0[:, 0] - CX, self.p0[:, 1] - CY)
        self.a = LIFT + 1.30 * (d0 / 50.0) ** 0.8 + 0.55 * deep + rng.uniform(0, 0.42, n)
        self.up_t = 1.9 + 0.7 * rng.random(n)
        # --- its own height, sway, roll -------------------------------------------------------
        u = rng.random(n)
        self.h = 2.2 + 12.6 * u ** 1.05
        self.sway = rng.uniform(0, 2 * np.pi, (n, 3))
        self.jit = rng.normal(0, 1, (n, 3))
        self.ph = rng.uniform(0, 2 * np.pi, n)
        self.dn = 2.15 + 0.55 * rng.random(n)
        self.dn = np.where(self.kind == 2, self.dn - 0.3, self.dn)
        self.room = room(self.p0)
        self.when()

    # ----------------------------------------------------------------------
    def wind(self, t):
        """Where the wind has each tile at t (n,3), and which way it is going."""
        qo, w = self.qo, self.w
        left = self.b - t
        th = self.tc - w * left
        # Five arms: the tiles crowd together in them.
        n = 5
        arm = n * th + 2.4 * np.log(qo) + 0.45 * t
        k = 0.80 * ss(t, LIFT + 0.4, LIFT + 2.4)
        th2 = th + k * np.sin(arm) / n
        # The eye narrows and the whole thing sinks as it is used up.
        s = np.sin(self.sway[:, 0] + 0.7 * t)
        q = qo * (1 + 0.035 * s)
        x, y = ring(q, th2)
        z = self.h * (0.62 + 0.38 * ss(t, LIFT + 0.6, LIFT + 3.4)) + 0.35 * np.sin(self.sway[:, 1] + 0.9 * t)
        z = z * (0.80 + 0.20 * np.clip(qo / 22.0, 0, 1)) + 0.9 * np.cos(arm) * k
        # (Nothing flies into the board, or through the wall.)
        y = np.where(z > 8.6, np.minimum(y, 10.4 + 1.2 * np.tanh((y - 10.4) / 3)), np.minimum(y, 13.6))
        return np.stack([x, y, np.clip(z, 1.35, 16.2)], 1), th2, arm

    def facing(self, t, th, arm):
        """Along the wind, and all of them rolling together, in waves: a shoal that turns."""
        c, s = np.cos(th), np.sin(th)
        yaw = np.arctan2(c, -s)                      # the way it flies
        roll = 1.15 * t + 1.4 * np.sin(arm * 0.4 + 0.8 * t) + 0.55 * self.jit[:, 0] + 0.16 * self.p1[:, 2] + 0.055 * self.qo
        pitch = 0.20 * self.jit[:, 1] + 0.12 * np.sin(self.sway[:, 2] + 1.3 * t)
        Z = np.tile([0, 0, 1.0], (self.n, 1))
        q = L.quat_mul(L.quat_axis(Z, yaw), L.quat_axis(np.tile([1.0, 0, 0], (self.n, 1)), roll))
        return L.quat_mul(q, L.quat_axis(np.tile([0, 0, 1.0], (self.n, 1)), pitch))

    # --- when each turns -----------------------------------------------------------------------------------------
    # A tile turns out of the heap into the wind, and out of the wind into its place, while the wind goes on rolling it, and it
    # takes the shorter way round. That way swaps sides the moment the two stand half a turn apart: until 1 January 4,200 tiles
    # swung over within a sixtieth of a second in the finished pictures. So each does its turning in a time in which the
    # two are never half a turn apart. Most of them can as they did; the others finish before that moment, or begin after it.
    # Worked out once (tools/turnkeep.py), so that every machine turns them at the same time.
    def when(self):
        self.up0, self.up1 = self.a + UP[0] * self.up_t, self.a + UP[1] * self.up_t
        self.dn0, self.dn1 = self.b - self.dn * (1 - DOWN[0]), self.b - self.dn * (1 - DOWN[1])
        f = os.path.join(HERE, "data", "turns.npz")
        if not os.environ.get("STORM_FRESH") and os.path.exists(f):
            z = np.load(f)
            if np.allclose(z["check"], stamp(self.p0), atol=0.6):
                for k in ("up", "dn"):
                    getattr(self, k + "0")[z[k]], getattr(self, k + "1")[z[k]] = z[k + "0"], z[k + "1"]
                return
            print("STORM: the times to turn were worked out for other heaps (run tools/turnkeep.py again)", flush=True)
            if os.environ.get("FILM_STRICT"):
                raise SystemExit("storm: turns.npz does not fit")
        self.kept = {}
        i = np.arange(self.n)
        for k, lo, hi in (("up", self.a, np.maximum(self.a + self.up_t, self.up1)), ("dn", self.b - 0.98 * self.dn, self.dn1)):
            T0, T1 = getattr(self, k + "0"), getattr(self, k + "1")
            apart = (lambda t: (self.q0 * self.blown(t, i)).sum(1)) if k == "up" else (lambda t: (self.risen(t, i) * self.q1).sum(1))
            # Every free stretch: from one moment of half a turn apart to the next.
            N = 420
            was, begin = apart(lo), lo.copy()
            best, w0, w1, bad = np.full(self.n, -1.0), T0.copy(), T1.copy(), np.zeros(self.n, bool)
            for j in range(1, N + 1):
                t = lo + (hi - lo) * j / N
                now = apart(t)
                flip = (now > 0) != (was > 0)
                bad |= flip & (ss(t, T0, T1) > 0.002) & (ss(t - (hi - lo) / N, T0, T1) < 0.998)
                end = np.where(flip, t - (hi - lo) / N, t)
                close = flip | (j == N)
                # (As it was, as far as that lies in the stretch; made longer inside it to a second and a quarter, if there is room.)
                x0, x1 = np.maximum(begin, T0), np.minimum(end, T1)
                want = np.minimum(1.25, end - begin)
                x1 = np.where(x1 - x0 < want, np.minimum(end, x0 + want), x1)
                x0 = np.where(x1 - x0 < want, np.maximum(begin, x1 - want), x0)
                worth = np.minimum(x1 - x0, 1.25) - 0.10 * np.abs(x0 + x1 - T0 - T1)
                take = close & (x1 > x0) & (worth > best)
                best, w0, w1 = np.where(take, worth, best), np.where(take, x0, w0), np.where(take, x1, w1)
                begin = np.where(flip, t, begin)
                was = now
            T0[bad], T1[bad] = w0[bad], w1[bad]
            self.kept.update({k: np.flatnonzero(bad), k + "0": w0[bad], k + "1": w1[bad]})

    def blown(self, t, i):
        """facing() for the tiles i, each at its own moment, as one unbroken turn (its sign never swaps)."""
        th = self.tc[i] - self.w[i] * (self.b[i] - t)
        arm = 5 * th + 2.4 * np.log(self.qo[i]) + 0.45 * t
        th = th + 0.80 * ss(t, LIFT + 0.4, LIFT + 2.4) * np.sin(arm) / 5
        roll = 1.15 * t + 1.4 * np.sin(arm * 0.4 + 0.8 * t) + 0.55 * self.jit[i, 0] + 0.16 * self.p1[i, 2] + 0.055 * self.qo[i]
        pitch = 0.20 * self.jit[i, 1] + 0.12 * np.sin(self.sway[i, 2] + 1.3 * t)
        Z, X = np.tile([0, 0, 1.0], (len(th), 1)), np.tile([1.0, 0, 0], (len(th), 1))
        return L.quat_mul(L.quat_mul(L.quat_axis(Z, th + math.pi / 2), L.quat_axis(X, roll)), L.quat_axis(Z, pitch))

    def risen(self, t, i):
        """Out of the heap into the wind: the turn of the tiles i at their own moments, unbroken too."""
        F = self.blown(t, i)
        k = ss(t, self.up0[i], self.up1[i])
        if not hasattr(self, "_side"):
            m = np.arange(self.n)
            self._side = np.where((self.q0 * self.blown((self.up0 + self.up1) / 2, m)).sum(1) < 0, -1.0, 1.0)[:, None]
        return np.where((k >= 1)[:, None], F, L.slerp(self.q0[i], F, k) * self._side[i])

    def way(self, t, ids=None):
        """Where the wind has each of them at t, how it lies, and how free it is to make way (0 on the heap and in its place)."""
        if ids is not None:
            return self.some(ids).way(t)
        p, q = self.p0.copy(), self.q0.copy()
        # 1. They tremble.
        # (The line's nine stand in the middle of the picture, in full light: as each lets go, its trembling dies away in
        # the air. In the heap, among thousands that rattle, it may end there and then.)
        e = ss(t, SHAKE, LIFT) * (t < self.a)
        line = (np.abs(self.p0[:, 0]) < 4.9) & (np.abs(self.p0[:, 1] - 0.75) < 0.06) & (np.abs(self.p0[:, 2] - 2.47) < 0.06)
        f = 9.0 + 3.0 * self.jit[:, 0]
        tilt = np.where(line, ss(t, SHAKE, LIFT) * (1 - ss(t, self.a, self.a + 0.40)), e)
        if tilt.max() > 0:
            hop = np.abs(np.sin(f * (t - SHAKE) * 2.1 + self.ph))
            p[:, 2] += 0.022 * e * hop
            q = L.quat_mul(L.quat_axis(self.jit + 1e-6, 0.030 * tilt * np.sin(f * 1.7 * (t - SHAKE) + self.ph)), q)
        # 2. They rise into the wind.
        W, th, arm = self.wind(t)
        F = self.facing(t, th, arm)
        u = np.clip((t - self.a) / self.up_t, 0, 1)
        w1 = u * u * (3 - 2 * u) * (0.35 + 0.65 * u)          # it takes hold slowly
        lift = self.p0.copy()
        lift[:, 2] += 2.6 * u * u
        i = np.where(line & (t >= self.a) & (t < self.a + 0.5))[0]
        if len(i):                                            # (from where its last hop has it, as fast as that was: a spring brings it in)
            w, s, k = f[i] * 2.1, t - self.a[i], 13.0
            x = np.sin(w * (self.a[i] - SHAKE) + self.ph[i])
            h, v = np.abs(x), w * np.cos(w * (self.a[i] - SHAKE) + self.ph[i]) * np.sign(x)
            lift[i, 2] += 0.022 * ss(self.a[i], SHAKE, LIFT) * (h + np.maximum(v + k * h, 0) * s) * np.exp(-k * s)
        P = lift + (W - lift) * w1[:, None]
        m = u > 0
        p[m] = P[m]
        q[m] = L.slerp(q[m], F[m], ss(t, self.up0, self.up1)[m])
        # 3. They come down to their places.
        d = self.dn
        v = np.clip((t - (self.b - d)) / d, 0, 1)
        m = v > 0
        if m.any():
            wall = self.kind == 1
            hover = self.p1.copy()
            hover[:, 2] += np.where(wall, 0.0, np.where(self.under, 0.16, 0.42))
            hover[:, :2] += self.side
            hover[:, 1] -= np.where(wall, 0.55, 0.0)
            w2 = s5(np.clip(v / np.where(self.under, 0.80, 0.90), 0, 1))
            w2 = 1 - np.clip(1 - w2, 0, 1) ** 1.25
            D = p + (hover - p) * w2[:, None]
            L0 = np.where(self.under, 0.46, 0.20)
            last = np.clip((v * d - (d - L0)) / L0, 0, 1)
            drop = np.where(self.under, 1 - (1 - np.clip(last * 1.7, 0, 1)) ** 2, last * last)
            slide = np.where(self.under, last * last * (3 - 2 * last), last * last)
            D += (self.p1 - hover) * np.stack([slide, slide, drop], 1)
            p[m] = D[m]
            q[m] = L.slerp(q[m], self.q1[m], ss(t, self.dn0, self.dn1)[m])
        done = t >= self.b
        p[done], q[done] = self.p1[done], self.q1[done]
        return p, q, np.where(done, 0.0, ss(u, 0.0, 0.30) * (1 - ss(v, 0.78, 0.97)))

    def some(self, ids):
        """The same storm with only these in it."""
        if getattr(self, "_some", (None,))[0] is not ids:
            o = object.__new__(Storm)
            for k, v in self.__dict__.items():
                if isinstance(v, np.ndarray) and v.ndim and len(v) == self.n:
                    o.__dict__[k] = v[ids]
                elif not k.startswith("_"):
                    o.__dict__[k] = v
            o.n = len(ids)
            self._some = (ids, o)
        return self._some[1]

    def names(self, t):
        """The number of everybody's print, and by how much it is another than the one they had in the heap."""
        now = self.dealt[1] if self.dealt and t >= self.dealt[0] else self.id
        return now, now - self.id

    def at(self, t):
        """
        And with the making way: for the lens, for the sight of the person, for Sam's and for one another
        (worked out beforehand with weight and springs: sims/jostle.py).
        """
        p, q, _ = self.way(t)
        J = self.room
        if J is not None:
            f = (t - J["t0"]) * J["fps"]
            i = int(math.floor(f))
            n = len(J["off"])
            if -1 < f < n:
                at = lambda k: J["off"][min(max(k, 0), n - 1)] / 4000.0
                g = f - i
                a, b, c, d = at(i - 1), at(i), at(i + 1), at(i + 2)
                o = b + 0.5 * g * (c - a + g * (2 * a - 5 * b + 4 * c - d + g * (3 * (b - c) + d - a)))
                k = J["ids"]
                # (Gone again by the time a tile is laid.)
                v = np.clip((t - (self.b[k] - self.dn[k])) / self.dn[k], 0, 1)
                p[k] += o * (1 - ss(v, 0.78, 0.97))[:, None]
        return p, q

    def flowing(self, t):
        return LIFT < t < float(self.b.max())


END = 97.6                   # everything has landed


# --------------------------------------------------------------------------
# the works go down
# --------------------------------------------------------------------------
SINK = (88.5, 92.1)
DEPTH = 17.5


def sink(t):
    """How far the old works have gone down (metres)."""
    u = np.clip((t - SINK[0]) / (SINK[1] - SINK[0]), 0, 1)
    return DEPTH * float(s5(u ** 0.94))


if __name__ == "__main__":
    import time

    rng = np.random.default_rng(1)
    n = 36000
    P = np.stack([rng.uniform(-56, 56, n), np.where(rng.random(n) < 0.55, rng.uniform(-22, -4, n), rng.uniform(3, 14.5, n)), rng.uniform(0.05, 1.8, n)], 1)
    Q = L.quat_axis(rng.normal(size=(n, 3)), rng.uniform(0, 3, n))
    a = time.time()
    s = Storm(P, Q)
    print("kinds", np.bincount(s.kind), "built", round(time.time() - a, 2), "last laid", s.b.max().round(2), "wall", s.b[s.kind == 1].min().round(2), s.b[s.kind == 1].max().round(2))
    prev = None
    for t in np.arange(86, 98, 0.5):
        a = time.time()
        p, q = s.at(t)
        dt = time.time() - a
        p2, _ = s.at(t + 1 / 60)
        v = np.linalg.norm(p2 - p, axis=1) * 60
        print(f"{t:5.1f} {dt * 1000:4.0f} ms  z {p[:, 2].min():5.2f}..{p[:, 2].max():5.2f}  y {p[:, 1].min():6.1f}..{p[:, 1].max():5.1f}  speed mean {v.mean():5.1f} 99% {np.percentile(v, 99):5.1f} max {v.max():5.1f}  laid {(t >= s.b).mean():.2f}")
