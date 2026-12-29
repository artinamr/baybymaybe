#!/usr/bin/env python3
"""Packs the stills of Sid's and Cobble's other videos, and the app's own screens, into the
pictures the site uses. Only crops, resizes and packs. Nothing is generated or retouched.

usage: python3 tools/cast.py <Sid's stills> <the App Store screens> <the pictures on cobble.video>

Sid's stills are the public covers of videos on his YouTube channel (docs/SOURCES.md says
which), saved as <video id>-<1|2|3>.jpg. The screens are 1.png to 6.png, the way the App
Store shows them. The pictures are the ones on cobble.video under their own names, with the
launch reel, main.mp4, next to them. Got the original footage? Export the same moments under
the same names, at any size, and run this again: every crop is a share of the picture.

The clips that play in the wall start as stills, so the first ten cells are their first
frames. Which clips those are is in tools/cut.py. Two of the footer's letters use moments of
Peter's reel, out of public/video/reel.mp4.

Raw footage has no captions on it, so the stones use the part of each still above or below
the words that were burnt in later. The finished reels use the whole still, words and all.
"""
import io
import subprocess
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cut

STILLS, SCREENS, SITE = (Path(a) for a in sys.argv[1:4])
cut.FILE[cut.LAUNCH] = SITE / "main.mp4"
OUT = Path(__file__).resolve().parent.parent / "public" / "img"

BUILD, AWAY, TRIP, NERD = "7ffOFo3vj-s", "5lXFYvswhoQ", "yCtUIZFjpu4", "h1ftghxWAPI"
HELLO, REAL = "DNhl_szkGt8", "cTU2d02xlQU"               # sideways videos
TOWN = "thJ53VWdbZc"                                     # Cobble's own animated ad

# (video, still, left, top, width) in thousandths of the still's width; the height follows from
# the shape. A picture from cobble.video has a name and no number.
def crop(video, still, x, y, w, shape):
    f = next(p for p in (SITE / f"{video}.jpg", STILLS / f"{video}-{still}.jpg", STILLS / f"{video}-maxres{still}.jpg") if p.exists())
    im = Image.open(f).convert("RGB"); k = im.width / 1000
    box = (x * k, y * k, (x + w) * k, (y + w / shape) * k)
    if box[2] > im.width + 1 or box[3] > im.height + 1: raise SystemExit(f"{f.name}: the crop {box} is outside {im.size}")
    return im.crop(tuple(round(v) for v in box))

# A moment of Peter's reel: seconds in, then left, top and height in pixels of its 720 x 1280.
def reel(t, x, y, h, shape):
    png = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(OUT.parent / "video" / "reel.mp4"), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB").crop((x, y, round(x + h * shape), y + h))

def picture(c, w, h):
    if isinstance(c, str) or len(c) == 2: return cut.first(c, w, h)             # a shot from tools/cut.py
    return (crop if isinstance(c[0], str) else reel)(*c, w / h)

def pack(cells, across, size, name, quality):
    w, h = size; down = -(-len(cells) // across)
    sheet = Image.new("RGB", (across * w, down * h))
    for i, c in enumerate(cells): sheet.paste(picture(c, w, h).resize(size, Image.LANCZOS), ((i % across) * w, (i // across) * h))
    sheet.save(OUT / f"{name}.webp", quality=quality, method=6)
    print(f"{name}.webp", sheet.size, f"{(OUT / f'{name}.webp').stat().st_size / 1024:.0f} KB", len(cells), "cells")

# ---- the wall: 8 x 4 cells of 384 x 288 (src/content/cast.mjs says which is which) ----
pack([clip[0] for clip in cut.WALL] + [                                                     # 0 to 9: the clips that play
    (HELLO, 1, 375, 10, 625), (HELLO, 2, 275, 20, 612), (HELLO, 3, 175, 25, 612),           # Sid, hello
    (TOWN, 1, 44, 481, 900), (TOWN, 2, 0, 400, 996), (TOWN, 3, 111, 556, 781),              # Cobble's ad
    ("clip-2", None, 10, 90, 900), ("clip-1", None, 17, 75, 633),                           # a cobblestone, and Peter having a closer look
    ("clip-5", None, 250, 50, 712), ("clip-6", None, 120, 190, 800),                        # Peter with the globe, and in the park
    ("broll-2", None, 40, 0, 800), ("broll-1", None, 100, 180, 800),                        # Sid: how to win
    (TRIP, 2, 0, 911, 990), (AWAY, 1, 37, 481, 926), (AWAY, 2, 52, 481, 919),
    (REAL, 1, 225, 0, 750), (REAL, 3, 50, 0, 750),
    ("clip-3", None, 80, 130, 840), ("clip-4", None, 100, 280, 560),                        # Peter in the mirror, and the first cut of "It's called"
    (NERD, 3, 148, 311, 841), ("broll-3", None, 89, 133, 889), (BUILD, 3, 111, 311, 815),
], 8, (384, 288), "cast", 80)

# ---- the style card's preview: Sid talking to the camera, no captions on it: 3 x 1 cells of 360 x 640 ----
pack([(REAL, 1, 386, 0, 316), (REAL, 2, 404, 6, 270), (REAL, 3, 357, 0, 316)], 3, (360, 640), "style", 80)

# ---- the three kinds of video: what each stands on, and a still of every clip for the row under it ----
for name, shot in (("talk", ("sid together", 48)), ("voice", ("everything", 10)), ("song", ("shed", 50))): pack([shot], 1, (528, 296), name, 82)
pack([(shot, skip + n // 2) for kind in cut.KINDS.values() for shot, skip, n in kind], 17, (108, 60), "strips", 76)

# ---- Sid and Peter's teaser: the frame it stands on, "together" ----
cut.frame(cut.LAUNCH, cut.US + 87, cut.BOTH).save(OUT / "us.webp", quality=80, method=6)

# ---- what the letters at the foot of the page are cut from: 6 x 2 cells of 360 x 480 ---------
pack([
    ("clip-5", None, 0, 25, 410), ("clip-2", None, 130, 130, 450), ("clip-3", None, 200, 130, 560), (TOWN, 3, 140, 270, 680), ("timber", 7), ("broll-1", None, 150, 180, 700),
    (TOWN, 1, 130, 270, 680), ("clip-1", None, 20, 75, 560), ("clip-4", None, 120, 300, 420), (25.4, 190, 440, 270), (TOWN, 2, 60, 90, 790), "digging",
], 6, (360, 480), "word", 78)

# ---- the app's own screens, out of the App Store pictures ------------------------------------
for n, name in ((1, "app-edit"), (2, "app-ready"), (3, "app-ask"), (4, "app-captions"), (6, "app-export")):
    im = Image.open(SCREENS / f"{n}.png").convert("RGB")
    im.crop((133, 470, 1073, 2512)).save(OUT / f"{name}.webp", quality=86, method=6)
    print(f"{name}.webp", (940, 2042), f"{(OUT / f'{name}.webp').stat().st_size / 1024:.0f} KB")
