"""The right elbow at the lamp through the film's lens, large: as it is and ironed.   elbow_lamp.py out.jpg wide t,t,t [way way]"""
from elbowpic import *
from lampfold import pose
def epic(t, wide, way, S=330, at="fore1_r", sh=(0, 0, 0), lamp=(-0.9, -1.2, 2.2), key=0.95):
    p = pose(t, way) if isinstance(way, str) else way; s = P.shapes(p, fo); c = np.asarray(cam_of(t), float)
    R, tt = P.globals_of(p); h = R[g.i[at]] @ g.head[g.i[at]] + tt[g.i[at]] + sh
    q = vw.Cam(c[:3], h, np.degrees(2 * np.arctan(wide / 2 / np.linalg.norm(h - c[:3]))), (S, S))
    im = vw.draw(q, [(s[k], fg[k]["F"]) for k in names], lamp=tuple(h + lamp), lampat=tuple(h), floor=None, key=key, shadow=1800, bg=(0.42, 0.42, 0.45))
    ImageDraw.Draw(im).text((5, 3), "%.2f %s" % (t, way if isinstance(way, str) else ""), fill=(220, 70, 0)); return im
if __name__ == "__main__":
    out, wide, ts, ways = av[0], float(av[1]), [float(x) for x in av[2].split(",")], av[3:] or ["asis", "both"]
    o = Image.new("RGB", (330 * len(ts), 330 * len(ways)))
    for j, w in enumerate(ways):
        for i, t in enumerate(ts): o.paste(epic(t, wide, w), (330 * i, 330 * j))
    o.save("C:/Nerodyn/story-film/out/day/" + out, quality=92); print(o.size)
