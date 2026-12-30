"""Pictures of a trial in a row, with their seconds.   strip.py folder out.jpg columns width from to"""
import glob, os, sys
from PIL import Image, ImageDraw
d, out, cols, w, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
f = [p for p in sorted(glob.glob("C:/Nerodyn/story-film/farm/" + d + "/*.jpg")) if a - 1e-6 <= int(os.path.basename(p)[:6]) / 1000 <= b + 1e-6]
f = [p for p in f if Image.open(p).size[0] < 1000] or f
h = round(w * 9 / 16); o = Image.new("RGB", (cols * w, h * -(-len(f) // cols)), (30, 30, 34))
for i, p in enumerate(f):
    im = Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS); ImageDraw.Draw(im).text((6, 4), "%.2f" % (int(os.path.basename(p)[:6]) / 1000), fill=(255, 90, 0)); o.paste(im, (i % cols * w, i // cols * h))
o.save("C:/Nerodyn/story-film/out/day/" + out, quality=90); print(len(f), o.size)
