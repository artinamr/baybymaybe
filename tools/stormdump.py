"""What the storm is made from, for looking at it without Blender: python tools/bl.py tools/stormdump.py -- <out.npz>"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))
import numpy as np

import lib as L
import world as WD

L.reset()
w = WD.World()
w.pose(86.0)
S = w.storm
T = np.arange(85.9, 94.6, 1 / 60)
sam = [w.sam_storm(t) for t in T]
np.savez_compressed(L.argv()[0], p0=S.p0, q0=S.q0, id=S.id, tone=S.tone, T=T, sam_p=np.array([s[0] for s in sam]), sam_q=np.array([s[1] for s in sam]), sam_on=np.array([bool(s[2]) for s in sam]))
print("saved", S.n)
