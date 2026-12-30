"""
EVERYTHING PRINTED IN THE FILM, as ink masks (white paper, black ink) and
screens, drawn large with Pillow in the site's own typeface. The words follow
docs/BLOG-GUIDE.md: first names only, no phone numbers, no em dashes.

    python film/prints.py <out dir>
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "tex")
os.makedirs(OUT, exist_ok=True)

JOBS = [
    ("Aroha", "Fence, 18 m", "7:02pm"), ("Tom", "Deck repair", "7:04pm"), ("Priya", "Pergola", "7:05pm"), ("Hemi", "New deck, 30 m²", "7:09pm"),
    ("Mei", "Steps and rail", "7:11pm"), ("Jack", "Retaining wall", "7:12pm"), ("Ana", "Garden gate", "7:16pm"), ("Ravi", "Deck, 24 m²", "7:18pm"),
    ("Ella", "Screen fence", "7:21pm"), ("Sione", "Pool fence", "7:22pm"), ("Kate", "Balustrade", "7:25pm"), ("Liam", "Deck oil", "7:27pm"),
    ("Ruby", "Raised beds", "7:28pm"), ("Wiremu", "New deck, 16 m²", "7:30pm"), ("Isla", "Fence repair", "7:31pm"), ("Omar", "Outdoor stairs", "7:33pm"),
    ("Tess", "Pergola roof", "7:34pm"), ("Finn", "Side gate", "7:35pm"), ("Hana", "Deck, 12 m²", "7:36pm"), ("Max", "Timber screen", "7:41pm"),
    ("Zoe", "Front fence", "7:52pm"), ("Dev", "Deck extension", "8:05pm"), ("Maia", "Handrail", "8:20pm"), ("Ollie", "Bench seating", "8:44pm"),
    ("Nina", "Deck, 40 m²", "9:15pm"), ("Luca", "Fence, 32 m", "10:02pm"), ("Freya", "Planter boxes", "11:20pm"), ("Tane", "Boundary fence", "1:10am"),
    ("Bella", "Deck repair", "3:12am"), ("Leo", "Clothesline deck", "5:55am"), ("Grace", "Courtyard deck", "7:08am"), ("Noah", "Privacy screen", "8:30am"),
]
# The ones that come in on the belt round Sam's, in the order they come, three a minute (flow.py: the first is number -28).
EVENING = [
    ("Nikau", "Deck, 18 m²", "7:31pm"), ("Sophie", "Gate and latch", "7:32pm"), ("Arjun", "Pool deck", "7:32pm"), ("Moana", "Front steps", "7:32pm"),
    ("Ben", "Fence, 24 m", "7:33pm"), ("Chloe", "Trellis", "7:33pm"), ("James", "Deck repair", "7:33pm"), ("Leilani", "Balcony rail", "7:34pm"),
    ("George", "Bike shed", "7:34pm"), ("Lucy", "Side gate", "7:34pm"), ("Rawiri", "Carport", "7:35pm"), ("Emma", "Deck, 14 m²", "7:35pm"),
    ("Vikram", "Retaining wall", "7:35pm"), ("Rose", "Raised beds", "7:36pm"), ("Pita", "Boundary fence", "7:36pm"), ("Jess", "Outdoor stairs", "7:36pm"),
    ("Theo", "Pergola", "7:37pm"), ("Mere", "New deck, 28 m²", "7:37pm"), ("Harry", "Fence repair", "7:37pm"), ("Alice", "Deck oil", "7:38pm"),
    ("Ivy", "Window seat", "7:38pm"), ("Caleb", "Ramp and rail", "7:38pm"), ("Yuki", "Screen fence", "7:38pm"), ("Daniel", "Deck extension", "7:39pm"),
    ("Olivia", "Handrail", "7:39pm"), ("Tui", "Deck stain", "7:39pm"), ("Amelia", "Garden gate", "7:40pm"), ("Manaia", "New deck, 36 m²", "7:40pm"),
    ("Jonah", "Courtyard deck", "7:40pm"), ("Harriet", "Planter boxes", "7:41pm"), ("Arlo", "Fence, 40 m", "7:41pm"), ("Maeve", "Privacy screen", "7:41pm"),
]
# The ones who have stood before the slow page the longest. In the queue nobody sent theirs in the night, so its own sheet
# has these in the places of the night's (JOBS 19 to 31): enough names for no two of the same in one picture.
WAITED = [
    ("Holly", "Deck, 22 m²", "6:36pm"), ("Ngaire", "Gate repair", "6:38pm"), ("Oscar", "Deck sanding", "6:41pm"), ("Kiri", "Fence, 26 m", "6:43pm"),
    ("Simon", "Stair treads", "6:44pm"), ("Lani", "Rooftop deck", "6:47pm"), ("Hugo", "Screen wall", "6:49pm"), ("Anika", "Deck lighting", "6:50pm"),
    ("Matiu", "Pergola, 4 m", "6:52pm"), ("Clara", "Fence paint", "6:54pm"), ("Tama", "Raised deck", "6:55pm"), ("Julia", "Timber edging", "6:58pm"),
    ("Blake", "Deck, 34 m²", "7:00pm"),
]
COLS, ROWS = 8, 8
CW, CH = 1024, 711  # one tile's face, 0.72 x 0.50 m


def font(weight, size, display=True):
    fam = "InterDisplay" if display else "Inter"
    return ImageFont.truetype(os.path.join(HERE, "fonts", f"{fam}-{weight}.ttf"), int(size))


def text(d, xy, s, f, fill, track=0.0, anchor="ls"):
    """Text with letter-spacing (in ems), kerned."""
    x, y = xy
    if anchor[0] in "mr":
        w = width(s, f, track)
        x -= w / 2 if anchor[0] == "m" else w
    if not track:
        d.text((x, y), s, font=f, fill=fill, anchor="l" + anchor[1])
        return
    for i, ch in enumerate(s):
        d.text((x, y), ch, font=f, fill=fill, anchor="l" + anchor[1])
        pair = s[i:i + 2]
        adv = f.getlength(pair) - f.getlength(pair[1]) if len(pair) == 2 else f.getlength(ch)
        x += adv + track * f.size


def width(s, f, track=0.0):
    return f.getlength(s) + track * f.size * max(0, len(s) - 1)


def tile_face(d, x, y, name, job, foot, k=1.0):
    """A job as it is printed on a tile (ink is 0, bare glaze is 255)."""
    text(d, (x + 72 * k, y + 226 * k), name, font("SemiBold", 188 * k), 0, -0.028)
    text(d, (x + 78 * k, y + 338 * k), job, font("Regular", 82 * k), 40, -0.012)
    d.rectangle((x + 78 * k, y + 430 * k, x + (CW - 78) * k, y + 433 * k), fill=150)
    text(d, (x + 78 * k, y + 560 * k), foot, font("Regular", 62 * k, False), 95, -0.005)


def atlas(name="jobs", jobs=JOBS + EVENING):
    im = Image.new("L", (COLS * CW, ROWS * CH), 255)
    d = ImageDraw.Draw(im)
    for i, (n, j, t) in enumerate(jobs):
        tile_face(d, (i % COLS) * CW, (i // COLS) * CH, n, j, t)
    im.save(os.path.join(OUT, name + ".png"), optimize=True)


QUEUE = JOBS[:19] + WAITED + EVENING


def sam():
    """Sam's own tile, through the film: the job, then what each press puts on it, then what the new line does."""
    S = 2
    W, H = CW * S, CH * S

    def sheet():
        im = Image.new("L", (W, H), 255)
        return im, ImageDraw.Draw(im)

    im, d = sheet()
    tile_face(d, 0, 0, "Sam", "New deck, 20 m²", "7:38pm", S)
    im.save(os.path.join(OUT, "sam-job.png"), optimize=True)

    def form(title, paid=False, lines=3):
        im, d = sheet()
        text(d, (150, 250), title, font("SemiBold", 176), 0, -0.026)
        d.rectangle((150, 330, W - 150, 338), fill=60)
        for i, (k, v) in enumerate((("Name", "Sam"), ("Job", "New deck, 20 m²"), ("Email", "sam@example.com"))[:lines]):
            y = 520 + i * 210
            text(d, (156, y), k, font("Regular", 104, False), 110)
            text(d, (520, y), v, font("Medium", 128), 0, -0.014)
            d.rectangle((156, y + 58, W - 150, y + 62), fill=185)
        if paid:
            st = Image.new("L", (1000, 420), 0)
            sd = ImageDraw.Draw(st)
            sd.rounded_rectangle((22, 22, 978, 398), 60, outline=255, width=30)
            text(sd, (500, 302), "PAID", font("Bold", 280), 255, 0.03, "ms")
            st = st.rotate(9, expand=True, resample=Image.BICUBIC)
            paidm = Image.new("L", (W, H), 0)
            paidm.paste(st, (W - st.width - 70, 40))
            paidm.save(os.path.join(OUT, "sam-paid.png"), optimize=True)
        return im

    for key, title in (("sheet", "Spreadsheet"), ("quote", "Quote"), ("invoice", "Invoice")):
        form(title).save(os.path.join(OUT, f"sam-{key}.png"), optimize=True)
    form("Invoice", True)


if __name__ == "__main__":
    atlas()
    sam()
    print("prints ->", OUT, sorted(os.listdir(OUT)))


# ---- the split-flap board's letters --------------------------------------------
GLYPHS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:%.',&+-/£$?!"
GC, GR = 10, 5
GW, GH = 410, 660  # one flap pair, 1.06 x 1.706 m


def flaps():
    im = Image.new("L", (GC * GW, GR * GH), 0)
    d = ImageDraw.Draw(im)
    f = font("SemiBold", 590)
    for i, ch in enumerate(GLYPHS):
        x, y = (i % GC) * GW, (i // GC) * GH
        if ch == " ":
            continue
        cell = Image.new("L", (GW * 2, GH), 0)
        cd = ImageDraw.Draw(cell)
        # Cap height centred on the hinge; a wide letter is drawn in a little to stay on its flap.
        cd.text((GW, GH / 2 + 590 * 0.727 / 2), ch, font=f, fill=255, anchor="ms")
        x0, _, x1, _ = cell.getbbox()
        w = x1 - x0
        g = cell.crop((x0, 0, x1, GH))
        lim = GW - 44
        if w > lim:
            g = g.resize((lim, GH), Image.LANCZOS)
            w = lim
        im.paste(g, (x + (GW - w) // 2, y))
    im.save(os.path.join(OUT, "flaps.png"), optimize=True)


if __name__ == "__main__":
    flaps()
