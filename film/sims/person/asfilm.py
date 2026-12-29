"""Crops drawn at 2880 brought to the film's own size (1920 across), side by side: python asfilm.py out.png a.png b.png ..."""
import sys
from PIL import Image
ims = [Image.open(p).convert("RGB") for p in sys.argv[2:]]
ims = [i.resize((round(i.width / 1.5), round(i.height / 1.5)), Image.LANCZOS) for i in ims]
w, h = sum(i.width for i in ims) + 12 * (len(ims) - 1), max(i.height for i in ims)
o = Image.new("RGB", (w, h), (20, 20, 20))
x = 0
for i in ims:
    o.paste(i, (x, 0))
    x += i.width + 12
o.save(sys.argv[1])
print(sys.argv[1], o.size)
