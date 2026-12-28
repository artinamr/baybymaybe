"""crop.py <out> <x0,y0,x1,y1 (parts of the picture)> <pics...>: the same piece of each, one under the other."""
import sys
from PIL import Image
out, box, *pics = sys.argv[1:]
b = [float(v) for v in box.split(",")]
cut = []
for p in pics:
    im = Image.open(p).convert("RGB")
    cut.append(im.crop((int(b[0] * im.width), int(b[1] * im.height), int(b[2] * im.width), int(b[3] * im.height))))
w = max(c.width for c in cut); h = sum(c.height + 8 for c in cut)
S = Image.new("RGB", (w, h), (200, 0, 120)); y = 0
for c in cut: S.paste(c, (0, y)); y += c.height + 8
S.save(out, quality=92); print(S.size)
