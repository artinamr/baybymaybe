"""How far the evening moves the cloth: the seat and the elbow, moment by moment (mm; and in points of the 2880 picture).   even_size.py a b step"""
from lampfold import *
if __name__ == "__main__":
    a, b, st = (float(v) for v in av[:3])
    C = fg["cloth"]["V"]
    for t in np.arange(a, b + 1e-9, st):
        x = P.shapes(pose(t, "asis"), fo)["cloth"]
        r = []
        c = np.asarray(cam_of(float(t)), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620))
        for w in ("seat", "elbow"):
            y = P.shapes(pose(t, w), fo)["cloth"]; d = np.linalg.norm(y - x, axis=1); s = np.linalg.norm((q.px(y) - q.px(x))[:, :2], axis=1)
            r.append("%s most %4.1f mm, mean of the moved %4.1f, on the picture %4.1f px" % (w, d.max() * 1000, d[d > 1e-4].mean() * 1000, s.max()))
        print("%.2f  " % t, "   ".join(r), flush=True)
