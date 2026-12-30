"""The lattice at 67.18 s in the plate and in the surfaces (matt, shine, facing), the page's window (1330,60)-(1440,200) of 1440x810."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools"); sys.path.append("C:/Nerodyn/tools/pylib")
import numpy as np
from PIL import Image
import handlamp as by
a = by.K.unpack("C:/Nerodyn/story-film/surfaces/rests/04031.g.jxl").astype(np.float32) / 65535
h, w = a.shape[0] // 4, a.shape[1]
print("surfaces", w, h)
k = w / 1440
x0, y0, x1, y1 = [int(v * k) for v in (1322, 60, 1432, 200)]
ims = []
for i, n in enumerate(("matt", "shine", "facing", "rough/near")):
    c = a[i * h + y0:i * h + y1, x0:x1]
    if i < 2: c = np.clip(c * 1.6, 0, 1)
    ims.append(Image.fromarray(np.uint8(c * 255)).resize((330, 420), Image.LANCZOS))
o = Image.new("RGB", (4 * 338 - 8, 420), (128, 128, 128))
for i, m in enumerate(ims): o.paste(m, (i * 338, 0))
o.save("shots/lining.png")
