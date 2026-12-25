"""THE NEW LINE: white glaze, brushed metal, soft corners. The same phone; a
speech bubble as thick as a pillow; three sheets; a shelf; and where the wheel
stood, a table with a lamp and a chair.

  python new.py <what> <out dir> [look]      (what: nphone bubble sheet shelf desk post)
"""
import sys, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import Model, T, rounded, bmesh
from old import phone, QUAY
from mathutils import Vector
FLOOR = [((0, -.5, 0, 0, 0, 0, 1), (60, 1, 60))]

def pillow(k, mat, outline, t, edge, m, steps=7, soft=None):
    """A thick soft slab: its front and back flat, its rim one round curve."""
    o = np.array(outline); n = len(o)
    d = np.roll(o, -1, 0) - np.roll(o, 1, 0); d /= np.linalg.norm(d, axis=1, keepdims=True); nr = np.stack([d[:, 1], -d[:, 0]], 1)
    e = np.full(n, edge)
    if soft is not None:
        e = np.where(soft(o), edge * .3, edge)
        for _ in range(14): e = (np.roll(e, 1) + e * 2 + np.roll(e, -1)) / 4
    bm = bmesh.new(); R = []
    for i in range(2 * steps + 1):
        a = math.pi * (i / (2 * steps)) - math.pi / 2
        z = t / 2 * math.sin(a)
        R.append([bm.verts.new((*(p - q * g * (1 - math.cos(a))), z)) for p, q, g in zip(o, nr, e)])
    for a, b in zip(R, R[1:]):
        for j in range(n): bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    k.add(bm, mat, m, 0)

def dense(o, step=.12):
    r = []
    for i in range(len(o)):
        a, b = np.array(o[i]), np.array(o[(i + 1) % len(o)]); m = max(1, int(np.linalg.norm(b - a) / step))
        r += [tuple(a + (b - a) * j / m) for j in range(m)]
    return r
def foot(k, x, z, r=.26):
    k.lathe("alu", [(0, 0), (r, 0), (r, .012), (r * .96, .02), (.05, .034), (.036, .06)], T(x, 0, z), 56)

BW, BH = 4.7, 2.75
def bubble():
    """Its middle at 0, its tail to the lower right (the page mirrors it)."""
    k = Model("bubble")
    o = rounded(BW, BH, .66, 14, power=2.3)
    # The tail: a soft drop off the lower edge.
    tail = [(-.1, -BH / 2), (.1, -BH / 2 - .04), (.28, -BH / 2 - .17), (.42, -BH / 2 - .36), (.52, -BH / 2 - .49), (.6, -BH / 2 - .53), (.67, -BH / 2 - .48), (.7, -BH / 2 - .34), (.76, -BH / 2 - .14), (.88, -BH / 2 - .03), (1.05, -BH / 2)]
    i = next(j for j, (x, y) in enumerate(o) if y <= -BH / 2 + 1e-4 and x > -BW / 2 + .5 and j > 20)
    o = dense(o[:i + 1] + tail + o[i + 1:], .07)
    pillow(k, "white", o, .44, .2, None, soft=lambda p: p[:, 1] < -BH / 2 - .02)
    return k, [], dict(eye=(-3, .6, 8), at=(0, 0, 0), dark=False)
SW, SH = 3.3, 2.42
def sheet():
    """Its foot at y = 0; it leans back a little on a fin behind it."""
    k = Model("sheet")
    M = T(0, SH / 2 + 1.62, 0, rx=-.05)
    pillow(k, "white", dense(rounded(SW, SH, .2, 12, power=2.3)), .17, .075, M, 5)
    for s in (1, -1):
        k.beam("alu", (s * 1.05, .02, -.3), (s * 1.05, 1.95, -.16), .035, .15, .012)
        k.plate("alu", rounded(.3, .62, .1, 6), .02, T(s * 1.05, .011, -.24, rx=-math.pi / 2), .005, 2)
    k.rod("alu", .02, 2.1, T(-1.05, 1.2, -.21, rz=-math.pi / 2), 14)
    return k, FLOOR, dict(eye=(-3, 2.6, 8), at=(0, 1.9, 0), dark=False)
def shelf():
    k = Model("shelf"); foot(k, 0, 0, .24); k.rod("alu", .03, 1.0, T(0, .02, 0), 24)
    pillow(k, "white", dense(rounded(1.16, .5, .1, 8)), .06, .025, T(0, 1.03, 0, rx=-math.pi / 2), 4)
    pillow(k, "white", dense(rounded(1.16, .26, .07, 8)), .05, .022, T(0, .92, .25), 4)
    return k, FLOOR, dict(eye=(-1.4, 1.9, 3), at=(0, .8, 0), dark=False)
def desk():
    """A round table on a trumpet foot, a lamp, a closed laptop, a cup; a shell of a chair, pushed back."""
    k = Model("desk")
    k.lathe("white", [(0, 0), (.33, 0), (.335, .008), (.31, .02), (.16, .045), (.075, .1), (.045, .22), (.038, .42), (.05, .6), (.1, .69), (.2, .722), (0, .722)], None, 64)
    k.lathe("white", [(0, .72), (.5, .722), (.535, .728), (.545, .737), (.535, .746), (.5, .75), (0, .75)], None, 80)
    pillow(k, "alu", dense(rounded(.36, .25, .024, 6), .06), .017, .006, T(-.1, .761, .13, rx=-math.pi / 2, ry=0) @ T(0, 0, 0, rz=.35), 3)
    k.lathe("indigo", [(0, .012), (.03, .012), (.038, .03), (.041, .09), (.037, .09), (.034, .03), (0, .024)][::-1], T(.27, .75, .2), 36)
    k.tube("indigo", [(.307, .832, .2), (.335, .828, .2), (.337, .797, .2), (.306, .782, .2)], .0055, 8, 6)
    # The lamp: one bent line, a small dome.
    k.lathe("white", [(0, 0), (.095, 0), (.095, .01), (.085, .018), (0, .02)], T(.2, .75, -.24), 48)
    k.tube("white", [(.2, .76, -.24), (.2, .98, -.24), (.2, 1.2, -.24), (.15, 1.335, -.24), (.03, 1.375, -.235), (-.09, 1.335, -.23)], .0095, 12, 10)
    k.lathe("white", [(0, .1), (.02, .1), (.055, .092), (.1, .062), (.128, .012), (.131, 0), (.126, .002), (.095, .055), (.05, .082), (0, .088)], T(-.09, 1.24, -.23), 48)
    # The chair: a moulded shell on four thin legs.
    c = T(1.02, 0, .34, ry=-.95)
    bm = bmesh.new(); N, R_ = 26, 22; V = []
    for r in range(R_ + 1):
        t = r / R_; row = []
        for i in range(N + 1):
            u = i / N * 2 - 1
            # A seat that turns up into a back: t 0 (front edge) .. 1 (top).
            a = t * 1.0
            if a < .5: z, y = .24 - .46 * (a / .5), .45 - .025 * math.sin(a / .5 * math.pi)
            else: b = (a - .5) / .5; z, y = -.22 - .13 * b ** .8, .45 + .4 * b ** 1.25
            w = .245 * (1 - .16 * t) * (1 - .34 * max(0, t - .72) / .28 * abs(u) ** 2)
            cup = .05 * abs(u) ** 2.4
            z += cup * (t > .4) * min(1, (t - .4) * 3); y += cup * (1 - .6 * t)
            row.append(bm.verts.new((u * w, y, z)))
        V.append(row)
    for r in range(R_):
        for i in range(N): bm.faces.new((V[r][i], V[r][i + 1], V[r + 1][i + 1], V[r + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.012)
    k.add(bm, "white", c, 0)
    for sx in (1, -1):
        for sz in (1, -1): k.between("alu", c @ Vector((sx * .13, .43, -.02 + sz * .11)), c @ Vector((sx * .22, .004, -.02 + sz * .21)), .011, 12, .008)
    return k, FLOOR, dict(eye=(-1.6, 1.7, 3.2), at=(.3, .65, 0), dark=False)
def post():
    """A leg of the loop: a blade that opens like a hand to hold the beam (1 m tall; the page stretches it)."""
    k = Model("post")
    R = []
    for i in range(17):
        t = i / 16; f = max(0, (t - .55) / .45) ** 2.2; g = (1 - min(1, t / .1)) ** 2
        w, d = .055 + .05 * g + .0 * f, .11 + .62 * f + .12 * g
        R.append((t, [(a, b) for a, b in rounded(w, d, min(w, d) * .48, 5)][::-1]))
    k.loft("white", R)
    return k, FLOOR, dict(eye=(-1.6, 1.2, 3), at=(0, .5, 0), dark=False)
WHAT = dict(nphone=lambda: phone(True), bubble=bubble, sheet=sheet, shelf=shelf, desk=desk, post=post)
if __name__ == "__main__":
    what, out = sys.argv[1], sys.argv[2]
    k, ground, cam = WHAT[what]()
    d = k.finish(ground, sharp=40)
    np.savez(f"{out}/{k.name}.npz", **{f"{n}|{a}": v for n, q in d.items() for a, v in q.items()})
    print(k.name, {n: len(q["ao"]) // 3 for n, q in d.items()})
    if len(sys.argv) > 3: k.look(f"{out}/{k.name}.png", **cam)
