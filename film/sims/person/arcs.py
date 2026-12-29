"""The ways of hands, head, hips and feet as lines with a dot for every 30th of a second, from a camera that stands still:
    arcs.py out.png t0 t1 cam=T | eye=x,y,z,atx,aty,atz,fov  [box=x0,y0,x1,y1 of 1920x1080] [k=0.6] [ghosts=t,t,t]"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from t_person import parts, P, vw
from strip import wheel, cam_at, table
import timeline as TM
out, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
A = dict(a.split("=", 1) for a in sys.argv[4:])
c = cam_at(float(A["cam"])) if "cam" in A else np.array([float(v) for v in A["eye"].split(",")])
k = float(A.get("k", 0.6))
W, H = int(1920 * k), int(1080 * k)
cam = vw.Cam(c[:3], c[3:6], c[6], (W, H))
G = [float(v) for v in A.get("ghosts", f"{t0},{(t0 + t1) / 2},{t1}").split(",")]
im = None
for i, t in enumerate(G):
    p = P.act(t)
    pp = parts(p)
    if t < 90:
        pp += [(v, q, (0.34, 0.22, 0.13)) for v, q in wheel(np.degrees(TM.wheel(t)))]
    if t > 140:
        pp += [(v, q, (0.30, 0.20, 0.13)) for v, q in table()]
    a = np.asarray(vw.draw(cam, pp, lamp=(1.6, -4.6, 5.2), lampat=(0, -1.9, 1.9), key=1.25, amb=0.20, shadow=1000), float)
    im = a if im is None else im + a
im = Image.fromarray(np.clip(im / len(G) * 0.8, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(im)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12)
J = [("hand_r", 0, (255, 140, 60)), ("f33_r", 1, (255, 200, 120)), ("hand_l", 0, (90, 170, 255)), ("f33_l", 1, (160, 210, 255)), ("head", 1, (255, 255, 120)), ("pelvis", 0, (120, 255, 150)), ("toe_r", 1, (255, 90, 90)), ("toe_l", 1, (200, 120, 255)), ("fore1_r", 0, (200, 110, 50)), ("fore1_l", 0, (70, 120, 200))]
T = np.arange(int(round(t0 * 60)), int(round(t1 * 60)) + 1) / 60
X = np.array([[P.joint(p, n, bool(e)) for n, e, _ in J] for p in (P.act(float(t)) for t in T)])
for j, (n, e, col) in enumerate(J):
    q = cam.px(X[:, j])
    d.line([tuple(v[:2]) for v in q], fill=col, width=1)
    for i, t in enumerate(T):
        x, y = q[i, :2]
        if i % 2 == 0:
            d.ellipse((x - 1.7, y - 1.7, x + 1.7, y + 1.7), fill=col)
        if int(round(t * 60)) % 30 == 0:
            d.ellipse((x - 4, y - 4, x + 4, y + 4), outline=col)
            if n in ("hand_r", "hand_l", "head", "pelvis"):
                d.text((x + 5, y - 6), f"{t:.1f}", fill=col, font=font)
if "box" in A:
    im = im.crop([int(float(v) * k) for v in A["box"].split(",")])
im.save(vw.OUT + out)
print(vw.OUT + out, im.size)
