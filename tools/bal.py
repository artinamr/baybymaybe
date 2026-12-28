"""bal.py <run> <name,name> <out.jpg>: variants of the lights' balance, side by side (rows: frames, columns: variants)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grade import *
V = eval(open(sys.argv[4]).read()) if len(sys.argv) > 4 else [dict()]
rows = []
for n in sys.argv[2].split(","):
    f = load(sys.argv[1], n)
    s = f["sun"], f["sky"], f["rest"]
    print(n, "medians sun %.3f sky %.3f rest %.3f" % tuple(np.median(x) for x in s), "95%% sun %.3f sky %.3f rest %.3f" % tuple(np.percentile(x, 95) for x in s))
    row = [mix(f, **v)[::2, ::2] if len(V) > 2 else mix(f, **v) for v in V]
    rows.append(np.concatenate(row, 1))
C.write(sys.argv[3], np.concatenate(rows, 0), quality=92)
