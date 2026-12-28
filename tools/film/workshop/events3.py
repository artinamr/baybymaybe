import sys
sys.dont_write_bytecode = True
from unittest.mock import MagicMock
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules[k] = MagicMock()
import numpy as np, crowd as CR
c = CR.Crowd()
off = np.sort(c.off[np.isfinite(c.off)])
print(len(off), ", ".join(f"{t:.2f}".rstrip("0").rstrip(".") for t in off))
