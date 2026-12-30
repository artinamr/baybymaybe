"""The person at the lamp through the film's lens (sketch): seat and sleeves, close.   lampview.py out.jpg wide t t t"""
from posture import *
S = 400; wide = float(sys.argv[2]); ims = []
for t in sys.argv[3:]:
    t = float(t); p = P.act(t); s = P.shapes(p, fo); c = np.asarray(cam_of(t), float); h = np.asarray(p.root, float) + [0.05, 0, 0.05]
    q = vw.Cam(c[:3], h, np.degrees(2 * np.arctan(wide / 2 / np.linalg.norm(h - c[:3]))), (S, S))
    im = vw.draw(q, [(s[k], fg[k]["F"]) for k in names], lamp=tuple(h + [2.4, -2.4, 2.4]), lampat=tuple(h), floor=None, key=1.9, shadow=1800, bg=(0.42, 0.42, 0.45))
    ImageDraw.Draw(im).text((6, 4), "%.2f" % t, fill=(220, 70, 0)); ims.append(im)
o = Image.new("RGB", (S * len(ims), S))
for i, a in enumerate(ims): o.paste(a, (S * i, 0))
o.save("C:/Nerodyn/story-film/out/day/" + sys.argv[1], quality=90); print(o.size)
