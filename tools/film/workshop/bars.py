import sys
from PIL import Image
# bars.py <out> <y0> <y1> <pics...>: the same strip of each, one under the other
out, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
a = [Image.open(p).crop((0, y0, Image.open(p).width, y1)) for p in sys.argv[4:]]
o = Image.new("RGB", (a[0].width, sum(i.height + 8 for i in a)), (200, 0, 120))
y = 0
for i in a:
    o.paste(i, (0, y)); y += i.height + 8
o.save(out)
