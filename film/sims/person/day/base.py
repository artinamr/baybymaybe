"""The day scenes' planning table: the film's own modules out of wt/farm-day, without Blender (only places and times)."""
import os, sys
from unittest.mock import MagicMock
F = "C:/Nerodyn/wt/farm-day/film"
sys.path.insert(0, F)
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise", "mathutils.geometry"):
    sys.modules.setdefault(k, MagicMock())
import numpy as np
import timeline as TM
import newline as NL
import camera as CAM
import person as P
import byday      # (at once, from here: other working copies have a byday.py as well, and gripper.py looks there first)
assert byday.__file__.replace("\\", "/").startswith(F), byday.__file__
