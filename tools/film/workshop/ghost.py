"""python -B ghost.py <before tag> <after tag> <out.jpg> : the two places by the lamp, before and after, twice (three times) the size."""
import sys
from PIL import Image, ImageDraw
a, b, out = sys.argv[1:4]
places = [("2.06", (1010, 350, 1440, 510), 2), ("12.62", (1296, 110, 1440, 290), 3)]   # (in the page of 1440 x 810)
def shot(tag, P):
    for k in ("with", "hand"):
        try: return Image.open(f"shots/{tag}-{P}-{k}.png").convert("RGB")
        except FileNotFoundError: pass
rows = [[shot(t, P).crop(x).resize(((x[2] - x[0]) * z, (x[3] - x[1]) * z), Image.LANCZOS) for t in (a, b)] for P, x, z in places]
W = max(sum(i.width for i in r) + 8 for r in rows)
o = Image.new("RGB", (W, sum(r[0].height + 8 for r in rows) - 8), (128, 128, 128)); y = 0
for r in rows:
    o.paste(r[0], (0, y)); o.paste(r[1], (r[0].width + 8, y)); d = ImageDraw.Draw(o)
    d.text((6, y + 6), "before", fill=(255, 255, 255)); d.text((r[0].width + 14, y + 6), "after", fill=(255, 255, 255)); y += r[0].height + 8
o.save(out, quality=94); print(o.size)
