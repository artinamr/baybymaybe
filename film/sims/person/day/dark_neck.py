"""If the neck's cure were on from 80.5 as well: the count around the letting go, now and then."""
import sys
sys.argv = sys.argv[:1]
from poke_all import *
for t in (80.5, 80.8, 80.9, 81.0, 81.4, 81.7, 81.8, 81.9, 82.0, 82.5):
    p = P.act(t); a = look(t, p)[2]; p.cloth = [*p.cloth, ("under head", 1.0, 0.0)]; b = look(t, p)[2]; print("%.1f  now %s   with the cure %s" % (t, {k: v[:2] for k, v in a.items()}, {k: v[:2] for k, v in b.items()}), flush=True)
