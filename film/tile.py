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
    Sam's amber glass: a lamp for what it looks at, and not for the face it frames, which it can never light.
    WHAT GLOWS, OR ONLY MIGHT, MUST NOT BE A LAMP FOR ITSELF. The ray tracer keeps a list of lamps and gives each point's rays to the
    nearest and strongest. On the domed face of this tile the edge, and the face too (its material can glow: presses.sam_face_material),
    stood in that list wherever a corner of theirs rose above the point's shading plane. Such points spent their rays on them and
    lost the light of the real lamp: half the light of press 1, and at press 2 a sharp star with eight points behind the words.
    Either of the two is enough to do it (tried one by one on 30 December), so both are off the list.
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
