"""A contact sheet: python tools/sheet.py <dir> <out.jpg> [cols] [width] [from] [to]"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
d, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
w = int(sys.argv[4]) if len(sys.argv) > 4 else 320
fs = sorted(glob.glob(os.path.join(d, "*.jpg")))
if len(sys.argv) > 6: fs = [f for f in fs if float(sys.argv[5]) <= float(os.path.basename(f)[:-4]) / 1000 <= float(sys.argv[6])]
h = w * 9 // 16
rows = (len(fs) + cols - 1) // cols
im = Image.new("RGB", (cols * w, rows * h))
f = ImageFont.truetype("arial.ttf", max(12, w // 22))
for i, p in enumerate(fs):
    a = Image.open(p).resize((w, h), Image.LANCZOS)
    dr = ImageDraw.Draw(a); s = f"{float(os.path.basename(p)[:-4]) / 1000:g}"
    dr.text((6, 4), s, font=f, fill=(255, 210, 90), stroke_width=2, stroke_fill=(0, 0, 0))
    im.paste(a, ((i % cols) * w, (i // cols) * h))
im.save(out, quality=88); print(len(fs), "frames", im.size)
