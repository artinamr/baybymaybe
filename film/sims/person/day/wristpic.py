"""The right wrist cut out of real pictures.   wristpic.py folder out.jpg half t t t"""
import sys, os
from PIL import Image, ImageDraw
from plan import *
D = "C:/Nerodyn/story-film/farm/" + sys.argv[1] + "/"; half = float(sys.argv[3]); a = []
for t in sys.argv[4:]:
    t = float(t); im = Image.open(D + "%06d.jpg" % round(t * 1000)).convert("RGB"); w, h = im.size
    g = P.rig(); R, tt = P.globals_of(P.act(t)); m = R[g.i["hand_r"]] @ g.head[g.i["hand_r"]] + tt[g.i["hand_r"]]
    v = View(cam_of(t), w, h); q = v.to(np.array([m])); c = v.px(q)[0]; r = half * v.k / q[0, 2]
    x = im.crop((int(c[0] - r), int(c[1] - r), int(c[0] + r), int(c[1] + r))).resize((420, 420), Image.LANCZOS)
    ImageDraw.Draw(x).text((5, 3), f"{t:g}  {int(2 * r)} px of {w}", fill=(255, 90, 0)); a.append(x)
o = Image.new("RGB", (420 * len(a), 420))
for i, x in enumerate(a): o.paste(x, (420 * i, 0))
o.save("C:/Nerodyn/story-film/out/day/" + sys.argv[2], quality=92); print(o.size)
