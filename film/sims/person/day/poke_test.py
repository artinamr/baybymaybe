"""Does the count see the fault it is meant to see? The same moments without the skin drawn in."""
import sys
sys.argv = sys.argv[:1]
from poke_all import *
for t in (117.8, 118.0, 118.3, 145.6, 148.2, 149.0):
    p = P.act(t); p.cloth = [q for q in p.cloth if not q[0].startswith("under")]; print("without:", look(t, p), "  with:", look(t)[2], flush=True)
