"""python -B crops1.py <out.png> <zoom> <x,y,w,h> <pics...> : the same window out of several pictures, side by side."""
import sys
from PIL import Image
out, zoom, box = sys.argv[1], int(sys.argv[2]), [int(v) for v in sys.argv[3].split(",")]
pics = sys.argv[4:]
x, y, w, h = box
a = [Image.open(p).convert("RGB").crop((x, y, x + w, y + h)).resize((w * zoom, h * zoom), Image.NEAREST) for p in pics]
n = len(a); cols = min(n, 4 if w * zoom < 500 else 3 if w * zoom < 700 else 2); rows = -(-n // cols)
o = Image.new("RGB", (cols * (w * zoom + 6) - 6, rows * (h * zoom + 6) - 6), (200, 0, 120))
for i, p in enumerate(a):
    o.paste(p, ((i % cols) * (w * zoom + 6), (i // cols) * (h * zoom + 6)))
o.save(out); print(o.size)
