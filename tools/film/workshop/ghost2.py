"""python -B ghost2.py <before> <after> <out.jpg> : the two places by the lamp on a large screen (the real plate, two pixels a point), before and after."""
import sys
from PIL import Image, ImageDraw
a, b, out = sys.argv[1:4]
places = [("2.06", (1010, 350, 1440, 510)), ("12.62", (1240, 110, 1440, 290))]
rows = [[Image.open(f"shots/{t}-{P}.png").convert("RGB").crop([v * 2 for v in x]) for t in (a, b)] for P, x in places]
rows[1] = [i.resize((int(i.width * 1.4), int(i.height * 1.4)), Image.LANCZOS) for i in rows[1]]
W = max(sum(i.width for i in r) + 8 for r in rows)
o = Image.new("RGB", (W, sum(r[0].height + 8 for r in rows) - 8), (128, 128, 128)); y = 0
for r in rows:
    d = ImageDraw.Draw(o)
    o.paste(r[0], (0, y)); o.paste(r[1], (r[0].width + 8, y))
    d.text((6, y + 6), "before", fill=(255, 255, 255)); d.text((r[0].width + 14, y + 6), "after", fill=(255, 255, 255)); y += r[0].height + 8
o.save(out, quality=94); print(o.size)
