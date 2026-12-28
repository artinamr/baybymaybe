"""Every third picture of a run, side by side: motion_strip.py DIR out.png t0 t1 [every 3] [across 10] [width 190] [rate 30]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont
d, out, a, b = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
every = int(sys.argv[5]) if len(sys.argv) > 5 else 3
across = int(sys.argv[6]) if len(sys.argv) > 6 else 10
TW = int(sys.argv[7]) if len(sys.argv) > 7 else 190
TH = round(TW / 0.8)
RATE = int(sys.argv[8]) if len(sys.argv) > 8 else 30
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", max(12, TW // 14))
F = [f for f in range(int(round(a * RATE)), int(round(b * RATE)) + 1, every) if os.path.exists(f"{d}/{f:05d}.png")]
rows = -(-len(F) // across)
s = Image.new("RGB", (across * (TW + 3) - 3, rows * (TH + 3) - 3), (90, 90, 90))
q = ImageDraw.Draw(s)
for k, f in enumerate(F):
    im = Image.open(f"{d}/{f:05d}.png").convert("RGB")
    if im.size != (TW, TH):
        im = im.resize((TW, TH), Image.LANCZOS)
    x, y = (k % across) * (TW + 3), (k // across) * (TH + 3)
    s.paste(im, (x, y))
    q.text((x + 5, y + 2), f"{f / RATE:.3f}", fill=(255, 255, 255), font=font)
s.save(out)
print(out, s.size, len(F), "pictures")
