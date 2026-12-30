"""Where the ironed place at the elbow begins and ends: some ways, at two moments.   elbow_ways.py out.jpg wide t,t   up0,up1,down1,down0,side0,side1[,left] ..."""
from elbowpic import *
out, wide = av[0], float(av[1]); ts = [float(x) for x in av[2].split(",")]
cols = []; il = P.IRON_LEFT
for a in av[3:]:
    v = [float(x) for x in a.split(",")]
    P.ELBOW_AT["elbow"] = ((v[0], v[1]), (v[2], v[3]), (v[4], v[5])); P.IRON_LEFT = v[6] if len(v) > 6 else il
    fo.iron.pop("elbow", None)
    cols.append([pic(t, wide, S=360, tag=a) for t in ts]); print(a, "points", len(fo.iron["elbow"][0]), flush=True)
o = Image.new("RGB", (360 * len(cols), 360 * len(ts)))
for i, r in enumerate(cols):
    for j, x in enumerate(r): o.paste(x, (360 * i, 360 * j))
o.save("C:/Nerodyn/story-film/out/day/" + out, quality=92); print(o.size)
