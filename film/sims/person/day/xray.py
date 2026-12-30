"""The lamp scene with the left arm seen through the body.   xray.py out.jpg left,up,right,down scale t,t,t   (the window round the pelvis, in points of the 2880 picture)"""
from lampfold import *
from lefthand import ishand, isarm


def around(t, l, u, r, d, p=None):
    c = np.asarray(cam_of(float(t)), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620)); x, y = q.px(np.asarray((p or pose(t, "asis")).root, float)[None])[0, :2]
    return int(x) - l, int(y) - u, int(x) + r, int(y) + d


def xray(t, box, s, p=None, tag=""):
    p = p or pose(t, "both"); im = pic(t, box, s, p=p).convert("RGB")
    X = P.shapes(p, fo); X = np.concatenate([X[k] for k in names]); q = Win(np.asarray(cam_of(float(t)), float), box, s)
    a = np.asarray(im, float)
    for m, col in ((isarm, (90, 140, 255)), (ishand, (255, 60, 40))):
        tt = np.ascontiguousarray(T[m[T].all(1)]); _, _, tid, _, _ = vw.cast(q, X, tt); on = tid.reshape(q.H, q.W) >= 0
        a[on] = a[on] * 0.55 + np.array(col) * 0.45
    im = Image.fromarray(a.astype(np.uint8)); ImageDraw.Draw(im).text((5, 18), tag, fill=(0, 60, 200)); return im


if __name__ == "__main__":
    out, half, s, ts = av[0], [int(v) for v in av[1].split(",")], float(av[2]), [float(v) for v in av[3].split(",")]
    r = [xray(t, around(t, *half), s) for t in ts]
    o = Image.new("RGB", (r[0].width * len(r), r[0].height))
    for i, x in enumerate(r): o.paste(x, (r[0].width * i, 0))
    o.save("C:/Nerodyn/story-film/out/day/" + out, quality=92); print(o.size)
