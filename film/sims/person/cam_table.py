import sys
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
import numpy as np
import camera as CAM
T = np.round(np.arange(-4.0, 160.001, 1 / 30), 5)
R = []
for t in T:
    e, l, f = CAM.at(float(t))
    R.append([*e, *l, f])
np.savez("C:/Nerodyn/story-film/person/work/cam.npz", t=T, c=np.array(R, float))
print("cams", len(T))
