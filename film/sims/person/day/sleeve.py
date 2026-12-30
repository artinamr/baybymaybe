"""The right sleeve through the film's own lens (no Blender): sleeve.py out cols width t t t ... [zoom=x0,y0,x1,y1] [new=1]"""
import os, sys
os.environ["NEW"] = "C:/Nerodyn/wt/farm-day/film"
os.environ.setdefault("WORKDIR", "C:/Nerodyn/story-film/person/work/final/")
sys.path.insert(0, "C:/Nerodyn/story-film/person/dev")
sys.path.insert(0, "C:/Nerodyn/story-film/person/dev/day")
from common import *
from PIL import Image, ImageDraw
import base
from camera import at as lens
kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
av = [a for a in sys.argv[1:] if "=" not in a]
out, cols, w = av[0], int(av[1]), int(av[2])
Z = [float(x) for x in kw.get("zoom", "0,0,1,1").split(",")]
fg, fo = P.figure(), P.Folds()
ims = []
for t in av[3:]:
    t = float(t)
    p = P.act(t)
    s = P.shapes(p, fo)
    eye, at, fov = lens(t)
    W = int(w / (Z[2] - Z[0]))
    c = vw.Cam(eye, at, fov, (W, round(W * 9 / 16)))
    im = vw.draw(c, [(s[n], fg[n]["F"]) for n in fg], lamp=(2.2, -4.5, 4.6), lampat=tuple(p.root + [0, 0, 0.4]), floor=None, key=2.2, shadow=1800)
    im = im.crop((int(Z[0] * W), int(Z[1] * im.size[1]), int(Z[0] * W) + w, int(Z[3] * im.size[1])))
    ImageDraw.Draw(im).text((5, 3), f"{t:.3f}", fill=(255, 150, 60))
    ims.append(im)
h = ims[0].size[1]
o = Image.new("RGB", (cols * w, (len(ims) + cols - 1) // cols * h))
for i, a in enumerate(ims):
    o.paste(a, (i % cols * w, i // cols * h))
o.save("C:/Nerodyn/story-film/out/day/" + out, quality=93)
print(o.size)
