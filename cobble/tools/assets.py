#!/usr/bin/env python3
"""Makes every picture the site uses from the footage and screens Cobble already
publishes. Only resizes, crops and packs. Nothing is generated or retouched.

usage: python3 tools/assets.py <path to a checkout of cobble-ai/website>

Swap in sharper originals: put them in that checkout under the same names and
run this again. RAW_CROP and SHOT_T below say which part and which moment.
"""
import subprocess, sys, io, os
from pathlib import Path
from PIL import Image

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "/home/user/cobble-ai/website") / "public"
OUT = Path(__file__).resolve().parent.parent / "public"
(OUT / "img").mkdir(parents=True, exist_ok=True)
(OUT / "video").mkdir(parents=True, exist_ok=True)

# ---- the 20 raw clips -> clips.webp, 5 x 4 cells of 252 x 184 --------------------
# The stills carry a burnt-in duration label bottom right, so each is trimmed to a
# part without it. Durations live in src/content/reel.mjs and are set as real text.
CW, CH = 252, 184
RAW_CROP = {i: (0, 0, 252, 184) for i in range(14)}
RAW_CROP[8] = (128, 0, 328, 146)
RAW_CROP[4] = (4, 0, 256, 184)
for i in range(14, 19):
    RAW_CROP[i] = (38, 0, 290, 184)
RAW_CROP[19] = (62, 0, 314, 184)
sheet = Image.new("RGB", (CW * 5, CH * 4))
for i in range(20):
    im = Image.open(SRC / f"board/clip-{i}.webp").convert("RGB").crop(RAW_CROP[i]).resize((CW, CH), Image.LANCZOS)
    sheet.paste(im, ((i % 5) * CW, (i // 5) * CH))
sheet.save(OUT / "img/clips.webp", quality=84, method=6)

# ---- the reel's 16 shots -> shots.webp, 4 x 4 cells of 512 x 288 -----------------
REEL = SRC / "board/reel.mp4"
SHOT_T = [0.60, 1.77, 3.33, 4.29, 5.58, 9.71, 13.98, 15.62, 17.66, 19.23, 22.50, 24.55, 25.36, 26.11, 27.34, 28.34]
STRIP = (0, 437, 720, 842)          # where the footage sits in the 720 x 1280 reel
def frame(t):
    png = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(REEL), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")
SW, SH = 512, 288
shots = Image.new("RGB", (SW * 4, SH * 4))
for i, t in enumerate(SHOT_T):
    im = frame(t).crop(STRIP)
    if i == 3:                       # this shot is shown smaller for a moment, on black
        im = im.crop((74, 42, 644, 363))
    shots.paste(im.resize((SW, SH), Image.LANCZOS), ((i % 4) * SW, (i // 4) * SH))
shots.save(OUT / "img/shots.webp", quality=80, method=6)
shots.resize((768, 432), Image.LANCZOS).save(OUT / "img/shots-small.webp", quality=78, method=6)     # for the timeline on the phone's own screen

# ---- posters, screens, people -----------------------------------------------------
frame(0.60).save(OUT / "img/reel.webp", quality=82, method=6)
frame(0.60).resize((360, 640), Image.LANCZOS).save(OUT / "img/reel-small.webp", quality=82, method=6)
ed = Image.open(SRC / "board/editor.webp").convert("RGB")
ed.save(OUT / "img/editor.webp", quality=88, method=6)
ed.resize((640, 1386), Image.LANCZOS).save(OUT / "img/editor-640.webp", quality=88, method=6)   # for screens that can't show more
for n, who in ((1, "sid"), (2, "peter")):
    Image.open(SRC / f"hero/founder-{n}.jpg").convert("RGB").save(OUT / f"img/{who}.webp", quality=88, method=6)

# ---- the reel, as it is --------------------------------------------------------------
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(REEL), "-c", "copy", "-an", "-movflags", "+faststart", str(OUT / "video/reel.mp4")], check=True)
# The small one runs in the phone at the top. A keyframe every half second, so its timeline can be dragged.
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(REEL), "-t", "28.85", "-an", "-vf", "scale=396:704:flags=lanczos", "-c:v", "libx264", "-preset", "veryslow", "-pix_fmt", "yuv420p", "-g", "15", "-keyint_min", "15", "-sc_threshold", "0", "-bf", "2", "-crf", "29", "-movflags", "+faststart", str(OUT / "video/reel-small.mp4")], check=True)
for p in sorted((OUT / "img").glob("*")) + sorted((OUT / "video").glob("*")):
    size = Image.open(p).size if p.suffix == ".webp" else ""
    print(f"{p.name:14s} {os.path.getsize(p)/1024:8.1f} KB  {size}")
