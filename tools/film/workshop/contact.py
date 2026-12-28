"""contact.py <out.jpg> <cols> <width> <files...>: pictures side by side with their names."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
fs = [Path(f) for f in sys.argv[4:]]
ims = [Image.open(f).convert("RGB") for f in fs]
h = round(w * ims[0].height / ims[0].width)
rows = -(-len(ims) // cols)
sheet = Image.new("RGB", (cols * w, rows * h))
for i, (f, im) in enumerate(zip(fs, ims)):
    im = im.resize((w, h), Image.LANCZOS); d = ImageDraw.Draw(im); d.rectangle((0, h - 14, 90, h), fill=(0, 0, 0)); d.text((3, h - 13), f.stem, fill=(255, 255, 255))
    sheet.paste(im, (i % cols * w, i // cols * h))
sheet.save(out, quality=88); print(ims[0].size, len(ims))
