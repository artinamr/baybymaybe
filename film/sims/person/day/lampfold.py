"""
The lamp scene (144.5 to 151.6) through the film's own lens, a window of the 2880 picture as large as you like, without Blender.
lampfold.py out.jpg x0,y0,x1,y1 scale t,t,t  way way ...      (way: asis, both, seat, elbow)
"""
import sys
av = sys.argv[1:]; sys.argv = sys.argv[:1]
from inside_day import *
import byday as D
from PIL import Image, ImageDraw
g = P.rig()


class Win(vw.Cam):
    """The film's lens at t, 2880 x 1620, of which only the window x0..x1, y0..y1 is drawn, s times as large."""
    def __init__(self, c, box, s, res=(2880, 1620)):
        super().__init__(c[:3], c[3:6], c[6], res)
        self.k *= s; self.at_ = ((res[0] / 2 - box[0]) * s, (res[1] / 2 - box[1]) * s)
        self.W, self.H = round((box[2] - box[0]) * s), round((box[3] - box[1]) * s)

    def px(self, v):
        p = (np.asarray(v, float) - self.eye) @ self.R.T
        z = np.maximum(p[:, 2], 1e-3)
        return np.ascontiguousarray(np.stack([self.at_[0] + p[:, 0] * self.k / z, self.at_[1] - p[:, 1] * self.k / z, np.where(p[:, 2] > 0.02, 1 / z, -1)], 1), np.float32)


def marks(way):
    return dict(asis=[], both=[("seat", 1.0, 0.0), ("crook", 1.0, 0.0), ("under", 1.0, 0.0)], seat=[("seat", 1.0, 0.0)], elbow=[("crook", 1.0, 0.0), ("under", 1.0, 0.0)])[way]


def pose(t, way="asis"):
    p = P.act(float(t))
    p.cloth = [q for q in p.cloth if q[0] not in ("seat", "elbow", "crook", "under")] + marks(way) if way != "film" else p.cloth
    return p


def pic(t, box, s, way="asis", p=None, lamp=(-1.9, -4.2, 3.6), key=2.0, colour=None):
    p = p or pose(t, way); x = P.shapes(p, fo); c = np.asarray(cam_of(float(t)), float)
    q = Win(c, box, s); h = np.asarray(p.root, float)
    parts = [(x[k], fg[k]["F"], (colour or {}).get(k, (0.8, 0.785, 0.755))) for k in names]
    im = vw.draw(q, parts, lamp=tuple(lamp), lampat=tuple(h), floor=0.9, key=key, shadow=2400, bg=(0.42, 0.42, 0.45))
    ImageDraw.Draw(im).text((5, 3), "%.2f  %s" % (t, way), fill=(220, 70, 0)); return im


if __name__ == "__main__":
    out, box, s, ts = av[0], tuple(int(v) for v in av[1].split(",")), float(av[2]), [float(v) for v in av[3].split(",")]
    ways = av[4:] or ["asis", "both"]
    rows = [[pic(t, box, s, w) for t in ts] for w in ways]
    if len(ts) == 1: rows = [[r[0] for r in rows]]
    w, h = rows[0][0].size
    o = Image.new("RGB", (w * len(rows[0]), h * len(rows)))
    for j, r in enumerate(rows):
        for i, x in enumerate(r): o.paste(x, (w * i, h * j))
    o.save("C:/Nerodyn/story-film/out/day/" + out, quality=93); print(o.size)
