"""The two sheets of a trial: what moves (small), and the rests with the hands large.   sheets3.py da3"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
from plan import *
D = "C:/Nerodyn/story-film/farm/" + sys.argv[1] + "/"
O = "C:/Nerodyn/story-film/out/day/" + sys.argv[1]
F = ImageFont.truetype("arial.ttf", 15)
def path(t, d=D):
    p = d + "%06d.jpg" % round(t * 1000)
    return p if os.path.exists(p) else None
def mark(a, s):
    ImageDraw.Draw(a).text((5, 3), s, fill=(255, 120, 0), font=F, stroke_width=2, stroke_fill=(0, 0, 0)); return a
def around(t, half, size, d=D, bone="f23_r", dx=0.0, dz=0.0):
    im = Image.open(path(t, d)).convert("RGB"); w, h = im.size
    g = P.rig(); R, tt = P.globals_of(P.act(t))
    m = R[g.i[bone]] @ g.head[g.i[bone]] + tt[g.i[bone]] + np.array([dx, 0, dz])
    v = View(CAM_OF(t), w, h); q = v.to(np.array([m])); c = v.px(q)[0]; r = half * v.k / q[0, 2]
    a = im.crop((int(c[0] - r), int(c[1] - r), int(c[0] + r), int(c[1] + r))).resize((size, size), Image.LANCZOS)
    return mark(a, f"{t:g}  {int(2 * r)} px of {w}")
CAM_OF = cam_of
T = [116.9, 117.0, 117.1, 117.2, 117.3, 117.4, 117.5, 117.6, 117.7, 117.8, 117.9, 118.0, 118.1, 118.2, 118.4, 118.6, 118.8, 119.4,
     123.2, 123.3, 123.4, 123.5, 123.6, 123.7, 123.8, 124.0, 124.6, 125.2, 125.6, 126.2,
     128.4, 128.8, 129.2, 129.6, 130.0, 130.2, 130.4, 130.6, 130.8, 131.2, 131.6, 132.0,
     142.6, 143.0, 143.4, 143.8, 144.2, 144.6]
w, h, n = 332, 187, 6
s = Image.new("RGB", (w * n, h * -(-len(T) // n)), (40, 40, 44))
for i, t in enumerate(T):
    p = path(t)
    if p: s.paste(mark(Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS), f"{t:g}"), (i % n * w, i // n * h))
    else: print("missing", t)
s.save(O + "-a.jpg", quality=91); print(s.size)
if len(sys.argv) > 2: sys.exit(0)
s = Image.new("RGB", (2000, 562 * 2 + 400), (40, 40, 44))
big = lambda t, w_: mark(Image.open(path(t)).convert("RGB").resize((w_, w_ * 9 // 16), Image.LANCZOS), f"{t:g}")
s.paste(big(118.3, 1000), (0, 0)); s.paste(big(125.617, 1000), (1000, 0))
s.paste(big(129.783, 1000), (0, 562))
s.paste(around(118.3, 0.17, 500), (1000, 562)); s.paste(around(125.617, 0.40, 500, dz=0.05), (1500, 562))
E = "C:/Nerodyn/story-film/farm/da2/"
k = [q for q in (81.4, 81.6, 81.8, 82.0, 82.2, 82.4) if path(q, E)]
for i, t in enumerate(k[:5]): s.paste(around(t, 0.33, 400, E, "hand_r"), (400 * i, 1124))
s.save(O + "-b.jpg", quality=91); print(s.size, k)
