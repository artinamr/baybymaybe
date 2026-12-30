"""Two rests and the places that changed in them, on one sheet.   two_rests.py folder out.jpg"""
import sys
from PIL import Image, ImageDraw
from plan import *
D = "C:/Nerodyn/story-film/farm/" + sys.argv[1] + "/"
o = Image.new("RGB", (2000, 562 + 500), (30, 30, 34))
def cut(t, what, half, S=500):
    im = Image.open(D + "%06d.jpg" % round(t * 1000)).convert("RGB"); w, h = im.size
    p = P.act(t); g = P.rig(); R, tt = P.globals_of(p); at = lambda n: R[g.i[n]] @ g.head[g.i[n]] + tt[g.i[n]]
    m = {"hand": lambda: at("f23_r"), "seat": lambda: np.asarray(p.root, float) - [0, 0, 0.08], "body": lambda: np.asarray(p.root, float)}[what]()
    v = View(cam_of(t), w, h); z = v.to(np.array([m])); c = v.px(z)[0]; k = half * v.k / z[0, 2]
    x = im.crop((int(c[0] - k), int(c[1] - k), int(c[0] + k), int(c[1] + k))).resize((S, S), Image.LANCZOS)
    ImageDraw.Draw(x).text((5, 3), f"{t:g} {what}  {int(2 * k)} px of {w}", fill=(255, 90, 0)); return x
for i, t in enumerate((118.3, 125.617)):
    o.paste(Image.open(D + "%06d.jpg" % round(t * 1000)).convert("RGB").resize((1000, 562), Image.LANCZOS), (1000 * i, 0))
for i, a in enumerate(((118.3, "hand", 0.34), (118.3, "seat", 0.40), (125.617, "hand", 0.36), (125.617, "body", 1.0))): o.paste(cut(*a), (500 * i, 562))
o.save("C:/Nerodyn/story-film/out/day/" + sys.argv[2], quality=92); print(o.size)
