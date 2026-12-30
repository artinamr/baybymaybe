"""A job: the china tile, its brass shoe, and Sam's, with the amber edge."""
import numpy as np

import lib as L
import mats as M

W, H, D = 0.72, 0.50, 0.056


def mesh(name="tile", mats=None, side=0):
    # (Twenty pieces to a corner: the lens goes by at arm's length.)
    return L.slab(name, W, H, D, r=0.058, bevel=0.015, seg=20, bseg=7, crown=0.005, mats=mats or [M.china()], side_mat=side)


def amber_edge():
    """
    Sam's amber glass, as a lamp from outside only. Taken from both sides, the edge also stood in the ray tracer's list of
    lamps for the face it frames, which it can never light: wherever a corner of it rose above that point's shading plane it got
    nearly all the rays, and a real lamp's light was lost there. What was left of it was an eight-pointed star behind the words.
    """
    m = M.amber()
    m.cycles.emission_sampling = "FRONT"
    return m


def sam_mesh(face, name="sam", edge=None):
    """Sam's tile: its own face, and the amber edge all the way round."""
    return L.slab(name, W, H, D, r=0.058, bevel=0.015, seg=24, bseg=8, crown=0.005, mats=[face, edge or amber_edge()], side_mat=1)


def shoe(name="shoe"):
    """The small brass foot that holds a tile up on the belt."""
    prof = [(-0.055, 0.0), (0.055, 0.0), (0.055, 0.022), (0.043, 0.040), (0.040, 0.062), (0.0325, 0.062), (0.0315, 0.020), (-0.0315, 0.020), (-0.0325, 0.062), (-0.040, 0.062), (-0.043, 0.040), (-0.055, 0.022)]
    me = L.extrude(name, prof, 0.22, 0.003, 2, axis="X", mats=[M.brass()])
    return me


# lying flat, print up / print down; standing, print to the camera
FLAT_UP = L.quat_axis([1.0, 0, 0], -np.pi / 2)
FLAT_DOWN = L.quat_axis([1.0, 0, 0], np.pi / 2)
STAND = np.array([1.0, 0, 0, 0])
