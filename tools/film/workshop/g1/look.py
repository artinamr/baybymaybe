"""look.py <folder of the farm> <out.jpg> <columns> <width> <second ...>: the pictures nearest those seconds (names are pictures at 30 a second), their time on each."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
D, out, cols, w = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
have = sorted(int(f[:-4]) for f in os.listdir(D) if f.endswith(".jpg"))
want = [float(a) for a in sys.argv[5:]]
if len(want) == 3 and want[2] < 0:                       # from, to, -step
    a, z, s = want; want = [a + i * -s for i in range(int((z - a) / -s) + 1)]
pics = []
for s in want:
    k = min(have, key=lambda n: abs(n / 30 - s))
    if not pics or pics[-1] != k: pics.append(k)
h = round(w * 9 / 16); rows = -(-len(pics) // cols)
sheet = Image.new("RGB", (cols * (w + 4), rows * (h + 4)), (190, 0, 120))
d = ImageDraw.Draw(sheet); font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", max(13, w // 26))
for i, k in enumerate(pics):
    x, y = (i % cols) * (w + 4), (i // cols) * (h + 4)
    sheet.paste(Image.open(f"{D}/{k:05d}.jpg").convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
    d.text((x + 6, y + h - w // 14), f"{k / 30:.2f} s", fill=(230, 0, 90), font=font, stroke_width=2, stroke_fill=(255, 255, 255))
sheet.save(out, quality=90); print(sheet.size, len(pics), "of", len(have))
