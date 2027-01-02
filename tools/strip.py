"""
Moments of the film in order, side by side, to see how something MOVES.

    python strip.py <out.jpg> <from picture> <to picture> <step> [cols=6] [crop=x0,y0,x1,y1] [width=420]

Pictures are numbered in sixtieths of a second (picture 600 = 10.0 s). `crop` is in shares of the picture (0..1, from the left and the top), and is cut out of the full
2880 x 1620 picture, so small things can be seen large. Each is labelled with its number; a word in red = this one isn't drawn yet, and another stands in:
"trial" = right light and right movement, drawn small; "old" = right movement, something in it is being mended; "preview" = old light, and now and then another camera: for these, judge only what moves, not how it looks.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

OWN = r"C:\Nerodyn\Story film pictures\Final film, every frame"
PRE = r"C:\Nerodyn\story-film\farm\p3"
a = [x for x in sys.argv[1:] if "=" not in x]
o = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x)
out, f, t, step = a[0], int(a[1]), int(a[2]), int(a[3])
cols, width = int(o.get("cols", 6)), int(o.get("width", 420))
x0, y0, x1, y1 = (float(v) for v in o.get("crop", "0,0,1,1").split(","))
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 16)
ims = []
for k in range(f, t + 1, step):
    p, old = os.path.join(OWN, f"{k:05d}.jpg"), ""
    if os.path.exists(p) and not os.path.exists(rf"C:\Nerodyn\story-film\final\look\{k:05d}.jpg"):
        old = " old"      # (set aside: it is being drawn again, and this is how it was)
    if not os.path.exists(p):
        L = r"C:\Nerodyn\story-film"
        ms = round(k / 60 * 1000)
        q = [(rf"{L}\farm\ck1\{ms:06d}.jpg", " trial"), (rf"{L}\farm\pr28\{ms:06d}_s.jpg", " trial"), (rf"{L}\final\old\{k:05d}.jpg", " old"), (rf"{PRE}\{k // 2:05d}.jpg", " preview")]
        p, old = next(((v, g) for v, g in q if os.path.exists(v)), (None, ""))
    if p is None:
        continue
    im = Image.open(p)
    if x1 - x0 > 0.5 and not old:
        im.draft("RGB", (1440, 810))
    im = im.convert("RGB")
    w, h = im.size
    im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    im = im.resize((width, max(1, round(width * im.height / im.width))), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    s = f"{k}  {k / 60:.2f} s{old}"
    d.rectangle((0, 0, 8 + d.textlength(s, font=font), 22), fill=(0, 0, 0))
    d.text((4, 1), s, font=font, fill=(255, 90, 90) if old else (255, 255, 255))
    ims.append(im)
if not ims:
    sys.exit("none of them is there")
H = max(i.height for i in ims)
rows = -(-len(ims) // cols)
pg = Image.new("RGB", (cols * (width + 4), rows * (H + 4)), (200, 0, 120))
for i, im in enumerate(ims):
    pg.paste(im, ((i % cols) * (width + 4), (i // cols) * (H + 4)))
pg.save(out, quality=90)
print(len(ims), "pictures", pg.size)
