"""The ironed sleeve in person.py: the same as the trial, and nothing else changed."""
import importlib.util, os, sys
sys.path.insert(0, "C:/Nerodyn/story-film/person/dev/day")
import base
import numpy as np
import person as N
sp = importlib.util.spec_from_file_location("old_person", "C:/Nerodyn/wt/farm/film/person.py"); O = importlib.util.module_from_spec(sp); sp.loader.exec_module(O)
fn, fo = N.Folds(), O.Folds()
hung = N.figure()["cloth"]["V"]
for t in list(np.arange(70, 113, 0.31)) + list(np.arange(81, 83, 0.05)) + list(np.arange(134.5, 160, 0.4)):
    if 113 < t < 149.98: continue
    a, b = fn.at(N.act(t).cloth, hung), fo.at(O.act(t).cloth, hung)
    d = np.linalg.norm(a - b, axis=1).max() * 1000
    if d > 0: print(f"{t:.2f} changed by {d:.3f} mm")
print("the rest is the same to the last bit")
