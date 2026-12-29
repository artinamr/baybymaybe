"""How far the body of the version in work (NEW) is from another set's (first argument: its folder): which joints, how much, when. left_diff.py FOLDER t0 t1 step"""
import importlib.util
import sys
from common import *
sp = importlib.util.spec_from_file_location("p_old", sys.argv[1] + "/person.py")
O = importlib.util.module_from_spec(sp)
sys.modules["p_old"] = O
sp.loader.exec_module(O)
t0, t1, st = (float(v) for v in sys.argv[2:5])
g = P.rig()
print("new", P.__file__, "| old", O.__file__)
print("   t   | hand_l mm  elbow_l mm  | hand_r mm | all the other joints mm | reach l r")
worst = 0
for t in np.arange(t0, t1 + 1e-9, st):
    a, b = P.act(float(t)), O.act(float(t))
    J = {n: float(np.linalg.norm(P.joint(a, n) - O.joint(b, n))) * 1000 for n in g.names}
    left = [n for n in g.names if n.endswith("_l") and n.startswith(("arm", "fore", "hand", "meta", "f1", "f2", "f3", "f4", "f5", "clav", "scap"))]
    rest = max(v for n, v in J.items() if n not in left)
    worst = max(worst, rest)
    # (how straight the arms are)
    R = []
    for s in "lr":
        S, E, W = (P.joint(a, n + s) for n in ("arm1_", "fore1_", "hand_"))
        R.append(np.linalg.norm(W - S) / (np.linalg.norm(E - S) + np.linalg.norm(W - E)))
    print(f"{t:6.2f} | {J['hand_l']:7.1f} {J['fore1_l']:7.1f}     | {J['hand_r']:7.2f} | {rest:7.3f} | {R[0]:.3f} {R[1]:.3f}")
print("the rest of the body never more than", round(worst, 4), "mm away")
