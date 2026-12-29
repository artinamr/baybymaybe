#!/usr/bin/env python3
"""Packs the stills of Sid's and Cobble's other videos, and the app's own screens, into the
pictures the site uses. Only crops, resizes and packs. Nothing is generated or retouched.

usage: python3 tools/cast.py <folder with the stills> <folder with the App Store screens>

The footer's letters also use five moments of Peter's reel, taken out of public/video/reel.mp4
with ffmpeg.

The stills are the public covers of videos on Sid's YouTube channel (docs/SOURCES.md says
which), saved as <video id>-<1|2|3>.jpg. The screens are 1.png to 6.png, the way the App
Store shows them. Got the original footage? Export the same moments under the same names,
at any size, and run this again: every crop is a share of the picture.

Raw footage has no captions on it, so the stones use the part of each still above or below
the words that were burnt in later. The finished reels use the whole still, words and all.
"""
import io
import subprocess
import sys
from pathlib import Path
from PIL import Image

STILLS, SCREENS = Path(sys.argv[1]), Path(sys.argv[2])
OUT = Path(__file__).resolve().parent.parent / "public" / "img"

TALK, PARK, BUILD, HOME, WEEK, EXAM, HACK, AWAY, TRIP, NOTES, NERD, LIFE, AGE = (
    "ad0a1hs49Ys", "jX9RETEB1eg", "7ffOFo3vj-s", "wedoog1UqpI", "11JSPGlQkpc", "YbpUTSrjjFY", "w2gwkct3WXw",
    "5lXFYvswhoQ", "yCtUIZFjpu4", "3sZaRO_mN-M", "h1ftghxWAPI", "92Nmr1RPJiI", "KBS5KNbmsIE")
TOWN = "thJ53VWdbZc"                                     # Cobble's own animated ad
HELLO, LATE, REAL, YEAR = "DNhl_szkGt8", "Ji1YzvdMdIg", "cTU2d02xlQU", "gG4bP_KXsbM"   # sideways videos

# name: (video, still, left, top, width) in thousandths of the still's width; the height follows from the shape
def crop(video, still, x, y, w, shape):
    f = next(p for p in (STILLS / f"{video}-{still}.jpg", STILLS / f"{video}-maxres{still}.jpg") if p.exists())
    im = Image.open(f).convert("RGB"); k = im.width / 1000
    box = (x * k, y * k, (x + w) * k, (y + w / shape) * k)
    if box[2] > im.width + 1 or box[3] > im.height + 1: raise SystemExit(f"{f.name}: the crop {box} is outside {im.size}")
    return im.crop(tuple(round(v) for v in box))

# A moment of Peter's reel: seconds in, then left, top and height in pixels of its 720 x 1280.
def reel(t, x, y, h, shape):
    png = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(OUT.parent / "video" / "reel.mp4"), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB").crop((x, y, round(x + h * shape), y + h))

def pack(cells, across, size, name, quality):
    w, h = size; down = -(-len(cells) // across)
    sheet = Image.new("RGB", (across * w, down * h))
    for i, c in enumerate(cells): sheet.paste((crop if isinstance(c[0], str) else reel)(*c, w / h).resize(size, Image.LANCZOS), ((i % across) * w, (i // across) * h))
    sheet.save(OUT / f"{name}.webp", quality=quality, method=6)
    print(f"{name}.webp", sheet.size, f"{(OUT / f'{name}.webp').stat().st_size / 1024:.0f} KB", len(cells), "cells")

# ---- raw footage: 8 x 4 cells of 384 x 288 (src/content/cast.mjs says which is which) ----
pack([
    (TALK, 1, 80, 303, 722), (TALK, 2, 5, 104, 985), (TALK, 3, 96, 274, 770), (PARK, 3, 74, 296, 852),
    (PARK, 2, 74, 267, 852), (BUILD, 1, 326, 437, 648), (BUILD, 2, 74, 259, 889), (BUILD, 3, 111, 311, 815),
    (HOME, 2, 0, 363, 990), (WEEK, 2, 0, 252, 990), (WEEK, 1, 0, 259, 990), (EXAM, 2, 222, 289, 741),
    (HACK, 3, 22, 0, 975), (AWAY, 1, 37, 481, 926), (AWAY, 2, 52, 481, 919), (NOTES, 2, 0, 889, 990),
    (NERD, 3, 148, 311, 841), (LIFE, 3, 111, 222, 870), (AGE, 2, 0, 222, 1000), (TRIP, 2, 0, 911, 990),
    (HELLO, 1, 375, 10, 625), (HELLO, 2, 275, 20, 612), (HELLO, 3, 175, 25, 612), (LATE, 1, 300, 110, 427),
    (LATE, 3, 262, 70, 483), (REAL, 1, 225, 0, 750), (REAL, 3, 50, 0, 750), (YEAR, 2, 225, 20, 625),
    (YEAR, 3, 150, 80, 540), (TOWN, 1, 44, 481, 900), (TOWN, 2, 0, 400, 996), (TOWN, 3, 111, 556, 781),
], 8, (384, 288), "cast", 80)

# ---- upright shots: 9 x 2 cells of 360 x 640 ------------------------------------------------
pack([
    (TALK, 1, 0, 0, 1000), (TALK, 2, 0, 0, 1000), (TALK, 3, 0, 0, 1000),                                       # as posted, his captions on
    (REAL, 1, 386, 0, 316), (REAL, 2, 404, 6, 270), (REAL, 3, 357, 0, 316),                                    # talking to the camera, no captions on it: the style card's
    (BUILD, 1, 370, 0, 520), (NOTES, 2, 333, 889, 500), (BUILD, 3, 407, 60, 480), (BUILD, 2, 400, 0, 520),      # hands, screens, work
    (PARK, 2, 259, 0, 519), (TOWN, 3, 178, 0, 640), (WEEK, 2, 198, 0, 565), (PARK, 3, 265, 0, 545),
    (HACK, 3, 292, 0, 413), (HOME, 2, 167, 0, 628), (NERD, 3, 289, 0, 533), (TOWN, 2, 150, 0, 645),
], 9, (360, 640), "upright", 80)

# ---- what the letters at the foot of the page are cut from: 6 x 2 cells of 360 x 480 ---------
pack([
    (TOWN, 1, 130, 270, 680), (22.2, 240, 440, 270), (TRIP, 1, 300, 900, 650), (TOWN, 3, 140, 270, 680), (13.3, 20, 440, 380), (16.95, 428, 440, 380),
    (PARK, 3, 190, 60, 690), (EXAM, 2, 100, 900, 650), (TOWN, 2, 60, 90, 790), (25.4, 190, 440, 270), (REAL, 1, 290, 0, 420), (HOME, 1, 170, 180, 690),
], 6, (360, 480), "word", 78)

# ---- the app's own screens, out of the App Store pictures ------------------------------------
for n, name in ((1, "app-edit"), (2, "app-ready"), (3, "app-ask"), (4, "app-captions"), (6, "app-export")):
    im = Image.open(SCREENS / f"{n}.png").convert("RGB")
    im.crop((133, 470, 1073, 2512)).save(OUT / f"{name}.webp", quality=86, method=6)
    print(f"{name}.webp", (940, 2042), f"{(OUT / f'{name}.webp').stat().st_size / 1024:.0f} KB")
