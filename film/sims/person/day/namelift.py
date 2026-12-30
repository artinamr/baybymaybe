"""How much higher (or further left) the sleeve must be for the name to be free: the whole person moved, only to measure."""
from namefree import *
import copy
def moved(t, dx, dz):
    p = copy.copy(P.act(float(t))); p.root = np.asarray(p.root, float) + [dx, 0, dz]; return p
for t in (118.0, 118.2, 118.3, 118.4):
    print(t, "raised by mm:", "  ".join("%d: %.0f%%" % (d, 100 * hidden(t, moved(t, 0, d / 1000))[0].mean()) for d in (0, 10, 20, 30, 40, 50)), "   to the left by mm:", "  ".join("%d: %.0f%%" % (d, 100 * hidden(t, moved(t, -d / 1000, 0))[0].mean()) for d in (20, 40, 60, 80, 100)))
