"""
ARTWORK FOR THE THREE PRESSES, drawn from prints.py's own numbers so that a
die and what it prints agree to a tenth of a millimetre.

    python film/prints_presses.py

Writes to film/tex/:
    press-name-1..3.png   the engraved name plates (white is cut metal)
    press-no-1..3.png     the enamel numbers
    press-dial.png        the pressure gauge's face
    sam-*-wet.png         each print as ink: R what shows once dry, G where the
                          wet ink sits (it squeezes out a little), B how high
    press-type.npz        the raised type of the dies, as outlines in metres
"""
import math
import os

import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import prints as P

OUT = os.path.join(P.HERE, "tex")
FONTS = os.path.join(P.HERE, "fonts")
S = 2
W, H = P.CW * S, P.CH * S
TW, TH = 0.72, 0.50  # the tile's face, metres
K = TW / W


# --------------------------------------------------------------------------
# type as outlines
# --------------------------------------------------------------------------
class Flat(BasePen):
    """A glyph's contours as polylines, close enough that no facet shows."""

    def __init__(self, gs, n=5):
        super().__init__(gs)
        self.n = n
        self.c = []

    def _moveTo(self, p):
        self.c.append([p])

    def _lineTo(self, p):
        self.c[-1].append(p)

    def _curveToOne(self, a, b, c):
        p = self.c[-1][-1]
        for i in range(1, self.n + 1):
            t = i / self.n
            u = 1 - t
            self.c[-1].append(tuple(u ** 3 * p[k] + 3 * u * u * t * a[k] + 3 * u * t * t * b[k] + t ** 3 * c[k] for k in (0, 1)))

    def _qCurveToOne(self, a, c):
        p = self.c[-1][-1]
        for i in range(1, self.n + 1):
            t = i / self.n
            u = 1 - t
            self.c[-1].append(tuple(u * u * p[k] + 2 * u * t * a[k] + t * t * c[k] for k in (0, 1)))

    def _closePath(self):
        if len(self.c[-1]) > 1 and self.c[-1][0] == self.c[-1][-1]:
            self.c[-1].pop()


_tt = {}


def glyph(face, ch):
    """The contours of a letter, in ems, baseline at 0, y up."""
    if face not in _tt:
        f = TTFont(os.path.join(FONTS, face + ".ttf"))
        _tt[face] = (f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm)
    f, gs, cm, em = _tt[face]
    pen = Flat(gs)
    gs[cm[ord(ch)]].draw(pen)
    return [np.array(c, float) / em for c in pen.c if len(c) > 2]


def tidy(c, tol):
    """As few points as keep the line within tol of where it was."""
    c = np.array([q for i, q in enumerate(c) if np.hypot(*(q - c[i - 1])) > 1e-7])
    n, keep, last = len(c), [0], 0
    for i in range(1, n):
        a, b = c[last], c[(i + 1) % n]
        v = b - a
        q = c[last + 1:i + 1] - a
        far = np.abs(v[0] * q[:, 1] - v[1] * q[:, 0]) / max(np.hypot(*v), 1e-9)
        # (A corner always stays, and no side grows so long that a round letter looks cut.)
        u, w = c[i] - c[i - 1], b - c[i]
        sharp = np.dot(u, w) < 0.85 * np.hypot(*u) * np.hypot(*w)
        if sharp or far.max() > tol:
            keep.append(i)
            last = i
    return c[keep]


class Type:
    """Collects raised shapes: each is a list of rings, in metres from the tile's middle."""

    def __init__(self):
        self.shapes = []

    def px(self, c, M=None):
        c = np.asarray(c, float)
        if M is not None:
            c = M(c)
        return np.stack([(c[:, 0] - W / 2) * K, (H / 2 - c[:, 1]) * K], 1)

    def text(self, xy, s, weight, size, track=0.0, display=True, anchor="l", M=None):
        face = ("InterDisplay" if display else "Inter") + "-" + weight
        f = P.font(weight, size, display)
        x, y = xy
        if anchor == "m":
            x -= P.width(s, f, track) / 2
        for i, ch in enumerate(s):
            if ch != " ":
                rings = [np.stack([x + g[:, 0] * int(size), y - g[:, 1] * int(size)], 1) for g in glyph(face, ch)]
                self.shapes.append([tidy(self.px(r, M), 3.5e-5) for r in rings])
            pair = s[i:i + 2]
            adv = f.getlength(pair) - f.getlength(pair[1]) if len(pair) == 2 else f.getlength(ch)
            x += adv + track * f.size

    def rect(self, x0, y0, x1, y1, least=0.0, M=None):
        """A rule; `least` keeps a hairline thick enough to be cut in brass (pixels)."""
        d = max(0.0, least - (y1 - y0)) / 2
        self.shapes.append([self.px([(x0, y1 + d), (x1, y1 + d), (x1, y0 - d), (x0, y0 - d)], M)])

    def pack(self):
        pts, ring, shape = [], [], []
        for k, s in enumerate(self.shapes):
            for r in s:
                ring.append(len(r))
                shape.append(k)
                pts.append(r)
        return np.concatenate(pts).astype(np.float32), np.array(ring, np.int32), np.array(shape, np.int32)


def rrect(x0, y0, x1, y1, r, n=9):
    p = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            p.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(p)


def dies():
    """prints.sam()'s forms, letter by letter."""
    out = {}
    for key, title in (("sheet", "Spreadsheet"), ("quote", "Quote"), ("invoice", "Invoice")):
        t = Type()
        t.text((150, 250), title, "SemiBold", 176, -0.026)
        t.rect(150, 330, W - 150, 338, 10)
        for i, (k, v) in enumerate((("Name", "Sam"), ("Job", "New deck, 20 m²"), ("Email", "sam@example.com"))):
            y = 520 + i * 210
            t.text((156, y), k, "Regular", 104, 0.0, False)
            t.text((520, y), v, "Medium", 128, -0.014)
            t.rect(156, y + 58, W - 150, y + 62, 8)
        out[key] = t
    # The PAID stamp sits 9 degrees round, as it was pasted.
    a = math.radians(9)
    c, s = math.cos(a), math.sin(a)
    st = Image.new("L", (1000, 420), 0).rotate(9, expand=True)
    ox, oy = W - st.width - 70 + st.width / 2, 40 + st.height / 2
    M = lambda q: np.stack([ox + c * (q[:, 0] - 500) + s * (q[:, 1] - 210), oy - s * (q[:, 0] - 500) + c * (q[:, 1] - 210)], 1)
    t = Type()
    t.shapes.append([t.px(rrect(22, 22, 978, 398, 60), M), t.px(rrect(52, 52, 948, 368, 32), M)])
    t.text((500, 302), "PAID", "Bold", 280, 0.03, True, "m", M)
    out["paid"] = t
    d = {}
    for k, t in out.items():
        d[k + "_p"], d[k + "_r"], d[k + "_s"] = t.pack()
        print(k, len(t.shapes), "shapes", len(d[k + "_p"]), "points")
    # The block the PAID stamp is cut on: its middle and its turn.
    d["paid_at"] = np.array([(ox - W / 2) * K, (H / 2 - oy) * K, a, 1000 * K, 420 * K], np.float32)
    np.savez_compressed(os.path.join(OUT, "press-type.npz"), **d)


# --------------------------------------------------------------------------
# ink, as it lies on the glaze
# --------------------------------------------------------------------------
def grow(im, r):
    return im.filter(ImageFilter.MaxFilter(2 * r + 1)) if r else im


def wet():
    for key in ("sheet", "quote", "invoice", "paid"):
        im = Image.open(os.path.join(OUT, f"sam-{key}.png")).convert("L")
        ink = im if key == "paid" else ImageChops.invert(im)
        solid = ink.point(lambda v: 255 if v > 60 else int(v * 4.25))
        # The die drives the ink outwards: the letter prints a hair fat, and its edge stands up in a bead.
        fat = grow(solid, 1).filter(ImageFilter.GaussianBlur(1.1))
        a = np.asarray(fat, np.float32) / 255
        inner = np.asarray(solid.filter(ImageFilter.GaussianBlur(5.0)), np.float32) / 255
        wide = np.asarray(solid.filter(ImageFilter.GaussianBlur(11.0)), np.float32) / 255
        h = np.clip(a * (1.0 - 0.52 * np.clip((inner - 0.55) / 0.45, 0, 1) - 0.16 * np.clip((wide - 0.6) / 0.4, 0, 1)), 0, 1)
        h = np.asarray(Image.fromarray((h * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4)))
        # (Ink takes the grey of the lines and labels from the artwork: they were set in a lighter ink.)
        Image.merge("RGB", (ink, ImageChops.multiply(fat, ink.filter(ImageFilter.MaxFilter(5))), Image.fromarray(h))).save(os.path.join(OUT, f"sam-{key}-wet.png"), optimize=True)


# --------------------------------------------------------------------------
# plates
# --------------------------------------------------------------------------
def names():
    PW, PH, k = 2.30, 0.34, 2000
    w, h = int(PW * k), int(PH * k)
    for i, s in enumerate(("SPREADSHEET", "QUOTE", "INVOICE")):
        im = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(im)
        f = P.font("SemiBold", 0.158 / 0.727 * k, True)
        tr = 0.085
        x = w / 2 - P.width(s, f, tr) / 2
        P.text(d, (x, h / 2 + 0.158 * k / 2), s, f, 255, tr)
        # One line round the edge, its corners turned in, the way a sign engraver finishes a plate.
        m, r, lw = 0.026 * k, 0.030 * k, 0.0042 * k
        d.line([(m + r, m), (w - m - r, m)], fill=255, width=int(lw))
        d.line([(m + r, h - m), (w - m - r, h - m)], fill=255, width=int(lw))
        d.line([(m, m + r), (m, h - m - r)], fill=255, width=int(lw))
        d.line([(w - m, m + r), (w - m, h - m - r)], fill=255, width=int(lw))
        for cx, cy, a0 in ((m, m, 0), (w - m, m, 90), (w - m, h - m, 180), (m, h - m, 270)):
            d.arc((cx - r, cy - r, cx + r, cy + r), a0, a0 + 90, fill=255, width=int(lw))
        im = im.filter(ImageFilter.GaussianBlur(0.8))
        im.save(os.path.join(OUT, f"press-name-{i + 1}.png"), optimize=True)


def numbers():
    n = 1024
    for i in (1, 2, 3):
        im = Image.new("L", (n, n), 0)
        d = ImageDraw.Draw(im)
        d.ellipse((58, 58, n - 58, n - 58), outline=255, width=30)
        f = P.font("SemiBold", 640, True)
        d.text((n / 2, n / 2 + 640 * 0.727 / 2), str(i), font=f, fill=255, anchor="ms")
        im.filter(ImageFilter.GaussianBlur(1.0)).save(os.path.join(OUT, f"press-no-{i}.png"), optimize=True)


def dial():
    """The gauge: few marks and big ones, to be read from across the hall."""
    n = 1024
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    c = n / 2
    a0, a1 = 225, -45  # degrees, anticlockwise from the right
    for i in range(31):
        a = math.radians(a0 + (a1 - a0) * i / 30)
        big = i % 5 == 0
        r1, r0 = 458, 458 - (92 if big else 50)
        d.line([(c + r0 * math.cos(a), c - r0 * math.sin(a)), (c + r1 * math.cos(a), c - r1 * math.sin(a))], fill=255, width=24 if big else 11)
        if big:
            f = P.font("SemiBold", 128, True)
            d.text((c + 288 * math.cos(a), c - 288 * math.sin(a) + 128 * 0.727 / 2), str(i * 2), font=f, fill=255, anchor="ms")
    d.arc((c - 462, c - 462, c + 462, c + 462), -a0, -a1, fill=255, width=9)
    d.text((c, c + 408), "tonnes", font=P.font("SemiBold", 84, True), fill=255, anchor="ms")
    im.filter(ImageFilter.GaussianBlur(0.8)).save(os.path.join(OUT, "press-dial.png"), optimize=True)


if __name__ == "__main__":
    dies()
    wet()
    names()
    numbers()
    dial()
    print("presses' artwork ->", OUT)
