"""THE OLD LINE, as cast iron, black enamel, brass and ivory: a phone sunk in
the quay, an in-tray with a cage for its pile, three presses, a belt that ends
in the air, a wheel taller than the person who turns it, and what hangs overhead.

  python old.py <what> <out dir> [look]      (what: phone inbox press end wheel belts over)
"""
import sys, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import Model, T, rounded, PAL
from mathutils import Vector

BEDS = (29, 33, 37)
sm = lambda t: (lambda c: c * c * (3 - 2 * c))(min(1, max(0, t)))
beltA = lambda x: 1.0 + 1.7 * sm((-5 - x) / 9) + 2.15 * sm((x - 9) / 5.6)
beltB = lambda x: 0.5 + 0.5 * sm((x - 18.25) / 2.6)
beltC = lambda x: 1.0 + 1.25 * sm((x - 38.9) / 4.1)
LEANB = 0.86
QUAY = ((12, -0.5, 0, 0, 0, 0, 1), (140, 1.0, 3.4))

# ------------------------------------------------------------------ belts
def frame(k, x0, x1, y, legs, ends=(False, False)):
    """A length of belt: two channel rails, a brass line, rollers, cast trestles."""
    n = max(2, int((x1 - x0) / 0.42)); xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    path = [(x, y(x), 0) for x in xs]
    ch = [(0, .035), (.051, .035), (.058, .028), (.058, .006), (.022, -.004), (.022, -.15), (.058, -.16), (.058, -.183), (.051, -.19), (0, -.19)]
    for s in (1, -1):
        k.sweep("black", path, [((.352 + a) * s, b) for a, b in (ch if s > 0 else ch[::-1])])
        k.sweep("brass", path, [((.4102 + a) * s, b) for a, b in ((0, .03), (.005, .027), (.005, .014), (0, .011))])
        x = math.ceil(x0)
        while x < x1 - .1:
            if s > 0: k.bolt("brass", (x, y(x) - .078, .374), r=.026, h=.02)
            x += 1
    # The belt coming back underneath, slack.
    k.sweep("rubber", [(x, y(x) - .3 - .035 * math.sin((x - x0) * 2.4) ** 2, 0) for x in xs], [(-.3, .008), (.3, .008), (.3, -.008), (-.3, -.008)])
    for x in legs: trestle(k, x, y(x) - .19)
    for on, x in ((ends[0], x0), (ends[1], x1)):
        if on:
            k.rod("steel", .088, .69, T(x, y(x) - .09, -.345, rx=math.pi / 2), 28)
            for z in (.415, -.45): k.lathe("brass", [(0, -.0), (.062, 0), (.062, .02), (.03, .034), (0, .036)], T(x, y(x) - .09, z, rx=math.pi / 2), 24)

def trestle(k, x, h):
    """A cast-iron leg: splayed, waisted, footed."""
    w = .33 + min(.34, h * .13)
    for s in (1, -1):
        a, b = (x, h, .375 * s), (x, .03, w * s)
        k.beam("iron", b, a, .10, .05, .008, up=(0, 0, 1), taper=(.72, .9), cell=.7)
        k.beam("iron", (x, .03, w * s), (x, h, .375 * s), .028, .12, .006, up=(0, 0, 1), taper=(1, .7), cell=.7)
        k.box("iron", .26, .035, .2, T(x, .018, w * s + .01 * s), .008)
        for dx in (-.09, .09): k.bolt("steel", (x + dx, .036, (w + .055) * s), (0, 1, 0), .016, .014)
    if h > .5:
        y = min(.42, h * .42); z = .375 + (w - .375) * (1 - y / h)
        k.beam("iron", (x, y, -z), (x, y, z), .05, .05, .008, up=(0, 1, 0))
    if h > 1.7:
        for s in (1, -1): k.between("iron", (x, .5, .5 * s), (x, h - .15, -.36 * s), .013, 8)
        k.lathe("brass", [(0, -.03), (.05, -.03), (.05, .03), (0, .03)], T(x, .5 + (h - .65) * .5, 0, rz=math.pi / 2), 16)
    # The arch under the belt.
    k.beam("iron", (x, h - .02, -.38), (x, h - .02, .38), .09, .07, .008, up=(0, 1, 0))

def belts():
    k = Model("belts")
    for x0, x1, y, legs, ends in (
        (-23, 6.62, beltA, [-21, -17.8, -14.6, -11.4, -8.2, -5, -1.9, 1.2, 4.2, 6.2], (0, 1)),
        (7.38, 15.1, beltA, [7.8, 9.9, 12.0, 13.6, 14.9], (1, 1)),
        (18.2, 28.05, beltB, [18.9, 21.0, 23.3, 25.6, 27.6], (1, 1)),
        (38.05, 42.7, beltC, [38.5, 40.2, 41.7], (1, 0)),
    ): frame(k, x0, x1, y, legs, ends)
    return k, [QUAY], dict(eye=(16, 3.2, 8), at=(12, 1.5, 0))

# ------------------------------------------------------------------ the phone
S = 1.72
PW, PH, PT = 1.95 * S, 3.9 * S, .46
# (the doorway, in the page's own frame: faces.ts PAGE.door; its foot stands level with the belt)
def door():
    import json
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "door.json")))
    return [c * S for c in (d["x0"], d["x1"], d["y0"], d["y1"])]
def phoneY():
    return 1.0 - .07 - door()[2]
def phone(new=False):
    k = Model("nphone" if new else "phone")
    x0, x1, y0, y1 = door(); cy = phoneY(); X = 7.0
    M = T(X, cy, 0, ry=-math.pi / 2)
    hole = rounded(x1 - x0 + .1, y1 - y0 + .1, .13, 6, (x0 + x1) / 2, (y0 + y1) / 2)
    r = .47
    body, edge, glass = ("alu", "white", "white") if new else ("titan", "black", "glass")
    k.plate(body, rounded(PW, PH, r, 14, power=2.35), PT - .06, M, .075, 5, holes=[hole[::-1]])
    # A hairline where the frame meets the glass, front and back.
    for s in (1, -1): k.plate(edge if new else glass, rounded(PW - .1, PH - .1, r - .05, 14, power=2.35), .03, M @ T(0, 0, s * (PT / 2 - .017)), .01, 2, holes=[hole[::-1]])
    # The doorway: a lined tunnel.
    lo = rounded(x1 - x0 + .1, y1 - y0 + .1, .13, 6, (x0 + x1) / 2, (y0 + y1) / 2); li = rounded(x1 - x0, y1 - y0, .1, 6, (x0 + x1) / 2, (y0 + y1) / 2)
    k.plate("alu" if new else "brass", lo, PT + .02, M, .006, 1, holes=[li[::-1]])
    # A sill, level with the belt.
    if not new: k.box("brass", .7, .03, .66, T(X, .982, 0), .008)
    # Buttons down the sides, and the bands of its aerials.
    for s, ys in ((1, ((1.35, .5),)), (-1, ((1.75, .24), (1.2, .42), (.62, .42)))):
        for y, h in ys: k.plate(body, rounded(.13, h, .06, 6), .06, M @ T(s * (PW / 2 + .004), y, 0, ry=math.pi / 2), .015, 3)
    for s in (1, -1):
        for y in (-2.3, 2.3): k.box("seam", .012, .03, PT - .055, M @ T(s * (PW / 2 - .002), y, 0), 0)
        # The back's lenses.
    k.plate(body, rounded(1.36, 1.36, .38, 12, power=2.35), .1, M @ T(.72, 2.42, -PT / 2 - .04), .035, 3)
    for lx, ly in ((.42, 2.72), (1.02, 2.12), (.42, 2.12)):
        L = M @ T(lx, ly, -PT / 2 - .085, rx=-math.pi / 2)
        k.lathe(body, [(0, 0), (.25, 0), (.25, .075), (.21, .095), (.2, .06), (0, .06)], L, 40)
        k.lathe("glass", [(.2, .062), (.12, .072), (0, .076)], L, 40)
    if not new:
        # Bolted down years ago: a collar, its bolts, two cables that go under.
        c = rounded(PT + .34, PW + .34, .16, 6); hc = rounded(PT + .02, PW + .02, .1, 6)
        k.plate("iron", c, .06, T(X, .032, 0, rx=-math.pi / 2), .012, 2, holes=[hc[::-1]])
        for z in [(-1.5 + i * .6) for i in range(6)]:
            for s in (1, -1): k.bolt("steel", (X + s * (PT / 2 + .1), .062, z), (0, 1, 0), .034, .03)
        for z, dz in ((-1.86, -.2), (-1.98, -.5)):
            k.tube("rubber", [(X + .05, 2.1 + dz, z + .2), (X + .1, 1.9 + dz, z - .12), (X + .16, .9, z - .2), (X + .3, .25, z - .1), (X + .75, .05, z + .05), (X + 1.7, .045, z + .2), (X + 2.6, .045, z - .05)], .045, 12)
        k.on("shutter", (X, cy, 0))
        n = 8; h = (y1 - y0 + .1) / n
        for i in range(n):
            k.box("steel" if i else "brass", .05, h - .012, x1 - x0 + .06, T(0, y0 - .05 + h * (i + .5), (x0 + x1) / 2), .018, 3)
        k.box("brass", .09, .05, .5, T(-.05, y0 + .07, (x0 + x1) / 2), .015)
    return k, [QUAY] if not new else [((12, -.5, 0, 0, 0, 0, 1), (140, 1, 40))], dict(eye=(-1.5, 2.6, 9.5), at=(7, 2.7, 0))

# ------------------------------------------------------------------ the inbox
def plinth(k, x, w, d, h=.5, z=0, r=.22):
    """A stepped foot, its corners round, a brass line let into it."""
    o = lambda g, rr: [(a, b) for a, b in rounded(w + g, d + g, rr, 8)]
    lay = lambda mat, g, rr, y, t, b=.014: k.plate(mat, o(g, rr), t, T(x, y + t / 2, z, rx=-math.pi / 2), b, 3)
    lay("iron", .16, r + .06, 0, .07); lay("black", 0, r, .07, h - .15, .02); lay("brass", .012, r, h - .08, .018, .004); lay("black", 0, r, h - .062, .062, .02)
def inbox():
    k = Model("inbox"); X = 17
    plinth(k, X, 2.3, 1.8, .36, -.05)
    # The tray: a floor, a low lip, sides that curve up to a tall back.
    k.plate("black", rounded(1.5, 1.24, .1, 6), .06, T(X, .4, -.02, rx=-math.pi / 2), .016, 3)
    for s in (1, -1):
        hi = .95 if s < 0 else 1.15
        prof = [(-.62, 0), (.56, 0), (.58, .1), (.5, .16), (.2, .2), (-.1, .32), (-.34, .6), (-.46, hi), (-.62, hi)]
        k.plate("black", prof, .05, T(X + s * .73, .42, -.02, ry=-math.pi / 2), .014, 2, holes=[])
    k.plate("black", rounded(1.5, 1.05, .1, 6), .05, T(X, .93, -.62), .014, 2)
    k.box("brass", 1.36, .022, .03, T(X, .47, .57), .006)
    # The cage round the pile: four rods, five hoops open to the front, far taller than anyone thought it would need.
    H = 7.6
    for sx in (1, -1):
        for sz in (1, -1):
            h = H if sz < 0 else 1.0
            k.rod("brass", .024, h, T(X + sx * .47, .43, sz * .34 - .02), 16)
            k.lathe("brass", [(0, 0), (.026, .0), (.03, .02), (.055, .05), (.06, .085), (.045, .12), (0, .135)], T(X + sx * .47, .42 + h, sz * .34 - .02), 20)
            k.lathe("brass", [(0, 0), (.07, 0), (.07, .02), (.03, .035), (0, .035)], T(X + sx * .47, .43, sz * .34 - .02), 20)
    for y in (2.0, 3.6, 5.2, 6.8):
        k.tube("brass", [(X - .47, y, .12), (X - .47, y, -.36), (X + .47, y, -.36), (X + .47, y, .12)], .013, 8, 6)
        for s in (1, -1): k.lathe("brass", [(0, -.02), (.026, -.015), (.026, .015), (0, .02)], T(X + s * .47, y, .12), 12)
    # Stays, back to the quay.
    for s in (1, -1): k.between("iron", (X + s * .47, 5.2, -.36), (X + s * 1.5, .02, -1.55), .012, 8)
    for s in (1, -1): k.lathe("iron", [(0, 0), (.09, 0), (.09, .02), (.03, .06), (0, .06)], T(X + s * 1.5, 0, -1.55), 16)
    # The sign's surround, and the arm that holds the number up.
    k.plate("brass", rounded(1.66, .3, .07, 6), .03, T(X, .215, .865), .006, 2)
    k.tube("iron", [(X + .73, .7, -.5), (X + 1.0, 1.4, -.55), (X + 1.18, 2.1, -.3), (X + 1.22, 2.55, .1)], .035, 12, 8)
    k.lathe("red", [(0, -.09), (.4, -.09), (.47, -.05), (.49, 0), (.47, .05), (.4, .085), (0, .085)], T(X + 1.22, 2.62, .2, rx=math.pi / 2), 56)
    return k, [QUAY], dict(eye=(20.5, 2.6, 7.4), at=(17, 1.7, 0))

# ------------------------------------------------------------------ the presses
def press():
    """One press at x = 0 (the page stands three of them on the line)."""
    k = Model("press")
    n = Vector((0, math.sin(LEANB), math.cos(LEANB))); c = Vector((0, 1.3, .02)); up = Vector((0, math.cos(LEANB), -math.sin(LEANB)))
    A = lambda a, u, x=0: c + n * a + up * u + Vector((x, 0, 0))
    M = T(0, 1.3, .02, rx=-LEANB)               # x across, y up the bed, z out of it
    plinth(k, 0, 2.5, 1.9, .42, .05)
    # The body: one casting, swelling from the bed down to the plinth, as an old press is.
    R = []
    for i in range(15):
        t = i / 14; y = .42 + t * .74
        f = (1 - t) ** 2.6
        w, d = 1.02 + .92 * f, .62 + .82 * f
        zc = -.1 * t - .0
        R.append((y, [(a, b + zc) for a, b in rounded(w, d, min(w, d) * .3, 8, power=2.3)][::-1]))
    k.loft("black", R)
    for s in (1, -1): k.lathe("brass", [(.2, 0), (.2, .02), (.16, .03), (0, .03)], T(s * .62, .8, .43, rx=math.pi / 2 - .5), 32) if False else None
    # The bed: a thick plate, a brass edge, two stops, a dial of a gauge at its side.
    k.plate("black", rounded(1.3, .98, .12, 8), .1, M @ T(0, 0, -.095), .02, 3)
    k.plate("brass", rounded(1.316, .996, .124, 8), .02, M @ T(0, 0, -.1), .004, 1)
    k.plate("ivory", rounded(1.1, .8, .07, 8), .012, M @ T(0, 0, -.042), .004, 1)
    for s in (1, -1): k.box("brass", .16, .05, .1, M @ T(s * .2, -.255, -.0), .012)
    # Two columns the stamp rides on, their sockets and caps, the bridge across.
    L0, L1, W = -.34, 2.75, .86
    for s in (1, -1):
        k.between("steel", A(L0, 0, s * W), A(L1, 0, s * W), .05, 24)
        k.lathe("black", [(0, 0), (.15, 0), (.15, .1), (.1, .3), (.085, .34), (0, .34)], T(s * W, *A(-.42, 0)[1:], rx=math.pi / 2 - LEANB), 28)
        k.lathe("brass", [(.05, 0), (.092, 0), (.092, .05), (.05, .06)], T(s * W, *A(-.08, 0)[1:], rx=math.pi / 2 - LEANB), 28)
        k.beam("black", A(-.34, 0, s * W), A(-.34, -.0, s * .5), .3, .2, .03, up=tuple(n))
        k.lathe("brass", [(0, 0), (.085, 0), (.095, .05), (.07, .11), (.03, .15), (0, .155)], T(s * W, *A(L1, 0)[1:], rx=math.pi / 2 - LEANB), 28)
    B0 = [(-W - .16, -.1), (-W - .16, .1), (-W + .16, .15), (0, .2), (W - .16, .15), (W + .16, .1), (W + .16, -.1), (W - .16, -.12), (0, -.15), (-W + .16, -.12)]
    out = []
    for i in range(len(B0)): out.append(B0[len(B0) - 1 - i])
    k.plate("black", out, .16, M @ T(0, 0, L1 - .12), .03, 3)
    # Its screw, and the hand wheel nobody turns any more.
    k.between("steel", A(L1 - .75, 0), A(L1 + .28, 0), .035, 18)
    k.lathe("brass", [(.03, -.1), (.1, -.1), (.12, 0), (.1, .1), (.03, .1)], T(0, *A(L1 - .12, 0)[1:], rx=math.pi / 2 - LEANB), 28)
    ring = [tuple(M @ Vector((.34 * math.cos(a), .34 * math.sin(a), L1 + .22))) for a in [i / 16 * 2 * math.pi for i in range(16)]]
    k.tube("black", ring, .028, 12, 4, closed=True)
    for i in range(4):
        a = i / 4 * 2 * math.pi + .3; k.between("black", M @ Vector((.03 * math.cos(a), .03 * math.sin(a), L1 + .22)), M @ Vector((.34 * math.cos(a), .34 * math.sin(a), L1 + .22)), .015, 10)
    k.lathe("brass", [(0, .3), (.05, .29), (.06, .24), (.05, .18), (0, .17)], T(0, *A(L1, 0)[1:], rx=math.pi / 2 - LEANB), 20)
    # The sign's surround.
    k.plate("brass", rounded(1.86, .34, .08, 6), .03, T(0, .235, 1.005), .006, 2)

    # The stamp itself, along its own y (0 at the rubber's face).
    k.on("stamp")
    k.plate("rubber", rounded(.72, .52, .03, 4), .05, T(0, .025, 0, rx=-math.pi / 2), .006, 1)
    k.plate("brass", rounded(.82, .62, .05, 5), .03, T(0, .064, 0, rx=-math.pi / 2), .006, 2)
    k.plate("black", rounded(.94, .74, .11, 8, power=2.4), .2, T(0, .178, 0, rx=-math.pi / 2), .045, 4)
    k.lathe("brass", [(.24, .275), (.25, .29), (.23, .315), (.15, .33), (.13, .36), (0, .36)], None, 44)
    k.lathe("black", [(.1, .34), (.118, .37), (.098, .46), (.09, .58), (.1, .7), (.135, .84), (.19, .98), (.232, 1.12), (.24, 1.25), (.215, 1.37), (.155, 1.46), (.08, 1.505), (0, 1.515)], None, 52)
    k.lathe("brass", [(.104, .425), (.114, .44), (.104, .455)], None, 40)
    for s in (1, -1):
        k.beam("black", (s * .3, .2, 0), (s * W, .2, 0), .15, .12, .025, up=(0, 0, 1))
        k.lathe("black", [(.052, .02), (.115, .02), (.12, .05), (.12, .35), (.115, .38), (.052, .38)], T(s * W, 0, 0), 30)
        for y in (.0, .38): k.lathe("brass", [(.052, 0), (.1, 0), (.1, .03), (.052, .035)], T(s * W, y, 0), 28)
    return k, [((0, -.5, 0, 0, 0, 0, 1), (30, 1, 3.4))], dict(eye=(-2.2, 2.8, 7.4), at=(0, 1.8, .4))

# ------------------------------------------------------------------ where it ends
def end():
    k = Model("end")
    ch = [(0, .035), (.058, .035), (.058, .006), (.022, -.004), (.022, -.15), (.058, -.16), (.058, -.19), (0, -.19)]
    for s, L, dy, dz in ((1, .74, -.34, .16), (-1, .42, -.12, -.05)):
        path = [(42.7 + .1 * i, beltC(42.7 + .1 * i), 0) for i in range(7)]
        for i in range(1, 9): t = i / 8; path.append((43.3 + L * t, beltC(43.3) + dy * t ** 2.2, dz * t ** 2))
        k.sweep("black", path, [((.352 + a) * s, b) for a, b in (ch if s > 0 else ch[::-1])], bevel=.004)
        k.sweep("brass", path, [((.4102 + a) * s, b) for a, b in ((0, .03), (.005, .027), (.005, .014), (0, .011))])
    k.rod("steel", .088, .69, T(43.36, beltC(43.36) - .09, -.345, rx=math.pi / 2), 28)
    for z in (.415, -.45): k.lathe("brass", [(0, 0), (.062, 0), (.062, .02), (.03, .034), (0, .036)], T(43.36, beltC(43.36) - .09, z, rx=math.pi / 2), 24)
    for x in (42.75, 43.1): k.rod("steel", .04, .66, T(x, beltC(x) - .06, -.33, rx=math.pi / 2), 16)
    # The last leg, on the lip of the quay.
    trestle(k, 43.0, beltC(43.0) - .19)
    # Iron left in the quay's broken edge.
    rng = np.random.default_rng(5)
    for z in np.linspace(-1.6, 1.3, 9):
        a = rng.uniform(.25, .8); y = rng.uniform(-.5, -.14)
        k.tube("iron", [(44.2, y, z), (44.2 + a * .6, y + .01, z + rng.uniform(-.04, .04)), (44.2 + a, y - rng.uniform(.02, .22), z + rng.uniform(-.12, .12))], .014, 8, 5)
    return k, [QUAY], dict(eye=(47, 2.6, 6), at=(43, 1.6, 0))

# ------------------------------------------------------------------ the wheel
WX, WY, WZ, WR = 21.12, 2.28, 2.72, 2.62
def wheel():
    k = Model("wheel")
    # Its two frames, cast, either side; the pit it turns in.
    for dz in (.55, -.55):
        z = WZ + dz
        for s in (1, -1):
            k.beam("iron", (WX + s * 1.15, .05, z), (WX + s * .12, WY - .06, z), .22, .1, .02, up=(0, 0, 1), taper=(.62, 1))
            k.beam("iron", (WX + s * 1.15, .05, z), (WX + s * .12, WY - .06, z), .06, .17, .01, up=(0, 0, 1), taper=(.7, 1))
            k.box("iron", .52, .06, .3, T(WX + s * 1.17, .03, z), .014)
            for q in (-.17, .17): k.bolt("steel", (WX + s * 1.17 + q, .06, z), (0, 1, 0), .03, .03)
        k.beam("iron", (WX - .74, .92, z), (WX + .74, .92, z), .1, .08, .012, up=(0, 0, 1))
        k.lathe("iron", [(0, -.09), (.24, -.09), (.26, -.06), (.26, .06), (.24, .09), (0, .09)], T(WX, WY, z, rx=math.pi / 2), 36)
        k.lathe("brass", [(0, 0), (.13, 0), (.13, .05), (.09, .085), (0, .09)], T(WX, WY, z + (.09 if dz > 0 else -.09), rx=math.pi / 2 if dz > 0 else -math.pi / 2), 32)
    # The leather that takes its turning back to the line.
    y1, z1 = .62, WZ - 1.3
    k.on("turn", (WX, WY, WZ))
    # The rim: a heavy section with a brass tyre let into each side.
    n = 96
    prof = [(-.085, -.12), (.085, -.12), (.1, -.09), (.1, .07), (.075, .1), (-.075, .1), (-.1, .07), (-.1, -.09)]
    ring = [(WR * math.cos(i / n * 2 * math.pi), WR * math.sin(i / n * 2 * math.pi), 0) for i in range(n)]
    import bmesh
    def hoop(mat, r, pr):
        bm = bmesh.new(); rs = []
        for i in range(n):
            a = i / n * 2 * math.pi; rs.append([bm.verts.new(((r + b) * math.cos(a), (r + b) * math.sin(a), z)) for z, b in pr])
        m_ = len(pr)
        for i in range(n):
            for j in range(m_): bm.faces.new((rs[i][j], rs[(i + 1) % n][j], rs[(i + 1) % n][(j + 1) % m_], rs[i][(j + 1) % m_]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); k.add(bm, mat, None, 0)
    hoop("black", WR, prof)
    for s in (1, -1): hoop("brass", WR, [(s * .1, -.035), (s * .106, -.03), (s * .106, .015), (s * .1, .02)])
    hoop("black", WR * .56, [(-.035, -.045), (.035, -.045), (.045, 0), (.035, .045), (-.035, .045), (-.045, 0)])
    # Spokes, turned like a chair's; a handle where each comes through the rim.
    N = 20
    for i in range(N):
        a = i / N * 2 * math.pi
        m = T(0, 0, 0, rz=a - math.pi / 2)
        k.lathe("black", [(.0, .2), (.075, .2), (.062, .34), (.05, .6), (.046, .95), (.06, 1.28), (.07, 1.46), (.06, 1.64), (.044, 1.95), (.04, 2.2), (.055, 2.44), (.06, WR - .1)], m, 20)
        k.lathe("brass", [(.056, .44), (.07, .455), (.07, .475), (.056, .49)], m, 20)
        k.lathe("brass", [(.0, WR + .09), (.055, WR + .09), (.06, WR + .11), (.04, WR + .14), (0, WR + .14)], m, 20)
        # A stub, and a bar across it for two hands.
        k.lathe("black", [(.0, WR + .1), (.042, WR + .1), (.03, WR + .17), (.034, WR + .3), (0, WR + .3)], m, 16)
        k.lathe("black", [(0, -.33), (.02, -.328), (.03, -.31), (.026, -.28), (.024, -.2), (.029, -.1), (.034, -.04), (.034, .04), (.029, .1), (.024, .2), (.026, .28), (.03, .31), (.02, .328), (0, .33)], m @ T(0, WR + .3, 0, rx=math.pi / 2), 16)
        for q in (.29, -.29): k.lathe("brass", [(.024, -.012), (.033, -.01), (.033, .01), (.024, .012)], m @ T(0, WR + .3, q, rx=math.pi / 2), 16)
    k.lathe("black", [(0, -.24), (.24, -.24), (.27, -.2), (.33, -.1), (.35, 0), (.33, .1), (.27, .2), (.24, .24), (0, .24)], T(0, 0, 0, rx=math.pi / 2), 44)
    for s in (1, -1): k.lathe("brass", [(.2, .24), (.2, .262), (.15, .275), (0, .275)], T(0, 0, 0, rx=s * math.pi / 2), 40)
    k.rod("steel", .07, 1.7, T(0, 0, -1.02, rx=math.pi / 2), 24)
    # The pulley on its far end.
    k.lathe("black", [(0, -.09), (.4, -.09), (.42, -.07), (.41, 0), (.42, .07), (.4, .09), (0, .09)], T(0, 0, -.86, rx=math.pi / 2), 44)
    k.on("main")
    # What they stand on: an iron box with a plate on it, and a step up to it.
    for x, w, h in ((24.62, 1.36, .42), (25.62, .62, .21)):
        k.plate("iron", rounded(w, 1.5, .07, 6), .045, T(x, h - .0225, WZ + .02, rx=-math.pi / 2), .008, 2)
        for sx in (1, -1):
            for sz in (1, -1): k.box("iron", .07, h - .04, .07, T(x + sx * (w / 2 - .07), (h - .04) / 2, WZ + .02 + sz * .66), .008)
        for sz in (1, -1): k.beam("iron", (x - w / 2 + .07, h - .09, WZ + .02 + sz * .66), (x + w / 2 - .07, h - .09, WZ + .02 + sz * .66), .03, .09, .006, up=(0, 1, 0))
        k.plate("brass", rounded(w + .012, 1.512, .076, 6), .012, T(x, h - .02, WZ + .02, rx=-math.pi / 2), .002, 1)
        for i in range(int(w / .085) - 1):
            k.box("rubber", .03, .008, 1.3, T(x - w / 2 + .1 + i * .085, h + .003, WZ + .02), .003, 1, cell=0)
    # Leather, from that pulley down to the shaft under the line.
    zb = WZ - .86
    for s in (1, -1): k.beam("leather", (WX + s * .4, WY, zb), (WX + s * .2, .3, zb), .012, .13, .003, up=(0, 0, 1), cell=.2)
    k.lathe("black", [(0, -.08), (.2, -.08), (.2, .08), (0, .08)], T(WX, .3, zb, rx=math.pi / 2), 32)
    k.rod("steel", .04, 1.5, T(WX, .3, zb - 1.42, rx=math.pi / 2), 18)
    k.box("iron", .3, .3, .12, T(WX, .15, zb - .2), .02)
    return k, [((22.6, -.5, .2, 0, 0, 0, 1), (9.2, 1, 4.24)), ((22.6, -.5, 3.7, 0, 0, 0, 1), (9.2, 1, 1.2))], dict(eye=(24.5, 2.2, 11), at=(22.4, 2.1, 2.7), lens=40)

# ------------------------------------------------------------------ overhead
def over():
    k = Model("over")
    y = 3.86
    # The claws' runway: a riveted girder, its hangers.
    for s in (1, -1):
        for yy, h in ((y + .14, .03), (y - .14, .03)): k.box("black", 11.8, h, .1, T(33.7, yy, -.06 + s * .13), .006, cell=.6)
        k.box("black", 11.8, .27, .022, T(33.7, y, -.06 + s * .1), .004, cell=.6)
        x = 28
        while x < 39.6:
            if s > 0: k.bolt("steel", (x, y + .09, .062), r=.02); k.bolt("steel", (x, y - .09, .062), r=.02)
            x += .4
    for x in (28.4, 31.95, 35.5, 39.1):
        for s in (1, -1): k.between("iron", (x, y + .14, -.06 + s * .13), (x, y + 1.1, -.06), .014, 8)
        k.rod("iron", .016, 9, T(x, y + 1.1, -.06), 8)
    # A lamp: a spun shade, white inside, a cage, its cable.
    k.on("lamp")
    k.lathe("black", [(0, .74), (.05, .74), (.06, .7), (.09, .66), (.095, .52), (.13, .47), (.3, .36), (.52, .2), (.66, .04), (.69, .0), (.695, -.03), (.68, -.035)], None, 64)
    k.lathe("ivory", [(.68, -.035), (.65, .02), (.5, .18), (.28, .335), (.1, .42), (0, .425)], None, 64)
    k.lathe("brass", [(.095, .6), (.108, .6), (.108, .63), (.095, .63)], None, 32)
    for i in range(6):
        a = i / 6 * 2 * math.pi; c, s = math.cos(a), math.sin(a)
        k.tube("steel", [(.24 * c, .3, .24 * s), (.27 * c, .1, .27 * s), (.2 * c, -.09, .2 * s), (0, -.14, 0)], .008, 6, 5)
    k.rod("iron", .014, 22, T(0, .7, 0), 8)
    # The claw: a trolley, an arm, a finger.
    k.on("car")
    k.box("black", .56, .26, .44, T(0, -.27, 0), .05, 4); k.box("brass", .568, .02, .448, T(0, -.2, 0), .004)
    for s in (1, -1):
        for z in (.2, -.2): k.lathe("steel", [(0, -.02), (.075, -.02), (.085, 0), (.075, .02), (0, .02)], T(s * .17, .0 - .06, z, rx=math.pi / 2), 24)
    k.on("arm")
    k.rod("steel", .034, 3.2, T(0, .2, 0), 20); k.lathe("brass", [(0, 0), (.09, .01), (.13, .07), (.12, .17), (.055, .25), (0, .25)], T(0, 0, 0), 32)
    k.beam("black", (-.43, .05, 0), (.43, .05, 0), .1, .12, .02, up=(0, 0, 1))
    k.on("finger")
    k.lathe("brass", [(0, -.05), (.04, -.05), (.04, .05), (0, .05)], T(0, 0, 0, rx=math.pi / 2), 20)
    k.beam("black", (0, -.29, 0), (0, .01, 0), .05, .1, .012, up=(0, 0, 1)); k.box("rubber", .06, .15, .17, T(-.012, -.32, 0), .015)
    return k, [], dict(eye=(35, 5.2, 7), at=(33.6, 3.9, 0))

WHAT = dict(phone=phone, inbox=inbox, press=press, end=end, wheel=wheel, belts=belts, over=over)
if __name__ == "__main__":
    what, out = sys.argv[1], sys.argv[2]
    k, ground, cam = WHAT[what]()
    d = k.finish(ground)
    np.savez(f"{out}/{k.name}.npz", **{f"{n}|{a}": v for n, q in d.items() for a, v in q.items()})
    print(k.name, {n: len(q["ao"]) // 3 for n, q in d.items()})
    if len(sys.argv) > 3: k.look(f"{out}/{k.name}.png", **cam)
