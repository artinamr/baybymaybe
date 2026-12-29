"""Before and after, one over the other, from two folders of motion.py: before_after.py DIR_BEFORE DIR_AFTER out.png t0 t1 every across height x0,x1,y1 (parts of the picture)"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont
A, B, out, t0, t1, ev, ac, h = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7]), int(sys.argv[8])
x0, x1, y1 = (float(v) for v in sys.argv[9].split(",")) if len(sys.argv) > 9 else (0, 1, 1)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)
def one(d, f, word, col):
    im = Image.open(os.path.join(d, f"{f:05d}.png")).convert("RGB")
    im = im.crop((int(im.width * x0), 0, int(im.width * x1), int(im.height * y1)))
    im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    q = ImageDraw.Draw(im)
    q.rectangle((0, 0, 118, 22), fill=(0, 0, 0))
    q.text((4, 0), f"{f / 30:.2f} {word}", fill=col, font=font)
    return im
fs = [f for f in range(int(round(t0 * 30)), int(round(t1 * 30)) + 1, ev) if all(os.path.exists(os.path.join(d, f"{f:05d}.png")) for d in (A, B))]
P = [(one(A, f, "before", (200, 200, 200)), one(B, f, "after", (255, 220, 120))) for f in fs]
w = P[0][0].width + 3
n = (len(P) + ac - 1) // ac
s = Image.new("RGB", (w * ac, (2 * h + 12) * n), (90, 90, 90))
for i, (a, b) in enumerate(P):
    s.paste(a, (i % ac * w, i // ac * (2 * h + 12)))
    s.paste(b, (i % ac * w, i // ac * (2 * h + 12) + h + 3))
s.save(out)
print(out, s.size, len(P), "moments")
