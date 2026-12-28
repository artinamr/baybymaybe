# python look.py <dir> <out.jpg> <cols> <width> <second> <second> ... : the rendered pictures nearest those seconds
import os, sys
from PIL import Image, ImageDraw
d, out, cols, w = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
T = sorted(int(f[:-4]) for f in os.listdir(d) if f.endswith(".jpg"))
pick = [min(T, key=lambda t: abs(t - float(s) * 1000)) for s in sys.argv[5:]]
h = round(w * 450 / 800)
rows = -(-len(pick) // cols)
S = Image.new("RGB", (cols * w, rows * h))
for k, t in enumerate(pick):
    im = Image.open(f"{d}/{t:06d}.jpg").convert("RGB").resize((w, h), Image.LANCZOS)
    S.paste(im, ((k % cols) * w, (k // cols) * h))
    ImageDraw.Draw(S).text(((k % cols) * w + 6, (k // cols) * h + 4), f"{t/1000:.1f}", fill=(255, 140, 60))
S.save(out, quality=88)
print(S.size)
