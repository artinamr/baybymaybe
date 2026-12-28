"""When things happen in the makers' film, in seconds and in screens. Reads their folder, writes nothing there."""
import sys, os
sys.dont_write_bytecode = True
from unittest.mock import MagicMock
F = "C:/Nerodyn/wt/farm/film"
sys.path.insert(0, F)
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules[k] = MagicMock()
import numpy as np
import cards as K
import timeline as TM
import crowd as CR
import sam as SM
P = lambda t: round(K.P(float(t)), 3)
c = CR.Crowd()
off = np.sort(c.off[np.isfinite(c.off)])
when = np.sort(c.when[np.isfinite(c.when)])
print("crowd turns away", len(when), when.min().round(2), when.max().round(2), "| over the edge", off.min().round(2), off.max().round(2))
print("  in screens", [round(K.P(float(t)), 2) for t in off])
print("arrive on forecourt", np.sort(c.arrive)[:3], np.sort(c.arrive)[-3:])
z = np.load(F + "/data/slide.npz", allow_pickle=True)
print("slide", {k: z[k].shape for k in z.files})
for k in z.files:
    if z[k].ndim <= 1 and z[k].size < 40: print("  ", k, np.round(z[k], 2))
e = np.load(F + "/data/end.npz", allow_pickle=True)
print("end", {k: e[k].shape for k in e.files})
for k in e.files:
    if e[k].ndim <= 1 and e[k].size < 40: print("  ", k, np.round(e[k], 2))
cr = np.load(F + "/data/crowd.npz", allow_pickle=True)
print("crowd", {k: cr[k].shape for k in cr.files})
# the pile
import inbox as IB
p = IB.Pile()
print("pile", p.n, "sam lands", round(float(p.land[0]), 2), "others", np.round(np.sort(p.land[1:])[[0, 1, 2, 10, 30, 63, 100, 126]], 2))
print("sam top", SM.TOP, "land", round(float(SM.LAND), 2), "out", SM.OUT, "tip", SM.TIP, "drop", SM.DROP)
import oldpaths as OP
tt = np.linspace(56, 90, 60001)
ph = TM.phase(tt)
endx = OP.RAMP.len - 0.02
w = []
for k in range(20, 80):
    s = -7.6 + ph - 0.85 - k * TM.PITCH - 18.8
    if s[0] > endx or s[-1] < endx: continue
    w.append((k, round(float(np.interp(endx, s, tt)), 2)))
print("reach the end", w)
