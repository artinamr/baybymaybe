"""
The film with its words, as one video to look at (the page itself does this live):
    python tools/preview.py <dir of numbered frames> <fps> <out.mp4> [height] [from to]
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
sys.path.insert(0, HERE)
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules[k] = MagicMock()
import numpy as np
from PIL import Image, ImageDraw

import cards as K
import words as W

FF = r"C:\Nerodyn\tools\ffmpeg\ffmpeg-n8.1-latest-win64-gpl-8.1\bin\ffmpeg.exe"
src, fps, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
h = int(sys.argv[4]) if len(sys.argv) > 4 else 720
lo, hi = (float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (0, 1e9)
w = h * 16 // 9
ims = sorted(f for f in os.listdir(src) if re.match(r"\d+\.(jpg|png)$", f))
ims = [f for f in ims if lo <= int(f.split(".")[0]) / fps <= hi]


def layer(c, t):
    """One card's words and the soft ground behind them, by themselves: (colour, how much), twice."""
    blk = W.lay(Image.new("RGB", (W.W, W.H), (0, 0, 0)), t, shade=False)
    wht = W.lay(Image.new("RGB", (W.W, W.H), (255, 255, 255)), t, shade=False)
    b, q = (np.asarray(i.resize((w, h), Image.LANCZOS), np.float32) / 255 for i in (blk, wht))
    a = 1 - (q - b).mean(-1, keepdims=True)
    s0 = np.asarray(W.lay(Image.new("RGB", (W.W, W.H), (0, 0, 0)), t).resize((w, h), Image.BILINEAR), np.float32) / 255
    s1 = np.asarray(W.lay(Image.new("RGB", (W.W, W.H), (255, 255, 255)), t).resize((w, h), Image.BILINEAR), np.float32) / 255
    return s0, s1 - s0                             # result = s0 + im * (s1 - s0): words and ground together, exactly


cards = []
for c in K.CARDS:
    t = (c[2] + c[3]) / 2
    cards.append((c[2], c[3], *layer(c, t)))


def frame(f):
    t = int(f.split(".")[0]) / fps
    im = Image.open(os.path.join(src, f)).convert("RGB")
    if im.size != (w, h):
        im = im.resize((w, h), Image.LANCZOS)
    x = None
    for a, b, s0, s1 in cards:
        k = min((t - a) / 0.45, (b - t) / 0.3, 1.0)
        if k <= 0:
            continue
        k = k * k * (3 - 2 * k)
        x = np.asarray(im, np.float32) / 255 if x is None else x
        x = x * (1 - k) + (s0 + x * s1) * k
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes() if x is not None else im.tobytes()


p = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", f"{fps:g}", "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
with ThreadPoolExecutor(3) as ex:
    q = 24
    for i in range(0, len(ims), q):
        for d in ex.map(frame, ims[i:i + q]):
            p.stdin.write(d)
p.stdin.close()
p.wait()
print(out, len(ims), "frames", round(os.path.getsize(out) / 1e6, 1), "MB")
