"""Other extents of the ironed place at the right elbow, in the lamp scene.   crook_ways.py out.jpg wide t,t  up0,up1,down1,down0,side0,side1[,left] ...   (as in person.ELBOW_AT)"""
import sys
mine7 = sys.argv[1:]; sys.argv = sys.argv[:1]
from elbow_lamp import *
def ways(out, wide, ts, sets, S=330, **k):
    rows = []; il = P.IRON_LEFT
    rows.append([epic(t, wide, "asis", S, **k) for t in ts])
    for a in sets:
        v = [float(x) for x in a.split(",")]
        P.ELBOW_AT["crook"] = ((v[0], v[1]), (v[2], v[3]), (v[4], v[5])); P.IRON_LEFT = v[6] if len(v) > 6 else il
        fo.iron.pop("crook", None); r = []
        for t in ts:
            im = epic(t, wide, "film", S, **k); ImageDraw.Draw(im).text((5, S - 16), a, fill=(0, 60, 200)); r.append(im)
        rows.append(r); print(a, "points", len(fo.iron["crook"][0]), flush=True)
    o = Image.new("RGB", (S * len(ts), S * len(rows)))
    for j, r in enumerate(rows):
        for i, x in enumerate(r): o.paste(x, (S * i, S * j))
    o.save("C:/Nerodyn/story-film/out/day/" + out, quality=92); print(o.size)
if __name__ == "__main__":
    ways(mine7[0], float(mine7[1]), [float(x) for x in mine7[2].split(",")], mine7[3:])
