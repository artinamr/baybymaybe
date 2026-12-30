"""
A sketch of the day scenes: boxes for the things, a jointed figure for the person, the words' place as a dotted frame.
Only lines and flat shapes (PIL), a few hundredths of a second each: for staging, before anything goes to the machines.

    plan.py out.jpg cols width t0:t1:step [cam="ex,ey,ez,ax,ay,az,fov"] [top]
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from base import *
import cards as K

try:
    import outline as SI
except ImportError:
    SI = None

FONT = ImageFont.truetype("arial.ttf", 13)
BONES = [("leg1", "shin1", 0.085, 0.06), ("shin1", "foot", 0.058, 0.045), ("foot", "toe", 0.045, 0.04)]
ARM = [("arm1", "fore1", 0.055, 0.045), ("fore1", "hand", 0.045, 0.032)]


class View:
    def __init__(self, c, W, H):
        e, a = np.array(c[:3], float), np.array(c[3:6], float)
        f = P.unit(a - e)
        r = P.unit(np.cross(f, [0, 0, 1.0]))
        self.e, self.R, self.k, self.W, self.H = e, np.stack([r, np.cross(r, f), f]), W / 2 / np.tan(np.radians(c[6]) / 2), W, H

    def to(self, v):
        q = (np.atleast_2d(np.asarray(v, float)) - self.e) @ self.R.T
        return q

    def px(self, q):
        z = np.maximum(q[:, 2], 0.05)
        return np.stack([self.W / 2 + q[:, 0] * self.k / z, self.H / 2 - q[:, 1] * self.k / z], 1)

    def poly(self, v):
        """Corner points on the picture, cut at the lens's plane."""
        q = self.to(v)
        n = 0.08
        out = []
        for a, b in zip(q, np.roll(q, -1, 0)):
            if a[2] >= n:
                out.append(a)
            if (a[2] >= n) != (b[2] >= n):
                u = (n - a[2]) / (b[2] - a[2])
                out.append(a + (b - a) * u)
        return self.px(np.array(out)) if len(out) > 1 else None

    def line(self, a, b):
        q = self.to([a, b])
        n = 0.08
        if q[0][2] < n and q[1][2] < n:
            return None
        for i, j in ((0, 1), (1, 0)):
            if q[i][2] < n:
                q[i] = q[i] + (q[j] - q[i]) * (n - q[i][2]) / (q[j][2] - q[i][2])
        return self.px(q)


def box(x0, x1, y0, y1, z0, z1):
    X = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    f = [[(*p, z0) for p in X], [(*p, z1) for p in X]]
    for i in range(4):
        a, b = X[i], X[(i + 1) % 4]
        f.append([(*a, z0), (*b, z0), (*b, z1), (*a, z1)])
    return [np.array(q, float) for q in f]


def disc(c, r, n=40):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(n, c[2])], 1)


def tilejob(c, h=0.0):
    w, z = 0.36, 0.25
    u = np.array([np.cos(h), np.sin(h), 0])
    c = np.asarray(c, float)
    return np.array([c - u * w - [0, 0, z], c + u * w - [0, 0, z], c + u * w + [0, 0, z], c - u * w + [0, 0, z]])


def things(t):
    """[(points, fill, edge, text)] for the moment t."""
    out = []
    add = lambda v, fill, edge=(120, 120, 130), text=None: out.append((np.asarray(v, float), fill, edge, text))
    # the wall, the door, the columns
    for i, s in enumerate((-1, 1)):
        add([(s * 4.2 + min(0, s) * 0 + (0 if s > 0 else -4.2) + (4.2 if s > 0 else 0) * 0, 14.98, 0.9), (0, 14.98, 0.9), (0, 14.98, 9.5), (s * 4.2, 14.98, 9.5)], (222, 216, 206), (170, 160, 148))
    for i in range(7):
        for s in (-1, 1):
            x = s * (7.6 * (i + 0.5) + 0.9)
            add([(x - 0.25, 13.9, 0.9), (x + 0.25, 13.9, 0.9), (x + 0.25, 13.9, 13.6), (x - 0.25, 13.9, 13.6)], (205, 205, 210))
    # the clock over the door
    add([(-8.7, 12.5, 9.5), (8.7, 12.5, 9.5), (8.7, 12.5, 15.9), (-8.7, 12.5, 15.9)], (228, 224, 218), (120, 115, 110), "      6:00 PM" if t > 143 else None)
    # the back run and its tiles
    y = 5.95
    add([(-46, y, 3.28), (27.5, y, 3.28), (27.5, y, 3.352), (-46, y, 3.352)], (225, 225, 232), (91, 61, 240))
    s0 = float(NL.sam_s(t))
    P0, H0 = NL.ribbon(s0 + np.arange(100) * NL.PITCH)
    for (p, h, k) in zip(P0, H0, range(100)):
        if p[1] > 3:
            add(tilejob(p, h), (214, 214, 220), (160, 160, 170))
    # the bubble, the phone
    add([(-11.8, 2.42, 3.86), (-6.2, 2.42, 3.86), (-6.2, 2.42, 6.68), (-11.8, 2.42, 6.68)], (250, 250, 252), (150, 150, 160), "say")
    add([(-9.0, 2.42, 0.9), (-8.8, 2.42, 0.9), (-8.8, 2.42, 3.86), (-9.0, 2.42, 3.86)], (235, 235, 240))
    for (p, h) in [((-20.0, 0.75), 0)]:
        add([(-20, -1.95, 0.9), (-20, 3.45, 0.9), (-20, 3.45, 11.9), (-20, -1.95, 11.9)], (238, 238, 244), (150, 150, 160))
    # the three sheets
    for q, x, a in zip(("Booking", "Quote", "Invoice"), NL.SHEET_X, NL.B["fill"]):
        w = 1.45
        add([(x - w, 2.35, 0.9), (x + w, 2.35, 0.9), (x + w, 2.35, 3.81), (x - w, 2.35, 3.81)], None, (190, 195, 205))
        add([(x - w, 2.35, 3.81), (x + w, 2.35, 3.81), (x + w, 2.35, 6.73), (x - w, 2.35, 6.73)], (252, 252, 254), (130, 130, 140), q)
        u = max(0.0, t - a)
        z = max(6.79 - 2.15 * (u - 0.22 * (1 - np.exp(-u / 0.22))), 3.81)
        if u > 0:
            for zz in np.arange(6.55, z, -0.21):
                add([(x - 1.2, 2.34, zz), (x + 1.2, 2.34, zz), (x + 1.2, 2.34, zz - 0.05), (x - 1.2, 2.34, zz - 0.05)], (90, 90, 100), None)
            if z > 3.82:
                add([(x - w, 2.33, z), (x + w, 2.33, z), (x + w, 2.33, z + 0.03), (x - w, 2.33, z + 0.03)], (91, 61, 240), (91, 61, 240))
        # the badge at the left of its foot, the price at the right
        b = NL.B["stamp"][("Booking", "Quote", "Invoice").index(q)]
        k = min(1, max(0, (t - b) / 0.4))
        bw = 1.05
        add([(x - 1.2, 2.33, 4.105), (x - 1.2 + bw, 2.33, 4.105), (x - 1.2 + bw, 2.33, 4.375), (x - 1.2, 2.33, 4.375)], (91, 61, 240) if k > 0.5 else (250, 250, 252), (91, 61, 240))
        if u > 0 and z < 4.2:
            add([(x + 0.45, 2.33, 4.15), (x + 1.2, 2.33, 4.15), (x + 1.2, 2.33, 4.33), (x + 0.45, 2.33, 4.33)], (20, 20, 25), None)
    # the front run, its fins, the jobs
    y = 0.75
    add([(-46, y - 0.21, 3.352), (27.5, y - 0.21, 3.352), (27.5, y + 0.21, 3.352), (-46, y + 0.21, 3.352)], (240, 240, 245), (91, 61, 240))
    add([(-46, y - 0.21, 3.282), (27.5, y - 0.21, 3.282), (27.5, y - 0.21, 3.352), (-46, y - 0.21, 3.352)], (222, 222, 228), (91, 61, 240))
    for x in (-42.5, -34.5, -27.2, -13.7, -4.4, 2.93, 10.26, 17.59, 21.55):
        add([(x, y - 0.17, 0.9), (x + 0.03, y - 0.17, 0.9), (x + 0.03, y - 0.17, 3.28), (x, y - 0.17, 3.28)], (225, 225, 232))
    names = ("Grace", "Ollie", "Ruby", "Zoe", "Ravi", "Mia", "Tom")
    aj = 0
    for (p, h, k) in zip(P0, H0, range(100)):
        if p[1] <= 3:
            add(tilejob(p, h), (255, 240, 225) if k == 0 else (246, 246, 249), (255, 140, 40) if k == 0 else (120, 120, 130), "Sam" if k == 0 else names[k % 7])
    if SI:
        for v, fill, edge, text in SI.sketch(t):
            add(v, fill, edge, text)
    # the island, the table
    out.append((disc((0.0, -2.1, 0.905), 1.35), None, (150, 120, 80), None))
    if t > 97:
        T = np.array([1.25, -2.05, 0.9])
        add(disc(T + [0, 0, 0.74], 0.43), (190, 150, 105), (120, 90, 60))
        add([T + [-0.03, 0, 0], T + [0.03, 0, 0], T + [0.03, 0, 0.7], T + [-0.03, 0, 0.7]], (230, 230, 230))
        import byday as BD
        q = BD.LAP
        hw, hd, al = q["w"] / 2, q["d"] / 2, np.radians(BD.lid(t) if t > 110 else 0.0)
        add([BD._lap((-hd, -hw, 0)), BD._lap((hd, -hw, 0)), BD._lap((hd, hw, 0)), BD._lap((-hd, hw, 0))], (150, 152, 160), (70, 70, 80))
        add([BD._lap((hd, -hw, 0.005)), BD._lap((hd, hw, 0.005)), BD._lap((hd - 2 * hd * np.cos(al), hw, 0.005 + 2 * hd * np.sin(al))), BD._lap((hd - 2 * hd * np.cos(al), -hw, 0.005 + 2 * hd * np.sin(al)))], (175, 177, 186), (60, 60, 70))
        L = np.array([1.075, -2.095, 0.9])
        a = np.radians(np.linspace(90, -4, 9))
        lit = t < 150
        for ang in (0, np.pi / 2):
            u = np.array([np.cos(ang), np.sin(ang), 0])
            q = [L + u * 0.132 * np.cos(b) * s + [0, 0, 0.970 + 0.098 * np.sin(b)] for s, bb in ((1, a[::-1]), (-1, a)) for b in bb]
            add(q, (255, 205, 130) if lit else (225, 220, 212), (170, 120, 60))
        add([L + [-0.008, 0, 0.75], L + [0.008, 0, 0.75], L + [0.008, 0, 0.97], L + [-0.008, 0, 0.97]], (190, 150, 90))
        add(disc(L + [0, 0, 1.0875], 0.012, 12), (190, 150, 90), (120, 90, 40))
    return out


def body(p):
    """The figure as flat shapes: [(centre, points or circle)]."""
    g = P.rig()
    R, tt = P.globals_of(p)
    J = lambda n, end=False: R[g.i[n]] @ (g.tail if end else g.head)[g.i[n]] + tt[g.i[n]]
    out = []
    for s in "lr":
        for a, b, ra, rb in BONES:
            out.append(("limb", J(f"{a}_{s}"), J(f"{b}_{s}"), ra, rb))
        out.append(("limb", J(f"toe_{s}"), J(f"toe_{s}", True), 0.04, 0.03))
    hl, hr = J("leg1_l"), J("leg1_r")
    sl, sr = J("arm1_l"), J("arm1_r")
    out.append(("limb", (hl + hr) / 2, J("spine4"), 0.165, 0.15))
    out.append(("limb", J("spine3"), J("neck1"), 0.17, 0.07))
    out.append(("limb", sl, sr, 0.07, 0.07))
    out.append(("limb", J("neck1"), J("head"), 0.055, 0.055))
    h = J("head")
    up = P.unit(J("head", True) - h)
    out.append(("limb", h + up * 0.045, h + up * 0.14, 0.075, 0.09))
    for s in "lr":
        for a, b, ra, rb in ARM:
            out.append(("limb", J(f"{a}_{s}"), J(f"{b}_{s}"), ra, rb))
        out.append(("limb", J(f"hand_{s}"), J(f"f21_{s}"), 0.030, 0.034))
        for f in (2, 3, 4, 5):
            out.append(("limb", J(f"f{f}1_{s}"), J(f"f{f}2_{s}"), 0.010, 0.009))
            out.append(("limb", J(f"f{f}2_{s}"), J(f"f{f}3_{s}", True), 0.009, 0.007))
    # where the face points (a short line from the middle of the head)
    fw = R[g.i["head"]] @ np.array([0, 1.0, 0])
    out.append(("nose", h + up * 0.10, h + up * 0.10 + fw * 0.17, 0, 0))
    return out


def picture(t, c, W=480, words=True, p=None, person=True):
    H = W * 9 // 16
    v = View(c, W, H)
    night = float(NL.night_at(t))
    bg = np.array([226, 226, 231]) * (1 - night) + np.array([58, 60, 80]) * night
    im = Image.new("RGB", (W, H), tuple(int(x) for x in bg))
    d = ImageDraw.Draw(im)
    dim = lambda q: None if q is None else tuple(int(x * (1 - 0.72 * night)) for x in q)
    # the floor to the wall
    f = v.poly([(-60, 15, 0.9), (60, 15, 0.9), (60, -29, 0.9), (-60, -29, 0.9)])
    if f is not None:
        d.polygon([tuple(q) for q in f], fill=dim((210, 210, 216)))
    e = v.e
    for x in np.arange(np.floor(e[0] - 22), e[0] + 22, 1.0):
        q = v.line((x, -29, 0.9), (x, 15, 0.9))
        if q is not None:
            d.line([tuple(a) for a in q], fill=dim((196, 196, 203)))
    for y in np.arange(-29, 15, 1.0):
        q = v.line((e[0] - 60, y, 0.9), (e[0] + 60, y, 0.9))
        if q is not None:
            d.line([tuple(a) for a in q], fill=dim((196, 196, 203)))
    draw = []
    for pts, fill, edge, text in things(t):
        z = v.to(pts)[:, 2]
        if z.max() < 0.08:
            continue
        draw.append((float(np.linalg.norm(pts.mean(0) - e)) if np.ptp(pts[:, 0]) < 30 else float(abs(pts[0, 1] - e[1]) + 0.3), "poly", pts, fill, edge, text))
    if person:
        p = P.act(t) if p is None else p
        B = body(p)
        near = float(np.linalg.norm(np.array([p.root[0], p.root[1], 1.9]) - e))
        for q in B:
            zc = v.to([(q[1] + q[2]) / 2])[0, 2]
            draw.append((near + 0.2 * (zc - v.to([[p.root[0], p.root[1], p.root[2]]])[0, 2]) if q[0] != "nose" else near - 0.3, "limb", q))
    draw.sort(key=lambda q: -q[0])
    for q in draw:
        if q[1] == "poly":
            _, _, pts, fill, edge, text = q
            a = v.poly(pts)
            if a is None or np.abs(a).max() > 60000:
                continue
            if fill is not None:
                d.polygon([tuple(x) for x in a], fill=dim(fill), outline=dim(edge))
            else:
                d.line([tuple(x) for x in a] + [tuple(a[0])], fill=dim(edge))
            if text:
                m = a.mean(0)
                w = np.ptp(a[:, 0])
                if w > 26:
                    d.text((a[:, 0].min() + w * 0.08, a[:, 1].min() + 2), text, fill=(20, 20, 30), font=ImageFont.truetype("arial.ttf", int(max(9, min(40, w * 0.17)))))
        else:
            k, a, b, ra, rb = q[2]
            z = v.to([a, b])
            if z[:, 2].min() < 0.10:
                continue
            s = v.px(z)
            wa, wb = ra * v.k / z[0, 2], rb * v.k / z[1, 2]
            if k == "nose":
                d.line([tuple(s[0]), tuple(s[1])], fill=(220, 40, 40), width=2)
                continue
            u = s[1] - s[0]
            n = np.array([-u[1], u[0]]) / max(np.hypot(*u), 1e-6)
            col = tuple(int(x * (1 - 0.6 * night)) for x in (122, 134, 160))
            d.polygon([tuple(s[0] + n * wa), tuple(s[1] + n * wb), tuple(s[1] - n * wb), tuple(s[0] - n * wa)], fill=col)
            for m, r in ((s[0], wa), (s[1], wb)):
                d.ellipse([m[0] - r, m[1] - r, m[0] + r, m[1] + r], fill=col)
    if words and K.on(t):
        c_ = K.on(t)[0]
        low = (c_[0], c_[1]) in K.LOW
        y0, y1 = ((0.55, 0.83) if c_[5] else (0.64, 0.84)) if low else (0.15, 0.42 if c_[5] else 0.30)
        d.rectangle([0.028 * W, y0 * H, 0.30 * W, y1 * H], outline=(230, 60, 60) if not night > 0.5 else (255, 190, 120), width=1)
    d.text((5, 3), f"{t:.2f}", fill=(200, 70, 0) if night < 0.5 else (255, 200, 120), font=FONT)
    return im


def cam_of(t):
    e, a, f = CAM.at(t)
    return [*e, *a, f]


def sheet(ims, cols, path):
    w, h = ims[0].size
    o = Image.new("RGB", (cols * w, (len(ims) + cols - 1) // cols * h), (30, 30, 30))
    for i, im in enumerate(ims):
        o.paste(im, ((i % cols) * w, (i // cols) * h))
    o.save(path, quality=88)
    return path


def times(s):
    out = []
    for q in s.split(","):
        if ":" in q:
            a, b, st = map(float, q.split(":"))
            out += list(np.arange(a, b + 1e-6, st))
        else:
            out.append(float(q))
    return out


if __name__ == "__main__":
    out, cols, W, ts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), times(sys.argv[4])
    own = next((np.array([float(x) for x in a.split("=")[1].split(",")]) for a in sys.argv if a.startswith("cam=")), None)
    print(sheet([picture(t, cam_of(t) if own is None else own, W) for t in ts], cols, "C:/Nerodyn/story-film/out/day/" + out), len(ts))
