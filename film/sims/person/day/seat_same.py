"""With the even seat in person.py: is every other moment the same to the last bit, and how long does a pose take?"""
import importlib.util, os, sys, time
import base
import numpy as np
import person as N
sp = importlib.util.spec_from_file_location("old_person", "C:/Nerodyn/story-film/person/dev/day/person_before.py"); O = importlib.util.module_from_spec(sp); sp.loader.exec_module(O)
O.DATA = N.DATA
fn, fo = N.Folds(), O.Folds()
n = 0
for t in list(np.arange(0.3, 113, 3.7)) + list(np.arange(81.3, 83.2, 0.12)) + list(np.arange(134.5, 160, 1.3)):
    p = N.act(float(t)); a, b = N.shapes(p, fn), O.shapes(p, fo); n += 1
    d = max(np.abs(a[k] - b[k]).max() for k in a) * 1000
    if d > 0: print("%.2f changed by %.6f mm" % (t, d))
print(n, "moments compared outside the card and the button")
for t in (117.4, 118.0, 118.3, 125.6, 129.8):
    p = N.act(float(t)); c = time.time(); a = N.shapes(p, fn); c = time.time() - c; b = O.shapes(p, fo)
    print("%.2f  %.2f s   " % (t, c), "  ".join("%s %.1f mm" % (k, 1000 * np.linalg.norm(a[k] - b[k], axis=1).max()) for k in a if np.abs(a[k] - b[k]).max() > 1e-6))
