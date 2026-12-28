"""sheetn.py <out.jpg> <width of each> <columns> <pictures...>"""
import sys
from PIL import Image
out, w, cols, *f = sys.argv[1:]
w, cols = int(w), int(cols)
ims = [Image.open(x).convert("RGB") for x in f]
ims = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) for i in ims]
rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
H = sum(max(i.height for i in r) + 12 for r in rows)
o = Image.new("RGB", (cols * (w + 12), H), (200, 0, 120)); y = 0
for r in rows:
    x = 0
    for i in r: o.paste(i, (x, y)); x += w + 12
    y += max(i.height for i in r) + 12
o.save(out, quality=88); print(o.size)
