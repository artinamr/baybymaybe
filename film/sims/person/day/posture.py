"""The whole person through the film's lens, with the card or the button (sketch).   posture.py out.jpg size t t t"""
from inside_day import *
import byday as D
from PIL import Image, ImageDraw
def quad_box(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    v = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    return v, np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
def dome():
    B = NL.BTN; r = np.linspace(0.002, 0.106, 14); a = np.linspace(0, 2 * np.pi, 49)[:-1]
    v = np.concatenate([np.stack([q * np.cos(a), q * np.sin(a), np.full(48, 0.015 * max(1 - (q / 0.106) ** 2, 0) ** 0.8)], 1) for q in r] + [np.stack([0.119 * np.cos(a), 0.119 * np.sin(a), np.full(48, -0.02)], 1)])
    f = np.array([[i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j] for i in range(14) for j in range(48)])
    return np.asarray(B["c"]) + v @ np.stack([B["right"], B["up"], B["out"]]), f
def see(t, S, wide, at=(0.25, 0, 0.35)):
    p = P.act(t); s = P.shapes(p, fo); c = np.asarray(cam_of(t), float); h = np.asarray(p.root, float) + at
    q = vw.Cam(c[:3], h, np.degrees(2 * np.arctan(wide / 2 / np.linalg.norm(h - c[:3]))), (S, S))
    parts = [(s[k], fg[k]["F"]) for k in names]
    if t < 120:
        up = D._rise(t); z = 1.9875 + up; top = 3.352 - NL.tray(t)
        parts += [(*quad_box((-7.28, -0.008, z - 0.5), (-6.56, 0.048, z)), (0.75, 0.55, 0.38)), (*quad_box((-7.48, -0.22, top - 0.026), (-6.36, 0.35, top)), (0.5, 0.55, 0.7))]
    else: parts += [(*dome(), (0.25, 0.18, 0.8))]
    im = vw.draw(q, parts, lamp=tuple(h + [2.4, -2.4, 2.4]), lampat=tuple(h), floor=0.9, key=1.9, shadow=1800, bg=(0.42, 0.42, 0.45))
    ImageDraw.Draw(im).text((6, 4), "%.2f" % t, fill=(220, 70, 0)); return im
if __name__ == "__main__":
    S = int(sys.argv[2]); ims = [see(float(t), S, 1.5 if float(t) < 120 else 2.1, (0.25, 0, 0.35) if float(t) < 120 else (0.2, 0, 0.0)) for t in sys.argv[3:]]
    o = Image.new("RGB", (S * len(ims), S))
    for i, a in enumerate(ims): o.paste(a, (S * i, 0))
    o.save("C:/Nerodyn/story-film/out/day/" + sys.argv[1], quality=90); print(o.size)
