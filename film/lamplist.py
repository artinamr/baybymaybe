"""
Who stands in the ray tracer's list of lamps.

Cycles aims rays at everything on that list. By itself it puts there every surface whose glow is stronger than a
half, and every one whose glow is worked out point by point: such a glow it takes for one, though it be nought all
through the film. So every china tile stood there, twenty thousand of them, and none gives any light: each took
its share of the rays from the lamps that do. The picture took longer and had more grain, and where the grain is
cut off (sample_clamp_direct) it came out a shade too dark.

try=list:1 takes off it what gives no light, or none worth aiming at: the tiles, the sheets, the bubbles, the white
backs of the stars. They look as before, and what they light they still light: a ray that meets them on its own way
brings their light home. Only nobody aims at them any more. Everything that is there to give light stays: the
lamps and their bulbs, the red sign, the pages of the two phones, the buttons, the doorway's indigo, the lamp on
the desk. (A new glowing surface stays on the list until its name is put here.)
"""
import bpy

import lib as L

# These names, and every name that goes on from one of them after a dot.
OFF = ("china", "nl.booking", "nl.quote", "nl.invoice", "nl.say", "nl.say2", "nl.starback")
_seen = -1


def aimless(m):
    return (m.name + ".").startswith(tuple(n + "." for n in OFF))


def short():
    """Is this drawn with the short list? (Then Sam's tile in the storm is no lamp for itself either: world.sam_pose.)"""
    return int(L.K("list", 0)) >= 1


def trim():
    """Called for every picture (some of the film is built only when it is first wanted): looks only when there is something new."""
    global _seen
    if not short() or len(bpy.data.materials) == _seen:
        return
    _seen = len(bpy.data.materials)
    off = [m for m in bpy.data.materials if aimless(m) and m.cycles.emission_sampling != "NONE"]
    for m in off:
        m.cycles.emission_sampling = "NONE"
    print("no longer aimed at:", ", ".join(m.name for m in off) or "(nothing more)", flush=True)
