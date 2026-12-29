"""The same small places of neighbouring 60ths side by side, moved along with the body: steady.py DIR out.png k joint half_w half_h [dx dy] f1.jpg f2.jpg ...   (names = milliseconds; the pictures are the PART=x0,y0 of a 1920 frame that shot.py part= cuts out)"""
import os
import sys
import numpy as np
from PIL import Image
from common import *
import view as vw
C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
def cam(t):
    x = (t - C["t"][0]) * 30
    i = min(max(int(np.floor(x)), 0), len(C["t"]) - 2)
    u = min(max(x - i, 0), 1)
    return C["c"][i] * (1 - u) + C["c"][i + 1] * u
d, out, k, joint, hw, hh, dx, dy = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], *(float(v) for v in sys.argv[5:9])
PX, PY = (float(v) for v in os.environ.get("PART", "0,0").split(","))
F = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
tiles = []
for f in F:
    t = round(int(f[:-4]) / 1000 * 60) / 60
    im = Image.open(f"{d}/{f}").convert("RGB")
    c = cam(t)
    q = vw.Cam(c[:3], c[3:6], c[6], (1920, 1080))
    x, y = q.px(np.array([P.joint(P.act(t), joint)]))[0][:2]
    x, y = x + dx - int(PX * 1920), y + dy - int(PY * 1080)
    tiles.append(im.crop((round(x - hw), round(y - hh), round(x + hw), round(y + hh))).resize((int(2 * hw * k), int(2 * hh * k)), Image.NEAREST))
w, h = tiles[0].size
s = Image.new("RGB", (len(tiles) * (w + 4), h))
for i, a in enumerate(tiles):
    s.paste(a, (i * (w + 4), 0))
s.save(out)
print(out, s.size, F)
