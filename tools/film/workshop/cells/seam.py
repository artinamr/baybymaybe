"""The start screen's straight lamp against the way in's first picture, both real plates: python -B cells/seam.py"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film"); sys.path.append("C:/Nerodyn/tools/pylib")
import numpy as np
from PIL import Image
import encode as E
F = Path("C:/Nerodyn/story-film/final")
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 2)
a = dev.picture(F / "door/00032.jxl", -4.0)
first = F / "plates/n04000.jxl"
if not first.exists():
    sys.exit("n04000 is not at home")
b = dev.picture(first, -4.0)
d = np.abs(a - b) * 255
print("size", a.shape, "apart: mean %.2f, 99%% %.1f, most %.0f of 255" % (d.mean(), np.percentile(d, 99), d.max()), " as light: %.3f" % (a.mean() / b.mean()))
out = np.concatenate([a, b], 1)[::3, ::3]
Image.fromarray(np.uint8(np.clip(out, 0, 1) * 255 + .5)).save("C:/Nerodyn/story-film/player/shots/seam.jpg", quality=90)
