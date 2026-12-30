import sys
from base import *
import byday as D
for t in [float(x) for x in sys.argv[1:]]:
    P.act(t); A = D.card.state
    print(t, "pelvis in the lamp's scene", np.round(A["p"], 3), " arm", round(D.card.last.reach.get("r", 0), 3))
