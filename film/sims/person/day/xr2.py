"""Ways of the left arm, seen through the body, moment by moment.   xr2.py out.jpg t,t,t f,o,e f,o,e"""
import sys
mine3 = sys.argv[1:]; sys.argv = sys.argv[:1]
from xray import *
ts = [float(v) for v in mine3[1].split(",")]; rows = []
for a in mine3[2:]:
    f, o, e = (float(v) for v in a.split(","))
    D.LEFT = np.array([0, 0, f, o, 0, e, 0, 0, 0])
    r = []
    for t in ts:
        b = (150, 300, 150, 390) if t < 145.7 else (200, 330, 240, 330)
        s = 0.88 if t < 145.7 else 0.6
        p = pose(t, "both"); m = xray(t, around(t, *b), s, p, a); r.append(m)
    h = min(x.height for x in r); rows.append((r, h))
W_ = sum(x.width for x in rows[0][0]); H_ = sum(h for _, h in rows)
o = Image.new("RGB", (W_, H_)); y = 0
for r, h in rows:
    x = 0
    for m in r: o.paste(m.crop((0, 0, m.width, h)), (x, y)); x += m.width
    y += h
o.save("C:/Nerodyn/story-film/out/day/" + mine3[0], quality=91); print(o.size)
