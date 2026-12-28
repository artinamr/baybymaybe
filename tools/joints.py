"""
Are the joints of the new floor even? Lists every place where one is wider than it should be, and every tile that is not where it belongs.
    python tools/bl.py tools/joints.py -- 157.0
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))
import bpy  # noqa: F401
import numpy as np

import lib as L
import storm as ST
import tile as TL
import world as WD

ALL = []
_i, _s = L.Copies.__init__, L.Copies.set


def init(self, name, *a, **k):
    _i(self, name, *a, **k)
    self.nm, self.now = name, {}
    ALL.append(self)


def put(self, pos=None, rot=None, size=None, id=None, tone=None, glow=None):
    for k, v in dict(pos=pos, rot=rot, size=size, id=id).items():
        if v is not None:
            self.now[k] = np.array(v, float)
    return _s(self, pos=pos, rot=rot, size=size, id=id, tone=tone, glow=glow)


L.Copies.__init__, L.Copies.set = init, put
t = next((float(a) for a in L.argv() if a.replace(".", "").isdigit()), 157.0)
L.reset()
W = WD.World()
W.pose(t)
for c in ALL:
    if c.nm.startswith("storm") and "pos" in c.now:
        p = c.now["pos"]
        z = c.now.get("size")
        print("JOINT", c.nm, p.shape, "sizes", None if z is None else np.unique(np.round(z, 3))[:6])
        m = np.abs(p[:, 2] - (ST.FLOOR - TL.D / 2)) < 0.03
        q = p[m]
        s = np.ones(len(p)) if z is None or np.ndim(z) == 0 else np.asarray(z).reshape(len(p), -1)[:, 0]
        print("JOINT on the floor", m.sum())
        row = np.round((ST.WALL_Y - 0.03 - q[:, 1]) / ST.PY - 0.5)
        col = q[:, 0] / ST.PX
        off = np.abs((col * 2) - np.round(col * 2)) / 2 * ST.PX
        dy = np.abs(ST.WALL_Y - 0.03 - (row + 0.5) * ST.PY - q[:, 1])
        bad = np.flatnonzero((off > 0.006) | (dy > 0.006) | (np.abs(s[m] - 1) > 0.01))
        print("JOINT not where they belong", len(bad))
        for i in bad[:40]:
            print("JOINT", np.round(q[i], 3), "off", round(off[i], 4), round(dy[i], 4), "size", round(s[m][i], 3))
        # every course: the steps from tile to tile
        wide = []
        for r in np.unique(row):
            x = np.sort(q[row == r, 0])
            g = np.diff(x) - ST.PX
            wide += [(round(float(x[i] + ST.PX / 2), 3), round(float(ST.WALL_Y - 0.03 - (r + 0.5) * ST.PY), 3), round(float(g[i]), 3)) for i in np.flatnonzero(np.abs(g) > 0.008)]
        print("JOINT wide or narrow ones:", len(wide), wide[:60])
