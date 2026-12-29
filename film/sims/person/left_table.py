"""Several ways of the left hand side by side, in the film's picture (px of 1920): wrist and finger tip against the middle of the head, how straight the arm. left_table.py FOLDER ..."""
import importlib.util
import sys
from common import *
from strip import cam_at
from left_try import px
def load(f):
    sp = importlib.util.spec_from_file_location("p_" + str(abs(hash(f))), f + "/person.py")
    m = importlib.util.module_from_spec(sp)
    sys.modules[sp.name] = m
    sp.loader.exec_module(m)
    return m
M = [(a.split("/")[-1], load(a)) for a in sys.argv[1:]]
print("each: wrist x  y | tip x  y | straight")
print("   t  | " + " | ".join("%-34s" % n for n, _ in M))
for t in np.arange(81.2, 82.61, 0.05):
    c, line = cam_at(float(t)), []
    for n, m in M:
        p = m.act(float(t))
        h, _ = px((m.joint(p, "head", False) + m.joint(p, "head", True)) / 2, c)
        w, f = (px(m.joint(p, *a), c)[0] for a in (("hand_l",), ("f33_l", True)))
        S, E, W = (m.joint(p, k + "l") for k in ("arm1_", "fore1_", "hand_"))
        R = np.linalg.norm(W - S) / (np.linalg.norm(E - S) + np.linalg.norm(W - E))
        line.append("%4.0f %4.0f | %4.0f %4.0f | %.3f" % (w[0] - h[0], w[1], f[0] - h[0], f[1], R))
    print("%.2f | " % t + " || ".join("%-32s" % q for q in line))
