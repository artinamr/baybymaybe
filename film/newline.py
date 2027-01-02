"""
THE NEW LINE: the same evening, on a line with no gaps. One white band runs
overhead in a loop, a thread of indigo light along its top, and the jobs float
on it. Four things stand beside it, each the real thing at giant size: a phone
whose button is the doorway, an answer in a speech bubble, three sheets that
fill themselves in, and at the bend a question a year later.

One family: a white core inside a polished clear shell, porcelain where it has
to carry something, and indigo only as light. What is written sits under the
glass; the words are masks drawn once (prints_new.py) and shown by numbers.

    line = NewLine()          builds everything (its own collection)
    line.pose(t)              all of it, for the moment t (seconds of film)
    line.rise(k)              0..1: up out of the floor (pose does this from t)
    line.show(on)
    ribbon(s) flow(t) sam_s(t) sam_at(t) night_at(t)   where things are
    CARD SEND tray(t) her_at(t)                        what a hand touches
    AREAS                     corner points of each station, for hovering
"""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import lib as L
import mats as M
import prints_new as PN
import storm as ST
import tile as TL
from lib import Rx, Ry, Rz, S, T

TEX = os.path.join(L.HERE, "tex")
NEW = os.path.join(TEX, "new")

# --------------------------------------------------------------------------
# where things are (metres)
# --------------------------------------------------------------------------
FLOOR = 0.9
LINE_Y = 0.75
RIDE = 3.62                          # the middle of a tile on the line
GAP = 0.018                          # it floats this far over the band
TOP = RIDE - TL.H / 2 - GAP          # the band's top
BAND_W, BAND_H = 0.42, 0.07
X0, X1 = -46.0, 27.5                 # the straights (the bend at the right goes round the tree: tree.py)
WIDE = 5.2                           # from the front run to the back one
BACK_Y = LINE_Y + WIDE

PHONE_X = -20.0
SAY_X, SAY_Y = -9.0, 2.42
SHEET_X, SHEET_Y = tuple(8.6 + i * (PN.SHEET["w"] + 0.42) for i in range(3)), 2.35     # side by side: Booking, Quote, Invoice
SAY2_X, SAY2_Y = 24.0, 3.35
SAY2_TURN, SAY2_ON = math.radians(10), 110.0      # how far it is turned to the lens, and from when on (out of the picture until 130.9)
SHELF_X, SHELF_Y = -6.92, 0.02
HAND = FLOOR + 1.0875                # as high as a hand is held down on something (person.SWITCH: the lamp's knob)
CARD = (SHELF_X, SHELF_Y, HAND)      # what it touches at 118.0: the top edge of Aroha's card, when the tray is down
SEND = (11.75, -0.85, HAND)          # and at 125.55: the button that sends the quote

# --------------------------------------------------------------------------
# when things happen (seconds of film)
# --------------------------------------------------------------------------
B = dict(
    rise=(93.0, 98.0),
    page=99.60,         # the old phone's spinner, for as long as it takes to see it; then the whole page at once
    think=106.6,        # three lights breathe in the glass: it is thinking
    reply=108.9,        # the words come up
    times=109.0,        # the three lights go down and become three times
    pick=112.2,         # Sam takes Wednesday
    night=(113.6, 117.0),
    ask=113.95,
    asked=(113.80, 114.60),     # on her own card first (the chime is at 113.95): only then does the bubble begin to think
    answer=114.85,
    tray=(116.08, 117.20),      # the tray comes down with it to where a hand is (and the camera with both: her card keeps its place in the picture)
    card=118.0,                 # a hand on the card: answered
    lift=(118.35, 119.7),       # and up again, to the line
    fill=(120.85, 123.60, 127.65),
    send=125.55,                # one button: the quote goes out
    stamp=(122.45, 125.95, 129.45),   # Booked, Accepted, Paid online
    review=131.6,
    stars=(132.60, 132.98, 133.36, 133.74, 134.12),
    thanks=134.6,
    year=(135.0, 139.6),        # the tree's: flowers, green, gold, bare, flowers (tree.py)
    remind=139.85,
    booked=141.05,
    late=152.90,                # six o'clock, everyone has gone, and an enquiry comes in: a pulse in the bubble's rim and in the thread
    evening=153.20,             # and it is answered, by itself (all there at 154.6)
)


# --------------------------------------------------------------------------
# the path
# --------------------------------------------------------------------------
def _bend():
    """
    A half turn drawn like a good road: the curve comes on and goes off
    gradually, so nothing on it is ever jerked round. (Close to a half circle
    of radius 2.6 m; it is the same width across.)
    """
    u = np.linspace(0, 1, 4001)
    f = 0.34
    k = L.smoothstep(u, 0, f) * (1 - L.smoothstep(u, 1 - f, 1))
    th = np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2)])
    th *= math.pi / th[-1]
    du = u[1]
    mid = lambda v: np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2) * du])
    x, y = mid(np.cos(th)), mid(np.sin(th))
    A = WIDE / y[-1]
    return A, u * A, x * A, y * A, th


ARC, _bs, _bx, _by, _bt = _bend()
RUN = X1 - X0
LOOP = 2 * RUN + 2 * ARC
COUNT = 100
PITCH = LOOP / COUNT                 # 1.67 m from tile to tile


def ribbon(s):
    """
    A point on the loop, s metres along it from x = -46 on the front run (it
    wraps): the middle of a tile there (n,3) and which way the line runs
    (radians from +X, turning left).
    """
    s = np.mod(np.asarray(s, float), LOOP)
    b1 = np.clip(s - RUN, 0, ARC)
    b2 = np.clip(s - 2 * RUN - ARC, 0, ARC)
    x = X0 + np.clip(s, 0, RUN) + np.interp(b1, _bs, _bx) - np.clip(s - RUN - ARC, 0, RUN) - np.interp(b2, _bs, _bx)
    y = LINE_Y + np.interp(b1, _bs, _by) - np.interp(b2, _bs, _by)
    h = np.interp(b1, _bs, _bt) + np.interp(b2, _bs, _bt)
    return np.stack([x, y, np.full_like(x, RIDE)], -1), h


def s_at(x):
    """How far along the front run a place x is."""
    return x - X0


# The line's speed, metres a second. It is one band, so everything on it keeps
# pace with Sam: brisk; all but standing while either bubble speaks to him, so that its
# tail points at him and at nobody else; brisk through the night, unhurried past the sheets.
_V = [(95.4, 0.0), (98.3, 1.28), (106.0, 1.28), (107.3, 2.063), (107.8, 2.063), (110.0, 0.11), (113.8, 0.11), (115.0, 1.85), (131.0, 1.85), (132.6, 0.055), (141.7, 0.045), (143.4, 1.10),
      (151.9, 1.10), (153.0, 0.05), (155.6, 0.05), (157.0, 1.10), (400.0, 1.10)]      # (at six it all but stands: Nina's tile is under the bubble's point)
# Through the night he keeps his place, behind Aroha. As the hand lies on her card the whole line is above the picture
# (from 117.0 to 119.0), and there he goes four places on, so that he is at the first sheet in time and the line need not
# race for it. Someone else has the place he left. (At 114.75, as it was, he stood at the picture's left edge.)
SKIP, AHEAD = 117.9, 4
# Aroha has the place before his. The one kept for her when a person has answered is four behind it.
HOME = -4
PAST = (117.0, 132.6)                # between these the sheets set the pace (below)
_tg = np.arange(90.0, 200.0, 0.005)


def _speed(t):
    v = np.zeros_like(t)
    for (a, va), (b, vb) in zip(_V, _V[1:]):
        m = (t >= a) & (t <= b)
        v[m] = va + (vb - va) * L.smoothstep(t[m], a, b)
    return v


def _gentlest(t0, v0, t1, v1, places, lam=12.0, h=0.04):
    """
    The speed from t0 to t1 that is in the right `places` [(t, metres since
    t0)] on time and, of all that are, changes least and most gradually. It
    comes on from v0 and goes off into v1 without a kink. Returns (t, speed).
    """
    n = int(round((t1 - t0) / h)) + 1
    I = np.eye(n)
    D1 = (I[1:] - I[:-1]) / h
    D2 = (I[2:] - 2 * I[1:-1] + I[:-2]) / h ** 2
    C, d = [I[0], I[-1], I[1] - I[0], I[-1] - I[-2]], [v0, v1, 0.0, 0.0]
    for t, x in places:
        u = (t - t0) / h
        k = min(int(u + 1e-9), n - 1)
        r = np.zeros(n)
        r[:k + 1] = h
        r[0] = r[k] = h / 2
        q = u - k
        if q > 1e-6:
            r[k] += h * q * (1 - q / 2)
            r[k + 1] += h * q * q / 2
        C.append(r)
        d.append(x)
    C = np.array(C)
    m = len(C)
    K = np.block([[2 * (D2.T @ D2 + lam * D1.T @ D1), C.T], [C, np.zeros((m, m))]])
    return t0 + np.arange(n) * h, np.linalg.solve(K, np.concatenate([np.zeros(n), d]))[:n]


SAM0 = s_at(-27.13)                  # where Sam's tile is at t = 98
_vg = _speed(_tg)
_run = lambda v: (lambda f: f - np.interp(98.0, _tg, f))(np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2) * 0.005]))
# Past the sheets: Sam's tile comes under each as its line of light starts down,
# and is still there when it is stamped. (The last time it is on its way out of the
# picture, and the camera goes after it.) Before and after, the line is where `_V` has it.
_x = lambda t: X0 + SAM0 + float(np.interp(t, _tg, _run(_vg)))
_a, _b, _q = _x(PAST[0]) + AHEAD * PITCH, SAY2_X - 1.40, SHEET_X      # (and it all but stands while the second bubble is speaking to it: under the tail)
_t, _v = _gentlest(PAST[0], float(np.interp(PAST[0], _tg, _vg)), PAST[1], float(np.interp(PAST[1], _tg, _vg)),
                   [(B["fill"][0], _q[0] - 1.20 - _a), (B["stamp"][0], _q[0] + 0.85 - _a), (125.2, _q[1] - 0.10 - _a), (B["stamp"][2], _q[2] + 0.90 - _a), (PAST[1], _b - _a)])
_vg = np.where((_tg >= PAST[0]) & (_tg <= PAST[1]), np.interp(_tg, _t, _v), _vg)
_fg = _run(_vg)


def flow(t):
    """Metres the line has run since t = 98."""
    t = np.asarray(t, float)
    return np.interp(t, _tg, _fg) + np.maximum(t - _tg[-1], 0) * 1.10


def speed(t):
    return np.interp(np.asarray(t, float), _tg, _vg)


def _down(x):
    """When the last tile of the floor is down at a place x of the line."""
    return ST.front(np.hypot(np.asarray(x, float) - ST.CX, LINE_Y - ST.CY)) + 0.47


def _late(a, b, k):
    """The later of the two, without a corner where they change over (or the band, rising, would be bent there)."""
    return 0.5 * (a + b + np.sqrt((a - b) ** 2 + k * k))


def opens(x):
    """When the floor opens for the line at a place x: as soon as the last tile there is down."""
    return _late(_down(x), 92.42, 0.4)


def base_s(t):
    """Where the line's own first place is, metres along the loop (the others are a PITCH apart, up to COUNT)."""
    return SAM0 + flow(t)


def sam_s(t):
    """Where Sam's tile is, metres along the loop."""
    return base_s(t) + np.where(np.asarray(t, float) >= SKIP, AHEAD, 0) * PITCH


def sam_at(t):
    """Sam's tile at t: its middle (x, y, z) and its heading."""
    p, h = ribbon(sam_s(t))
    return p, h


def night_at(t):
    """0..1: how far it is 3:12am (the hall's light goes down with this)."""
    a, b = B["night"]
    return L.smoothstep(t, a, a + 0.75) * (1 - L.smoothstep(t, b - 0.05, b + 0.85))


def _s5(t, a, b):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * u * (u * (6 * u - 15) + 10)


DOWN = RIDE - (GAP - 0.001) + TL.H / 2 - HAND      # how far the tray comes down


def tray(t):
    """How far the glass tray stands under its place at the line, metres (and it gives a little under the finger, as the lamp does)."""
    return DOWN * _s5(t, *B["tray"]) * (1 - _s5(t, *B["lift"])) + 0.004 * math.exp(-(((t - B["card"]) / 0.10) ** 2))


STOP = 0.90                          # Aroha's card runs out over so many metres, from the line on to the tray


def _hers():
    """When Aroha's card leaves the line, how long it takes; and the same for when it goes back to its place."""
    t = np.linspace(113.0, 117.0, 8001)
    off = float(np.interp(s_at(SHELF_X - STOP), base_s(t) + PITCH, t))
    back = B["lift"][1] - 0.06
    D = np.linspace(0.6, 2.4, 3601)
    gap = SHELF_X + speed(back + D) * D / 2 - (X0 + base_s(back + D) + HOME * PITCH)
    return off, 2 * STOP / float(speed(off)), back, float(np.interp(0, gap[::-1], D[::-1]) if gap[0] > gap[-1] else np.interp(0, gap, D))


OFF, OFF_D, BACK, BACK_D = _hers()


def her_at(t):
    """Aroha's card while it is not on the line: its middle, or None."""
    if OFF < t <= BACK:
        w = min(1.0, (t - OFF) / OFF_D)
        x = SHELF_X - STOP + 2 * STOP * (w - w * w / 2)
        e = w * w * w * (w * (6 * w - 15) + 10)
        sit = float(L.smoothstep(t, OFF + OFF_D * 0.90, OFF + OFF_D + 0.10))
        return np.array([x, LINE_Y + (SHELF_Y - LINE_Y) * e, RIDE - (GAP - 0.001) * sit - tray(t)])
    if BACK < t < BACK + BACK_D:
        w = (t - BACK) / BACK_D
        e = w * w * w * (w * (6 * w - 15) + 10)
        up = float(L.smoothstep(w, 0.0, 0.22))
        return np.array([SHELF_X + float(speed(BACK + BACK_D)) * BACK_D / 2 * w * w, SHELF_Y + (LINE_Y - SHELF_Y) * e, RIDE - (GAP - 0.001) * (1 - up) - tray(t)])
    return None


def _button():
    """
    The button that sends the quote, exactly: a cushion in a cup that lies almost
    level, at a slight tilt towards the person (and a hair to their side), so the
    finger comes down on its near half and the rest of it is still seen. Returns
    its own axes (right, up, out), its middle, and the line its stalk follows up
    from the floor.
    """
    yaw, tilt, bend = math.radians(-10), math.radians(20), 0.22
    d = np.array([math.sin(yaw), -math.cos(yaw), 0.0])
    z = np.array([0.0, 0.0, 1.0])
    out = d * math.sin(tilt) + z * math.cos(tilt)
    up = -d * math.cos(tilt) + z * math.sin(tilt)
    right = np.array([math.cos(yaw), math.sin(yaw), 0.0])
    lx, ly = 0.012, -0.040                                     # where on it the finger lands
    c = np.array(SEND) - right * lx - up * ly - out * CUSHION(math.hypot(lx, ly))
    neck = c - out * 0.054
    a = np.linspace(0, tilt, 15)
    base = neck - d * bend * (1 - math.cos(tilt)) - z * bend * math.sin(tilt)
    arc = base + d * (bend * (1 - np.cos(a)))[:, None] + z * (bend * np.sin(a))[:, None]
    lo = np.concatenate([np.linspace(0.0, 0.10, 9), np.linspace(0.10, base[2] - FLOOR, 16)[1:]])[:-1]
    path = np.concatenate([np.stack([np.full(len(lo), base[0]), np.full(len(lo), base[1]), FLOOR + lo], 1), arc])
    return dict(right=right, up=up, out=out, c=c, path=path, x=float(base[0]), y=float(base[1]), top=float(neck[2]))


CUSHION = lambda r: 0.015 * (1 - (r / 0.1060) ** 2) ** 0.8     # how high its glass stands, r from the middle
BTN = _button()


# --------------------------------------------------------------------------
# shapes
# --------------------------------------------------------------------------
def _fix(me, N):
    """Give a mesh exact normals, one for each corner point."""
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    me.normals_split_custom_set_from_vertices(N.tolist())
    me.update()
    return me


def _raw(name, V, F, mats=(), mi=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in np.asarray(V, float).tolist()], [], F)
    for m in mats:
        me.materials.append(m)
    if mi is not None:
        me.polygons.foreach_set("material_index", np.asarray(mi, dtype=np.int32))
    return me


def _area(p):
    x, z = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(z, -1) - np.roll(x, -1) * z))


def corner(P, A, C, r, seg=20, k=1.42):
    """A corner whose curve comes on gradually (as on a good phone), about radius r."""
    a, c = A - P, C - P
    la, lc = np.linalg.norm(a), np.linalg.norm(c)
    a, c = a / la, c / lc
    half = math.acos(np.clip(np.dot(a, c), -1, 1)) / 2
    t = r / math.tan(half)
    q = min(t * k, la * 0.499, lc * 0.499)
    p0, p5 = P + a * q, P + c * q
    m = 0.46
    p1, p2 = P + a * q * (1 - m), P + a * q * (1 - m * 1.86)
    p4, p3 = P + c * q * (1 - m), P + c * q * (1 - m * 1.86)
    u = np.linspace(0, 1, seg + 1)[:, None]
    v = 1 - u
    return v ** 5 * p0 + 5 * v ** 4 * u * p1 + 10 * v ** 3 * u ** 2 * p2 + 10 * v ** 2 * u ** 3 * p3 + 5 * v * u ** 4 * p4 + u ** 5 * p5


def outline(pts, radii, seg=20):
    """A polygon with each corner softened by its own radius, anticlockwise."""
    P = np.asarray(pts, float)
    n = len(P)
    if _area(P) < 0:
        P = P[::-1]
        radii = list(radii)[::-1]
    out = [corner(P[i], P[i - 1], P[(i + 1) % n], radii[i], seg) for i in range(n)]
    out = np.concatenate(out)
    d = np.linalg.norm(out - np.roll(out, 1, 0), axis=1)
    return out[d > 1e-5]


def rrect(w, h, r, cx=0.0, cz=0.0, seg=20):
    a, b = w / 2, h / 2
    return outline([(cx - a, cz - b), (cx + a, cz - b), (cx + a, cz + b), (cx - a, cz + b)], [r] * 4, seg)


def _normals(p):
    """Outward normals of an anticlockwise loop (into the hole, for a clockwise one)."""
    a = p - np.roll(p, 1, 0)
    b = np.roll(p, -1, 0) - p
    a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-12
    b /= np.linalg.norm(b, axis=1, keepdims=True) + 1e-12
    t = a + b
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    return np.stack([t[:, 1], -t[:, 0]], 1)


def refine(p, step=0.10):
    """More points along the long straights, so an edge can change smoothly there."""
    out = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out.append(a + (b - a) * (np.arange(k) / k)[:, None])
    return np.concatenate(out)


def room(p, cap, soft=0.05):
    """How far in from each point of a loop there is still room (the largest ball that sits against the edge there), up to `cap`."""
    q = _normals(p)
    d = p[None] - p[:, None]
    k = np.einsum("ijk,ik->ij", d, -q)
    r = np.where(k > 1e-6, np.sum(d * d, -1) / np.maximum(2 * k, 1e-9), cap)
    r = np.minimum(r.min(1), cap)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(p, -1, 0) - p, axis=1))])
    g = np.abs(s[:-1, None] - s[None, :-1])
    g = np.minimum(g, s[-1] - g)
    r = (r[None] + 0.62 * g).min(1)                 # nothing changes suddenly along the edge
    w = np.exp(-((g / soft) ** 2))
    return np.minimum(r, (w * r[None]).sum(1) / w.sum(1))


def taper(p, cap, k=0.42, soft=0.075):
    """The same as room, for an edge that is looked at closely: it narrows towards a tip in one long bend, and leaves the full width without a corner."""
    q = _normals(p)
    d = p[None] - p[:, None]
    b = np.einsum("ijk,ik->ij", d, -q)
    r = np.minimum(np.where(b > 1e-6, np.sum(d * d, -1) / np.maximum(2 * b, 1e-9), 9.0).min(1), 1.7 * cap)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(p, -1, 0) - p, axis=1))])
    g = np.abs(s[:-1, None] - s[None, :-1])
    g = np.minimum(g, s[-1] - g)
    r = (r[None] + k * (np.sqrt(g * g + soft * soft) - soft)).min(1)
    w = 0.6 * cap
    e = np.clip(0.5 + 0.5 * (cap - r) / w, 0, 1)
    return cap * (1 - e) + r * e - w * e * (1 - e)


def plate(name, loops, depth, bevel=0.02, bseg=5, mats=(), y=0.0, back=None, full=2.0):
    """
    A flat thing with thickness: loops[0] is its outline (x, z), the rest are
    holes. It faces -Y, its middle at y, and every edge is rolled over with
    exact normals, so the flats stay flat in a reflection. A bevel may be a
    number, or (how far in, how deep), and how far in may be one number a
    point; `full` above 2 fills the curve out, so it leaves the flat without
    a line. Materials: face, side, back (the last given serves for the rest).
    A list of bevels gives each loop its own.
    """
    loops = [np.asarray(l, float) for l in loops]
    loops = [l if (_area(l) > 0) == (i == 0) else l[::-1] for i, l in enumerate(loops)]
    V, N, F, MI = [], [], [], []
    caps = ([], [])
    base = 0
    n_m = max(len(mats), 1)
    im = lambda i: min(i, n_m - 1)

    def rolled(bev):
        bi, bd = bev if isinstance(bev, tuple) else (bev, bev)
        out = []
        for i in range(bseg + 1):
            a = math.pi / 2 * i / bseg
            sn, cs = max(math.sin(a), 0.0) ** (2 / full), max(math.cos(a), 0.0) ** (2 / full)
            gi = float(np.median(bi))
            ns, ny = sn ** (full - 1) / gi, cs ** (full - 1) / bd
            m = math.hypot(ns, ny)
            out.append((np.asarray(bi) * (1 - sn), bd * (1 - cs), ns / m, ny / m))
        return out

    each = lambda b: b if isinstance(b, list) else [b] * len(loops)
    for p, f0, b0 in zip(loops, each(bevel), each(bevel if back is None else back)):
        fr, bk = rolled(f0), rolled(b0)
        n = len(p)
        q = _normals(p)
        rings = [(i, y - depth / 2 + d, ns, -ny) for i, d, ns, ny in fr] + [(i, y + depth / 2 - d, ns, ny) for i, d, ns, ny in reversed(bk)]
        for ins, yy, ns, ny in rings:
            o = p - q * (ins[:, None] if np.ndim(ins) else ins)
            V.append(np.stack([o[:, 0], np.full(n, yy), o[:, 1]], 1))
            N.append(np.stack([q[:, 0] * ns, np.full(n, ny), q[:, 1] * ns], 1))
        R = len(rings)
        j = np.arange(n)
        j1 = (j + 1) % n
        for i in range(R - 1):
            f = np.stack([base + i * n + j, base + (i + 1) * n + j, base + (i + 1) * n + j1, base + i * n + j1], 1)
            F += f.tolist()
            MI += [im(1)] * n
        ii, ib = rings[0][0], rings[-1][0]
        caps[0].append((base, p - q * (ii[:, None] if np.ndim(ii) else ii)))
        caps[1].append((base + (R - 1) * n, p - q * (ib[:, None] if np.ndim(ib) else ib)))
        base += R * n
    from mathutils.geometry import tessellate_polygon

    for side, cap in enumerate(caps):
        idx = np.concatenate([b + np.arange(len(p)) for b, p in cap])
        pts = np.concatenate([p for _, p in cap])
        tri = tessellate_polygon([[Vector((a, b, 0)) for a, b in p] for _, p in cap])
        for a, b, c in tri:
            pa, pb, pc = pts[a], pts[b], pts[c]
            ar = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])
            if abs(ar) < 1e-12:
                continue
            # Seen from -Y, x runs right and z up: an anticlockwise face looks at us.
            f = [int(idx[a]), int(idx[b]), int(idx[c])]
            if (ar > 0) == (side == 1):
                f = f[::-1]
            F.append(f)
            MI.append(im(0) if side == 0 else im(2))
    return _fix(_raw(name, np.concatenate(V), F, mats, MI), np.concatenate(N))


def folded(name, w, run, drop, t, bend=0.05, r=0.05, mats=()):
    """
    One pane of glass, w wide, that comes forward `run` and folds down `drop`:
    a shelf and its lip in a single piece. Its top is at z = 0, the fold's
    outside at y = 0, the back edge at y = +run. Corners rounded, edges polished.
    """
    R = bend + t / 2
    L1, La, L2 = run - bend - t, R * math.pi / 2, drop - bend - t
    tot = L1 + La + L2
    e = t * 0.46
    ends = np.concatenate([e * (1 - np.cos(np.linspace(0, math.pi / 2, 5))), np.linspace(e, r, 9)[1:]])
    s = np.unique(np.round(np.concatenate([ends, [L1 / 2, L1], L1 + np.linspace(0, La, 13), [L1 + La + L2 * 0.5], tot - ends]), 6))
    V, N = [], []
    a8 = np.linspace(-math.pi / 2, math.pi / 2, 9)
    for q in s:
        if q <= L1:
            c, n, tg = np.array([run - q, -t / 2]), np.array([0.0, 1.0]), np.array([-1.0, 0.0])
        elif q <= L1 + La:
            a = (q - L1) / R
            c = np.array([bend + t - R * math.sin(a), -bend - t + R * math.cos(a)])
            n, tg = np.array([-math.sin(a), math.cos(a)]), np.array([-math.cos(a), -math.sin(a)])
        else:
            c, n, tg = np.array([t / 2, -bend - t - (q - L1 - La)]), np.array([-1.0, 0.0]), np.array([0.0, -1.0])
        d = min(q, tot - q)
        hw = w / 2 - (r - math.sqrt(max(r * r - (r - min(d, r)) ** 2, 0)))
        k = math.sqrt(max(1 - (1 - min(d / e, 1)) ** 2, 0.0004))
        h = t / 2 * (1 - (e / (t / 2)) * (1 - k))
        tip = (1 - min(d / e, 1)) * (-1 if q < tot / 2 else 1)
        ee = min(e, h)
        pts = [(hw - ee + ee * math.cos(a), math.copysign(h - ee, a) + ee * math.sin(a), math.cos(a), math.sin(a)) for a in a8]
        pts += [(-x, u, -nx, nu) for x, u, nx, nu in reversed(pts)]
        for x, u, nx, nu in pts:
            V.append((x, c[0] + n[0] * u, c[1] + n[1] * u))
            f = math.sqrt(max(1 - tip * tip, 0.0))
            N.append((nx * f, (n[0] * nu) * f + tg[0] * tip, (n[1] * nu) * f + tg[1] * tip))
    k = len(a8) * 2
    m = len(s)
    j = np.arange(k)
    F = []
    for i in range(m - 1):
        F += np.stack([i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j], 1).tolist()
    F.append(list(range(k))[::-1])
    F.append([(m - 1) * k + v for v in range(k)])
    V, N = np.array(V), np.array(N)
    a, b, c = V[F[k * 6][0]], V[F[k * 6][1]], V[F[k * 6][2]]
    if np.dot(np.cross(b - a, c - a), N[F[k * 6][0]]) < 0:
        F = [f[::-1] for f in F]
    return _fix(_raw(name, V, F, mats), N)


def loft(name, P, H, sec, secn, mats=(), closed=True):
    """A section (left, up) with its normals, carried along places P with headings H."""
    P, H, sec, secn = (np.asarray(v, float) for v in (P, H, sec, secn))
    n, k = len(P), len(sec)
    left = np.stack([-np.sin(H), np.cos(H), np.zeros(n)], 1)
    V = P[:, None, :] + left[:, None, :] * sec[None, :, 0, None]
    V[:, :, 2] += sec[None, :, 1]
    N = left[:, None, :] * secn[None, :, 0, None]
    N[:, :, 2] += secn[None, :, 1]
    N = np.broadcast_to(N, V.shape).reshape(-1, 3).copy()
    F = []
    m = n if closed else n - 1
    for j in range(k):
        j1 = (j + 1) % k
        if np.linalg.norm(sec[j] - sec[j1]) < 1e-6:
            continue
        i = np.arange(m)
        i1 = (i + 1) % n
        F.append(np.stack([i * k + j, i1 * k + j, i1 * k + j1, i * k + j1], 1))
    F = np.concatenate(F)
    V = V.reshape(-1, 3)
    a, b, c = V[F[0, 0]], V[F[0, 1]], V[F[0, 2]]
    if np.dot(np.cross(b - a, c - a), N[F[0, 0]]) < 0:
        F = F[:, ::-1]
    return _fix(_raw(name, V, F.tolist(), mats), N)


def round_section(w, h, r, seg=6, groove=None):
    """
    A flat bar's section, top at 0, with a groove (width, depth) in its top. Its
    underside is one plain face with soft edges: we walk out under it at six
    o'clock, and anything cut into it is finer than a pixel from there.
    """
    p, n = [], []

    def arc(cx, cz, a0):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            p.append((cx + r * math.cos(a), cz + r * math.sin(a)))
            n.append((math.cos(a), math.sin(a)))

    arc(w / 2 - r, -r, 0)  # top left... going anticlockwise seen from ahead
    if groove:
        g, d = groove
        for a, b, na, nb in ((g / 2, 0, 0, 1), (g / 2, 0, -1, 0), (g / 2, -d, -1, 0), (g / 2, -d, 0, 1), (-g / 2, -d, 0, 1), (-g / 2, -d, 1, 0), (-g / 2, 0, 1, 0), (-g / 2, 0, 0, 1)):
            p.append((a, b))
            n.append((na, nb))
    arc(-w / 2 + r, -r, 90)
    arc(-w / 2 + r, -h + r, 180)
    arc(w / 2 - r, -h + r, 270)
    return np.array(p), np.array(n)


def blade(name, h, mats=(), foot=1.0):
    """
    What holds the band up: a fin, thin as a hand from the front, waisted, its
    head opening out to meet the band. Its foot is at z = 0. (`foot` 0: it is as
    slim there as at its waist, so it can slide through the floor.)
    """
    z = np.concatenate([np.linspace(0, h - 0.5, 14, endpoint=False), np.linspace(h - 0.5, h, 14)])
    u = z / h
    wy = 0.118 + 0.050 * foot * (1 - u) ** 2.2 + 0.072 * np.clip((u - 0.78) / 0.22, 0, 1) ** 2.2   # across the line
    wx = 0.030 + 0.006 * foot * (1 - u) ** 2 + 0.018 * np.clip((u - 0.86) / 0.14, 0, 1) ** 2.4        # along it
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    e = 2 / 3.2
    qx, qy = np.sign(c) * np.abs(c) ** e, np.sign(s) * np.abs(s) ** e
    V = np.stack([wx[:, None] * qx[None] * 0.75, wy[:, None] * qy[None], np.broadcast_to(z[:, None], (len(z), len(a)))], -1)
    n, k = V.shape[:2]
    F = []
    j = np.arange(k)
    for i in range(n - 1):
        F += np.stack([i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j], 1).tolist()
    F.append((np.arange(k) + (n - 1) * k).tolist())
    me = _raw(name, V.reshape(-1, 3), F, mats)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    me.set_sharp_from_angle(angle=math.radians(50))
    return me


def star_loop(across, more=0.0, tip=0.030, inner=0.054):
    """A star's outline, soft at its points and in its corners; `more` = grown by so much all round."""
    R = across / (2 * math.sin(math.radians(72)))
    v = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        r = R * 1.05 if i % 2 == 0 else R * 0.515
        v.append((r * math.cos(a), r * math.sin(a)))
    P = refine(outline(v, [tip, inner] * 5, 12), 0.03)
    return P + _normals(P) * more


def star_mesh(name="star", across=0.62, thick=0.105, crown=0.026, mats=()):
    """
    A solid star: a soft, polished shoulder all round, a flat back, and a face
    that swells a little towards the middle, so a faint ridge runs out to every point.
    Materials: face, side, back.
    """
    P = star_loop(across)
    n = len(P)
    q = _normals(P)
    bi, bd, bs, full = np.minimum(0.024, room(P, 0.06) * 0.9), 0.020, 9, 2.15
    V, N, F, MI = [], [], [], []
    ring = lambda o, y, nn: (V.append(np.stack([o[:, 0], np.full(n, y), o[:, 1]], 1)), N.append(nn))
    prof = []
    for i in range(bs + 1):
        a = math.pi / 2 * i / bs
        sn, cs = max(math.sin(a), 0) ** (2 / full), max(math.cos(a), 0) ** (2 / full)
        ns, ny = sn ** (full - 1) / 0.032, cs ** (full - 1) / bd
        m = math.hypot(ns, ny)
        prof.append((1 - sn, bd * (1 - cs), ns / m, ny / m))
    for f, d, ns, ny in prof:
        ring(P - q * (bi * f)[:, None], -thick / 2 + d, np.stack([q[:, 0] * ns, np.full(n, -ny), q[:, 1] * ns], 1))
    for f, d, ns, ny in reversed(prof):
        ring(P - q * (bi * f)[:, None], thick / 2 - d, np.stack([q[:, 0] * ns, np.full(n, ny), q[:, 1] * ns], 1))
    R2 = len(V)
    j = np.arange(n)
    j1 = (j + 1) % n
    for i in range(R2 - 1):
        F += np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + j1, i * n + j1], 1).tolist()
        MI += [1] * n
    E = P - q * bi[:, None]
    dE = np.roll(E, -1, 0) - np.roll(E, 1, 0)
    ks = np.linspace(1, 0, 13)[:-1]
    for sg, crown in ((-1, crown), (1, 0.0)):
        first = len(V)
        for k in ks:
            o = E * k
            # The way up the swell, and along it: their cross is the face's own normal.
            up = np.stack([E[:, 0], np.full(n, sg * -2 * crown * k), E[:, 1]], 1)
            al = np.stack([dE[:, 0], np.zeros(n), dE[:, 1]], 1)
            nn = np.cross(up, al)
            nn *= np.sign(nn[:, 1:2]) * sg
            ring(o, sg * (thick / 2 + crown * (1 - k * k)), nn)
        for i in range(first, len(V) - 1):
            f = np.stack([i * n + j, i * n + j1, (i + 1) * n + j1, (i + 1) * n + j], 1)
            F += (f if sg < 0 else f[:, ::-1]).tolist()
            MI += [0 if sg < 0 else len(mats) - 1] * n
        i = len(V) - 1
        V.append(np.array([[0, sg * (thick / 2 + crown), 0]] * n))
        N.append(np.array([[0.0, sg, 0]] * n))
        f = np.stack([i * n + j, i * n + j1, np.full(n, (i + 1) * n)], 1)
        F += (f if sg < 0 else f[:, ::-1]).tolist()
        MI += [0 if sg < 0 else len(mats) - 1] * n
    me = _raw(name, np.concatenate(V), F, mats, MI)
    return _fix(me, np.concatenate(N))


MARK = (
    "M1024.1 223.099C1072.41 249.214 1124.15 274.149 1173.05 299.761C1308.95 370.927 1447.09 439.725 1582.27 512.166C1567.47 521.965 1538.01 537.433 1521.83 546.624L1398.95 616.541L1024.55 830.086C1016.42 828.418 909.427 765.123 891.335 754.789L465.643 512.402C522.324 481.003 585.352 449.565 643.049 419.672L1024.1 223.099Z",
    "M453.078 529.795C463.966 534.464 495.273 553.41 507.546 560.424L620.202 624.726L1013.4 848.933L1013.37 1505.9L1013.39 1702.25C1013.39 1738.89 1013.9 1776.85 1013.15 1813.41C1008.48 1805.57 998.714 1781.58 994.795 1772.55L958.748 1689.47L836.979 1408.55L453.078 529.795Z",
    "M1593.57 530.024L1594.27 530.56C1593.53 536.483 1566.1 595.725 1561.63 605.867L1465.4 825.407L1035.78 1812.2L1034.6 1811.5L1034.66 848.827L1593.57 530.024Z",
)


def mark_loops(h):
    """The maker's mark, h metres tall, about its own middle."""
    import re

    out = []
    for d in MARK:
        pts, cur = [], None
        for c, a in re.findall(r"([MCLZ])([^MCLZ]*)", d):
            v = [float(x) for x in a.split()]
            if c == "M" or c == "L":
                cur = np.array(v)
                pts.append(cur)
            elif c == "C":
                for k in range(0, len(v), 6):
                    p1, p2, p3 = (np.array(v[k + i:k + i + 2]) for i in (0, 2, 4))
                    for t in np.linspace(0, 1, 7)[1:]:
                        pts.append((1 - t) ** 3 * cur + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3)
                    cur = p3
        p = np.array(pts)
        p = p[np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > 4]
        out.append(np.stack([(p[:, 0] - 1023.5), 1018 - p[:, 1]], 1) * (h / 1590.0))
    return out


# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------
# Indigo as the day's own curve shows it: this much light reads as #5B3DF0, and a
# third more as #6B4BFF, the palest it may be.
INDIGO = (0.2727, 0.1386, 1.6199)
DEEP = (0.012, 0.003, 0.17)          # the same glass, unlit
INK = (0.0014, 0.0014, 0.0020)
WHITE = (0.875, 0.868, 0.852)        # one white: paper, glass, enamel, porcelain
PALE = (0.26, 0.26, 0.27)            # a form not yet filled in
PAGE = (0.93, 0.925, 0.905)          # a web page's white
LOW_SUN = (0.0399, 0.9946, 0.0958)   # towards the evening sun, through the door (evening.SUN)
CLAY = (0.45, 0.395, 0.335)            # the bare body of a tile, where its glaze stops
OWN = L.K("own", 0.24)                # white glass is never quite unlit: this much light of its own
ASKED = 0.62                         # how bright Aroha's question is, in the night


class Lit(L.Mat):
    """A material with numbers in it that Python turns, and a few flat shapes worked out exactly."""

    def __init__(self, name):
        super().__init__(name)
        self.v = {}

    def value(self, name, v=0.0):
        """A number of that name. (Asked for again, it is the same one: two of a name would leave the first where it began.)"""
        if name in self.v:
            return self.v[name]
        n = self.node("ShaderNodeValue")
        n.outputs[0].default_value = v
        self.v[name] = n.outputs[0]
        return n.outputs[0]

    def set(self, **kw):
        for k, v in kw.items():
            o = self.v[k]
            v = float(v)
            if o.default_value != v:
                o.default_value = v

    def big(self, a, b):
        return self.math("MAXIMUM", a, b)

    def small(self, a, b):
        return self.math("MINIMUM", a, b)

    def abs(self, a):
        return self.math("ABSOLUTE", a)

    def exp(self, a):
        return self.math("EXPONENT", a)

    def hyp(self, a, b):
        return self.math("SQRT", self.add(self.mul(a, a), self.mul(b, b)))

    def step(self, a, edge, w=0.002):
        """0 below the edge, 1 above it, over a width too small to see."""
        return self.math("MULTIPLY_ADD", self.sub(a, edge), 0.5 / w, 0.5, clamp=True)

    def capsule(self, x, z, half, r):
        """Distance to a pill lying along x (negative inside)."""
        return self.sub(self.hyp(self.big(self.sub(self.abs(x), half), 0.0), z), r)

    def rbox(self, x, z, hw, hh, r):
        qx, qz = self.sub(self.abs(x), hw - r), self.sub(self.abs(z), hh - r)
        return self.sub(self.add(self.hyp(self.big(qx, 0.0), self.big(qz, 0.0)), self.small(self.big(qx, qz), 0.0)), r)

    def crisp(self, v, lo=0.36, hi=0.64):
        """A mask's soft edge drawn tight again: type stays sharp however close the lens is."""
        return self.ramp(v, 0, 1, lo, hi, smooth=True)

    def tone(self, k, color):
        n = self.node("ShaderNodeVectorMath", operation="SCALE")
        n.inputs[0].default_value = color
        self.put(n.inputs["Scale"], k)
        return n.outputs[0]

    def sum(self, a, b):
        n = self.node("ShaderNodeVectorMath", operation="ADD")
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs[0]


def dark(mat, how="NONE"):
    """Its glow is too small to be worth aiming rays at."""
    mat.cycles.emission_sampling = how
    return mat


def porcelain(name="nl.porcelain", color=WHITE, rough=0.40):
    """Unglazed porcelain, ground smooth: a dry white that rolls light softly round an edge."""
    m = L.Mat(name)
    P = m.coord("Position")
    n = m.noise(1.7, 5, 0.6, vec=P)
    g = m.noise(210, 2, 0.6, vec=P)
    c = m.mix(m.ramp(n, 0, 1, 0.3, 0.75), tuple(v * 0.965 for v in color), color)
    m.bsdf(c, m.ramp(n, rough - 0.05, rough + 0.06, 0.3, 0.7), spec=0.5, normal=m.bump(g, 0.05, 0.0012), sheen=0.0)
    return m.done()


EDGE = (0.80, 0.87, 0.85)


def half(m, keep, of=None):
    """
    What `m` (a Lit) is, only on one side of an upright line: to the right of it (keep 1) or to the left (-1); on the
    other side there is clear air. The line's place is its number "line", metres along x, as the thing itself has it or `of`.
    """
    was = m.out.inputs["Surface"].links[0].from_socket
    x = m.xyz(m.coord() if of is None else m.node("ShaderNodeTexCoord", object=of).outputs["Object"])[0]
    q = m.node("ShaderNodeMixShader")
    m.put(q.inputs[0], m.step(m.mul(m.sub(x, m.value("line", 0.0)), float(keep)), 0.0, 0.0015))
    m.nt.links.new(m.node("ShaderNodeBsdfTransparent").outputs[0], q.inputs[1])
    m.nt.links.new(was, q.inputs[2])
    m.surface(q.outputs[0])
    return m.done()


def clear(name="nl.clear", rough=0.0, tint=(0.962, 0.985, 0.978), m=None):
    """
    Polished clear glass. Light passes straight through it to what is inside
    (no caustics to wait for); the eye sees it bend and shine.
    """
    m = m or L.Mat(name)
    g = m.bsdf(tint, rough, trans=1.0, ior=1.47)
    lp = m.node("ShaderNodeLightPath")
    t = m.node("ShaderNodeBsdfTransparent")
    m.put(t.inputs[0], (0.985, 0.992, 0.99))
    x = m.node("ShaderNodeMixShader")
    m.put(x.inputs[0], m.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]))
    # What is caught inside, going from wall to wall, would be given up as
    # black in the end: a pane's edge would be a black line. It is what a real
    # edge is, the pale green-grey of all the light in the pane.
    d = m.node("ShaderNodeBsdfDiffuse")
    m.put(d.inputs[0], EDGE)
    q = m.node("ShaderNodeMixShader")
    m.put(q.inputs[0], m.math("GREATER_THAN", lp.outputs["Glossy Depth"], 1.5))
    m.nt.links.new(g.outputs[0], q.inputs[1])
    m.nt.links.new(d.outputs[0], q.inputs[2])
    m.nt.links.new(q.outputs[0], x.inputs[1])
    m.nt.links.new(t.outputs[0], x.inputs[2])
    m.surface(x.outputs[0])
    return m.done()


def metal(name="nl.metal", color=(0.80, 0.775, 0.735), rough=0.24, grain=(1, 1, 60)):
    """Titanium, blasted fine and brushed one way."""
    m = L.Mat(name)
    n = m.noise(3.0, 3, 0.6, vec=m.scaled(m.coord(), grain))
    m.bsdf(color, m.ramp(n, rough - 0.035, rough + 0.05, 0.3, 0.7), 1.0)
    return m.done()


def gold(name="nl.gold", rough=0.30, m=None):
    """Gold: solid and warm; blasted so fine that its face only glows, or polished."""
    m = m or L.Mat(name)
    n = m.noise(3.0, 2, 0.5)
    m.bsdf((1.0, 0.70, 0.275), m.ramp(n, rough * 0.93, rough * 1.07, 0.3, 0.7), 1.0, emit=(1.0, 0.56, 0.13), emit_strength=0.16)
    return m.done()


def rimmed(mat, w=0.012):
    """
    A fine line of bare clay round both faces of a tile, where the glaze stops
    short of the edge, as a potter leaves it. So a white tile in full sun, before
    a white wall in full sun, is still seen to be a tile. At six o'clock, with
    the low sun behind it, that thin edge lets a little of it through ("warm"):
    most for a tile we see right before the sun, none outside the door's beam.
    (Worked into any material that has one principled shader; what it was stays
    as it was.) Returns the material with its numbers.
    """
    m = Lit.__new__(Lit)
    m.m, m.nt, m.v, m._co = mat, mat.node_tree, {}, {}
    if "warm" in m.nt.nodes:
        m.v["warm"] = m.nt.nodes["warm"].outputs[0]
        return m
    b = next(n for n in m.nt.nodes if n.type == "BSDF_PRINCIPLED")
    link = lambda q: q.links[0].from_socket if q.links else (tuple(q.default_value)[:3] if q.type == "RGBA" else q.default_value)
    was, em, col = link(b.inputs["Base Color"]), link(b.inputs["Emission Strength"]), link(b.inputs["Emission Color"])
    u, v, _ = m.xyz(m.coord("UV"))
    d = m.rbox(m.mul(m.sub(u, 0.5), TL.W), m.mul(m.sub(v, 0.5), TL.H), TL.W / 2, TL.H / 2, 0.058)
    g = m.node("ShaderNodeTexCoord")
    face = m.ramp(m.abs(m.xyz(g.outputs["Normal"])[1]), 0, 1, 0.10, 0.30)
    rim = m.mul(m.step(d, -w, 0.0007), face)
    m.put(b.inputs["Base Color"], m.mix(rim, was, CLAY))
    m.value("warm", 0.0)
    m.v["warm"].node.name = "warm"
    geo = m.node("ShaderNodeNewGeometry")
    dot = m.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    m.put(dot.inputs[0], geo.outputs["Incoming"])
    dot.inputs[1].default_value = [-c for c in LOW_SUN]
    x, y, _ = m.xyz(geo.outputs["Position"])
    beam = m.ramp(m.abs(m.add(x, m.mul(m.sub(15.0, y), LOW_SUN[0]))), 1, 0, 3.9, 4.4, smooth=True)
    look = m.pow(m.big(dot.outputs["Value"], 0.0), 24.0)
    k = m.mul(m.mul(m.mul(rim, beam), m.add(0.22, m.mul(look, 1.5))), m.v["warm"])
    lit = m.math("GREATER_THAN", k, 0.0)
    m.put(b.inputs["Emission Color"], m.mix(lit, col, (1.0, 0.46, 0.15)))
    m.put(b.inputs["Emission Strength"], m.add(em, k))
    return m


def nightlit(m):
    """
    At twelve past three the answer's glass is the one lamp left on in the
    hall. It hangs over the line, and some of its light comes back on to the
    faces of the jobs that stand below it: most at their heads, less the
    farther along the line, none on their backs. Without it they were black
    in front of a bright pane, and nobody could read whose they were.
    ("night": how much of it there is. Given back as the clay or the ink gives
    it back, so the print stays print.)
    """
    b = next(n for n in m.nt.nodes if n.type == "BSDF_PRINCIPLED")
    sock = lambda q: q.links[0].from_socket if q.links else (tuple(q.default_value)[:3] if q.type == "RGBA" else q.default_value)
    was, em, col = sock(b.inputs["Base Color"]), sock(b.inputs["Emission Strength"]), sock(b.inputs["Emission Color"])
    geo = m.node("ShaderNodeNewGeometry")
    x, _, z = m.xyz(geo.outputs["Position"])
    front = m.ramp(m.xyz(geo.outputs["Normal"])[1], 1, 0, -0.75, -0.25, smooth=True)
    near = m.ramp(m.abs(m.sub(x, SAY_X)), 1, 0.30, 2.2, 6.4, smooth=True)
    down = m.ramp(z, 0.62, 1.0, RIDE - TL.H / 2, RIDE + TL.H / 2)
    k = m.mul(m.mul(m.mul(front, near), down), m.value("night", 0.0))
    lit = m.node("ShaderNodeVectorMath", operation="MULTIPLY")
    m.put(lit.inputs[0], was)
    lit.inputs[1].default_value = L.K("night.tint", (0.70, 0.83, 1.0))
    old = m.node("ShaderNodeVectorMath", operation="SCALE")
    m.put(old.inputs[0], col)
    m.put(old.inputs["Scale"], em)
    new = m.node("ShaderNodeVectorMath", operation="SCALE")
    m.put(new.inputs[0], lit.outputs[0])
    m.put(new.inputs["Scale"], k)
    both = m.node("ShaderNodeVectorMath", operation="ADD")
    m.put(both.inputs[0], old.outputs[0])
    m.put(both.inputs[1], new.outputs[0])
    m.put(b.inputs["Emission Color"], both.outputs[0])
    for k in list(b.inputs["Emission Strength"].links):
        m.nt.links.remove(k)
    b.inputs["Emission Strength"].default_value = 1.0
    return m


def _front(m):
    """1 on the face that looks at us, 0 on the sides and the back."""
    n = m.node("ShaderNodeTexCoord")
    return m.ramp(m.xyz(n.outputs["Normal"])[1], 1, 0, -0.95, -0.6)


def _words(m, x, z, art, area, u, out, delay=0.17, lines=None):
    """
    Words written on the glass from the left, a line at a time, and taken off
    the same way: at every moment each letter that is there is sharp. `u` is
    seconds since they were sent for, `out` 0..1 takes them off.
    area = (x0, z0, w, h) metres. Returns the ink, 0..1.
    """
    x0, z0, w, h = area
    xf = m.math("DIVIDE", m.sub(x, x0), w)
    uv = m.vec(xf, m.math("DIVIDE", m.sub(z, z0), h), 0)
    sharp = m.crisp(m.image(os.path.join(NEW, art + ".png"), uv, data=True, ext="CLIP"))
    # Which line of type this is (0 at the top), from the heights between lines.
    q = 0.0
    for edge in lines or ():
        q = m.add(q, m.step(m.sub(z0 + edge, z), 0.0)) if not isinstance(q, float) else m.step(m.sub(z0 + edge, z), 0.0)
    wait = m.add(m.mul(q, delay), m.mul(xf, 0.50))
    on = m.math("DIVIDE", m.sub(u, wait), 0.05, clamp=True)
    off = m.math("DIVIDE", m.sub(m.mul(out, 1.08), xf), 0.07, clamp=True)
    return m.mul(sharp, m.mul(on, m.sub(1.0, off)))


# --------------------------------------------------------------------------
# the line
# --------------------------------------------------------------------------
class NewLine:
    def __init__(self, coll=None, gain=1.0, tiles=True):
        """`gain` scales everything that shines, if the hall is exposed differently."""
        self.c = coll or L.collection("newline")
        self.gain = gain
        self.tiles = tiles
        self.m = {}
        tt = np.linspace(98, 110, 6001)
        self.t_door = float(np.interp(s_at(PHONE_X), sam_s(tt), tt))   # Sam's tile is in the doorway
        self.up = {}          # stations: name -> (object, how far down it hides, k from, k to)
        self.shut = []        # the slides that close the floor behind them
        self.k = self.whole = None
        self.plates = []      # what the stations stand in: (object, where along the hall)
        self.materials()
        self.band()
        self.phone()
        self.bubble()
        self.shelf()
        self.sheets()
        self.send()
        self.bubble2()
        self.jobs()
        self.pose(100.0)

    # ------------------------------------------------------------------
    def materials(self):
        self.por = porcelain()
        self.cle = clear()
        self.sat = clear("nl.satin", 0.16)
        self.met = metal()
        self.stl = metal("nl.steel", (0.62, 0.61, 0.60), 0.2)
        self.gap = L.flat("nl.gap", (0.012, 0.012, 0.014), 0.7)

    def lit(self, name):
        self.m[name] = Lit("nl." + name)
        return self.m[name]

    def rig(self, name, at):
        """An empty that a whole station hangs on, so it can come up out of the floor as one."""
        e = bpy.data.objects.new("nl." + name, None)
        e.location = at
        L.link(e, self.c)
        return e

    def add(self, name, me, parent=None, at=(0, 0, 0), mat=None, turn=None):
        o = L.obj("nl." + name, me, self.c, mat)
        o.location = at
        if turn is not None:
            o.rotation_euler = turn
        if parent is not None:
            o.parent = parent
        return o

    def inlay(self, name, x, y, w, d, slot=None, turn=0.0, doors=None, lid=0.022, at=(0.0,)):
        """
        What a station stands in: a low porcelain plate let into the floor, with
        a slot the thing slides through (or several, their middles `at`).
        `doors` = (half width left open): two slides that close the rest of the
        slot once it is through.
        """
        me = plate("inlay", [rrect(w, d, 0.09)] + ([rrect(slot[0], slot[1], slot[2] if len(slot) > 2 else 0.012, c, seg=5) for c in at] if slot else []), 0.12, 0.010, 3, (self.por,))
        e = self.rig(name + ".foot", (x, y, FLOOR + lid - 0.06))
        self.plates.append((e, x))
        e.rotation_euler = (0, 0, turn)
        self.add(name + ".plate", me, e, turn=(math.radians(-90), 0, 0))
        if slot:
            # Under the slot: dark, so the gap round the thing reads as a gap.
            for c in at:
                self.add(name + ".well", L.box("well", slot[0] + 0.05, slot[1] + 0.05, 0.02, 0, 1, (self.gap,)), e, (c, 0, -0.055))
        if doors is not None:
            hw = slot[0] / 2
            ln = hw - doors
            for sgn in (-1, 1):
                o = self.add(name + ".slide", plate("slide", [rrect(ln - 0.004, slot[1] - 0.008, 0.006, seg=3)], 0.02, 0.003, 2, (self.por,)), e, turn=(math.radians(-90), 0, 0))
                self.shut.append((o, sgn, doors + ln / 2, ln, name))
        return e

    # ------------------------------------------------------------------
    def band(self):
        """The band itself, its thread of light, and the fins that hold it."""
        # Rings every 20 cm on the straights (it rises in a long wave), closer round the bends.
        s = [np.arange(0, RUN, 0.2), RUN + np.linspace(0, ARC, 220, endpoint=False), RUN + ARC + np.arange(0, RUN, 0.2), 2 * RUN + ARC + np.linspace(0, ARC, 220, endpoint=False)]
        s = np.concatenate(s)
        p, h = ribbon(s)
        p[:, 2] = TOP
        self.bs, self.bx = s, p[:, 0].copy()
        sec, nn = round_section(BAND_W, BAND_H, 0.026, 6, groove=(0.026, 0.009))
        me = loft("band", p, h, sec, nn, (self.por,))
        self.bando, self.bandq = self.add("band", me), sec
        # The thread: a bead of glass lying in the groove, standing a little proud of it.
        a = np.linspace(0, math.pi, 9)
        q = np.stack([0.0068 * np.cos(a), -0.006 + 0.0125 * np.sin(a)], 1)
        qn = np.stack([np.cos(a), np.sin(a)], 1)
        q = np.concatenate([q, [(-0.0068, -0.0085), (0.0068, -0.0085)]])
        qn = np.concatenate([qn, [(0, -1), (0, -1)]])
        me = loft("thread", p, h, q, qn)
        at = me.attributes.new("far", "FLOAT", "POINT")
        at.data.foreach_set("value", np.repeat(np.abs(self.bx) / 49.0, len(q)).astype(np.float32))
        self.threadq = q
        m = self.lit("thread")
        on = m.value("on", 1.0)
        far = m.attr("far", "GEOMETRY")
        lit = m.ramp(m.sub(on, far), 0, 1, 0.0, 0.03, smooth=True)
        q = m.math("DIVIDE", m.sub(m.xyz(m.coord("Position"))[0], SAY_X - 1.2), 1.7)          # (where an enquiry comes in at six)
        here = m.mul(m.exp(m.mul(m.mul(q, q), -1.0)), m.value("late", 0.0))
        m.bsdf(DEEP, 0.2, emit=INDIGO, emit_strength=m.mul(m.mul(lit, m.value("glow", 2.4)), m.add(1.0, here)))
        me.materials.append(dark(m.done()))
        self.threado = self.add("thread", me)
        # The slot it comes up through: two porcelain lips on the floor that close behind it.
        self.bh = h
        lip, ln = round_section(0.078, 0.009, 0.004, 3)
        self.lips = []
        for sgn in (-1, 1):
            q = lip.copy()
            q[:, 0] += sgn * (0.046 + 0.039)
            P = p.copy()
            P[:, 2] = FLOOR + 0.009
            me = loft("lip", P, h, q, ln, (self.por,))
            self.lips.append((self.add("lip", me), np.array([v.co[:] for v in me.vertices]), len(q), sgn))
        P = p.copy()
        P[:, 2] = FLOOR + 0.0015
        P[:, 2] = FLOOR + 0.0068
        self.slot = self.add("slot", loft("slot", P, h, np.array([(0.05, 0.0), (-0.05, 0.0), (-0.05, -0.001), (0.05, -0.001)]), np.array([(0, 1), (0, 1), (0, -1), (0, -1)]), (self.gap,)))
        self.slotv = np.array([v.co[:] for v in self.slot.data.vertices])
        self.xy = p[:, :2].copy()
        # The fins: between the stations, never in front of one.
        gap = (SHEET_X[0] + SHEET_X[1]) / 2
        front = [-42.5, -34.5, -27.2, -13.7, -4.4, (gap - 4.4) / 2, gap, gap + (gap + 4.4) / 2, 21.55]
        back = [-42.5, -32.0, -22.5, -13.0, -3.5, 6.0, 15.75, 24.6]
        self.fs = np.concatenate([[s_at(x) for x in front], [RUN + ARC / 2], [2 * RUN + ARC - (x - X0) for x in back], [LOOP - ARC / 2]])
        fp, fh = ribbon(self.fs)
        self.fp, self.fh = fp, fh
        self.finh = TOP - BAND_H - FLOOR + 0.02
        n = len(fp)
        self.fins = L.Copies("nl.fins", blade("fin", self.finh, (self.por,)), n, self.c)
        foot = plate("finfoot", [rrect(0.20, 0.52, 0.09)], 0.05, 0.010, 3, (self.por,))
        foot.transform(Rx(-90))
        self.feet = L.Copies("nl.feet", foot, n, self.c)
        # (A fine joint round it, in its own soft shadow: black it looked like a crack in the white.)
        ring = plate("fingap", [rrect(0.060, 0.342, 0.028)], 0.004, 0.001, 1, (L.flat("nl.joint", (0.26, 0.25, 0.24), 0.6),))
        ring.transform(Rx(-90))
        self.gaps = L.Copies("nl.gaps", ring, n, self.c)
        pad = L.box("pad", 0.05, 0.16, 0.012, 0.003, 2, (self.stl,))
        self.pads = L.Copies("nl.pads", pad, n, self.c)

    # ------------------------------------------------------------------
    def phone(self):
        """
        The website: a phone the height of a house, its page already open. The
        button is the doorway: a lit tunnel of indigo glass, right through.
        """
        W, H, D = 5.4, 11.0, 0.42
        z0 = 0.02                                   # its foot, over the plate
        e = self.rig("phone", (PHONE_X, LINE_Y, FLOOR + z0))
        e.rotation_euler = (0, 0, math.radians(-90))  # its screen looks up the line, to -X
        self.phone_e = e
        cz = H / 2
        dz = RIDE - (FLOOR + z0)                    # the doorway's middle
        dw, dh, dr = 2.6, 1.3, 0.34
        # (The camera flies through this at arm's length: curves of many short pieces.)
        body = rrect(W, H, 0.75, 0, cz, 56)
        door = lambda g: rrect(dw + 2 * g, dh + 2 * g, dr + g, 0, dz, 56)

        # The frame, with the hairlines a real one has where its aerials are.
        m = L.Mat("nl.frame")
        x, _, z = m.xyz(m.coord())
        n = m.noise(2.0, 3, 0.6, vec=m.scaled(m.coord(), (40, 40, 0.7)))
        band = lambda v, c, w=0.022: m.math("LESS_THAN", m.math("ABSOLUTE", m.sub(v, c)), w)
        lines = m.math("MAXIMUM", band(z, 0.98), band(z, H - 0.98))
        lines = m.math("MAXIMUM", lines, m.math("MAXIMUM", band(x, 1.62), band(x, -1.62)))
        m.bsdf(m.mix(lines, (0.82, 0.795, 0.755), (0.62, 0.60, 0.575)), m.mixf(lines, m.ramp(n, 0.19, 0.27, 0.3, 0.7), 0.42), m.sub(1.0, lines))
        frame = m.done()
        self.add("phone.body", plate("phone", [body, door(0.055)], D - 0.03, 0.045, 6, (frame,)), e)

        # The front: one sheet of black glass with the page alight behind it.
        g = 0.034
        inner = rrect(W - 2 * g, H - 2 * g, 0.75 - g, 0, cz, 56)
        self.add("phone.front", plate("phone.front", [inner, door(0.05)], 0.05, 0.020, 5, (self.page_mat(H, dz), M_black(), M_black())), e, (0, -D / 2 + 0.024, 0))
        # The back: white glass, and what a good back has on it.
        wm = L.Mat("nl.backglass")
        wm.bsdf(WHITE, 0.5, spec=0.5, coat=1.0, coat_rough=0.02)
        bm = self.lit("back")
        x, _, z = bm.xyz(bm.coord())
        d = bm.rbox(x, bm.sub(z, dz), dw / 2 + 0.13, dh / 2 + 0.13, dr + 0.13)
        near = bm.exp(bm.mul(bm.big(d, 0.0), -5.5))
        bm.bsdf(bm.mix(bm.mul(near, 0.85), WHITE, (0.10, 0.06, 0.62)), 0.5, spec=0.5, coat=1.0, coat_rough=0.02, emit=INDIGO, emit_strength=bm.mul(near, bm.value("glow", 0.5)))
        self.add("phone.back", plate("phone.back", [inner, door(0.05)], 0.05, 0.020, 5, (wm.done(), wm.done(), bm.done())), e, (0, D / 2 - 0.024, 0))

        # The button: a cushion of indigo glass, standing proud of the page.
        bw, bh = PN.BUTTON
        self.btn_z = dz + 0.27
        cush = rrect(bw, bh, 0.60, 0, self.btn_z, 72)
        self.btn = self.add("phone.button", plate("button", [cush, door(0.0)], 0.13, 0.055, 14, (self.button_mat(dz, dw, dh, dr),)), e, (0, -D / 2 - 0.02, 0))
        self.btn_y = -D / 2 - 0.02
        # The tunnel behind it.
        lm = self.lit("tunnel")
        _, yy, _ = lm.xyz(lm.coord())
        deep = lm.ramp(yy, 1.0, 0.45, -0.21, 0.20, smooth=True)
        lm.bsdf(DEEP, 0.35, spec=0.12, emit=INDIGO, emit_strength=lm.mul(deep, lm.value("glow", 1.6)))
        self.add("phone.tunnel", plate("tunnel", [door(0.056), door(0.0)], D - 0.02, 0.018, 4, (lm.done(),)), e, (0, 0.012, 0))
        ring = plate("doorring", [door(0.13), door(0.004)], 0.05, 0.016, 8, (metal("nl.ring", (0.80, 0.775, 0.735), 0.16, (1, 1, 1)),))
        self.add("phone.ring", ring, e, (0, D / 2 + 0.004, 0))

        # The side button (on the side we see), and two on the other.
        for sgn, zc, ln in ((1, 7.55, 1.16), (-1, 8.35, 0.62), (-1, 7.45, 0.62), (-1, 9.35, 0.34)):
            o = self.add("phone.key", plate("key", [rrect(0.125, ln, 0.06, 0, 0, 8)], 0.06, 0.018, 4, (self.met,)), e, (sgn * (W / 2 + 0.004), 0, zc))
            o.rotation_euler = (0, 0, math.radians(90 * sgn))

        # The camera: one plateau, two big lenses.
        cx, cz2 = 1.38, H - 1.38                    # seen from behind it is on the left
        yb = D / 2
        plat = plate("plateau", [rrect(2.12, 2.12, 0.62, 0, 0, 16)], 0.11, 0.045, 7, (wm.done(),))
        self.add("phone.plateau", plat, e, (cx, yb + 0.035, cz2))
        rim = [(0.0, 0.0), (0.40, 0.0), (0.418, -0.004), (0.43, -0.018), (0.43, -0.085), (0.402, -0.098), (0.372, -0.098), (0.360, -0.088), (0.352, -0.05)]
        lens = L.lathe("lensring", [(r, -h) for r, h in rim[1:]], 96, "Y", (self.met,))
        gl = L.Mat("nl.lens")
        gx, _, gz = gl.xyz(gl.coord())
        rr = gl.math("SQRT", gl.add(gl.mul(gx, gx), gl.mul(gz, gz)))
        c = gl.mix(gl.ramp(rr, 1, 0, 0.05, 0.17, smooth=True), (0.004, 0.004, 0.006), (0.012, 0.02, 0.06))
        c = gl.mix(gl.math("LESS_THAN", gl.math("ABSOLUTE", gl.sub(rr, 0.215)), 0.012), c, (0.05, 0.05, 0.055))
        gl.bsdf(c, 0.25, coat=1.0, coat_rough=0.0, coat_tint=(0.75, 0.82, 1.0))
        dome = L.lathe("lensglass", [(0.0001, 0.082), (0.10, 0.080), (0.20, 0.073), (0.30, 0.060), (0.356, 0.046)], 96, "Y", (gl.done(),))
        for lx, lz in ((-0.46, 0.46), (0.46, -0.46)):
            self.add("phone.lensring", lens, e, (cx + lx, yb + 0.09, cz2 + lz))
            self.add("phone.lens", dome, e, (cx + lx, yb + 0.09, cz2 + lz))
        fl = L.lathe("flash", [(0.0001, 0.02), (0.10, 0.018), (0.125, 0.008), (0.13, 0.0)], 48, "Y", (L.flat("nl.flash", (0.85, 0.78, 0.60), 0.25, coat=1.0, coat_rough=0.05),))
        self.add("phone.flash", fl, e, (cx + 0.46, yb + 0.09, cz2 + 0.46))
        # The maker's mark, let into the glass.
        pol = metal("nl.polished", (0.50, 0.49, 0.48), 0.07, (1, 1, 1))
        for p in mark_loops(1.02):
            self.add("phone.mark", plate("mark", [p], 0.016, 0.004, 3, (pol,)), e, (0, yb + 0.004, 7.05))
        self.inlay("phone", PHONE_X, LINE_Y, W + 0.5, D + 0.44, (W + 0.05, D + 0.05, 0.02), math.radians(-90), doors=2.16)
        self.up["phone"] = (e, FLOOR + z0, H + 0.12, 0.30, 0.90)

    def page_mat(self, H, dz):
        m = self.lit("page")
        x, _, z = m.xyz(m.coord())
        w, h = PN.SCREEN
        zc = H / 2
        U = m.add(m.math("DIVIDE", x, w), 0.5)
        V = m.add(m.math("DIVIDE", m.sub(z, zc), h), 0.5)
        uv = m.vec(U, V, 0)
        ink = m.crisp(m.image(os.path.join(NEW, "page-ink.png"), uv, data=True, ext="CLIP"))
        ph = PN.PHOTO_H / PN.PAGE_H
        pv = m.math("DIVIDE", m.sub(V, 1 - ph), ph)
        photo = m.image(os.path.join(NEW, "deck.jpg"), m.vec(U, pv, 0), ext="EXTEND")
        top = m.step(V, 1 - ph, 0.0003)
        # The photo goes darker and bluer towards the top, so the name and the menu stand on it.
        shade = m.ramp(pv, 1.0, 0.44, 0.50, 0.92, smooth=True)
        photo = m.mix(1.0, photo, m.vec(m.math("POWER", shade, 1.18), m.math("POWER", shade, 1.04), m.math("POWER", shade, 0.86)), "MULTIPLY")
        paper = m.mix(ink, PAGE, (0.006, 0.006, 0.009))
        photo = m.mix(ink, photo, (1.0, 1.0, 1.0))
        c = m.mix(top, paper, photo)
        # Until the page is there: a blank one, and the grey spinner everybody knows from the old phone.
        r = 1.0
        rot = m.node("ShaderNodeVectorRotate", rotation_type="Z_AXIS")
        m.put(rot.inputs["Vector"], m.vec(m.math("DIVIDE", x, 2 * r), m.math("DIVIDE", m.sub(z, zc + 1.35), 2 * r), 0))
        m.put(rot.inputs["Angle"], m.value("spin", 0.0))
        spin = m.image(os.path.join(TEX, "spinner.png"), m.scaled(rot.outputs[0], 1.0, (0.5, 0.5, 0)), data=True, ext="CLIP")
        c = m.mix(m.value("open", 1.0), m.mix(m.mul(spin, 0.93), PAGE, (0.02, 0.02, 0.028)), c)
        # The screen's own corners, the black round it, and the island.
        edge = m.rbox(x, m.sub(z, zc), w / 2, h / 2, 0.60)
        on = m.ramp(edge, 1, 0, -0.003, 0.003)
        isl = m.capsule(x, m.sub(z, zc + h / 2 - 0.405), 0.60, 0.205)
        on = m.mul(on, m.ramp(isl, 0, 1, -0.002, 0.002))
        m.bsdf((0.004, 0.004, 0.005), 0.4, spec=0.0, coat=1.0, coat_rough=0.0, emit=c, emit_strength=m.mul(on, m.value("glow", 2.7)))
        return m.done()

    def button_mat(self, dz, dw, dh, dr):
        m = self.lit("button")
        x, _, z = m.xyz(m.coord())
        d = m.rbox(x, m.sub(z, dz), dw / 2, dh / 2, dr)
        near = m.exp(m.mul(m.big(d, 0.0), -5.2))                # brightest at the doorway's lip
        w, h = PN.LABEL
        zc = dz + dh / 2 + 0.405
        uv = m.vec(m.add(m.math("DIVIDE", x, w), 0.5), m.add(m.math("DIVIDE", m.sub(z, zc), h), 0.5), 0)
        ink = m.mul(m.crisp(m.image(os.path.join(NEW, "button.png"), uv, data=True, ext="CLIP")), _front(m))
        g = m.mul(m.add(0.88, m.mul(near, 0.26)), m.value("glow", 1.0))
        col = m.mix(ink, m.tone(g, INDIGO), m.tone(m.value("label", 2.6), (1.0, 0.99, 0.97)))
        # (Until the page is there it is as white as the page, and nothing is to be read on it yet.)
        col = m.mix(m.value("open", 1.0), m.tone(m.value("blank", 1.0), PAGE), col)
        m.bsdf(m.mix(m.value("open", 1.0), (0.004, 0.004, 0.005), m.mix(ink, DEEP, (0.8, 0.8, 0.8))), 0.35, spec=0.0, coat=1.0, coat_rough=0.035, emit=col, emit_strength=1.0)
        return m.done()

    # ------------------------------------------------------------------
    def bubble(self):
        """The assistant: white glass, 5.6 m across, with its answer inside it."""
        W, z0, z1 = 5.6, 4.20, 6.68
        self.say_box = (W, z0, z1)
        e = self.rig("say", (SAY_X, SAY_Y, 0))
        # The words' area sits with even room round it.
        self.say_area = (-PN.SAY["w"] / 2, z0 + 0.17, PN.SAY["w"], PN.SAY["h"])
        self.glass_slab("say", e, self.speech(W, z0, z1, 0.54, tail=(-1.72, 0.50, 0.34)), 0.34, self.say_mat(), rim=L.K("say.rim", 0.085), skin=0.026, edge=(0.150, 0.150))
        self.stem("say", e, 0.0, z0, 0.30)
        self.inlay("say", SAY_X, SAY_Y, W + 0.44, 0.80, (W + 0.05, 0.39, 0.02), doors=0.115)
        self.up["say"] = (e, 0.0, z1 - FLOOR + 0.06, 0.26, 0.80)

    def speech(self, W, z0, z1, r, tail):
        """A speech bubble's outline: tail = (where it leaves, how wide, how long); it leans towards the line's start."""
        x, w, ln = tail
        a = W / 2
        pts = [(-a, z0), (x - w * 0.5, z0), (x - w * 0.62, z0 - ln), (x + w * 0.62, z0), (a, z0), (a, z1), (-a, z1)]
        return outline(pts, [r, 0.10, 0.055, 0.30, r, r, r], 36)

    def glass_slab(self, name, e, shape, depth, core_mat, rim=0.040, skin=0.013, edge=None, shell=None, holes=()):
        """
        The family's glass: a white core inside a clear shell, polished all
        round. `rim` is how far the core stays in from the outline, `edge` how
        the shell is rolled over (how far in, how deep). `holes` go right through.
        """
        if _area(shape) < 0:
            shape = shape[::-1]
        ei, ed = edge or (rim * 0.92, min(rim * 0.92, depth * 0.45))
        if ei > 0.06:
            shape = refine(shape)
            shape = refine(shape, 0.012)
            ei, rin = taper(shape, ei / 0.86) * 0.86, taper(shape, rim / 0.52) * 0.52
        else:
            rin = np.full(len(shape), rim)
        inner = shape - _normals(shape) * rin[:, None]
        bi = np.minimum(0.022, room(inner, 0.040) * 0.72)          # (at the tip of the tail there is no room for the whole of it)
        k = len(holes)
        sh = self.add(name + ".shell", plate(name + ".shell", [shape, *holes], depth, [(ei, ed)] + [(0.011, 0.013)] * k, 12, (shell or self.cle,), full=2.5), e)
        co = self.add(name + ".core", plate(name + ".core", [inner, *(h + _normals(h) * 0.022 for h in holes)], depth - 2 * skin, [(bi, min(0.022, depth * 0.2))] + [0.006] * k, 4, (core_mat,)), e)
        return sh, co

    def stem(self, name, e, x, z0, deep):
        """One porcelain fin, from under the floor up into the glass."""
        h = z0 - FLOOR + 0.03
        me = blade(name + ".stem", h, (self.por,))
        me.transform(S(2.7, deep / 0.38, 1))
        self.add(name + ".stem", me, e, (x, 0, FLOOR - 0.02))
        me = plate(name + ".collar", [rrect(0.205, deep + 0.012, 0.05, 0, 0, 6)], 0.030, 0.007, 3, (self.stl,))
        self.add(name + ".collar", me, e, (x, 0, z0 - 0.010), turn=(math.radians(-90), 0, 0))

    def say_mat(self):
        m = self.lit("say")
        x, _, z = m.xyz(m.coord())
        A = self.say_area
        reply = _words(m, x, z, "say-reply", A, m.value("reply", -9), m.value("reply_out"), lines=(1.80, 1.36))
        night = _words(m, x, z, "say-night", A, m.value("night", -9), m.value("night_out"), delay=0.38, lines=(0.56,))
        late = _words(m, x, z, "say-evening", A, m.value("evening", -9), 0.0, delay=0.255, lines=(1.78, 1.31, 0.885, 0.46))
        ink = m.big(m.big(reply, night), late)
        # Three lights that breathe while it thinks, then go down and open out into the three
        # times: each swells from a point, and opens from its middle until only its outline is
        # left. (Nothing indigo ever fades: half of it is lavender.)
        cz, gapx, half, r, e = (m.value(k, v) for k, v in (("cz", 5.4), ("gap", 0.5), ("half", 0.0), ("r", 0.13), ("soft", 0.02)))
        ring, tap = m.value("ring"), m.value("tap", 9.0)
        fill = line = lum = None
        for i in (-1, 0, 1):
            dx, dz = m.sub(x, m.mul(gapx, i)), m.sub(z, cz)
            d = m.capsule(dx, dz, half, m.mul(r, m.value(f"r{i + 1}", 1.0)))
            f = m.mul(m.math("DIVIDE", m.sub(e, d), m.mul(e, 2.0), clamp=True), m.value(f"p{i + 1}", 0.0))
            f = m.mul(f, m.step(m.add(d, m.value(f"h{i + 1}", 1.0)), 0.0, 0.0015))   # h: how much of it is left, in from the edge
            if i == 0:
                f = m.mul(f, m.step(tap, m.hyp(dx, dz), 0.004))      # it fills from where it was touched
            o = m.mul(m.step(m.mul(ring, 0.0062), m.abs(m.add(d, 0.0065)), 0.001), m.math("MULTIPLY", ring, 30.0, clamp=True))
            h = m.mul(f, m.value(f"l{i + 1}", 1.0))
            fill = f if fill is None else m.big(fill, f)
            line = o if line is None else m.big(line, o)
            lum = h if lum is None else m.big(lum, h)
        x0, z0, w, h = A
        uv = m.vec(m.math("DIVIDE", m.sub(x, x0), w), m.math("DIVIDE", m.sub(z, z0), h), 0)
        lab = m.mul(m.crisp(m.image(os.path.join(NEW, "say-pills.png"), uv, data=True, ext="CLIP")), m.value("labels"))
        # (Dark type on white; white type where the light is full behind it.)
        ink = m.big(ink, m.mul(lab, m.sub(1.0, fill)))
        ind = m.mul(m.big(fill, line), m.sub(1.0, m.mul(lab, fill)))
        lum = m.mul(m.big(lum, line), m.sub(1.0, m.mul(lab, fill)))
        return self.lit_glass(m, ink, ind, lum, 0.17 - 0.026, word=m.mul(lab, fill))

    def lit_glass(self, m, ink, ind, lum, c, word=None):
        """
        What a bubble's core is made of: white, with ink on it and indigo light
        in it, and round its edge the same hairline of light the band has.
        `c` is half its depth. `word`: white type on the indigo, which shines too.
        """
        f = _front(m)
        ink, ind, lum = m.mul(ink, f), m.mul(ind, f), m.mul(lum, f)
        g = m.node("ShaderNodeTexCoord")
        side = m.ramp(m.abs(m.xyz(g.outputs["Normal"])[1]), 1, 0, 0.45, 0.75)
        y = m.xyz(m.coord())[1]
        k = m.mul(side, m.ramp(m.abs(m.sub(y, -c + 0.042)), 1, 0, 0.0150, 0.0185))
        # The light in it is never quite even, and never quite still.
        n = m.noise(0.42, 1.0, 0.4, w=m.value("time", 0.0))
        n = m.ramp(n, 0, 1.0, m.value("edge", 0.36), 0.66, smooth=True)
        base = m.mix(k, m.mix(ind, m.mix(ink, WHITE, INK), DEEP), DEEP)
        light = m.mul(m.mul(m.sub(1.0, m.big(ink, ind)), m.sub(1.0, k)), m.value("white"))
        if word is not None:
            light = m.add(light, m.mul(m.mul(word, f), 1.1))
        glow = m.add(m.mul(lum, m.value("bright", 1.0)), m.mul(m.mul(k, m.mixf(n, 0.62, 1.15)), m.value("rim", 0.0)))
        em = m.sum(m.tone(light, (1.0, 0.985, 0.96)), m.tone(glow, INDIGO))
        m.bsdf(base, 0.6, spec=0.0, emit=em, emit_strength=1.0)
        return m.done()

    # ------------------------------------------------------------------
    def shelf(self):
        """
        Beside it, one small glass tray for what needs a person. It stands on a
        slim fin that goes down through the floor (`tray`): so it comes down to
        a hand, and goes up again.
        """
        w, d, t = 1.12, 0.57, 0.026
        F = d - 0.33                                 # (its front edge, before the card: there is room for a pair of legs)
        e = self.rig("shelf", (SHELF_X, SHELF_Y, 0))
        z = TOP
        drop = 0.235
        pane = folded("shelf", w, d, drop, t, 0.045, 0.045, (self.cle,))
        self.add("shelf.pane", pane, e, (0, -F, z))
        lz = z - t - 0.045 - 0.075                   # where its words sit on the lip
        m = self.lit("foryou")
        x, _, zz = m.xyz(m.coord())
        pw, ph = PN.SHELF["w"], PN.SHELF["h"]
        a = m.crisp(m.image(os.path.join(NEW, "foryou.png"), m.vec(m.add(m.math("DIVIDE", x, pw), 0.5), m.add(m.math("DIVIDE", zz, ph), 0.5), 0), data=True, ext="CLIP"))
        m.bsdf((0.05, 0.05, 0.055), 0.6, spec=0.0, alpha=a, emit=(1.0, 0.94, 0.86), emit_strength=m.value("glow", 0.0))
        lab = L.mesh_from("foryou", [(-pw / 2, 0, -ph / 2), (pw / 2, 0, -ph / 2), (pw / 2, 0, ph / 2), (-pw / 2, 0, ph / 2)], [[0, 1, 2, 3]], None, False, (dark(m.done()),))
        self.add("shelf.words", lab, e, (0, -F + t / 2, lz))
        # A thread of light where the two panes meet: it lights the words, and the tile above.
        tm = self.lit("shelfthread")
        tm.bsdf((0.6, 0.58, 0.55), 0.3, emit=(1.0, 0.86, 0.70), emit_strength=tm.value("glow", 0.0))
        self.add("shelf.thread", L.box("shelfthread", w - 0.12, 0.006, 0.006, 0.002, 1, (tm.done(),)), e, (0, -F + t + 0.055, z + 0.003))
        l = L.light("nl.shelf.light", "AREA", (0, -F + t + 0.05, z + 0.02), 0.0, L.kelvin(3600), w - 0.12, 0.02, look=(0, 0.10, z + 0.34), coll=self.c, spread=130)
        l.parent = e
        l.visible_camera = l.visible_glossy = False
        self.shelf_light = l
        self.shelf_e = e
        fin = blade("shelffin", z - t - FLOOR + 0.02, (self.por,), foot=0.0)
        self.add("shelf.fin", fin, e, (0, 0.03, FLOOR - 0.02))
        foot = plate("shelffoot", [rrect(0.20, 0.42, 0.09)], 0.05, 0.010, 3, (self.por,))
        self.add("shelf.foot", foot, None, (SHELF_X, SHELF_Y + 0.03, FLOOR + 0.022 - 0.025), turn=(math.radians(-90), 0, 0))
        # (The fine joint it slides through.)
        ring = plate("shelfgap", [rrect(0.056, 0.248, 0.027)], 0.004, 0.001, 1, (L.flat("nl.joint", (0.26, 0.25, 0.24), 0.6),))
        self.add("shelf.gap", ring, None, (SHELF_X, SHELF_Y + 0.03, FLOOR + 0.0215), turn=(math.radians(-90), 0, 0))
        self.up["shelf"] = (e, 0.0, z - FLOOR + 0.05, 0.36, 0.78)

    # ------------------------------------------------------------------
    def send(self):
        """
        "You check the price and send": one round button of indigo glass, as high
        as a hand, in a porcelain cup on a stalk as slim as a finger, white like
        everything here. Pressed, it gives a little, its paper plane goes, and the
        quote is accepted.
        """
        e = self.send_e = self.rig("send", (0, 0, 0))
        b = BTN
        frame = Matrix([[*(float(v[i]) for v in (b["right"], b["up"], b["out"]))] for i in range(3)]).to_euler()
        # The cup, turned like a saucer, with a soft lip; the cushion stands in it with a hair of air all round.
        cup = [(0.0135, -0.062), (0.0142, -0.053), (0.0178, -0.0445), (0.0300, -0.0360), (0.0560, -0.0272), (0.0860, -0.0178), (0.1080, -0.0086), (0.1184, -0.0010),
               (0.1190, 0.0022), (0.1172, 0.0040), (0.1140, 0.0038), (0.1116, 0.0020), (0.1104, -0.0020), (0.1100, -0.0130), (0.1030, -0.0150), (1e-4, -0.0150)]
        self.add("send.cup", L.lathe("sendcup", cup, 128, mats=(self.por,)), e, tuple(b["c"]), turn=frame)
        r = np.concatenate([[1e-4], np.linspace(0.010, 0.1040, 24), 0.1060 - 0.002 * (1 - np.sin(np.linspace(0.3, math.pi / 2, 5)))])
        glass = [(0.1060, -0.014), (0.1060, -0.003)] + [(q, CUSHION(min(q, 0.1047))) for q in r[::-1]]
        self.send_btn = self.add("send.button", L.lathe("sendglass", glass, 128, mats=(self.send_mat(),)), e, tuple(b["c"]), turn=frame)
        # The stalk: a hair fuller at its foot, where it runs out into a round plate.
        z = b["path"][:, 2] - FLOOR
        rad = 0.0136 + 0.0030 * np.clip(1 - z / 0.95, 0, 1) ** 1.6 + 0.024 * np.exp(-z / 0.013)
        self.add("send.stalk", L.tube("sendstalk", b["path"], rad, 64, mats=(self.por,)), e)
        self.add("send.foot", L.lathe("sendfoot", [(0.1190, -0.004), (0.1190, 0.0050), (0.1172, 0.0085), (0.1125, 0.0104), (0.1000, 0.0112), (1e-4, 0.0112)], 128, mats=(self.por,)), e, (b["x"], b["y"], FLOOR))

    def send_mat(self):
        """The button's glass: a paper plane on it. Sent, the plane goes, and there is a tick."""
        m = self.lit("send")
        x, y, _ = m.xyz(m.coord())
        q, a = 0.134, math.radians(33)
        fly, tick = m.value("fly", 0.0), m.value("tick", 0.0)
        img = os.path.join(NEW, "send.png")

        def sign(u, v, cell):
            inside = m.mul(m.step(u, 0.0, 0.002), m.step(1.0, u, 0.002))
            return m.mul(m.crisp(m.image(img, m.vec(m.mul(m.add(u, cell), 0.5), v, 0), data=True, ext="CLIP")), inside)

        u, v = m.add(m.math("DIVIDE", x, q), 0.5), m.add(m.math("DIVIDE", y, q), 0.5)
        plane = sign(m.sub(u, m.mul(fly, 1.45 * math.cos(a))), m.sub(v, m.mul(fly, 1.45 * math.sin(a))), 0.0)
        plane = m.mul(plane, m.step(0.999, fly, 0.001))
        done = m.mul(sign(u, v, 1.0), m.step(m.mul(tick, 1.1), u, 0.02))
        ink = m.big(plane, done)
        col = m.mix(ink, m.tone(m.value("glow", 1.0), INDIGO), m.tone(m.value("label", 1.5), (1.0, 0.99, 0.97)))
        m.bsdf(m.mix(ink, DEEP, (0.8, 0.8, 0.8)), 0.35, spec=0.0, coat=1.0, coat_rough=0.03, emit=col, emit_strength=1.0)
        return dark(m.done(), "FRONT")

    # ------------------------------------------------------------------
    def sheets(self):
        """
        The platform: three tall panes of clear glass, and in each a sheet of
        white that fills itself in. The sheet ends just above the jobs that pass.
        """
        W, D, z1 = PN.SHEET["w"], L.K("sheet.d", 0.062), 6.76
        z0 = FLOOR - 0.06
        self.sheet_box = (W, D, z1)
        rim, skin = L.K("sheet.rim", 0.036), 0.012
        self.foot = zf = z1 - 0.10 - PN.SHEET["h"] - 0.05          # where the white ends
        shape = outline([(-W / 2, z0), (W / 2, z0), (W / 2, z1), (-W / 2, z1)], [0.01, 0.01, 0.13, 0.13], 10)
        w2 = W / 2 - rim
        white = outline([(-w2, zf), (w2, zf), (w2, z1 - rim), (-w2, z1 - rim)], [0.105] * 4, 10)
        mid = sum(SHEET_X) / 3
        self.inlay("sheets", mid, SHEET_Y, SHEET_X[2] - SHEET_X[0] + W + 0.34, 0.42, (W + 0.03, D + 0.03, 0.008), at=[x - mid for x in SHEET_X])
        for i, (key, x) in enumerate(zip(("booking", "quote", "invoice"), SHEET_X)):
            e = self.rig(key, (x, SHEET_Y, 0))
            self.add(key + ".shell", plate(key + ".shell", [shape], D, (L.K("sheet.roll", 0.026), min(0.022, D * 0.4)), 6, (self.cle,), full=2.4), e)
            self.add(key + ".core", plate(key + ".core", [white], D - 2 * skin, 0.003, 2, (self.sheet_mat(key, W, z1),)), e)
            self.up[key] = (e, 0.0, z1 - FLOOR + 0.05, 0.16 + 0.07 * i, 0.66 + 0.07 * i)

    def sheet_mat(self, key, W, z1):
        m = self.lit(key)
        x, _, z = m.xyz(m.coord())
        h = PN.SHEET["h"]
        z0 = z1 - 0.10 - h                          # the foot of what is printed
        uv = m.vec(m.add(m.math("DIVIDE", x, W), 0.5), m.math("DIVIDE", m.sub(z, z0), h), 0)
        ink = m.crisp(m.image(os.path.join(NEW, f"sheet-{key}.png"), uv, data=True, ext="CLIP"))
        form = m.crisp(m.image(os.path.join(NEW, f"sheet-{key}-form.png"), uv, data=True, ext="CLIP"))
        at = m.value("line", 9.0)                   # the line of light's height
        done = m.step(z, at, 0.004)
        # The badge: a pill of light that runs open from its left end.
        bw, bh = PN.BADGE[key], PN.BADGE_H
        bx = -W / 2 + 0.25 + bw / 2
        bz = z0 + 0.38
        d = m.capsule(m.sub(x, bx), m.sub(z, bz), bw / 2 - bh / 2, bh / 2)
        k = m.value("badge", 0.0)
        area = m.ramp(d, 1, 0, 0.018, 0.022)
        body = m.mul(m.ramp(d, 1, 0, -0.0012, 0.0012), m.step(m.add(bx - bw / 2 - 0.02, m.mul(k, bw + 0.04)), x, 0.004))
        word = m.mul(ink, m.mul(area, body))
        ink = m.mul(ink, m.sub(1.0, area))
        if key == "booking":
            cw = (W - 0.5) / 5
            dot = m.ramp(m.hyp(m.sub(x, -W / 2 + 0.25 + 2 * cw + 0.055 + 0.052), m.sub(z, z0 + 0.905)), 1, 0, 0.050, 0.0525)
            body = m.big(body, m.mul(dot, m.ramp(k, 0, 1, 0.5, 0.9)))
        f = _front(m)
        # Until the line has been past, the form waits: its words and lines pale, the badge an empty outline.
        rim = m.mul(m.ramp(m.abs(m.add(d, 0.004)), 1, 0, 0.0025, 0.0045), m.sub(1.0, body))
        pale = m.mul(m.mul(m.big(m.mul(form, m.sub(1.0, area)), rim), m.sub(1.0, done)), f)
        ink = m.mul(m.mul(m.big(ink, rim), done), f)
        body, word = m.mul(body, f), m.mul(word, f)
        # Fresh ink is still light; it cools to black behind the line.
        fresh = m.mul(ink, m.exp(m.mul(m.big(m.sub(z, at), 0.0), -3.4)))
        run = m.mul(m.ramp(m.abs(m.sub(z, at)), 1, 0, 0.0055, 0.0085), f)
        near = m.mul(m.exp(m.mul(m.abs(m.sub(z, at)), -16.0)), f)
        ind = m.mul(body, m.sub(1.0, word))
        base = m.mix(ink, m.mix(pale, WHITE, PALE), INK)
        base = m.mix(m.big(ind, m.big(run, m.mul(near, 0.10))), base, DEEP)
        g = m.add(m.mul(ind, m.value("bright", 1.0)), m.add(m.mul(fresh, 0.85), m.add(m.mul(run, 1.15), m.mul(near, 0.10))))
        own = m.mul(m.mul(m.sub(1.0, m.big(m.mul(pale, 0.54), m.big(ink, m.big(ind, run)))), f), m.value("white", 0.0))
        em = m.sum(m.tone(m.mul(g, m.value("glow", 1.0)), INDIGO), m.tone(m.add(own, m.mul(word, 1.1)), (1.0, 0.985, 0.96)))
        m.bsdf(base, 0.6, spec=0.0, emit=em, emit_strength=1.0)
        return m.done()

    # ------------------------------------------------------------------
    def bubble2(self):
        """
        The follow-up, inside the bend: a bubble like the first. Five stars are
        set in it, cut right through; each hangs on its own upright and shows
        the bubble's white until it is given: then it turns over, and the other
        side is gold. Three of it stand here one after the other: as it is from
        the start; turned a little to the lens, with its point to the right, over
        Sam's tile (that change is made out of the picture); and without any
        stars, for what it has to say a year later. (It was seen: as the
        year begins the stars went with their words, by the same wipe, holes and
        all, for a third of a second the last two both there, each cut off where
        the wipe is, `half`, one a hair inside the other. But then it hung there
        empty while the camera left it. So now it keeps what it says until it is
        out of the picture, and there is nobody to see it change.)
        """
        W, z0, z1 = 3.62, 4.20, 7.02
        self.say2_box = (W, z0, z1)
        e = self.rig("say2", (SAY2_X, SAY2_Y, 0))
        self.say2_e = e
        A = PN.SAY2
        self.say2_area = (-A["w"] / 2, 5.215, A["w"], A["h"])          # over the stars
        self.star_x, self.star_z = [(i - 2) * 0.64 for i in range(5)], z0 + 0.60
        hole = star_loop(0.50, 0.013)
        shape = np.asarray(self.speech(W, z0, z1, 0.48, tail=(-0.92, 0.46, 0.32)), float)
        # (To the lens its point stands further in: where it was, it met a bough, and it was the tree that spoke.)
        near = np.asarray(self.speech(W, z0, z1, 0.48, tail=(-0.50, 0.46, 0.32)), float)
        other, holes, core = (near * [-1, 1])[::-1], [hole + (x, self.star_z) for x in self.star_x], self.say2_mat()
        how = dict(rim=L.K("say2.rim", 0.053), skin=0.020, edge=(0.110, 0.100))
        self.say2_is = [self.glass_slab("say2" + q, e, s, 0.22, core, holes=h, **how) for q, s, h in (("", shape, holes), (".b", other, holes), (".c", other, ()))]
        self.say2_wipe = []
        for q, s, d, h, keep in ((".going", other, 0.22, holes, 1), (".coming", other - _normals(other) * 3e-4, 0.22 - 6e-4, (), -1)):
            self.say2_mat("say2" + q)
            self.say2_wipe += self.glass_slab("say2" + q, e, s, d, half(self.m["say2" + q], keep), holes=h, shell=half(self.lit_as("clear" + q, clear), keep), **how)
        self.stem("say2", e, 0.0, z0, 0.20)
        self.inlay("say2", SAY2_X, SAY2_Y, W + 0.40, 0.66, (W + 0.05, 0.27, 0.02), doors=0.115)
        self.up["say2"] = (e, 0.0, z1 - FLOOR + 0.06, 0.38, 0.88)
        m = self.lit("starback")
        m.bsdf(WHITE, 0.32, spec=0.5, emit=(1.0, 0.985, 0.96), emit_strength=m.value("white"), coat=0.6, coat_rough=0.05)
        me = star_mesh("star", 0.50, 0.090, 0.024, mats=(gold(), gold("nl.gold.edge", 0.14), m.done()))
        self.star_y = -0.052                          # (the white side stands a finger back in its hole)
        self.stars = [self.add(f"star{i}", me, e) for i in range(5)]
        a, b = half(self.lit_as("gold.going", gold), 1, e), half(self.lit_as("goldedge.going", gold, 0.14), 1, e)
        me = star_mesh("star.going", 0.50, 0.090, 0.024, mats=(a, b, a))
        self.stars_wipe = [self.add(f"star{i}.going", me, e) for i in range(5)]

    @staticmethod
    def turned(u):
        """A star going over: 0..1, u seconds after it is given. Quick, a hair past, and home."""
        if u <= 0:
            return 0.0
        a, w = 9.1, 8.0
        return 1.0 - math.exp(-a * u) * (math.cos(w * u) + a / w * math.sin(w * u))

    def lit_as(self, name, make, rough=None):
        """One of the plain materials, `clear` or `gold`, with numbers in it (see `half`)."""
        m = self.lit(name)
        make(m=m) if rough is None else make(rough=rough, m=m)
        return m

    def say2_mat(self, name="say2"):
        m = self.lit(name)
        x, _, z = m.xyz(m.coord())
        A = self.say2_area
        rev = _words(m, x, z, "say-review", A, m.value("review", -9), m.value("review_out"), lines=(1.26, 0.786))
        yr = _words(m, x, z, "say-year", A, m.value("year", -9), m.value("year_out"), lines=(1.26, 0.86, 0.45))
        ink = m.big(rev, yr)
        cz = m.value("cz", 6.02)
        fill = lum = None
        for i in (-1, 0, 1):
            d = m.capsule(m.sub(x, 0.44 * i), m.sub(z, cz), 0.0, m.mul(0.115, m.value(f"r{i + 1}", 1.0)))
            f = m.mul(m.ramp(d, 1, 0, -0.008, 0.008), m.value(f"p{i + 1}", 0.0))
            h = m.mul(f, m.value(f"l{i + 1}", 1.0))
            fill = f if fill is None else m.big(fill, f)
            lum = h if lum is None else m.big(lum, h)
        # The one answer, a year on: a pill in line with the words. Its outline comes; then it is touched, and fills from there.
        q = PN.YES
        dx, dz = m.sub(x, q["x"]), m.sub(z, self.say2_box[1] + q["up"])
        d = m.capsule(dx, dz, (q["w"] - q["h"]) / 2, q["h"] / 2)
        ring = m.value("ring", 0.0)
        full = m.mul(m.ramp(d, 1, 0, -0.0014, 0.0014), m.step(m.value("tap", -1.0), m.hyp(dx, dz), 0.004))
        line = m.mul(m.step(m.mul(ring, 0.0062), m.abs(m.add(d, 0.0065)), 0.001), m.math("MULTIPLY", ring, 30.0, clamp=True))
        uv = m.vec(m.add(m.math("DIVIDE", dx, q["w"]), 0.5), m.add(m.math("DIVIDE", dz, q["h"]), 0.5), 0)
        lab = m.mul(m.crisp(m.image(os.path.join(NEW, "say-yes.png"), uv, data=True, ext="CLIP")), m.value("labels", 0.0))
        word = m.mul(lab, full)
        rest = m.sub(1.0, word)
        ink = m.big(m.mul(ink, m.sub(1.0, fill)), m.mul(lab, m.sub(1.0, full)))
        ind, lum = m.mul(m.big(m.big(fill, full), line), rest), m.mul(m.big(m.big(lum, full), line), rest)
        return self.lit_glass(m, ink, ind, lum, 0.11 - 0.020, word=word)

    # ------------------------------------------------------------------
    def jobs(self):
        """The tiles on the line: Sam's, Aroha's, and everyone else's."""
        self.m["jobs"] = nightlit(rimmed(M.china("china.new", old=0.0)))
        ch = dark(self.m["jobs"].m)
        n = self.n = COUNT - 1
        self.j = np.arange(1, COUNT)
        rng = np.random.default_rng(21)
        # Whose they are: nobody twice in a row, and not Aroha near her own.
        order = np.concatenate([rng.permutation(np.arange(1, 32)) for _ in range(4)])[:n]
        self.tid = order.astype(float)
        # (The end of the loop comes right before its beginning: who stands there has a name that nobody has over there.)
        for k, i in ((93, 35), (94, 41), (95, 34), (96, 48), (98, 43), (99, 42)):
            self.tid[k - 1] = i
        # A year on it is other people's turn (see `year_turn`): nobody who stood there before stands there still.
        k = base_s(137.0) + self.places(137.0)[0] * PITCH
        arc = np.mod(k - s_at(12.0), LOOP)
        self.seen_turn = arc < 23.8                    # from the left of the wide picture to the end of the bend
        self.turn_t = np.where(self.seen_turn, 136.55 + arc / 11.0, 137.0)
        new = np.setdiff1d(np.arange(1, 32), self.tid[self.seen_turn])
        self.tid2 = self.tid.copy()
        self.tid2[self.seen_turn] = np.random.default_rng(4).permutation(new)[: self.seen_turn.sum()]
        self.ttone = 0.45 + 0.5 * rng.random(n)
        self.line = L.Copies("nl.jobs", TL.mesh("job", [ch]), n, self.c)
        if self.tiles:
            rim = dark(M.amber("nl.amber", self.RIM), "FRONT")
            self.rim = next(n for n in rim.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
            self.sam = self.add("sam", TL.sam_mesh(self.sam_mat(), "nl.sam", rim))
            TL.not_itself(self.sam)                 # (its amber edge is no lamp for its own face)
            self.aroha = self.add("aroha", TL.mesh("aroha", [self.aroha_mat()]))

    CLEARED, REFILLED, HERS = 107.0, 117.25, 126.0
    RIM = 1.3                                       # the light in Sam's amber edge

    def places(self, t):
        """
        Which place on the line each tile has, and which of them are not there. Everyone keeps his own, but for
        three, and these change it only where nobody sees them: one goes to Sam's when Sam goes on ahead; one
        leaves the place Aroha will come back to, and later has the one she left; and one is there for Aroha,
        once she is long out of the picture. (Their first places: AHEAD, HOME, and hers, 1.)
        """
        J, gone = self.j.astype(float), np.zeros(self.n, bool)
        if t >= SKIP:
            J[AHEAD - 1] = 0
        k = HOME % COUNT - 1
        gone[k] = self.CLEARED <= t < self.REFILLED
        if t >= self.REFILLED:
            J[k] = 1
        gone[0] = t < self.HERS
        if t >= self.HERS:
            J[0] = HOME % COUNT
        return J, gone

    def _face(self, m, cream=None):
        """The clay and glaze every tile has. (Sam's comes out of the old half a little creamier.)"""
        c, r, gl = M._china(m, 1.0)
        return c if cream is None else m.mix(cream, c, (0.86, 0.80, 0.69)), r, gl

    def sam_mat(self):
        """Name and job as before; the foot of the face changes: in the phone's doorway from its leading edge back, everywhere else from the first letter to the last."""
        m = self.lit("sam")
        c, r, gl = self._face(m, m.value("cream", 0.0))
        u, v, _ = m.xyz(m.coord("UV"))
        a, b = PN.FOOT
        v1, v0 = 1 - a / 711, 1 - b / 711
        foot = m.mul(m.step(v, v0, 0.001), m.step(v1, v, 0.001))
        n = len(PN.FACES)
        q = m.math("DIVIDE", m.sub(v, v0), v1 - v0)
        q = m.ramp(q, 0.006, 0.994)
        img = os.path.join(NEW, "sam-foot.png")

        def strip(key):
            i = m.value(key, 0.0)
            vv = m.math("DIVIDE", m.add(m.sub(n - 1, i), q), n)
            return m.sub(1.0, m.image(img, m.vec(u, vv, 0), data=True, ext="EXTEND"))

        wipe = m.value("wipe", 0.0)                 # 0 the old words, 1 the new ones
        hand = m.value("hand", 0.0)                 # 0 the doorway it goes through changes them, 1 they are written
        edge = m.mixf(hand, m.sub(1.03, m.mul(wipe, 1.06)), m.sub(m.mul(wipe, 1.06), 0.03))
        new = m.mixf(hand, m.step(u, edge, 0.006), m.step(edge, u, 0.006))
        ink = m.mixf(new, strip("was"), strip("now"))
        head = m.sub(1.0, m.image(os.path.join(TEX, "sam-job.png"), m.coord("UV"), data=True, ext="EXTEND"))
        ink = m.mixf(foot, head, ink)
        tick = m.mul(m.mul(foot, m.step(0.158, u, 0.001)), m.mixf(new, m.value("wastick"), m.value("nowtick")))
        g = m.node("ShaderNodeTexCoord")
        face = m.ramp(m.xyz(g.outputs["Normal"])[1], 1, 0, -0.9, -0.6)
        ink = m.mul(ink, face)
        spark = m.mul(m.mul(m.mul(foot, face), m.ramp(m.abs(m.sub(u, edge)), 1, 0, 0.0, 0.012)), m.ramp(m.abs(m.sub(wipe, 0.5)), 1, 0, 0.44, 0.5))
        col = m.mix(m.mul(tick, 1.0), (0.012, 0.011, 0.012), (0.035, 0.004, 0.62))
        m.bsdf(m.mix(spark, m.mix(m.mul(ink, 0.95), c, col), DEEP), r, coat=0.6, coat_rough=0.07, coat_normal=gl, normal=m.bump(m.sub(1.0, ink), 0.25, 0.002), emit=INDIGO, emit_strength=m.mul(spark, 1.15))
        return dark(nightlit(m).done())

    def aroha_mat(self):
        """
        Her name, and under it what is so just now: by day the job, as on everyone's; in the night what she
        asks, lit from within; and in the morning, at its foot, that a person has answered it.
        """
        m = self.lit("aroha")
        c, r, gl = self._face(m)
        art = lambda f: m.sub(1.0, m.image(os.path.join(NEW, f + ".png"), m.coord("UV"), data=True, ext="EXTEND"))
        g = m.node("ShaderNodeTexCoord")
        face = m.ramp(m.xyz(g.outputs["Normal"])[1], 1, 0, -0.9, -0.6)
        u, v, _ = m.xyz(m.coord("UV"))
        name, foot = m.step(v, 1 - PN.HER_LINES / 711, 0.001), m.step(1 - PN.HER_FOOT / 711, v, 0.001)
        # (Written from its first word to its last, as a hand would.)
        wipe = m.value("wipe", 0.0)
        edge = m.sub(m.mul(wipe, 1.06), 0.03)
        new = m.mul(foot, m.step(edge, u, 0.006))
        day = art("aroha-day")
        under = m.big(m.mul(day, m.value("day", 1.0)), m.mul(m.mixf(new, art("aroha"), art("aroha-done")), m.value("asked", 0.0)))
        ink = m.mul(m.mixf(name, under, day), face)
        tick = m.mul(new, m.step(0.158, u, 0.001))
        spark = m.mul(m.mul(m.mul(foot, face), m.ramp(m.abs(m.sub(u, edge)), 1, 0, 0.0, 0.012)), m.ramp(m.abs(m.sub(wipe, 0.5)), 1, 0, 0.44, 0.5))
        # (In the dark her question lights up, as a phone does when a message comes in the night.)
        glow = m.mul(m.mul(m.value("lamp", 0.0), face), m.sub(1.0, m.mul(ink, 0.94)))
        col = m.mix(tick, (0.012, 0.011, 0.012), (0.035, 0.004, 0.62))
        m.bsdf(m.mix(spark, m.mix(m.mul(ink, 0.95), c, col), DEEP), r, coat=0.55, coat_rough=0.08, coat_normal=gl,
               emit=m.mix(spark, (1.0, 0.90, 0.76), INDIGO), emit_strength=m.add(m.mul(spark, 1.15), glow))
        return dark(rimmed(m.done()).m)

    # ------------------------------------------------------------------
    # moving
    # ------------------------------------------------------------------
    def show(self, on):
        self.c.hide_render = not on
        self.c.hide_viewport = not on

    def lift(self, x):
        """How far up (0..1) the band is over a place x, for the rise's own number."""
        a = (_late(_down(x) + 0.52, 93.02, 0.5) - B["rise"][0]) / (B["rise"][1] - B["rise"][0])
        u = np.clip((self.k - a) / 0.30, 0, 1)
        return u * u * u * (u * (6 * u - 15) + 10)

    REST = FLOOR - BAND_W / 2 - 0.03                # the band's middle, asleep: on edge in its slot

    def carried(self, x):
        """The band over a place x: its middle's height, and how it is turned (-90 degrees on edge, 0 flat)."""
        z = L.lerp(self.REST, TOP - BAND_H / 2, self.lift(x))
        return z, -math.pi / 2 * (1 - L.smoothstep(z, 1.30, TOP - BAND_H / 2 - 0.05))

    def come(self, x, t):
        """0..1: how far the floor has opened at a place x (the slot parts, the plates grow, the names come up)."""
        u = np.clip((t - opens(x)) / 0.50, 0, 1)
        return u * u * u * (u * (6 * u - 15) + 10)

    def rise(self, k, t=1e9):
        """
        0..1. The jobs lie in the floor, print up, a hair from a long slot. Out
        of the slot comes the band, on edge, like a blade; it lifts from the
        middle of the hall outwards, and as it goes up it turns flat, so every
        job it takes with it stands up. The slot closes under it. Meanwhile
        the glass comes up through its own slots, the phone last and tallest;
        each goes a finger past its seat and drops on to it. Then the light
        runs out along the thread.
        """
        k = float(np.clip(k, 0, 1))
        came = self.come(self.bx, t)
        whole = bool(came.min() >= 1)
        if self.k == k and self.whole and whole:
            return
        self.k, self.whole = k, whole
        for e, x in self.plates:
            v = max(1e-3, float(self.come(x, t)))
            e.scale = (v, v, 1)
        z, a = self.carried(self.bx)
        left = np.stack([-np.sin(self.bh), np.cos(self.bh)], 1)
        c, sn = np.cos(a)[:, None], np.sin(a)[:, None]
        for o, q in ((self.bando, self.bandq), (self.threado, self.threadq)):
            u, v = q[None, :, 0], q[None, :, 1] + BAND_H / 2
            l2, v2 = u * c - v * sn, u * sn + v * c
            A = np.empty((len(z), q.shape[0], 3), np.float32)
            A[:, :, :2] = self.xy[:, None] + left[:, None] * l2[:, :, None]
            A[:, :, 2] = z[:, None] + v2
            o.data.vertices.foreach_set("co", A.ravel())
            o.data.update()
        # Its slot closes once it is well clear.
        shut = np.maximum(L.smoothstep(z, 1.7, 3.0), 1 - np.clip((came - 0.35) / 0.65, 0, 1))
        for o, V, n, sgn in self.lips:
            A = V.copy()
            A[:, :2] -= np.repeat(left * (sgn * 0.0455 * shut)[:, None], n, 0)
            A[:, 2] -= np.repeat(0.018 * (1 - np.clip(came / 0.35, 0, 1)), n)       # (at first they are under the floor)
            o.data.vertices.foreach_set("co", A.astype(np.float32).ravel())
            o.data.update()
        A = self.slotv.copy()
        n = len(A) // len(z)
        mid = np.repeat(self.xy, n, 0)
        A[:, :2] = mid + (A[:, :2] - mid) * np.repeat(1 - shut, n)[:, None]
        A[:, 2] -= np.repeat(0.02 * (shut > 0.995), n)
        self.slot.data.vertices.foreach_set("co", A.astype(np.float32).ravel())
        self.slot.data.update()
        self.slot.hide_render = bool(shut.min() > 0.999)
        # The fins, under it.
        z, a = self.carried(self.fp[:, 0])
        under = z - np.abs(np.sin(a)) * BAND_W / 2 - np.cos(a) * BAND_H / 2
        n = len(self.fp)
        q = L.quat_axis(np.tile([0, 0, 1.0], (n, 1)), self.fh)
        at = lambda zz: np.stack([self.fp[:, 0], self.fp[:, 1], zz], 1)
        self.fins.set(pos=at(under - self.finh - 0.004), rot=q)
        self.pads.set(pos=at(under - 0.003), rot=q)
        size = np.repeat(np.maximum(1e-3, self.come(self.fp[:, 0], t))[:, None], 3, 1)
        self.feet.set(pos=at(np.full(n, FLOOR + 0.0)), rot=q, size=size)
        self.gaps.set(pos=at(np.full(n, FLOOR + 0.0245)), rot=q, size=size)
        # The stations: up, a finger past, and down on to their seats.
        self.seat = {}
        for name, (e, z0, deep, a, b) in self.up.items():
            u = np.clip((k - a) / (b - a), 0, 1)
            w = np.clip(u / 0.90, 0, 1)
            up = float(w ** 3 * (w * (6 * w - 15) + 10))
            past = 0.022 * float(np.sin(np.pi * np.clip((u - 0.78) / 0.22, 0, 1)) ** 1.5)
            e.location.z = z0 - deep * (1 - up) + past
            self.seat[name] = float(u)
        for o, sgn, x, ln, name in self.shut:
            u = float(L.smoothstep(k, self.up[name][4] - 0.015, self.up[name][4] + 0.085))
            o.location = (sgn * (x + ln * 0.985 * (1 - u)), 0, 0.0485)
        self.m["thread"].set(on=1.1 * float(L.smoothstep(k, 0.84, 1.0)))
        self.wake = float(L.smoothstep(k, 0.90, 0.985))

    def words(self, t):
        """What Sam's tile says: the old words, the new ones, how far they have changed, and whether they are written (or changed by the doorway)."""
        F = PN.FACES.index
        door = PHONE_X - 0.21
        # ("Paid" is written as the invoice's own mark fills: not before it, and quickly, for the tile is about to leave the picture.)
        steps = [("sent", None, 0), ("wed", B["pick"] + 0.15, 0.42), ("accepted", B["stamp"][1] + 0.1, 0.42), ("paid", B["stamp"][2] + 0.03, 0.34), ("stars", B["thanks"], 0.42), ("booked", B["booked"], 0.42)]
        was, now, w = "time", "time", 1.0
        for key, at, long in steps:
            if at is None:
                # The doorway changes them as the tile goes through, a letter at a time.
                x = float(sam_at(t)[0][0])
                k = np.clip((x + TL.W / 2 - door) / TL.W, 0, 1)
            else:
                k = float(L.smoothstep(t, at, at + long))
            if k > 0:
                was, now, w = now, key, float(k)
        ticks = lambda s: 1.0 if s in ("sent", "wed", "accepted", "paid", "booked") else 0.0
        return F(was), F(now), w, ticks(was), ticks(now), float(now not in ("time", "sent"))

    def pose(self, t, rise=None):
        """Everything, for the moment t. (`rise` overrides how far up it all is.)"""
        t = float(t)
        g = self.gain
        a, b = B["rise"]
        self.rise((t - a) / (b - a) if rise is None else rise, t if rise is None else 1e9)
        night = float(night_at(t))
        wake = self.wake
        ss = lambda x0, x1: float(L.smoothstep(t, x0, x1))
        m = self.m

        # (As the lamp goes out at six, the boards go out with it.)
        own = OWN * (1 - 0.95 * ss(149.98, 151.5))
        # Violet light. In full daylight it takes less of it to read as #5B3DF0, the
        # brand's own; by night and in the evening it gives all it has.
        v = g * L.lerp(L.K("violet", 0.72), 1.0, max(night, ss(150.9, 154.2)))

        # --- light in the glass ------------------------------------------------
        for q in ("say", "say2", "say2.going", "say2.coming"):
            m[q].set(time=t * 0.17)
        late = math.exp(-(((t - B["late"] - 0.35) / 0.42) ** 2))       # one slow swell
        m["thread"].set(glow=v * (1.05 - 0.40 * night), late=1.6 * late)
        pressed = math.exp(-((t - self.t_door) / 0.42) ** 2)
        there_ = 1.0 if t >= B["page"] else 0.0
        m["page"].set(glow=g * wake * (1.38 - 1.26 * night), open=there_, spin=((math.floor(t * 10) - 4) / 12) * 2 * math.pi)     # (the way a clock goes; less four: at 99.2 s it stands as it did when it still ran backwards)
        m["button"].set(open=there_, blank=g * wake * 1.38, glow=v * wake * (0.90 + 0.22 * pressed - 0.70 * night), label=g * wake * (1.55 - 1.30 * night))
        m["tunnel"].set(glow=v * wake * (0.95 + 0.25 * pressed - 0.68 * night))
        m["back"].set(glow=v * wake * (0.42 + 0.20 * pressed - 0.28 * night))
        self.btn.location.y = self.btn_y + 0.022 * pressed

        # --- the assistant -----------------------------------------------------
        r = B["reply"]
        go = ss(B["times"], B["times"] + 0.90)       # dots -> pills
        sink = ss(113.35, 113.85)
        br = [(0.5 + 0.5 * math.sin(2 * math.pi * (t / 1.30 - i * 0.16))) ** 1.5 for i in range(3)]
        lv = [0.42 + 0.66 * v for v in br]
        rv = [1 + 0.12 * (v - 0.5) for v in br]
        there = [ss(B["think"] - 0.40 + 0.13 * i, B["think"] + 0.10 + 0.13 * i) for i in range(3)]
        pick = ss(B["pick"], B["pick"] + 0.36)
        z0 = self.say_area[1]
        if t < 113.9:
            wide = [ss(B["times"] + 0.18 + 0.07 * i, B["times"] + 0.86 + 0.07 * i) for i in range(3)]
            open_ = [ss(B["times"] + 0.62 + 0.07 * i, B["times"] + 1.12 + 0.07 * i) for i in range(3)]
            # (They share one length: the middle one's. Their heights and openings are their own.)
            rad = [L.lerp(0.125 * L.lerp(rv[i], 1, go) * there[i], PN.PILL_H / 2, wide[i]) for i in range(3)]
            left = [1.0 if o <= 0 else q * (1 - o) for o, q in zip(open_, rad)]
            on = [1.0 if q > 0.001 and o < 1 else 0.0 for o, q in zip(open_, rad)]
            if t >= B["pick"]:
                left[1], on[1] = 1.0, 1.0 - sink          # (the time Sam picked goes as one piece, with the rest)
            m["say"].set(cz=L.lerp(z0 + 1.06, z0 + PN.PILL_Z, go), gap=L.lerp(0.50, PN.PILLS[2][0], go), half=L.lerp(0.0, PN.PILLS[0][1] / 2 - PN.PILL_H / 2, wide[1]), r=1.0,
                         soft=L.lerp(0.008, 0.0014, go), ring=(1 - sink) if t >= B["times"] + 0.62 else 0.0, labels=ss(B["times"] + 0.92, B["times"] + 1.30) * (1 - sink), tap=9.0 if t < B["pick"] else 0.95 * pick,
                         p0=on[0], p1=on[1], p2=on[2], h0=left[0], h1=left[1], h2=left[2], l0=L.lerp(lv[0], 1, go), l1=L.lerp(lv[1], 1, go), l2=L.lerp(lv[2], 1, go),
                         r0=rad[0], r1=rad[1], r2=rad[2])
        else:
            # (It is awake: the same three lights in the dark while it thinks over what she asks, where its answer then stands.)
            on = [ss(113.92 + 0.11 * i, 114.28 + 0.11 * i) * (1 - ss(B["answer"] - 0.22 + 0.06 * i, B["answer"] + 0.04 + 0.06 * i)) for i in range(3)]
            m["say"].set(cz=z0 + 0.60, gap=0.50, half=0.0, r=1.0, soft=0.008, ring=0.0, labels=0.0, tap=9.0, p0=on[0] > 0.004, p1=on[1] > 0.004, p2=on[2] > 0.004, h0=1.0, h1=1.0, h2=1.0, l0=lv[0], l1=lv[1], l2=lv[2],
                         r0=0.125 * rv[0] * on[0], r1=0.125 * rv[1] * on[1], r2=0.125 * rv[2] * on[2])
        hum = there[1] * (1 - go)
        m["say"].set(reply=t - r, reply_out=sink, night=t - B["answer"], night_out=ss(117.25, 117.75), evening=t - B["evening"],
                     white=g * wake * (own + (L.K("say.night", 1.35) - own) * night + L.K("six", 0.42) * ss(B["evening"] - 0.25, B["evening"] + 0.25)),
                     bright=v * (1.0 + 0.25 * night), rim=v * wake * (1.0 + 0.12 * hum - 0.45 * night + 0.60 * late), edge=0.36 - 0.12 * hum - 0.10 * late)
        # --- the shelf ----------------------------------------------------------
        if self.k >= 1:
            self.shelf_e.location.z = -tray(t)
        lit = ss(OFF - 0.2, OFF + 0.9) * (1 - ss(B["night"][1] + 0.4, B["night"][1] + 1.6))
        m["foryou"].set(glow=g * lit * 1.9)
        m["shelfthread"].set(glow=g * lit * 1.6)
        self.shelf_light.data.energy = 5.5 * g * lit
        self.shelf_light.hide_render = lit < 0.002

        # --- the platform --------------------------------------------------------
        top = self.sheet_box[2]
        for key, a0, b0 in zip(("booking", "quote", "invoice"), B["fill"], B["stamp"]):
            u = max(0.0, t - a0)
            fall = 2.15 * (u - 0.22 * (1 - math.exp(-u / 0.22)))
            m[key].set(line=top + 0.03 - fall if u > 0 else 9.0, badge=ss(b0, b0 + 0.32), bright=1.0, glow=v, white=g * wake * (own + (0.01 - own) * night))

        # The button. (It is only there from the night on until the last sheet is done.)
        up = float(_s5(t, 116.4, 117.6) * (1 - _s5(t, 132.0, 133.2)))
        self.send_e.location.z = -1.25 * (1 - up)
        for o in self.send_e.children:
            o.hide_render = up <= 0
        u = t - B["send"]
        press = math.exp(-((u / 0.10) ** 2))
        self.send_btn.location = BTN["c"] - BTN["out"] * (0.0045 * press)
        m["send"].set(glow=v * 0.90, label=g * 1.55, fly=ss(B["send"] + 0.10, B["send"] + 0.40), tick=ss(B["stamp"][1] + 0.12, B["stamp"][1] + 0.42))
        # --- the follow-up -------------------------------------------------------
        r = B["review"]
        y0 = B["year"][0]
        wipe = lambda t0: float(np.clip((t - t0) / 0.34, 0, 1))
        # It thinks before it asks. (And so it is found a year on, as it comes back into the picture: a message is on its way.)
        a, b = B["remind"], B["booked"]
        dots = [(ss(r - 1.75 + 0.11 * i, r - 1.40 + 0.11 * i) * (1 - ss(r - 0.42 + 0.07 * i, r - 0.10 + 0.07 * i))) if t < 137.5 else 1 - ss(a - 0.26 + 0.07 * i, a + 0.04 + 0.07 * i) for i in range(3)]
        gone = wipe(y0 + 1.90)                                     # (out of the picture from 136.7 to 138.8)
        now = dict(review=t - r, review_out=gone, year=t - a, year_out=0.0, ring=ss(a + 0.74, a + 0.98), labels=ss(a + 0.80, a + 1.04), tap=1.30 * ss(b, b + 0.36) if t >= b else -1.0, white=g * wake * (own + (0.30 - own) * night), bright=v, rim=v * wake, edge=0.36 - 0.10 * dots[1],
                      p0=dots[0] > 0.004, p1=dots[1] > 0.004, p2=dots[2] > 0.004, l0=lv[0], l1=lv[1], l2=lv[2], r0=rv[0] * dots[0], r1=rv[1] * dots[1], r2=rv[2] * dots[2])
        x0, _, w, _ = self.say2_area
        for q in ("say2", "say2.going", "say2.coming"):
            m[q].set(**now)
        for q in ("say2.going", "say2.coming", "clear.going", "clear.coming", "gold.going", "goldedge.going"):
            m[q].set(line=x0 + w * (1.08 * gone - 0.035))         # (where `_words` has a letter half gone)
        m["starback"].set(white=g * wake * (own + (0.30 - own) * night))
        going = 0 < gone < 1
        k = 0 if t < SAY2_ON else 1 if gone < 1 else 2               # (see `bubble2`)
        self.say2_e.rotation_euler = (0, 0, -SAY2_TURN if k else 0.0)
        for i, q in enumerate(self.say2_is):
            for o in q:
                o.hide_render = i != k or going
        for o in self.say2_wipe:
            o.hide_render = not going
        for i, (o, q) in enumerate(zip(self.stars, self.stars_wipe)):
            o.hide_render, q.hide_render = k == 2 or going, not going
            u = t - B["stars"][i]                                     # (given one by one)
            o.location = q.location = (self.star_x[i], self.star_y - 0.15 * math.sin(math.pi * min(1.0, max(0.0, u) / 0.40)), self.star_z)
            o.rotation_euler = q.rotation_euler = (0, 0, math.pi * (1 + self.turned(u)))
        # The three sheets are done: back down where they came from, while we are at the bend.
        if self.k >= 1:
            w = float(np.clip((t - 133.0) / 2.2, 0, 1))
            for q in ("booking", "quote", "invoice"):
                e, z0, deep = self.up[q][:3]
                e.location.z = z0 - deep * w ** 3 * (w * (6 * w - 15) + 10)

        # --- the jobs --------------------------------------------------------------
        if not self.tiles:
            return
        J, gone = self.places(t)
        p, h = ribbon(base_s(t) + J * PITCH)
        P, Q = self.stand(p, h)
        size = np.where(gone, 0.0, 1.0)[:, None] * np.ones(3)
        who, w = self.year_turn(t)
        if w is not None:
            Q = L.quat_mul(Q, L.quat_axis(np.tile([0, 0, 1.0], (self.n, 1)), 2 * math.pi * w))
        # Aroha's: next to Sam's on the line; on the tray; and then in the place that was kept for her.
        AP, AQ = her_at(t), np.array([1.0, 0, 0, 0])
        if AP is None:
            p, h = ribbon(np.array([base_s(t) + (1 if t <= OFF else HOME) * PITCH]))
            AP, AQ = (q[0] for q in self.stand(p, h))
        c = self.come(P[:, 0], t)
        P[:, 2] -= 0.016 * (1 - np.clip(c / 0.4, 0, 1))           # (a blank tile of the floor, until its name comes up)
        self.line.set(pos=P, rot=Q, size=size, id=who + 0.45 * (1 - np.clip((c - 0.25) / 0.75, 0, 1)), tone=self.ttone, glow=np.zeros(self.n))
        over = L.K("night.jobs", 0.24) * night
        m["jobs"].set(warm=ss(150.9, 154.2), night=over)        # as the great door opens; and under the answer, in the night
        a, b = B["asked"]
        m["aroha"].set(day=1 - ss(a - 0.34, a - 0.04), asked=ss(a, a + 0.30), lamp=ASKED * ss(a, b) * (1 - ss(116.9, 118.2)), wipe=ss(B["card"], B["card"] + 0.28))
        self.aroha.hide_render = t >= self.HERS
        self.aroha.location = AP
        self.aroha.rotation_mode = "QUATERNION"
        self.aroha.rotation_quaternion = AQ
        p, h = ribbon(np.array([sam_s(t)]))
        P, Q = self.stand(p, h)
        self.sam.location = P[0]
        self.rim.default_value = self.RIM * (1 - 0.85 * night)      # (at 3:12am it goes down with the light, to an ember: the night is Aroha's)
        self.sam.hide_render = 89 < t < 95.4            # (it is still in the wind)
        self.sam.rotation_mode = "QUATERNION"
        self.sam.rotation_quaternion = Q[0]
        i, j, w, q0, q1, hand = self.words(t)
        m["sam"].set(was=i, now=j, wipe=w, hand=hand, wastick=q0, nowtick=q1, cream=0.55 * (1 - ss(95.6, 98.4)), night=over)

    def settle(self, u):
        """Up fast, a little past, and down on to its seat: something with weight."""
        if u <= 0:
            return 0.0
        a = 0.40
        if u < a:
            w = u / a
            return 1.045 * (1 - (1 - w) ** 2.6)
        v = u - a
        # It drops the last of it and stops, with one small knock.
        d = 0.045 * max(0.0, 1 - (v / 0.13) ** 2) if v < 0.13 else 0.010 * math.sin(min(1, (v - 0.13) / 0.12) * math.pi)
        return 1.0 + d

    def year_turn(self, t):
        """
        The year of everyone else: a wave goes down the line, each tile turns once round itself and comes
        back with another name. Returns whose each is, and how far round it has gone (None: nobody turns).
        """
        T, D = self.turn_t, 0.58
        if t <= T.min():
            return self.tid, None
        who = np.where(t > T + np.where(self.seen_turn, D / 2, 0.0), self.tid2, self.tid)
        u = np.clip((t - T) / D, 0, 1) * self.seen_turn
        e = u * u * u * (u * (6 * u - 15) + 10)
        return who, (e if ((e > 0) & (e < 1)).any() else None)

    def stand(self, p, h):
        """Jobs over the band, whichever way it is turned; until it reaches them they lie in the floor."""
        z, a = self.carried(p[:, 0])
        d = BAND_H / 2 + GAP + TL.H / 2
        P = p.copy()
        out = -np.sin(a) * d
        P[:, 0] -= np.sin(h) * out
        P[:, 1] += np.cos(h) * out
        lie = FLOOR + 0.0085 - TL.D / 2                 # (proud of its neighbours, which lie a hair askew)
        u = (z + d * np.cos(a) - lie) / 0.022
        P[:, 2] = lie + 0.022 * np.logaddexp(0.0, u)
        q = L.quat_mul(L.quat_axis(np.tile([0, 0, 1.0], (len(p), 1)), h), L.quat_axis(np.tile([1.0, 0, 0], (len(p), 1)), a))
        return P, q


def M_black():
    m = bpy.data.materials.get("nl.blackglass")
    return m or L.flat("nl.blackglass", (0.004, 0.004, 0.005), 0.4, coat=1.0, coat_rough=0.0, spec=0.0)


def _areas():
    """World corners of each station (front face, then back), for hovering."""
    out = {}

    def box(name, x0, x1, y0, y1, z0, z1):
        out[name] = [(x, y, z) for y in (y0, y1) for z in (z0, z1) for x in (x0, x1)]

    box("site", PHONE_X - 0.25, PHONE_X + 0.21, LINE_Y - 2.7, LINE_Y + 2.7, FLOOR, FLOOR + 11.02)
    box("reply", SAY_X - 2.8, SAY_X + 2.8, SAY_Y - 0.17, SAY_Y + 0.17, 3.86, 6.68)
    box("shelf", SHELF_X - 0.58, SHELF_X + 0.58, SHELF_Y - 0.35, SHELF_Y + 0.33, 3.12, 3.90)
    for k, x in zip(("booking", "quote", "invoice"), SHEET_X):
        box(k, x - 1.45, x + 1.45, SHEET_Y - 0.03, SHEET_Y + 0.03, 3.4, 6.76)
    box("followup", -1.81, 1.81, -0.30, 0.10, 3.88, 7.02)
    c, s = math.cos(SAY2_TURN), math.sin(SAY2_TURN)
    out["followup"] = [(SAY2_X + c * x + s * y, SAY2_Y - s * x + c * y, z) for x, y, z in out["followup"]]
    return out


AREAS = _areas()
