"""Pieces of real pictures round a point of the person, large.   closer.py folder out.jpg  t:what:half ...   (what: hand head body seat)"""
import sys
from PIL import Image, ImageDraw
from plan import *
D = "C:/Nerodyn/story-film/farm/" + sys.argv[1] + "/"; a = []; S = 460
for q in sys.argv[3:]:
    t, what, half = q.split(":"); t = float(t); half = float(half)
    im = Image.open(D + "%06d.jpg" % round(t * 1000)).convert("RGB"); w, h = im.size
    p = P.act(t); g = P.rig(); R, tt = P.globals_of(p); at = lambda n: R[g.i[n]] @ g.head[g.i[n]] + tt[g.i[n]]
    m = {"hand": lambda: at("f23_r"), "head": lambda: at("head") + [0, 0, 0.08], "body": lambda: np.asarray(p.root, float), "seat": lambda: np.asarray(p.root, float) - [0, 0, 0.08]}[what]()
    v = View(cam_of(t), w, h); z = v.to(np.array([m])); c = v.px(z)[0]; k = half * v.k / z[0, 2]
    x = im.crop((int(c[0] - k), int(c[1] - k), int(c[0] + k), int(c[1] + k))).resize((S, S), Image.LANCZOS)
    ImageDraw.Draw(x).text((5, 3), f"{t:g} {what}  {int(2 * k)} px of {w}", fill=(255, 90, 0)); a.append(x)
o = Image.new("RGB", (S * len(a), S))
for i, x in enumerate(a): o.paste(x, (S * i, 0))
o.save("C:/Nerodyn/story-film/out/day/" + sys.argv[2], quality=92); print(o.size)
