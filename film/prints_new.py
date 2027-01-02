"""
WHAT THE NEW LINE SAYS: the page on the phone, the assistant's words, the three
sheets, the shelf's label and the foot of Sam's tile. Drawn once with Pillow in
the site's own typeface, as ink masks (white is ink), one file for each state;
newline.py decides what shows and when. Everything is laid out in metres of the
finished object, so a size here is a size in the hall.

    python film/prints_new.py [page button say sheets faces shelf send]

The words follow docs/BLOG-GUIDE.md: first names only, an example address, no
em dashes. The film's own numbers are kept: $8,950, 20 square metres, 7:41pm.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tex", "new")

# --------------------------------------------------------------------------
# Sizes that newline.py reads too (it runs in Blender, which has no Pillow).
# --------------------------------------------------------------------------
# The phone's screen, 5.16 x 10.76 m, in the page's own points (390 wide).
SCREEN = (5.16, 10.76)
PT = 390 / SCREEN[0]              # points to a metre
PAGE_H = SCREEN[1] * PT
PHOTO_H = 404.0                   # the picture runs from the top edge to here
BUTTON = (4.02, 2.24)             # the button, metres; its doorway is 2.6 x 1.3
LABEL = (3.70, 0.66)              # the strip its label is set in

# The big bubble's text area (metres), and the small one's.
SAY = dict(w=5.20, h=2.20, ppm=800)
SAY2 = dict(w=3.30, h=1.66, ppm=900)
YES = dict(x=-0.42, up=0.60, w=2.22, h=0.54)      # the one answer in it a year on: its middle (over the bubble's foot), how long and how high
EVENING = ("Hi Nina, thanks for", "getting in touch.", "When could we come", "and measure up?")      # (Nina's tile stands under its point just then: newline._V)
NIGHT, NIGHT_Z = ("Good question.", "A person will reply by 10am."), (0.67, 0.25)      # up from the text area's foot
PILLS = [(-1.62, 1.46), (0.0, 1.46), (1.62, 1.46)]   # middle, width
PILL_H = 0.47
PILL_Z = 0.30                     # their middle, up from the text area's foot
BLUR = (0.016, 0.055)             # metres: the two soft copies a word surfaces from

SHEET = dict(w=2.90, h=2.80, ppm=900)
BADGE_H = 0.27
BADGE = {"booking": 0.98, "quote": 1.08, "invoice": 1.18}

SHELF = dict(w=0.92, h=0.17, ppm=1500)
HER_LINES, HER_FOOT = 256, 528    # Aroha's tile: under the first line stands what changes, under the second only its foot

FACES = ["time", "sent", "wed", "accepted", "paid", "stars", "booked", "aroha"]
FOOT = (455, 690)                 # the band of a tile's face that changes (of 711)

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
except ImportError:  # inside Blender: only the numbers above are wanted
    Image = None


# --------------------------------------------------------------------------
# type, kerned
# --------------------------------------------------------------------------
class Face:
    """One cut of Inter, with its own kerning (Pillow's basic layout has none)."""

    _all = {}

    def __new__(cls, name):
        if name not in cls._all:
            f = super().__new__(cls)
            f.load(name)
            cls._all[name] = f
        return cls._all[name]

    def load(self, name):
        from fontTools.ttLib import TTFont

        self.path = os.path.join(HERE, "fonts", name + ".ttf")
        t = TTFont(self.path)
        self.cmap = t.getBestCmap()
        self.upm = t["head"].unitsPerEm
        self.cap = t["OS/2"].sCapHeight / self.upm
        self.xh = t["OS/2"].sxHeight / self.upm
        g = t["GPOS"].table
        idx = sorted({i for f in g.FeatureList.FeatureRecord if f.FeatureTag == "kern" for i in f.Feature.LookupListIndex})
        self.subs = []
        for i in idx:
            for st in g.LookupList.Lookup[i].SubTable:
                st = getattr(st, "ExtSubTable", st)
                if st.LookupType == 2:
                    self.subs.append((st, {n: k for k, n in enumerate(st.Coverage.glyphs)}))
        self.memo = {}
        self.sizes = {}

    def kern(self, a, b):
        k = (a, b)
        if k in self.memo:
            return self.memo[k]
        ga, gb, v = self.cmap.get(ord(a)), self.cmap.get(ord(b)), 0
        for st, cov in self.subs:
            if ga not in cov:
                continue
            if st.Format == 1:
                r = next((r for r in st.PairSet[cov[ga]].PairValueRecord if r.SecondGlyph == gb), None)
                if r is None:
                    continue
                v = getattr(r.Value1, "XAdvance", 0) or 0
            else:
                c1, c2 = st.ClassDef1.classDefs.get(ga, 0), st.ClassDef2.classDefs.get(gb, 0)
                v = getattr(st.Class1Record[c1].Class2Record[c2].Value1, "XAdvance", 0) or 0
            break
        self.memo[k] = v / self.upm
        return self.memo[k]

    def at(self, px):
        px = round(px, 2)
        if px not in self.sizes:
            self.sizes[px] = ImageFont.truetype(self.path, px, layout_engine=ImageFont.Layout.BASIC)
        return self.sizes[px]


SEMI, MED, REG, BOLD = "InterDisplay-SemiBold", "InterDisplay-Medium", "InterDisplay-Regular", "InterDisplay-Bold"
TSEMI, TMED, TREG = "Inter-SemiBold", "Inter-Medium", "Inter-Regular"


class Sheet:
    """
    A mask to write on, in metres: x from the left edge, z up from the foot.
    `ink` is white; `text` returns the width it used.
    """

    def __init__(self, w, h, ppm, ground=0):
        self.w, self.h, self.k = w, h, ppm
        self.im = Image.new("L", (round(w * ppm), round(h * ppm)), ground)
        self.d = ImageDraw.Draw(self.im)

    def width(self, s, size, face=SEMI, track=0.0):
        F = Face(face)
        f = F.at(1000)
        w = sum(f.getlength(c) / 1000 for c in s) + sum(F.kern(a, b) for a, b in zip(s, s[1:])) + track * (len(s) - 1)
        return w * size

    def text(self, x, z, s, size, face=SEMI, track=0.0, anchor="l", ink=255):
        F, k = Face(face), self.k
        f = F.at(size * k)
        w = self.width(s, size, face, track)
        if anchor == "r":
            x -= w
        elif anchor == "m":
            x -= w / 2
        f1 = F.at(1000)
        X, Z = x * k, (self.h - z) * k
        for i, c in enumerate(s):
            # A colon between figures stands at the figures' middle, not on the line.
            up = 0.082 * size * k if c == ":" and 0 < i < len(s) - 1 and s[i - 1].isdigit() and s[i + 1].isdigit() else 0
            self.d.text((X, Z - up), c, font=f, fill=ink, anchor="ls")
            X += f1.getlength(c) / 1000 * size * k + (F.kern(c, s[i + 1]) * size * k if i + 1 < len(s) else 0) + track * size * k
        return w

    def fit(self, s, size, face, track, room):
        """The size, or the largest that stays inside `room`."""
        w = self.width(s, size, face, track)
        return size if w <= room else size * room / w

    def rule(self, x0, x1, z, t, ink=255):
        k = self.k
        self.d.rectangle((x0 * k, (self.h - z - t / 2) * k, x1 * k - 1, (self.h - z + t / 2) * k - 1), fill=ink)

    def pill(self, x0, z0, x1, z1, r, ink=255):
        k = self.k
        self.d.rounded_rectangle((x0 * k, (self.h - z1) * k, x1 * k, (self.h - z0) * k), r * k, fill=ink)

    def dot(self, x, z, r, ink=255):
        k = self.k
        self.d.ellipse(((x - r) * k, (self.h - z - r) * k, (x + r) * k, (self.h - z + r) * k), fill=ink)

    def tick(self, x, z, s, t, ink=255):
        """A tick, s across, its middle at (x, z), t thick, with round ends."""
        k = self.k
        p = [(x - 0.50 * s, z - 0.02 * s), (x - 0.14 * s, z - 0.38 * s), (x + 0.52 * s, z + 0.40 * s)]
        q = [(a * k, (self.h - b) * k) for a, b in p]
        self.d.line(q, fill=ink, width=max(1, round(t * k)), joint="curve")
        for a, b in q:
            r = t * k / 2
            self.d.ellipse((a - r, b - r, a + r, b + r), fill=ink)

    def star(self, x, z, r, inner=0.47, soft=0.0, ink=255):
        k = self.k
        p = []
        for i in range(10):
            a = math.pi / 2 + i * math.pi / 5
            q = r if i % 2 == 0 else r * inner
            p.append(((x + q * math.cos(a)) * k, (self.h - z - q * math.sin(a)) * k))
        self.d.polygon(p, fill=ink)
        if soft:
            self.d.line([*p, p[0], p[1]], fill=ink, width=round(soft * k), joint="curve")

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        self.im.save(os.path.join(OUT, name), optimize=True)
        return self


def soften(sheet, name, px=6):
    """The word as it looks from inside the glass: two soft copies, small, in one file."""
    im = sheet.im
    w, h = im.width // px, im.height // px
    k = sheet.k / px
    s = im.resize((w, h), Image.BOX)
    a, b = (s.filter(ImageFilter.GaussianBlur(r * k)) for r in BLUR)
    Image.merge("RGB", (a, b, Image.new("L", (w, h), 0))).save(os.path.join(OUT, name), optimize=True)


# --------------------------------------------------------------------------
# the phone
# --------------------------------------------------------------------------
def page():
    """The page's ink, in one file: white type over the photo, dark type under it."""
    ppm = 7.4 * PT  # 2886 px across
    s = Sheet(SCREEN[0], SCREEN[1], ppm)
    m = lambda pt: pt / PT
    X = lambda pt: pt / PT
    Z = lambda pt: SCREEN[1] - pt / PT
    # The status bar.
    s.text(X(40), Z(41), "7:38", m(18), TSEMI, -0.01)
    for i in range(4):
        h = 4.2 + 2.6 * i
        s.pill(X(303 + i * 5.6), Z(40), X(306.8 + i * 5.6), Z(40 - h), m(1.0))
    s.pill(X(333), Z(41), X(357), Z(28.6), m(3.9))
    s.pill(X(334.2), Z(39.8), X(355.8), Z(29.8), m(2.8), 0)
    s.pill(X(335.8), Z(38.2), X(350), Z(31.4), m(1.6))
    s.pill(X(358.6), Z(37.2), X(360.2), Z(32.4), m(0.8))
    # The business, and the menu.
    s.text(X(26), Z(97), "Your Business", m(23), SEMI, -0.018)
    for i in (0, 1):
        s.pill(X(336), Z(88.5 + i * 7.5), X(364), Z(86.1 + i * 7.5), m(1.2))
    # Under the photo: what they do, and what happens next.
    sz = s.fit("Decks built to last.", m(42), SEMI, -0.034, X(338))
    s.text(X(25), Z(455), "Decks built to last.", sz, SEMI, -0.034)
    s.text(X(26), Z(486), "Measured and priced in a day.", m(21), REG, -0.012)
    s.text(X(195), Z(723), "Three questions. That\u2019s it.", m(18.5), REG, -0.008, "m")
    s.pill(X(128), Z(803), X(262), Z(798), m(2.5))
    s.save("page-ink.png")


def button():
    w, h = LABEL
    s = Sheet(w, h, 1100)
    t = "Get a quote"
    sz = s.fit(t, 0.50, SEMI, -0.024, w - 0.06)
    s.text(w / 2, h / 2 - Face(SEMI).cap * sz / 2, t, sz, SEMI, -0.022, "m")
    s.save("button.png")


# --------------------------------------------------------------------------
# the assistant
# --------------------------------------------------------------------------
def say():
    W, H = SAY["w"], SAY["h"]
    M = 0.22  # the text area sits this far inside the glass already; type starts here

    # 7:41pm: the reply.
    s = Sheet(W, H, SAY["ppm"])
    s.text(M, 1.925, "7:41pm", 0.150, TMED, -0.005)
    room = W - 2 * M
    b = "When could we come and measure?"
    sz = s.fit(b, 0.315, SEMI, -0.022, room)
    s.text(M, 1.475, "Hi Sam, thanks for the details.", sz, SEMI, -0.022)
    s.text(M, 1.055, b, sz, SEMI, -0.022)
    s.save("say-reply.png")
    soften(s, "say-reply-soft.png")

    # The three times, each on its own pill.
    s = Sheet(W, H, SAY["ppm"])
    for (x, w), t in zip(PILLS, ("Tue 10am", "Wed 2pm", "Thu 4pm")):
        q = 0.225
        s.text(W / 2 + x, PILL_Z - Face(SEMI).cap * q / 2, t, q, SEMI, -0.016, "m")
    s.save("say-pills.png")

    # 3:12am: a question it hands on. Low in the bubble, and in the middle of it: that is the part of it in the picture then,
    # over the card that asks. (Who asks what, and when, stands on the card.)
    s = Sheet(W, H, SAY["ppm"])
    x = (W - s.width(NIGHT[1], sz, SEMI, -0.022)) / 2
    for z, t in zip(NIGHT_Z, NIGHT):
        s.text(x, z, t, sz, SEMI, -0.022)
    s.save("say-night.png")

    # 6:00pm, as the big clock has it: the day is done, and this one is answered in the very minute they stop. Set large: it is read from the far end of the hall.
    s = Sheet(W, H, SAY["ppm"])
    s.text(M, 1.875, "6:00pm", 0.190, TMED, -0.006)
    for i, t in enumerate(EVENING):
        s.text(M, 1.430 - i * 0.425, t, 0.350, SEMI, -0.022)
    s.save("say-evening.png")

    # The follow-up, at the bend: over the five stars. When it was sent, small, as in the first bubble.
    W, H = SAY2["w"], SAY2["h"]
    M = 0.12
    room = W - 2 * M
    s = Sheet(W, H, SAY2["ppm"])
    s.text(M + 0.01, 1.405, "Deck finished", 0.180, TMED, -0.006)
    b = "How\u2019s the new deck?"
    q = s.fit(b, 0.40, SEMI, -0.026, room)
    s.text(M, 0.90, "Thanks, Sam.", q, SEMI, -0.026)
    s.text(M, 0.90 - q * 1.27, b, q, SEMI, -0.026)
    s.save("say-review.png")

    s = Sheet(W, H, SAY2["ppm"])
    s.text(M + 0.01, 1.405, "One year on", 0.180, TMED, -0.006)
    a, b, c = "Your deck is due for", "an oil. Same day", "as last time?"
    q = s.fit(a, 0.345, SEMI, -0.026, room)
    for i, t in enumerate((a, b, c)):
        s.text(M, 0.95 - i * q * 1.20, t, q, SEMI, -0.026)
    s.save("say-year.png")
    s = Sheet(YES["w"], YES["h"], SAY2["ppm"])
    q = 0.285
    s.text(YES["w"] / 2, YES["h"] / 2 - Face(SEMI).cap * q / 2, "Yes, Wed 2pm", q, SEMI, -0.016, "m")
    s.save("say-yes.png")


# --------------------------------------------------------------------------
# the platform
# --------------------------------------------------------------------------
ROWS = (("Name", "Sam"), ("Job", "New deck, 20 square metres"), ("Email", "sam@example.com"))


def sheets():
    """
    One grid, three times: a title, the same three lines, what this sheet is
    for, and one big answer at the foot. The badge at the foot's left is glass
    (newline.py); only its words are here.
    """
    W, H = SHEET["w"], SHEET["h"]
    L, R = 0.25, W - 0.25

    def base(title):
        """
        The sheet, and beside it its empty form: what stands there before
        anything is filled in. (The ink is a cut heavier: the sun eats small type.)
        """
        s, f = Sheet(W, H, SHEET["ppm"]), Sheet(W, H, SHEET["ppm"])
        for q in (s, f):
            q.text(L - 0.012, 2.335, title, 0.330, SEMI, -0.030)
            q.text(R, 2.335, "Your Business", 0.094, TSEMI if q is s else TMED, -0.006, "r")
            q.rule(L, R, 2.165, 0.0075)
        for i, (k, v) in enumerate(ROWS):
            z = 1.945 - i * 0.232
            for q in (s, f):
                q.text(L, z, k, 0.094, TMED if q is s else TREG, -0.002)
                q.rule(L, R, z - 0.080, 0.0046)
            s.text(L + 0.44, z, v, s.fit(v, 0.140, MED, -0.012, R - L - 0.44), MED, -0.012)
        return s, f

    def lines(s, f, rows):
        for i, (a, b) in enumerate(rows):
            z = 1.100 - i * 0.232
            s.text(L, z, a, 0.112, TMED, -0.008)
            s.text(R, z, b, 0.112, TMED, -0.008, "r")
            if i < len(rows) - 1:
                for q in (s, f):
                    q.rule(L, R, z - 0.080, 0.0046)
        for q in (s, f):
            q.rule(L, R, z - 0.080, 0.0075)

    def foot(s, key, badge, big, size):
        # The badge's words, and the tick, sit on the glass pill.
        zc = 0.38
        s.tick(L + 0.155, zc, 0.088, 0.0165)
        s.text(L + 0.245, zc - Face(TSEMI).cap * 0.118 / 2, badge, 0.118, TSEMI, -0.010)
        s.text(R + 0.008, zc - Face(SEMI).cap * size / 2, big, size, SEMI, -0.034, "r")

    def save(s, f, key):
        s.save(f"sheet-{key}.png")
        f.save(f"sheet-{key}-form.png")

    # Booking: the week, with the day Sam picked.
    s, f = base("Booking")
    cw = (R - L) / 5
    for i, d in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
        x = L + i * cw
        for q in (s, f):
            q.text(x + (0 if i == 0 else 0.055), 1.085, d, 0.094, TREG if q is f else TSEMI if i == 2 else TMED, -0.002)
            if i:
                q.rule(x, x + 0.0040, 0.99, 0.36)
    foot(s, "booking", "Booked", "Wed 2pm", 0.300)
    save(s, f, "booking")

    # The quote: two lines that add up to the total ($5,820 + $3,130 = $8,950).
    s, f = base("Quote")
    lines(s, f, (("Timber and fixings", "$5,820"), ("Labour, four days", "$3,130")))
    foot(s, "quote", "Accepted", "$8,950", 0.330)
    save(s, f, "quote")

    s, f = base("Invoice")
    lines(s, f, (("Deck, as quoted", "$8,950"), ("GST", "Included")))
    foot(s, "invoice", "Paid online", "$8,950", 0.330)
    save(s, f, "invoice")


# --------------------------------------------------------------------------
# the shelf, and Sam's tile
# --------------------------------------------------------------------------
def shelf():
    w, h = SHELF["w"], SHELF["h"]
    s = Sheet(w, h, SHELF["ppm"])
    q = 0.128
    s.text(w / 2, h / 2 - Face(SEMI).xh * q / 2 - 0.004, "For you", q, SEMI, -0.012, "m")
    s.save("foryou.png")


def faces():
    """
    The foot of Sam's tile, state by state (paper white, ink black, like the
    other tiles' prints), and Aroha's whole face. The name and the job stay
    as prints.py drew them.
    """
    S = 2
    W, (a, b) = 1024 * S, FOOT
    h = (b - a) * S
    im = Image.new("L", (W, h * len(FACES)), 255)

    def strip(i, fn):
        s = Sheet(W, h, 1)  # one pixel to the "metre": the tile's own units
        fn(s)
        im.paste(ImageChops.invert(s.im), (0, i * h))

    base = h - (560 - a) * S  # prints.py sets the foot's line at y 560
    big = lambda t: (lambda s: (s.tick(78 * S + 37 * S, base + 32 * S, 62 * S, 13 * S), s.text(78 * S + 104 * S, base - 6 * S, t, 104 * S, SEMI, -0.018)))
    strip(0, lambda s: s.text(78 * S, base, "7:38pm", 62 * S, TREG, -0.005, ink=160))
    strip(1, big("Sent 7:40pm"))
    strip(2, big("Wed 2pm"))
    strip(3, big("Accepted"))
    strip(4, big("Paid"))
    strip(5, lambda s: [s.star(78 * S + (52 + i * 118) * S, base + 26 * S, 50 * S, soft=8 * S) for i in range(5)])
    strip(6, big("Booked again"))
    strip(7, lambda s: s.text(78 * S, base, "3:12am", 62 * S, TREG, -0.005, ink=160))
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, "sam-foot.png"), optimize=True)

    # Aroha's tile: by day the same drawing as everyone's; at twelve past three, what she asked; and that a person
    # has answered it. (Her name stands in the same place on all three: only what is under it changes.)
    y = lambda v: 711 * S - v * S

    def aroha(name, base, lines, rule, foot, when, ink, done=False, hour=160):
        s = Sheet(W, 711 * S, 1)
        s.text(72 * S, y(base), "Aroha", 188 * S, SEMI, -0.028)
        for v, t in lines:
            s.text(78 * S, y(v), t, 82 * S, REG, -0.012, ink=ink)
        s.rule(78 * S, (1024 - 78) * S, y(rule), 3 * S, ink=105)
        if done:
            q = s.fit(when, 104 * S, SEMI, -0.018, (1024 - 78 - 78 - 104) * S)
            s.tick(78 * S + 37 * S, y(foot) + 0.31 * q, 62 * S, 13 * S)
            s.text(78 * S + 104 * S, y(foot), when, q, SEMI, -0.018)
        else:
            s.text(78 * S, y(foot), when, 62 * S, TREG, -0.005, ink=hour)
        ImageChops.invert(s.im).save(os.path.join(OUT, name), optimize=True)

    asked = [(336, "Do I need"), (434, "council consent?")]
    aroha("aroha-day.png", 226, [(338, "Fence, 18 m")], 431.5, 560, "7:02pm", 215)
    aroha("aroha.png", 226, asked, 510, 618, "3:12am", 245, hour=245)      # (the one sign of what time it is: as dark as what she asks)
    aroha("aroha-done.png", 226, asked, 510, 644, "Answered 8:05am", 245, True)


def send():
    """What is on the button that sends a quote: a paper plane, and beside it the tick that takes its place."""
    n, q = 512, 4
    im = Image.new("L", (2 * n * q, n * q), 0)
    d = ImageDraw.Draw(im)
    # The plane: two wings and the fold that parts them, nose to the right, then turned to climb.
    a = math.radians(33)
    k = 0.0325
    turn = lambda x, z: ((0.5 + k * ((x - 11.2) * math.cos(a) - (12 - z) * math.sin(a))) * n * q, (0.5 - k * ((x - 11.2) * math.sin(a) + (12 - z) * math.cos(a))) * n * q)
    soft = 0.030 * n * q
    p = [turn(x, z) for x, z in ((2.7, 20.2), (22.0, 12), (2.7, 3.8), (2.7, 9.9), (15.6, 12), (2.7, 14.1))]
    d.polygon(p, fill=255)
    d.line([*p, p[0], p[1]], fill=255, width=round(soft), joint="curve")
    for x, y in p:
        d.ellipse((x - soft / 2, y - soft / 2, x + soft / 2, y + soft / 2), fill=255)
    s = Sheet(1.0, 1.0, n * q)
    s.tick(0.5, 0.5, 0.50, 0.088)
    im.paste(s.im, (n * q, 0))
    im.resize((2 * n, n), Image.LANCZOS).save(os.path.join(OUT, "send.png"), optimize=True)


ALL = dict(page=page, button=button, say=say, sheets=sheets, faces=faces, shelf=shelf, send=send)

if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if a in ALL] or list(ALL)
    os.makedirs(OUT, exist_ok=True)
    for k in want:
        ALL[k]()
    print("prints ->", OUT, {f: os.path.getsize(os.path.join(OUT, f)) // 1024 for f in sorted(os.listdir(OUT))})
