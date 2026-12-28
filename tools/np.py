"""Run a film script that only needs numpy, without Blender: python tools/np.py film/storm.py [args]"""
import runpy
import sys
from unittest.mock import MagicMock

for k in ("bpy", "bmesh", "mathutils", "mathutils.noise", "mathutils.bvhtree"):
    sys.modules[k] = MagicMock()
sys.path.insert(0, "film")
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
