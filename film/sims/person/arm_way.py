"""What the arms do while letting go, as Fig.arm_by takes them: arm_way.py t0 t1 every(1/30)"""
import sys
from common import *
np.set_printoptions(precision=0, suppress=True, linewidth=200)
a, b, e = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
print("      up fwd | arm fwd out in | elbow | palm down, wrist to palm, to little finger")
for f in range(int(round(a * 30)), int(round(b * 30)) + 1, e):
    t = f / 30
    P.act(t)
    q = (P.let_go if P.TM_LET <= t < P.TM_LET + P.LETGO_TIME else P.watch if t >= P.TM_LET else P.helm).last if hasattr(P, "TM_LET") else P.let_go.last
    print("%.2f  L" % t, np.round(q.arm_read("l"), 0), " R", np.round(q.arm_read("r"), 0))
