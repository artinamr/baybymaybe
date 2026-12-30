"""One sheet: three pictures with the words, and under them the hands, large.   hands.py <folder> <out.jpg>"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from plan import *
dr, out = sys.argv[1], sys.argv[2]
O = "C:/Nerodyn/story-film/out/day/"
f = ImageFont.truetype("arial.ttf", 18)
W = 2000
sheet = Image.new("RGB", (W, 420 + 500), (30, 30, 34))
x = 0
for n, w in (("w1", 672), ("w2", 656), ("w3", 672)):
    im = Image.open(O + n + ".jpg"); h = int(w * im.size[1] / im.size[0]); sheet.paste(im.resize((w, h), Image.LANCZOS), (x, 0)); x += w
x = 0
for t, half in ((118.3, 0.36), (125.617, 0.42), (148.2, 0.36), (150.0, 0.36)):
    p = os.path.join(dr, "%06d.jpg" % round(t * 1000))
    if not os.path.exists(p): p = os.path.join(dr, "%06d.jpg" % (round(t * 5) * 200))
    im = Image.open(p).convert("RGB"); w, h = im.size
    P_ = P.act(t) or None
    g = P.rig(); R, tt = P.globals_of(P_)
    m = R[g.i["f23_r"]] @ g.head[g.i["f23_r"]] + tt[g.i["f23_r"]]
    v = View(cam_of(t), w, h); q = v.to(np.array([m]))
    c = v.px(q)[0]; r = half * v.k / q[0, 2]
    b = (int(c[0] - r), int(c[1] - r), int(c[0] + r), int(c[1] + r))
    a = im.crop(b).resize((500, 500), Image.LANCZOS); ImageDraw.Draw(a).text((8, 6), f"{t:g}   {int(2 * r)} px of {w}", font=f, fill=(255, 140, 40), stroke_width=2, stroke_fill=(0, 0, 0))
    sheet.paste(a, (x, 420)); x += 500
sheet.save(O + out, quality=90); print(sheet.size)
