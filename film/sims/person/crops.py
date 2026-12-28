"""Pieces of the full frames, larger, side by side: crops.py out file,x0,y0,x1,y1[,scale] ..."""
import sys
from PIL import Image
im = []
for a in sys.argv[2:]:
    f, *q = a.split(",")
    x0, y0, x1, y1 = (int(v) for v in q[:4])
    k = float(q[4]) if len(q) > 4 else 2
    p = Image.open("C:/Nerodyn/story-film/out/person/" + f).convert("RGB").crop((x0, y0, x1, y1))
    im.append(p.resize((int(p.width * k), int(p.height * k)), Image.LANCZOS))
W, H = sum(p.width for p in im), max(p.height for p in im)
out = Image.new("RGB", (W, H))
x = 0
for p in im:
    out.paste(p, (x, 0))
    x += p.width
out.save("C:/Nerodyn/story-film/out/person/" + sys.argv[1])
print(out.size)
