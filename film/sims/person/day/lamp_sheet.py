"""The six pieces of the lamp scene's proof (table8.txt) on one sheet, with 148.2 as it was before beside the new one.   lamp_sheet.py da9 [old-148200.jpg]"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont
J = "C:/Nerodyn/story-film/farm/%s/" % (sys.argv[1] if len(sys.argv) > 1 else "da9")
rows = [dict(q.split("=") for q in l.split()) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "table8.txt")) if l.strip()]
OLD = sys.argv[2] if len(sys.argv) > 2 else ""          # (a whole picture of 148.2 with the person as they were)
H, ims, f = 900, [], ImageFont.truetype("arial.ttf", 24)
def put(im, t):
    im = im.convert("RGB"); im = im.resize((round(im.width * H / im.height), H), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 16 + d.textlength(t, font=f), 34], fill=(25, 25, 28)); d.text((8, 3), t, fill=(255, 170, 90), font=f); ims.append(im)
for r in rows:
    b = [float(v) for v in r["part"].split(",")]; p = J + "%06d.jpg" % round(float(r["times"]) * 1000)
    if r["times"] == "148.200" and os.path.exists(OLD):
        i = Image.open(OLD); put(i.crop(tuple(round(v * k) for v, k in zip(b, (i.width, i.height, i.width, i.height)))), "148.2 before")
    if not os.path.exists(p): print("missing", p); continue
    i = Image.open(p); print(r["times"], i.size); put(i, "%g now" % float(r["times"]))
one, two = ims[:4], ims[4:]
o = Image.new("RGB", (max(sum(k.width for k in q) + 8 * max(len(q) - 1, 0) for q in (one, two)), H * 2 + 8), (30, 30, 32))
for j, q in enumerate((one, two)):
    x = 0
    for k in q: o.paste(k, (x, j * (H + 8))); x += k.width + 8
o.save("C:/Nerodyn/story-film/out/day/lamp-proof.jpg", quality=93); print(o.size)
