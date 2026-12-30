"""The rest at 118.3 as it is now, and its elbow before and after."""
from PIL import Image, ImageDraw
n, b = (Image.open("C:/Nerodyn/story-film/farm/%s/118300.jpg" % d).convert("RGB") for d in ("da6", "da4"))
k = n.size[0] / 1000.0; c, r = (500, 285), 75
f = lambda im: im.crop((int((c[0] - r) * k), int((c[1] - r) * k), int((c[0] + r) * k), int((c[1] + r) * k))).resize((337, 337), Image.LANCZOS)
o = Image.new("RGB", (1200 + 337, 675)); o.paste(n.resize((1200, 675), Image.LANCZOS), (0, 0)); o.paste(f(b), (1200, 0)); o.paste(f(n), (1200, 338))
d = ImageDraw.Draw(o); d.text((1206, 4), "before", fill=(255, 90, 0)); d.text((1206, 342), "now", fill=(255, 90, 0))
o.save("C:/Nerodyn/story-film/out/day/elbow_real.jpg", quality=93); print(o.size)
