"""The waist from the film's camera and from above it, close."""
import sys
import numpy as np
from common import *
import view as vw
FG, F, g = P.figure(), P.Folds(), P.rig()
ims = []
for t, d, fov in ((90.0, (0.45, 0.8, 0.9), 22), (91.2, (0.15, 0.35, 1.0), 22), (91.2, (-0.8, 0.1, 0.9), 22), (97.8, (0.2, -0.5, 0.9), 22), (88.2, (0.6, -0.8, 0.9), 22), (149.0, (0.0, 0.8, 0.6), 22)):
    X = P.shapes(P.act(t), F)
    c = X["belt"].mean(0)
    ims.append(vw.draw(vw.Cam(c + P.unit(np.array(d, float)) * 1.3, c, fov, (640, 520)), [(X[k], FG[k]["F"]) for k in X], lamp=tuple(c + np.array([1.0, 1.0, 1.6])), lampat=tuple(c), key=1.5))
print(vw.sheet(ims, 3, vw.OUT + "waist.png"))
