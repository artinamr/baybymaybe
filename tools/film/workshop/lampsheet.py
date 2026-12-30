"""python -B lampsheet.py <tag> <out.jpg> "P:x,y ..." : those pictures side by side, a small ring where the hand is."""
import sys
from PIL import Image, ImageDraw
tag, out, at = sys.argv[1], sys.argv[2], [s.split(":") for s in sys.argv[3].split()]
W, H = 1080, 607
o = Image.new("RGB", (2 * W + 8, len(at) * (H + 8) - 8), (128, 128, 128))
for i, (P, m) in enumerate(at):
    x, y = [float(v) for v in m.split(",")]
    for j, k in enumerate(("without", "with")):
        a = Image.open(f"shots/{tag}-{P}-{k}.png").convert("RGB").resize((W, H), Image.LANCZOS)
        if j:
            d = ImageDraw.Draw(a); d.ellipse([x * W - 7, y * H - 7, x * W + 7, y * H + 7], outline=(255, 255, 255), width=2)
        o.paste(a, (j * (W + 8), i * (H + 8)))
o.save(out, quality=92); print(o.size)
