"""The right wrist through the film's lens, close; what is seen of the cloth from its inside is black, as in the film.   wrist.py out.jpg [half metres] t t t"""
from inside_day import *
from PIL import Image, ImageDraw
def close(t, half=0.13, S=420, bone="hand_r", at=(0, 0, 0), fold=None):
    c0 = np.asarray(cam_of(float(t)), float); p = P.act(float(t))
    if fold: p = fold(p)
    R, tt = P.globals_of(p); g = P.rig(); h = R[g.i[bone]] @ g.head[g.i[bone]] + tt[g.i[bone]] + np.asarray(at)
    s = P.shapes(p, fo); X = np.concatenate([s[k] for k in names])
    fv = np.degrees(2 * np.arctan(half / np.linalg.norm(h - c0[:3])))
    q = vw.Cam(c0[:3], h, fv, (S, S))
    im = np.asarray(vw.draw(q, [(s[k], fg[k]["F"]) for k in names], lamp=tuple(h + [2.0, -2.2, 2.4]), lampat=tuple(h), floor=None, key=1.9, shadow=1800, bg=(0.35, 0.35, 0.38))).copy()
    _, iz, tid, b0, b1 = vw.cast(q, X, T); ok = np.where(tid >= 0)[0]
    m = part[tid[ok]] == names.index("cloth"); tr = T[tid[ok[m]]]
    nn = np.cross(X[tr[:, 1]] - X[tr[:, 0]], X[tr[:, 2]] - X[tr[:, 0]])
    w = ok[m][((q.eye - X[tr].mean(1)) * nn).sum(1) < 0]
    im.reshape(-1, 3)[w] = (20, 0, 0)
    im = Image.fromarray(im); ImageDraw.Draw(im).text((5, 3), f"{t:g}  {len(w)}", fill=(200, 60, 0)); return im
if __name__ == "__main__":
    ims = [close(float(t), float(sys.argv[2])) for t in sys.argv[3:]]
    o = Image.new("RGB", (420 * len(ims), 420))
    for i, a in enumerate(ims): o.paste(a, (420 * i, 0))
    o.save("C:/Nerodyn/story-film/out/day/" + sys.argv[1], quality=90); print(o.size)
