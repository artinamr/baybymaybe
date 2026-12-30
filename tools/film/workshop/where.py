"""Where the tiles stand at 12.0 s: in the preview p3, in the real plate, in the surfaces. (1440x810 window, x 960..1440, y 350..510)"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools"); sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film"); sys.path.append("C:/Nerodyn/tools/pylib")
import numpy as np
from PIL import Image
import handlamp as by, encode as E
a = by.K.unpack("C:/Nerodyn/story-film/surfaces/rests/00721.g.jxl").astype(np.float32) / 65535
h = a.shape[0] // 4
matt = Image.fromarray(np.uint8(np.clip(a[:h], 0, 1) * 255)).resize((1440, 810), Image.LANCZOS)
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 2)
plate = Image.fromarray(np.uint8(np.clip(dev.picture(E.Path("C:/Nerodyn/story-film/final/plates/00720.jxl"), 12.0), 0, 1) * 255 + .5)).resize((1440, 810), Image.LANCZOS)
p3 = Image.open("C:/Nerodyn/story-film/farm/p3/00360.jpg").convert("RGB").resize((1440, 810), Image.LANCZOS)
box = (960, 350, 1440, 510)
o = Image.new("RGB", (960, 3 * 324 - 4), (128, 128, 128))
for i, m in enumerate((p3, plate, matt)): o.paste(m.crop(box).resize((960, 320), Image.LANCZOS), (0, i * 324))
o.save("shots/where.png")
