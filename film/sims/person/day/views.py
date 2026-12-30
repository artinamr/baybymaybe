"""One moment from several lenses.   views.py out.jpg cols width t  ex,ey,ez,ax,ay,az,fov  ..."""
import sys
from plan import *
out, cols, W, t = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
p = P.act(t)
ims = []
for c in sys.argv[5:]:
    im = picture(t, [float(x) for x in c.split(",")], W, p=p)
    ImageDraw.Draw(im).text((60, 3), c, fill=(20, 60, 160), font=FONT)
    ims.append(im)
print(sheet(ims, cols, "C:/Nerodyn/story-film/out/day/" + out))
