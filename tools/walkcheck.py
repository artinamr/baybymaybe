import os, sys
from unittest.mock import MagicMock
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE,'..','film'))
for k in ("bpy","bmesh","mathutils","mathutils.noise"): sys.modules[k]=MagicMock()
import numpy as np, camera as CAM
for t in np.arange(154,160.01,0.5):
    e,l,f=CAM.at(t); print(round(float(t),2), np.round(e,2), np.round(l,2), round(float(f),1))
