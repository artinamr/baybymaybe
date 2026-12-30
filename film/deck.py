"""
SAM'S DECK: what all of this was for, a customer's finished job. Five metres by
four of new cedar round the jacaranda, one step above the white floor: real
boards with a gap between them, two screws at every joist, an eight-sided
trimmer mitred round the trunk, and a bench under the tree.

    D = Deck(); D.pose(t)

Every board is sawn out of a log of its own (`cedar`): its grain runs along it,
closes in arches on its face and shows its rings at the ends. It is dry wood:
planed, satin, never shiny. Through the year the sun bleaches it a little, each
board at its own pace; then the oil runs along the boards, end to end, and they
are deep and warm again (darker, not wetter). All of it is a pure function of t.
"""
import math

import bpy
import numpy as np

import lib as L
import newline as NL

FLOOR = NL.FLOOR
HIGH = 0.180                              # its top over the floor: one step
TOP = FLOOR + HIGH
BOARD, GAP, THICK, COUNT = 0.138, 0.006, 0.030, 28
STEP = BOARD + GAP
LONG = 5.0
EYE = (27.95, 3.22)                       # the middle of the opening round the trunk
CUT = 13                                  # so many boards are cut for it
RO = (CUT * STEP - GAP) / 2               # the trimmer: from its outer edge ...
RI = RO - BOARD                           # ... to its inner one (half its width across the flats)
X0, Y0 = 26.12, EYE[1] - RO - 7 * STEP
X1, Y1 = X0 + LONG, Y0 + COUNT * STEP - GAP
ON, OFF = 110.0, 143.6                    # it stands there from here to here: the lens is on the speech bubble then, 35 metres off, and nobody sees the place between 106.5 and 130.9 or after 142.6
BENCH = (30.10, 4.42, 1.62, 0.37, 0.415)  # its middle, how long, how deep, and how high over the boards
OIL = (141.10, 142.40)                    # a front of fresh oil runs along the boards


def eight(x, y):
    """How far a place is from the middle of the opening, measured across the flats of its eight sides."""
    a, b = np.abs(np.asarray(x, float) - EYE[0]), np.abs(np.asarray(y, float) - EYE[1])
    return np.maximum(np.maximum(a, b), (a + b) / math.sqrt(2))


def ground(x, y):
    """How high the deck is at a place: its boards, the bench; nan beside it and in its opening, -1 where nothing may come to lie."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = np.full(x.shape, np.nan)
    on = (x > X0 - 0.03) & (x < X1 + 0.03) & (y > Y0 - 0.03) & (y < Y1 + 0.03)
    z = np.where(on, TOP, z)
    e = eight(x, y)
    z = np.where(on & (e < RI + 0.03), -1.0, z)
    z = np.where(e < RI - 0.03, np.nan, z)
    edge = on & ((x < X0 + 0.02) | (x > X1 - 0.02) | (y < Y0 + 0.02) | (y > Y1 - 0.02))
    z = np.where(edge, -1.0, z)
    bx, by, w, d, h = BENCH
    u, v = np.abs(x - bx) - w / 2, np.abs(y - by) - d / 2
    z = np.where((u < 0.03) & (v < 0.03), -1.0, z)
    return np.where((u < -0.03) & (v < -0.03), TOP + h, z)


# --------------------------------------------------------------------------
# the wood
# --------------------------------------------------------------------------
def _at(m, name):
    return m.xyz(m.node("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=name).outputs["Vector"])


def cedar(name="deck.cedar"):
    """
    Western red cedar, sawn. `p`: where in its board a point is (along, across, up; metres), `q`: three numbers of
    the board's own, `end`: 1 on sawn ends. Values: age (0 new, 1 after a year), front (how far along X the oil is).
    No varnish and no wet look anywhere: one soft sheen, like planed wood in the sun.
    """
    m = NL.Lit(name)
    a, c, h = _at(m, "p")
    i1, i2, i3 = _at(m, "q")
    P = m.coord("Position")
    X, Y, Z = m.xyz(P)
    end = m.node("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="end").outputs["Fac"]
    own = lambda s, o: m.add(m.mul(i1, 61.0 * s), m.add(m.mul(i2, 37.0 * s), o))          # (a place in the noise that is this board's)
    line = lambda k, o: m.sub(m.noise(1.0, 2, 0.5, vec=m.vec(m.mul(a, k), own(1.0, o), 0.0)), 0.5)

    # The middle of the tree it was sawn from: under the board or beside it, and not quite along it.
    cy = m.add(m.mul(m.sub(i1, 0.5), L.K("cedar.side", 0.24)), m.mul(line(0.55, 3.1), 0.10))
    ch = m.sub(m.mul(line(0.75, 9.7), L.K("cedar.arch", 0.17)), m.add(0.030, m.mul(i2, 0.13)))
    u, v = m.sub(c, cy), m.sub(h, ch)
    r = m.math("SQRT", m.add(m.mul(u, u), m.mul(v, v)))
    stretch = lambda ka, kc: m.vec(m.add(m.mul(a, ka), own(1.0, 0.0)), m.mul(c, kc), m.mul(h, kc))
    f1 = m.noise(1.0, 4, 0.62, vec=stretch(2.6, 90.0))
    f2 = m.noise(1.0, 3, 0.65, vec=stretch(16.0, 520.0))
    r = m.add(r, m.mul(m.sub(f1, 0.5), 0.0028))
    years = m.noise(1.0, 3, 0.6, vec=m.vec(m.mul(r, 46.0), own(1.0, 17.0), m.mul(a, 0.10)))      # fat years and lean ones
    ring = m.math("FRACT", m.add(m.math("DIVIDE", r, L.K("cedar.ring", 0.0042)), m.mul(years, 5.0)))
    late = m.mul(m.ramp(ring, 0.0, 1.0, 0.30, 0.90, smooth=True), m.ramp(ring, 1.0, 0.0, 0.92, 1.0, smooth=True))

    # New: honey, some boards paler, some redder; the late wood of every year a darker line. (It is the one warm wood on the
    # floor and the shade in this hall is lavender: kept to three quarters of cedar's own colour and a little to the yellow, or it goes pink.)
    honey, pale, red = L.K("cedar.honey", (0.465, 0.288, 0.152)), L.K("cedar.pale", (0.585, 0.405, 0.246)), L.K("cedar.red", (0.335, 0.172, 0.095))
    new = m.mix(m.ramp(m.add(m.mul(i3, 0.62), m.mul(years, 0.38)), 0, 1, 0.30, 0.62, smooth=True), pale, honey)
    new = m.mix(m.ramp(m.add(m.mul(i2, 0.55), m.mul(years, 0.55)), 0, 0.85, 0.52, 0.80, smooth=True), new, red)
    new = m.mix(m.mul(late, L.K("cedar.late", 0.62)), new, m.mix(1.0, new, (0.50, 0.38, 0.30), "MULTIPLY"))
    new = m.mix(1.0, new, m.mix(m.ramp(f1, 0, 1, 0.28, 0.72), (0.84, 0.82, 0.80), (1.12, 1.12, 1.12)), "MULTIPLY")
    new = m.mix(1.0, new, m.mix(m.ramp(f2, 0, 1, 0.30, 0.70), (0.90, 0.88, 0.86), (1.06, 1.06, 1.06)), "MULTIPLY")

    # After a year: silver. It begins at the ends and in patches, and every board has its own pace.
    patch = m.noise(1.0, 4, 0.6, vec=m.vec(m.mul(a, 0.9), m.add(m.mul(c, 2.2), own(1.0, 5.0)), 0.0))
    pace = m.add(m.mul(i3, 0.30), m.add(m.mul(patch, 0.55), m.mul(f1, 0.15)))
    g = m.ramp(m.sub(m.mul(m.value("age", 0.0), 1.55), m.mul(pace, 0.62)), 0, 1, 0.02, 0.86, smooth=True)
    grey = m.mix(m.mul(late, 0.70), L.K("cedar.silver", (0.455, 0.430, 0.392)), (0.255, 0.225, 0.190))
    grey = m.mix(1.0, grey, m.mix(m.ramp(f1, 0, 1, 0.25, 0.75), (0.76, 0.76, 0.77), (1.14, 1.14, 1.13)), "MULTIPLY")
    grey = m.mix(1.0, grey, m.mix(i2, (0.86, 0.86, 0.87), (1.08, 1.07, 1.05)), "MULTIPLY")
    dry = m.mix(m.mul(g, L.K("cedar.bleach", 0.68)), new, grey)

    # The oil: a front that runs along the boards, on each a little ahead or behind, in fingers along the grain. It soaks in:
    # the wood is deeper and warmer behind it, and just behind the front a shade darker still.
    lead = m.add(m.mul(m.sub(i2, 0.5), 0.52), m.add(m.mul(m.sub(f1, 0.5), 0.34), m.mul(m.sub(m.noise(5.0, 3, 0.6, vec=P), 0.5), 0.16)))
    in_ = m.sub(m.add(m.value("front", -99.0), lead), X)                                      # how far behind the front a place is, metres
    wet = m.ramp(in_, 0, 1, 0.0, 0.05, smooth=True)
    fresh = m.mul(wet, m.ramp(in_, 1, 0, 0.05, 1.6, smooth=True))
    warm = m.mix(1.0, m.mix(L.K("cedar.even", 0.30), new, honey), L.K("cedar.oil", (0.74, 0.60, 0.48)), "MULTIPLY")
    warm = m.mix(m.mul(fresh, 0.35), warm, m.mix(1.0, warm, (0.76, 0.70, 0.64), "MULTIPLY"))
    col = m.mix(wet, dry, warm)
    col = m.mix(m.mul(end, 0.55), col, m.mix(1.0, col, (0.55, 0.50, 0.46), "MULTIPLY"))        # (end grain drinks more, and looks darker)

    rough = m.add(m.mixf(g, m.add(L.K("cedar.rough", 0.56), m.mul(late, 0.08)), 0.78), m.mul(m.sub(f2, 0.5), 0.10))
    rough = m.mixf(wet, rough, L.K("cedar.soaked", 0.50))
    # The grain stands up a little where the weather has been, and no board is quite flat.
    b1 = m.bump(m.add(m.mul(late, m.mixf(g, 0.35, 1.0)), m.mul(f2, 0.5)), m.mixf(wet, m.mixf(g, 0.22, 0.55), 0.18), 0.0008)
    wave = m.noise(1.0, 2, 0.5, vec=m.vec(m.mul(a, 1.3), m.add(m.mul(c, 5.0), own(1.0, 2.0)), 0.0))
    b2 = m.bump(wave, 0.35, 0.010, normal=b1)
    m.bsdf(col, rough, 0.0, normal=b2, spec=L.K("cedar.spec", 0.40))
    return m


# --------------------------------------------------------------------------
# boards
# --------------------------------------------------------------------------
def inset(P, d):
    """An outline (n,2), counter-clockwise, made smaller by d all round."""
    P = np.asarray(P, float)
    e = np.roll(P, -1, 0) - P
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    n = np.stack([-e[:, 1], e[:, 0]], 1)                      # inwards
    a, b = np.roll(n, 1, 0), n
    return P + d * (a + b) / (1 + (a * b).sum(1))[:, None]


class Pile:
    """Boards put together into one mesh, each with its own place in its own log."""

    def __init__(self):
        self.V, self.F, self.p, self.q, self.end, self.part, self.n = [], [], [], [], [], [], 0

    def board(self, P, lo, hi, own, frame=None, r=0.0032, place=(0.0, 0.0), ends=True, turn=None):
        """
        An outline (n,2) from lo to hi, its upper edges rounded. `own`: three numbers. `frame` (3x3 columns: along, across, up; and
        a place) stands it anywhere; without one it lies along X. `place`: what to add to (along, across) for the grain.
        """
        P = np.asarray(P, float)
        n = len(P)
        rings = [(0.0006, lo), (0.0, lo + 0.0006), (0.0, hi - r)] + [(r * (1 - math.cos(q)), hi - r + r * math.sin(q)) for q in np.radians([22, 45, 68, 90])] + [(r + 0.0012, hi)]
        V = np.concatenate([np.concatenate([inset(P, d), np.full((n, 1), z)], 1) for d, z in rings])
        k = len(rings)
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
        e = np.roll(P, -1, 0) - P
        cut = (np.abs(e[:, 0]) < np.abs(e[:, 1]) * 1.05) & ends          # (a side that goes across the board: its sawn end)
        E = [float(cut[j]) if i < 3 else 0.0 for i in range(k - 1) for j in range(n)]
        F += [tuple(range((k - 1) * n, k * n)), tuple(range(n))[::-1]]
        E += [0.0, 0.0]
        g = V + [place[0], place[1], -hi]
        if frame is not None:
            R, o = frame
            V = V @ np.asarray(R, float).T + np.asarray(o, float)
        self.V.append(V)
        self.F += [tuple(self.n + v for v in f) for f in F]
        self.p.append(g)
        self.q.append(np.tile(np.asarray(own, float), (len(V), 1)))
        self.end += E
        self.part.append(np.full(len(V), len(self.part)))
        self.n += len(V)

    def mesh(self, name, mat):
        me = L.mesh_from(name, np.concatenate(self.V), self.F, mats=(mat,))
        for k, v in (("p", self.p), ("q", self.q)):
            at = me.attributes.new(k, "FLOAT_VECTOR", "POINT")
            at.data.foreach_set("vector", np.concatenate(v).astype(np.float32).ravel())
        at = me.attributes.new("end", "FLOAT", "FACE")
        at.data.foreach_set("value", np.asarray(self.end, np.float32))
        L.autosmooth(me, 40)
        return me


def left(y, A):
    """Where a board at y (from the opening's middle) meets the cut on the left: X from the middle."""
    return -np.minimum(A, A * math.sqrt(2) - np.abs(y))


class Deck:
    def __init__(self):
        self.c = L.collection("deck")
        rng = np.random.default_rng(31)
        self.m = cedar()
        wood = self.m.done()
        A = RO + GAP
        k = A * (math.sqrt(2) - 1)
        self.cuts = []                                       # where the boards end at the opening: for their screws
        pile = Pile()
        for i in range(COUNT):
            y0 = Y0 + i * STEP
            y1 = y0 + BOARD
            own = rng.random(3)
            dz = rng.normal() * 0.0004
            u0, u1 = y0 - EYE[1], y1 - EYE[1]
            place = (-X0, -(y0 + y1) / 2)
            if u1 < -RO or u0 > RO:
                pile.board([(X0, y0), (X1, y0), (X1, y1), (X0, y1)], HIGH - THICK + dz, HIGH + dz, own, place=place)
                continue
            mid = sorted(v for v in (-k, k) if u0 + 1e-6 < v < u1 - 1e-6)
            ys = [u0, *mid, u1]
            xs = [float(left(v, A)) for v in ys]
            L_ = [(X0, y0)] + [(EYE[0] + x, EYE[1] + y) for x, y in zip(xs, ys)] + [(X0, y1)]
            R_ = [(EYE[0] - x, EYE[1] + y) for x, y in zip(xs[::-1], ys[::-1])] + [(X1, y0), (X1, y1)]
            pile.board(L_, HIGH - THICK + dz, HIGH + dz, own, place=place)
            pile.board(R_, HIGH - THICK + dz, HIGH + dz, rng.random(3), place=place)
            self.cuts.append((i, EYE[0] + max(xs), EYE[0] - max(xs), xs, ys))
        # The trimmer: eight pieces, mitred, with a hair between them.
        t = math.tan(math.pi / 8)
        for i in range(8):
            a = i * math.pi / 4
            al, ac = np.array([-math.sin(a), math.cos(a), 0]), np.array([-math.cos(a), -math.sin(a), 0])      # along the side; across it, inwards
            s = 0.0010
            Q = [(-RO * t + s, -BOARD / 2), (RO * t - s, -BOARD / 2), (RI * t - s, BOARD / 2), (-RI * t + s, BOARD / 2)]
            R = np.stack([al, ac, np.cross(al, ac)], 1)
            if R[2, 2] < 0:                                  # (its upper side up)
                al = -al
                R = np.stack([al, ac, np.cross(al, ac)], 1)
            o = np.array([*EYE, 0]) - ac * (RO + RI) / 2
            pile.board(Q, HIGH - THICK, HIGH, rng.random(3) * [0.4, 1, 0.8] + [0.3, 0, 0], frame=(R, o), place=(rng.random() * 3, 0.0), ends=False)
        # Under its inner edge, and round the outside under the overhang: boards on edge, down to the floor.
        def skirt(p0, p1, z0, z1, th=0.020, ends=False):
            """A board on edge from p0 to p1 (x, y), its face to the right of that way."""
            p0, p1 = np.array(p0, float), np.array(p1, float)
            al = np.array([*(p1 - p0), 0]) / np.linalg.norm(p1 - p0)
            up = np.array([al[1], -al[0], 0])                # its face looks this way
            ac = np.cross(up, al)
            ln, w = np.linalg.norm(p1 - p0), z1 - z0
            Q = [(-ln / 2, -w / 2), (ln / 2, -w / 2), (ln / 2, w / 2), (-ln / 2, w / 2)]
            pile.board(Q, -th, 0.0, rng.random(3), frame=(np.stack([al, ac, up], 1), np.array([*((p0 + p1) / 2), (z0 + z1) / 2])), r=0.002, place=(rng.random() * 2, 0.0), ends=ends)

        v = 0.024                                            # the overhang
        z0, z1 = 0.010, HIGH - THICK - 0.001
        x0, x1, y0, y1 = X0 + v, X1 - v, Y0 + v, Y1 - v
        s = 0.0208                                           # (at the corners the short ones stand between the long ones, as a carpenter leaves them; never two faces in one plane)
        skirt((x0, y0), (x1, y0), z0, z1, ends=True)
        skirt((x1, y0 + s), (x1, y1 - s), z0, z1)
        skirt((x1, y1), (x0, y1), z0, z1, ends=True)
        skirt((x0, y1 - s), (x0, y0 + s), z0, z1)
        B = RI + 0.012
        for i in range(8):
            a = i * math.pi / 4
            n, al = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
            q = np.array(EYE) + n * B
            skirt(q + al * (B * t - 0.001), q - al * (B * t - 0.001), 0.060, z1)      # (its face to the trunk)
        o = L.obj("deck.boards", pile.mesh("deck.boards", wood), self.c)
        o.location.z = FLOOR
        self.boards = o
        self.under()
        self.screws(rng)
        self.bench(rng, wood)
        self.pose(ON)

    # ------------------------------------------------------------------
    def under(self):
        """What is seen through the gaps: joists, and dark under them."""
        dark = L.flat("deck.under", (0.018, 0.015, 0.012), 0.9, spec=0.1)
        joist = L.flat("deck.joist", (0.085, 0.060, 0.040), 0.85, spec=0.2)
        parts = []
        self.joists = np.linspace(X0 + 0.060, X1 - 0.060, 12)
        z1 = HIGH - THICK - 0.0015
        for x in self.joists:
            # (Each stops at the opening.)
            hit = abs(x - EYE[0]) < RI + 0.05
            half = RI * math.sqrt(2) - abs(x - EYE[0]) if hit else 0
            half = min(RI, half) + 0.05 if hit else 0
            for a, b in ([(Y0 + 0.05, EYE[1] - half), (EYE[1] + half, Y1 - 0.05)] if hit else [(Y0 + 0.05, Y1 - 0.05)]):
                parts.append((L.box("j", 0.045, b - a, 0.09, 0.0, 1), L.T(x, (a + b) / 2, FLOOR + z1 - 0.045)))
        L.obj("deck.joists", L.join("deck.joists", parts, (joist,)), self.c)
        # The dark: a sheet over the floor with the opening left out.
        a = np.arange(8) * math.pi / 4 + math.pi / 8
        B = (RI + 0.030) / math.cos(math.pi / 8)
        I = np.stack([EYE[0] + B * np.cos(a), EYE[1] + B * np.sin(a)], 1)
        O = np.array([(X1 - 0.06, EYE[1] + 1.0), (EYE[0] + 1.6, Y1 - 0.06), (X0 + 0.06, Y1 - 0.06), (X0 + 0.06, EYE[1] + 0.5), (X0 + 0.06, EYE[1] - 0.5), (X0 + 0.06, Y0 + 0.06), (X1 - 0.06, Y0 + 0.06), (X1 - 0.06, EYE[1] - 1.0)])
        O[1] = (X1 - 0.06, Y1 - 0.06)
        V = np.concatenate([np.c_[I, np.full(8, FLOOR + 0.012)], np.c_[O, np.full(8, FLOOR + 0.012)]])
        F = [(j, j + 8, (j + 1) % 8 + 8, (j + 1) % 8) for j in range(8)]
        L.obj("deck.dark", L.mesh_from("deck.dark", V, F, mats=(dark,), smooth=False), self.c)

    def screws(self, rng):
        """Two at every joist, and two at every cut; stainless, let in a hair."""
        at = []
        for i in range(COUNT):
            y = Y0 + i * STEP + BOARD / 2
            cut = next((q for q in self.cuts if q[0] == i), None)
            for s in (-0.043, 0.043):
                xs = list(self.joists)
                if cut:
                    e = float(left(y + s - EYE[1], RO + GAP)) + EYE[0]
                    f = 2 * EYE[0] - e
                    xs = [x for x in xs if x < e - 0.13 or x > f + 0.13] + [e - 0.034, f + 0.034]
                at += [(x + rng.normal() * 0.0012, y + s + rng.normal() * 0.0012) for x in xs]
        t = math.tan(math.pi / 8)
        for i in range(8):                                   # the trimmer's
            a = i * math.pi / 4
            n, al = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
            for u in (-1, 1):
                for r in (RO - 0.030, RI + 0.030):
                    at.append(tuple(np.array(EYE) + n * r + al * u * (r * t - 0.045)))
        at = np.array(at)
        steel = L.flat("deck.steel", (0.62, 0.61, 0.59), 0.30, 1.0)
        sunk = L.flat("deck.sunk", (0.030, 0.020, 0.014), 0.8, spec=0.2)
        ring = L.lathe("deck.sunk", [(0.0052, 0.00035), (1e-4, 0.00035)], 20, mats=(sunk,))
        head = L.lathe("deck.screw", [(0.0043, 0.0002), (0.0043, 0.0006), (0.0036, 0.0011), (0.0017, 0.0012), (0.0015, 0.0004), (1e-4, 0.0004)], 20, mats=(steel,))
        P = np.concatenate([at, np.full((len(at), 1), TOP)], 1)
        for q, me in (("ring", ring), ("head", head)):
            cp = L.Copies(f"deck.{q}", me, len(at), self.c)
            cp.set(pos=P, rot=L.quat_axis(np.tile([0, 0, 1.0], (len(at), 1)), rng.random(len(at)) * 6.283))
        self.at = at

    def bench(self, rng, wood):
        """Two thick boards on two blocks of the same tree."""
        x, y, w, d, h = BENCH
        pile = Pile()
        t = 0.062
        g = 0.008
        b = (d - g) / 2
        for s in (-1, 1):
            y0 = y + s * (b + g) / 2 - b / 2
            pile.board([(x - w / 2, y0), (x + w / 2, y0), (x + w / 2, y0 + b), (x - w / 2, y0 + b)], h - t, h, rng.random(3) * [1, 0.4, 0.6], r=0.006, place=(-x, -(y0 + b / 2)))
        for s in (-1, 1):
            q = x + s * (w / 2 - 0.27)
            a, k = 0.085, d - 0.06
            # (Upright: along is up.)
            R = np.stack([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]], 1)
            H = h - t - 0.001
            pile.board([(-H / 2, -k / 2), (H / 2, -k / 2), (H / 2, k / 2), (-H / 2, k / 2)], -a, 0.0, rng.random(3) * [1, 0.4, 0.6], frame=(R, (q - a / 2, y, H / 2)), r=0.005, place=(rng.random() * 3, 0.0), ends=False)
        o = L.obj("deck.bench", pile.mesh("deck.bench", wood), self.c)
        o.location.z = TOP

    # ------------------------------------------------------------------
    def pose(self, t):
        t = float(t)
        on = ON <= t < OFF
        self.show(on)
        if not on:
            return
        a, b = NL.B["year"]
        u = float(np.clip((t - a) / (b - a), 0, 1))
        age = L.K("deck.age", u * u * (3 - 2 * u))
        front = L.K("deck.front", X0 - 0.75 + (LONG + 1.5) * float(np.clip((t - OIL[0]) / (OIL[1] - OIL[0]), 0, 1)) if t > OIL[0] else -99.0)
        self.m.set(age=age, front=front)

    def show(self, on):
        self.c.hide_render = self.c.hide_viewport = not on
