"""crops.py <out.jpg> <columns> <width> <from> <to> <every nth picture> <x0,y0,x1,y1>: one corner of the preview, picture after picture, its seconds on it"""
import math, sys
from PIL import Image, ImageDraw, ImageFont
out, cols, w, a, z, nth = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
x0, y0, x1, y1 = (float(v) for v in sys.argv[7].split(","))
box = (round(x0 * 640), round(y0 * 360), round(x1 * 640), round(y1 * 360))
h = round(w * (box[3] - box[1]) / (box[2] - box[0]))
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 12)
ns = list(range(math.ceil(a * 15), math.floor(z * 15) + 1, nth))
rows = -(-len(ns) // cols)
sheet = Image.new("RGB", (cols * (w + 2), rows * (h + 2)), (190, 0, 120))
d = ImageDraw.Draw(sheet)
for i, n in enumerate(ns):
    f = f"C:/Nerodyn/story-film/player/m2/c/{n:05d}.jpg" if n >= 0 else f"C:/Nerodyn/story-film/player/m2/way/n{round(-n / 15 * 1000):05d}.jpg"
    im = Image.open(f).crop(box).resize((w, h), Image.LANCZOS)
    x, y = (i % cols) * (w + 2), (i // cols) * (h + 2)
    sheet.paste(im, (x, y))
    d.text((x + 3, y + h - 15), f"{n / 15:.2f}", fill=(255, 220, 0), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
sheet.save(out, quality=88)
print(sheet.size, len(ns))
