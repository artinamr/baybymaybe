"""The sleeve at the elbow through the film's lens, large, for some ways of the arm at the card.   elbowpic.py out.jpg t wide  az,ex,ey,ez ..."""
import sys
av = sys.argv[1:]; sys.argv = sys.argv[:1]
from inside_day import *
import byday as D
from PIL import Image, ImageDraw
from dataclasses import replace, is_dataclass
g = P.rig()
def clear():
    for f in vars(D).values():
        if hasattr(f, "cache_clear"): f.cache_clear()
def setcard(az, E):
    D.ON_CARD = D.Flat(D.CARD, (-6.866, 0.0445, D.H), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), az, 12.0, 0.194, 0.052, D._hand([[-25.0, 6, 3], [-24.0, 8, 4], [-19.9, 8, 4], [-18.0, 7, 3]], (-6, 10, 12, 10), 0, 30.0, 0.9), 0.004, elbow=E)
    clear()
def pic(t, wide, S=440, at="fore1_r", sh=(0, 0, 0), tag=""):
    p = P.act(t); s = P.shapes(p, fo); c = np.asarray(cam_of(t), float)
    R, tt = P.globals_of(p); h = R[g.i[at]] @ g.head[g.i[at]] + tt[g.i[at]] + sh
    q = vw.Cam(c[:3], h, np.degrees(2 * np.arctan(wide / 2 / np.linalg.norm(h - c[:3]))), (S, S))
    im = vw.draw(q, [(s[k], fg[k]["F"]) for k in names], lamp=tuple(h + [-2.4, -1.0, 2.4]), lampat=tuple(h), floor=None, key=1.9, shadow=1800, bg=(0.42, 0.42, 0.45))
    ImageDraw.Draw(im).text((5, 3), "%.2f  %s" % (t, tag), fill=(220, 70, 0)); return im
if __name__ == "__main__":
    out, t, wide = av[0], float(av[1]), float(av[2]); ims = [pic(t, wide, tag="as it is")]
    for a in av[3:]:
        v = [float(x) for x in a.split(",")]; setcard(v[0], tuple(v[1:4])); ims.append(pic(t, wide, tag=a))
    o = Image.new("RGB", (440 * len(ims), 440))
    for i, x in enumerate(ims): o.paste(x, (440 * i, 0))
    o.save("C:/Nerodyn/story-film/out/day/" + out, quality=92); print(o.size)
