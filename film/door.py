"""
THE DOOR: the picture behind the film's title before it starts, and the film's way in.

The works at night, one lamp lit over the person at the wheel. The reader's hand swings it:
the page scrubs these pictures by the lamp's angle, so every shadow in the hall is the real one.

    shot.py -- out=DIR door=0:65 w=1920 spp=48          (65 pictures, -A to A degrees; 32 hangs straight)

Then t = T0 to 0: the other lamps come on, from the middle out, while the camera goes up over
the wheel to the board (camera.py). The film's own clock starts at 0.
"""
import numpy as np

import hall as H
import look

N = 65
A = 16.0            # degrees each way
T0 = -3.2

X = np.array([l[0] for l in H.LAMPS])
ONE = int(np.argmin(np.abs(X)))


def light(w, t, deg=0.0):
    """After look.at: what is lit at t <= 0."""
    o = np.argsort(np.argsort(np.abs(X)))                       # the middle one first
    on = T0 + 0.75 + 0.16 * o
    k = np.clip((t - on) / 0.32, 0, 1)
    v = look.LAMP_K * k * k * (3 - 2 * k)
    u = look.s5(t, T0 + 0.5, -0.5)
    v[ONE] = 1.25 + (look.LAMP_K[ONE] - 1.25) * u
    w.hall.light_lamps(v)
    a = np.zeros(len(X))
    a[ONE] = deg
    w.hall.swing_lamps(a)
    w.board.lit(0.25 + 0.75 * look.s5(t, -2.1, -0.4))
    r = look._rig
    for ob, e in ((r.moon, 1.15), (r.mwall, 300.0), (r.mback, 420.0)):
        ob.data.energy = e + (ob.data.energy - e) * u
    if isinstance(w.sun, dict):
        w.sun = dict(w.sun, power=w.sun["power"] * (0.45 + 0.55 * u))
    # Nothing on the left that calls for attention: the title stands there.
    quiet(w, t < -1.0, 0.12 + 0.88 * u)


def quiet(w, badge, clock):
    """The red badge and the wall clock are left out until the camera has turned away from them (it goes up at -2.2)."""
    if w.inbox:
        import bpy

        for ob in (w.inbox.badge, w.inbox.ring, *(o for o in bpy.data.objects if o.name.startswith("clock."))):
            ob.hide_render = badge
        for n in bpy.data.materials["clockface"].node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Emission Strength"].default_value = 0.42 * clock


def leave(w):
    for l in w.hall.lampo:           # (straight down again, at whatever height they hang now)
        l["e"].location[0] = l["x"]
        l["e"].rotation_euler = (0, 0, 0)
    quiet(w, False, 1.0)


def pose(w, i):
    """After w.pose(T0): the lamp swung to its place."""
    light(w, T0, -A + 2 * A * i / (N - 1))
