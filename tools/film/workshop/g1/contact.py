"""contact.py <out.jpg> <columns> <width> <folder> <from s> <to s>: what watch.mjs caught, the time since Play (and the film's own) on each."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
out, cols, w, D, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], float(sys.argv[5]), float(sys.argv[6])
fs = [f for f in sorted(os.listdir(D)) if a <= float(f.split("_")[1][:-1]) <= b]
ims = [Image.open(f"{D}/{f}").convert("RGB") for f in fs]
h = round(ims[0].height * w / ims[0].width)
rows = -(-len(ims) // cols)
sheet = Image.new("RGB", (cols * (w + 4), rows * (h + 4)), (190, 0, 120))
d = ImageDraw.Draw(sheet); font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", max(12, w // 26))
for i, (f, im) in enumerate(zip(fs, ims)):
    x, y = (i % cols) * (w + 4), (i // cols) * (h + 4)
    sheet.paste(im.resize((w, h), Image.LANCZOS), (x, y))
    s = f[:-4].split("_"); d.text((x + 5, y + h - w // 9), f"{s[1]}  film {s[2]}", fill=(220, 0, 90), font=font, stroke_width=2, stroke_fill=(255, 255, 255))
sheet.save(out, quality=88); print(sheet.size, len(fs))
