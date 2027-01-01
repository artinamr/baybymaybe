"""
EVERY JOB THE LINE EVER DROPPED: some 34,000 tiles lying where Bullet let them
come to rest (sims/sea.py), and later the storm and the floor they become.
"""
import os

import numpy as np

import lib as L
import mats as M
import tile as TL

HEAP_X = 27.75
PROP = ((28.1931, 0.615, 2.1507), (0.97364, 0.18533, 0.09811, -0.08972))
HEAP_Y = 1.50           # (a little behind the line: what falls off it lands on the side we see)
DECK = (-16.75, -0.8, 0.45, 82.5, 6.8, 0.9)      # the old deck: its middle and its size
CORE = 0.70            # (how high the mound beneath it stands, of 1.95 m)
DATA = os.path.join(L.HERE, "data")


def patch(name, whole=False):
    z = np.load(os.path.join(DATA, name + ".npz"))
    k = np.ones(len(z["pos"]), bool)
    if not whole:                   # (less the few that would cut through each other where the patch repeats)
        k[np.load(os.path.join(DATA, f"under-{name}.npz"))["gone"]] = False
    return z["pos"][k].astype(float), z["rot"][k].astype(float), float(z["lx"])


LX = 16.0
SEED = {"front": 11, "back": 23}
SPAN = {"front": (-21.0, -3.4), "back": (3.0, 14.4)}


def dune_of(zone):
    """The drift's own shape (as sims/sea.py has it): a height for every place."""
    Y0, Y1 = SPAN[zone]
    ph = np.random.default_rng(SEED[zone]).uniform(0, 2 * np.pi, 12)
    k = 2 * np.pi / LX

    def dune(x, y):
        v = np.clip((y - Y0) / (Y1 - Y0), 0, 1)
        w = 0.5 + 0.30 * np.sin(k * x + ph[0] + 0.25 * y) + 0.20 * np.sin(2 * k * x + ph[1] - 0.32 * y) + 0.12 * np.sin(3 * k * x + ph[2] + 0.55 * y)
        if zone == "front":
            return np.clip(w, 0.05, None) * (0.32 + 0.75 * np.exp(-(((v - 0.8) / 0.2) ** 2)) + 0.45 * np.exp(-(((v - 0.33) / 0.22) ** 2)))
        return np.clip(w, 0.08, None) * (0.4 + 2.9 * v ** 1.35)

    return dune


def pile(x, y):
    """What the heap under the broken end was poured on to (sims/heap.py), about its own middle."""
    r = np.hypot(x, y * 1.12)
    return CORE * 1.95 * np.exp(-((r / 2.15) ** 2)) + 0.12 * np.sin(1.7 * x + 0.6) * np.exp(-((r / 3.5) ** 2))


def clay_bed(name, height, x, y, coll, fade=0.7, depth=0.085):
    """
    The jobs lie several deep. Where all that are modelled happen to leave a
    gap, this is what is seen in it: more clay, not a black hole. It dips
    away at its own edges and is gone before anything has lifted.
    """
    X, Y = np.meshgrid(x, y)
    out = np.minimum(np.minimum(X - x[0], x[-1] - X), np.minimum(Y - y[0], y[-1] - Y)) if fade else np.full_like(X, 9.0)
    k = np.clip(out / max(fade, 1e-6), 0, 1)
    Z = height(X, Y) - depth - 0.6 * (1 - k * k * (3 - 2 * k))
    nx, ny = len(x), len(y)
    i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    F = np.stack([i, i + 1, i + nx + 1, i + nx], 1)
    me = L.mesh_from(name, np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1), F, mats=[M.bedclay()])
    return L.obj(name, me, coll)


def under(zone):
    """What lies beneath, so no bare ground shows through: laid by `rule`, less what cuts through another (tools/under.py)."""
    z = np.load(os.path.join(DATA, f"under-{zone}.npz"))
    return z["pos"].astype(float), z["rot"].astype(float)


def rule(zone, seed, n):
    """The same drift (sims/sea.py), covered once."""
    Y0, Y1 = SPAN[zone]
    dune = dune_of(zone)
    rng = np.random.default_rng(seed + 1)
    x, y = rng.uniform(-LX / 2, LX / 2, n), rng.uniform(Y0, Y1, n)
    z = dune(x, y)
    e = 0.05
    gx, gy = (dune(x + e, y) - dune(x - e, y)) / (2 * e), (dune(x, y + e) - dune(x, y - e)) / (2 * e)
    nrm = np.stack([-gx, -gy, np.ones(n)], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    ax = np.cross(np.tile([0, 0, 1.0], (n, 1)), nrm)
    ang = np.arccos(np.clip(nrm[:, 2], -1, 1))
    lean = L.quat_axis(ax + 1e-9, ang)
    spin = L.quat_axis(np.tile([0, 0, 1.0], (n, 1)), rng.uniform(0, 6.283, n))
    jit = L.quat_axis(rng.normal(size=(n, 3)), rng.normal(0, 0.16, n))
    up = np.where(rng.random(n) < 0.6, -np.pi / 2, np.pi / 2)
    lay = L.quat_axis(np.tile([1.0, 0, 0], (n, 1)), up)
    return np.stack([x, y, z - 0.03 + rng.uniform(-0.03, 0.05, n)], 1), L.quat_mul(lean, L.quat_mul(spin, L.quat_mul(jit, lay)))


def heap():
    """The paid jobs under the broken end, as they were poured (sims/heap.py). No two cut through each other."""
    z = np.load(os.path.join(DATA, "heap.npz"))
    return z["pos"].astype(float) + np.array([HEAP_X, HEAP_Y, 0.0]), z["rot"].astype(float)


def drifts(reps=range(-3, 4)):
    """Every tile of the long drifts, before and behind the line."""
    P, Q = [], []
    for nme, dy in (("front", -0.95), ("back", 0.15)):
        p, q, lx = patch(nme)
        up, uq = under(nme)
        p, q = np.concatenate([p, up]), np.concatenate([q, uq])
        for r in reps:
            a = p.copy()
            a[:, 0] += r * lx + (lx * 0.37 if nme == "back" else 0)
            a[:, 1] += dy
            P.append(a)
            Q.append(q)
    return np.concatenate(P), np.concatenate(Q)


def beside_heap(rx=5.6, y=(-6.4, 7.2)):
    """The drifts' tiles that lie about the heap: it was poured against them."""
    p, q = drifts()
    k = (np.abs(p[:, 0] - HEAP_X) < rx) & (p[:, 1] > y[0]) & (p[:, 1] < y[1])
    return p[k], q[k]


def dealt(tiles, heap):
    """
    Who lies where Sam's comes down, as it was dealt (tools/deal.py heap): there are 32 names among all that lies, and close as the camera comes there, three
    of the same could be read at once. From `at` to `to` those whose names come to be read have one of all 64; who shows at either moment keeps theirs.
    """
    f = os.path.join(DATA, "dealt_heap.npz")
    if not os.path.exists(f):
        return None
    z = np.load(f)
    if len(tiles) > z["tiles"].max() and np.array_equal(tiles[z["tiles"]], z["tiles_was"]) and np.array_equal(heap[z["heap"]], z["heap_was"]):
        a, b = tiles.copy(), heap.copy()
        a[z["tiles"]], b[z["heap"]] = z["tiles_now"], z["heap_now"]
        return float(z["at"]), float(z["to"]), a, b
    print("LOST: the names were dealt for another heap (run tools/deal.py again)", flush=True)
    if os.environ.get("FILM_STRICT"):
        raise SystemExit("lost: dealt_heap.npz does not fit")
    return None


class Lost:
    def __init__(self, reps=range(-3, 4), coll=None):
        self.c = coll or L.collection("lost")
        rng = np.random.default_rng(12)
        self.pos, self.rot = drifts(reps)
        n = self.n = len(self.pos)
        self.id = rng.integers(0, 32, n)
        self.tone = rng.random(n)
        self.tiles = L.Copies("lost.tiles", TL.mesh("lost", [M.china()]), n, self.c)
        self.tiles.set(pos=self.pos, rot=self.rot, id=self.id, tone=self.tone, glow=np.zeros(n))
        self.hpos, self.hrot = heap()
        k = len(self.hpos)
        self.heap = L.Copies("heap.tiles", TL.mesh("heap", [M.china()]), k, self.c)
        self.hid, self.htone = rng.integers(0, 32, k), rng.random(k)
        self.heap.set(pos=self.hpos, rot=self.hrot, id=self.hid, tone=self.htone, glow=np.zeros(k))
        # One stands among them: Sam's comes to lean on it.
        self.prop = L.Copies("heap.prop", TL.mesh("prop", [M.china()]), 1, self.c)
        self.prop.set(pos=np.array([PROP[0]]), rot=np.array([PROP[1]]), id=np.array([32]), tone=np.array([0.4]), glow=np.zeros(1))
        z = np.load(os.path.join(DATA, "end.npz"))
        self.knock = (float(z["t0"]), z["loose"].astype(int), z["loose_pos"].astype(float), z["loose_rot"].astype(float)) if "loose" in z.files else None
        self.at = -1.0
        self.dealt, self.renamed = dealt(self.id, self.hid), False
        if self.dealt:
            for cp in (self.tiles, self.heap):          # (the clay's own unevenness goes by the number they had: see mats.py)
                cp.me.attributes.new("shift", "FLOAT", "POINT")
        # Under them all (see clay_bed): the drifts, and the heap.
        self.bed = L.collection("lost.bed", self.c)
        for nme, dy in (("front", -0.95), ("back", 0.15)):
            y0, y1 = SPAN[nme]
            sh = LX * 0.37 if nme == "back" else 0.0
            f = dune_of(nme)
            x = np.arange(-LX / 2 + min(reps) * LX, LX / 2 + max(reps) * LX + 0.01, 0.20) + sh
            clay_bed("bed." + nme, lambda X, Y, f=f, sh=sh, dy=dy: f(X - sh, Y - dy), x, np.linspace(y0, y1, 90) + dy, self.bed)
        a = np.linspace(-3.4, 3.4, 60)
        clay_bed("bed.heap", pile, a, a / 1.12, self.bed, fade=0.9).location = (HEAP_X, HEAP_Y, 0)

    def pose(self, t):
        """The last jobs come down on the heap, and it gives (sims/fall.py)."""
        self.prop.ob.hide_render = t > 74
        self.names(t)
        if self.knock is None:
            return
        import sam

        t0, i, P, Q = self.knock
        f = float(np.clip((sam.clock(t) - t0) * 60, 0, len(P) - 1.001))
        if f == self.at:
            return
        self.at = f
        j = int(f)
        p, q = self.hpos.copy(), self.hrot.copy()
        p[i], q[i] = P[j] + (P[j + 1] - P[j]) * (f - j), L.slerp(Q[j], Q[j + 1], f - j)
        self.heap.set(pos=p, rot=q)

    def names(self, t):
        on = self.dealt is not None and self.dealt[0] <= t < self.dealt[1]
        if on == self.renamed:
            return
        self.renamed = on
        for cp, was, now in ((self.tiles, self.id, self.dealt[2]), (self.heap, self.hid, self.dealt[3])):
            cp.me.attributes["shift"].data.foreach_set("value", np.asarray((now - was) * on, np.float32))
            cp.set(id=now if on else was)

    def lie(self, gone):
        """`gone` 0: at rest. As the jobs lift, what lay under them sinks out of sight."""
        self.bed.hide_render = gone >= 1
        for ob in self.bed.objects:
            ob.location.z = -3.4 * gone
