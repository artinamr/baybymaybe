"""Pictures of a motion folder in rows, large: sheet_rows.py DIR out.png t0 t1 every across height [x0,x1 as parts of the width]  (30 a second)"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont
d, out, t0, t1, ev, ac, h = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7])
x0, x1 = (float(v) for v in sys.argv[8].split(",")) if len(sys.argv) > 8 else (0, 1)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
ims = []
for f in range(int(round(t0 * 30)), int(round(t1 * 30)) + 1, ev):
    p = os.path.join(d, f"{f:05d}.png")
    if not os.path.exists(p):
        continue
    im = Image.open(p).convert("RGB")
    im = im.crop((int(im.width * x0), 0, int(im.width * x1), im.height))
    im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    q = ImageDraw.Draw(im)
    q.rectangle((0, 0, 58, 20), fill=(0, 0, 0))
    q.text((4, 0), f"{f / 30:.2f}", fill=(255, 230, 150), font=font)
    ims.append(im)
w = ims[0].width + 3
n = (len(ims) + ac - 1) // ac
s = Image.new("RGB", (w * ac, (h + 3) * n), (90, 90, 90))
for i, im in enumerate(ims):
    s.paste(im, (i % ac * w, i // ac * (h + 3)))
s.save(out)
print(out, s.size, len(ims))
