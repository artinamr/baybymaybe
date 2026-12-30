"""The seat of the trousers through the film's lens, close, with other folds (no Blender).   seat.py out.jpg t t t ... [ways=now,walk,none]"""
import sys, os, copy
os.environ["NEW"] = "C:/Nerodyn/wt/farm-day/film"
os.environ.setdefault("WORKDIR", "C:/Nerodyn/story-film/person/work/final/")
sys.path.insert(0, "C:/Nerodyn/story-film/person/dev")
from base import *
from plan import cam_of
import view as vw
from PIL import Image, ImageDraw
kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
av = [a for a in sys.argv[1:] if "=" not in a]
fg, fo = P.figure(), P.Folds()
S = int(kw.get("size", 330)); fov = float(kw.get("fov", 11)); dz = float(kw.get("dz", -0.08))
ways = kw.get("ways", "now,walk,none").split(",")
def variant(p, w):
    q = copy.copy(p)
    c = list(p.cloth)
    if w == "walk": c = [a for a in c if a[0] != "lamp"] or c
    if w == "lamp": c = [a for a in c if a[0] == "lamp"] or c
    if w == "none": c = []
    if w.startswith("stand"): c = [("stand", float(w[5:] or 0), 1.0)]
    q.cloth = c
    return q
if __name__ == "__main__":
    ims = []
    for w in ways:
        for t in av[1:]:
            t = float(t); p = variant(P.act(t), w)
            s = P.shapes(p, fo); e = np.asarray(cam_of(t)[:3], float)
            hip = np.asarray(p.root, float) + [0, 0, dz]
            c = vw.Cam(e, hip, fov * 2.9 / np.linalg.norm(e - hip), (S, S))
            im = vw.draw(c, [(s[n], fg[n]["F"]) for n in fg], lamp=tuple(hip + [2.4, -2.6, 2.6]), lampat=tuple(hip), floor=None, key=1.9, shadow=1800)
            ImageDraw.Draw(im).text((5, 3), f"{w} {t:g}", fill=(255, 150, 60)); ims.append(im)
    n = len(av) - 1
    o = Image.new("RGB", (S * n, S * len(ways)))
    for i, a in enumerate(ims): o.paste(a, (S * (i % n), S * (i // n)))
    o.save("C:/Nerodyn/story-film/out/day/" + av[0], quality=90); print(o.size)
