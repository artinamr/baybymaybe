"""A small place of some pictures, large.   spot.py folder out.jpg x0,y0,x1,y1 height t t t"""
import sys
from PIL import Image, ImageDraw
D = "C:/Nerodyn/story-film/farm/" + sys.argv[1] + "/"
b = [float(q) for q in sys.argv[3].split(",")]; h = int(sys.argv[4])
a = []
for t in sys.argv[5:]:
    im = Image.open(D + "%06d.jpg" % round(float(t) * 1000)).convert("RGB"); W, H = im.size
    c = im.crop((int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H)))
    c = c.resize((round(h * c.size[0] / c.size[1]), h), Image.LANCZOS); ImageDraw.Draw(c).text((4, 2), t, fill=(255, 100, 0)); a.append(c)
o = Image.new("RGB", (sum(c.size[0] for c in a) + 4 * len(a), h)); x = 0
for c in a: o.paste(c, (x, 0)); x += c.size[0] + 4
o.save("C:/Nerodyn/story-film/out/day/" + sys.argv[2], quality=92); print(o.size)
