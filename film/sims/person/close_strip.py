"""
The person with their real folds and the wheel, drawn quickly from the film's own camera:
    close_strip.py out.png t0 t1 every(1/30 s) across x0,y0,x1,y1 [scale .5] [name=eyex,eyey,eyez,atx,aty,atz,fov]
The box is in the film's 1920 x 1080.
"""
import sys
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from t_person import parts, P, vw
from strip import wheel, cam_at, table
import timeline as TM
out, t0, t1, every, across = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
box = [int(v) for v in sys.argv[6].split(",")]
k = float(sys.argv[7]) if len(sys.argv) > 7 and "=" not in sys.argv[7] else 0.5
own = next((np.array([float(v) for v in a.split("=")[1].split(",")]) for a in sys.argv if a.startswith("eye=")), None)
W, H = int(1920 * k), int(1080 * k)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15)
ims, s = [], time.time()
for f in range(int(round(t0 * 30)), int(round(t1 * 30)) + 1, every):
    t = f / 30
    c = cam_at(t) if own is None else own
    p = P.act(t)
    pp = parts(p)
    if t < 90:
        pp += [(v, q, (0.34, 0.22, 0.13)) for v, q in wheel(np.degrees(TM.wheel(t)))]
    if t > 140:
        pp += [(v, q, (0.30, 0.20, 0.13)) for v, q in table()]
    m = np.array([p.root[0], p.root[1], P.FLOOR + 1.2])
    im = vw.draw(vw.Cam(c[:3], c[3:6], c[6], (W, H)), pp, lamp=(1.6, -4.6, 5.2), lampat=(0, -1.9, 1.9), key=1.25, amb=0.20, shadow=1400)
    im = im.crop([int(v * k) for v in box])
    ImageDraw.Draw(im).text((5, 3), f"{t:.2f}", fill=(255, 215, 130), font=font)
    ims.append(im)
print(vw.sheet(ims, across, vw.OUT + out), len(ims), "pictures", round(time.time() - s), "s")
