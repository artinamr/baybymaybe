"""Pictures side by side at their own size (or k of it): sheet3.py out.png k a.png b.png ..."""
import sys
from PIL import Image
k = float(sys.argv[2])
ims = [Image.open(p).convert("RGB") for p in sys.argv[3:]]
ims = [i.resize((round(i.width * k), round(i.height * k)), Image.LANCZOS) if k != 1 else i for i in ims]
o = Image.new("RGB", (sum(i.width for i in ims) + 6 * (len(ims) - 1), max(i.height for i in ims)), (20, 20, 20))
x = 0
for i in ims:
    o.paste(i, (x, 0)); x += i.width + 6
o.save(sys.argv[1]); print(sys.argv[1], o.size)
