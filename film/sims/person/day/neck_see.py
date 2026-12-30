"""The neck where the count found it through cloth: skin red, collar blue, large.   neck_see.py out.jpg t,x,y,half ..."""
import sys
neck_args = sys.argv[1:]; sys.argv = sys.argv[:1]
from poke_all import *
if __name__ == "__main__":
    ims = []
    for a in neck_args[1:]:
        t, x, y, h = [float(v) for v in a.split(",")]; box = (int(x - h), int(y - h), int(x + h), int(y + h)); k = 440 / (2 * h)
        r = [pic(t, box, k, "film", lamp=(-1.2, -2.0, 2.6), key=1.2, colour=c) for c in (None, dict(head=(0.85, 0.25, 0.2), collar=(0.25, 0.4, 0.8), hands=(0.85, 0.55, 0.2)))]
        o = Image.new("RGB", (r[0].width, r[0].height * 2)); o.paste(r[0], (0, 0)); o.paste(r[1], (0, r[0].height)); ims.append(o)
    W = Image.new("RGB", (sum(i.width for i in ims), ims[0].height)); x = 0
    for i in ims: W.paste(i, (x, 0)); x += i.width
    W.save("C:/Nerodyn/story-film/out/day/" + neck_args[0], quality=92); print(W.size)
