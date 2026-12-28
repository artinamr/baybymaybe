"""strip.py <out.jpg> <width of one> <name=seconds[@x0,y0,x1,y1]> ...: for every event seven of the preview's pictures round it (a fifteenth of a second apart; the middle one is the first at or after it), cropped if asked"""
import math, sys
from PIL import Image, ImageDraw, ImageFont
out, w = sys.argv[1], int(sys.argv[2])
rows = []
for a in sys.argv[3:]:
    name, rest = a.split("=")
    t, _, box = rest.partition("@")
    rows.append((name, float(t), [float(v) for v in box.split(",")] if box else [0, 0, 1, 1]))
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
ims = []
for name, t, (x0, y0, x1, y1) in rows:
    mid = math.ceil(t * 15 - 1e-6)
    h = round(w * (y1 - y0) * 360 / ((x1 - x0) * 640))
    row = Image.new("RGB", (7 * (w + 4), h + 4), (190, 0, 120))
    d = ImageDraw.Draw(row)
    for i, n in enumerate(range(mid - 3, mid + 4)):
        f = f"C:/Nerodyn/story-film/player/m2/c/{n:05d}.jpg" if n >= 0 else f"C:/Nerodyn/story-film/player/m2/way/n{round(-n / 15 * 1000):05d}.jpg"
        im = Image.open(f).crop((round(x0 * 640), round(y0 * 360), round(x1 * 640), round(y1 * 360))).resize((w, h), Image.LANCZOS)
        row.paste(im, (i * (w + 4), 0))
        d.text((i * (w + 4) + 5, h - 20), f"{name} " * (i == 0) + f"{n / 15:.2f}" + (" <" if i == 3 else ""), fill=(255, 220, 0), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
    ims.append(row)
sheet = Image.new("RGB", (ims[0].width, sum(i.height for i in ims)))
y = 0
for i in ims:
    sheet.paste(i, (0, y)); y += i.height
sheet.save(out, quality=88)
print(sheet.size)
