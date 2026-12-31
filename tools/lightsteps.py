"""
DOES ANY LIGHT JUMP? Runs the lighting (look.at) through every picture of the film without a scene and without drawing: where
the sun and the moon stand and how strong and how coloured they are, every lamp, every louvre, the sky, the air and the grade. Whatever
moves further from one picture to the next than it does just before and just after is said. (At 118.0 s the sun once stood six
degrees further round from one picture to the next.)

    python tools/lightsteps.py [from=-4] [to=160] [least=0.004]        (least: of all that this light ever does; under it nobody sees it)
"""
import os
import sys
from types import SimpleNamespace as NS
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))
import numpy as np

import look

A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
LO, HI, LEAST = float(A.get("from", -4)), float(A.get("to", 160)), float(A.get("least", 0.004))
rec = {}


def light():
    return NS(data=NS(energy=0.0, color=(1.0, 1.0, 1.0), angle=0.0), hide_render=False, location=None, visible_glossy=False, dir=(0.0, 0.0, 1.0))


class Hall:
    blade_x, blade_w, blade_deg, lampc = (np.arange(70) - 35) * 1.52 + 0.76, 1.52, np.zeros(70), NS(hide_render=False)

    def light_lamps(self, v):
        rec["lamps"] = np.ones(len(look.H.LAMPS)) * v

    def raise_lamps(self, v):
        rec["lamps' height"] = np.ones(len(look.H.LAMPS)) * v

    def open_roof(self, v):
        self.blade_deg = np.asarray(v, float)
        rec["louvres"] = self.blade_deg.copy()

    def fog(self, *a):
        rec["fog"] = np.hstack([np.ravel(q) for q in a]).astype(float)


class Rig:
    panes = None

    def __init__(self):
        for n in ("moon", "mwall", "mback", "sun", "key", "sky", "fill"):
            setattr(self, n, light())

    def sky_is(self, lo, hi, k):
        rec["the sky around"] = np.array((*lo, *hi, k), float)

    def aim(self, o, d):
        d = np.asarray(d, float)
        o.dir = d / np.linalg.norm(d)


hall, rig = Hall(), Rig()
look.rig = lambda h: rig
look.L.aim = lambda *a, **k: None
look.M = NS(turn=lambda k: rec.__setitem__("the turn of the finishes", np.array([float(k)])), shed=lambda k: rec.__setitem__("the old skin", np.array([float(k)])))
world = NS(hall=hall, board=NS(lit=lambda k: rec.__setitem__("the board", np.array([float(k)]))), evening=NS(k=0.0))


def at(t):
    rec.clear()
    rec["fog"] = np.zeros(5)
    g, _, air = look.at(float(t), world)
    out = dict(rec)
    for n in ("moon", "mwall", "mback", "sun", "key", "sky", "fill"):
        o = getattr(rig, n)
        e = 0.0 if o.hide_render else float(o.data.energy)
        out[n + ", how strong"] = e * np.array(o.data.color, float)
        if n in ("moon", "sun"):
            out[n + ", where"] = np.r_[o.dir, e, float(o.data.angle)]
    out["the grade"] = np.hstack([np.ravel(v) for _, v in sorted(g.items())]).astype(float)
    out["the air"] = np.hstack([np.ravel(v) for _, v in sorted(air.items())]).astype(float)
    return out


F = np.arange(round(LO * 60), round(HI * 60) + 1)
S = {}
for f in F:
    for k, v in at(f / 60).items():
        S.setdefault(k, []).append(v)
print(len(F), "pictures,", len(S), "things that make the light")
found = []
for k, v in S.items():
    n = max(len(q) for q in v)
    X = np.array([np.resize(q, n) if len(q) else np.zeros(n) for q in v])
    if k.endswith("where"):               # degrees, as bright as it is (of a turn of ten degrees, as the measure of what it ever does)
        c = np.clip((X[1:, :3] * X[:-1, :3]).sum(1), -1, 1)
        e = np.minimum(X[1:, 3], X[:-1, 3]) / max(X[:, 3].max(), 1e-9)
        d = (np.degrees(np.arccos(c)) / 10 * e)[:, None]
    else:
        d = np.abs(np.diff(X, axis=0)) / np.maximum(X.max(0) - X.min(0), 1e-9)
        if k in ("lamps", "lamps' height", "louvres"):
            d = np.abs(np.diff(X, axis=0)) / max(float(X.max() - X.min()), 1e-9)
    p = np.pad(d, ((2, 2), (0, 0)))
    near = np.maximum.reduce([p[0:-4], p[1:-3], p[3:-1], p[4:]])
    s = d - 2.0 * near
    for i in np.flatnonzero((s > LEAST).any(1)):
        j = int(s[i].argmax())
        found.append((F[i + 1] / 60, k, j, d[i, j], near[i, j]))
for t, k, j, a, b in sorted(found, key=lambda q: q[0]):
    print(f"  {t:8.3f} s  {k} ({j}): {100 * a:.2f}% of all it ever does, in one picture; {100 * b:.2f}% before and after")
print(len(found), "jumps" if found else "jumps: nothing does")
