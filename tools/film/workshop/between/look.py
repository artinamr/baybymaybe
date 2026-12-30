# look.py <time> <x,y,w,h> <out.jpg>: a piece of the faded, the moved and the true picture, one under the other, full size
import sys
from PIL import Image, ImageDraw
t, box, out = sys.argv[1], [int(v) for v in sys.argv[2].split(",")], sys.argv[3]
kinds = (sys.argv[4] if len(sys.argv) > 4 else "fade,moved,truth").split(",")
x, y, w, h = box
im = Image.new("RGB", (w, (h + 4) * len(kinds)), (255, 0, 0))
for i, k in enumerate(kinds):
    p = Image.open(f"seen/{t}-{k}.png").convert("RGB").crop((x, y, x + w, y + h))
    ImageDraw.Draw(p).text((8, 6), k, fill=(255, 220, 0))
    im.paste(p, (0, i * (h + 4)))
im.save(out, quality=94)
