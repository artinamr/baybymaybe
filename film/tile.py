"""A job: the china tile, its brass shoe, and Sam's, with the amber edge."""
import bpy
import numpy as np

import lib as L
import mats as M

W, H, D = 0.72, 0.50, 0.056


def mesh(name="tile", mats=None, side=0):
    # (Twenty pieces to a corner: the lens goes by at arm's length.)
    return L.slab(name, W, H, D, r=0.058, bevel=0.015, seg=20, bseg=7, crown=0.005, mats=mats or [M.china()], side_mat=side)


def not_itself(ob):
    """
    It lights everything but itself. For whatever glows and has a smooth face right beside the part that does.
    The ray tracer keeps a list of lamps and gives each point's rays to the nearest and brightest, by whole bundles of them. The
    amber edge of Sam's tile can never light the face it frames, but its bundle lies right beside it: wherever a corner of the edge
    rose above the domed face's shading plane, the face's rays went there, found nothing, and the light of the real lamp was lost.
    At press 2 there stood a sharp star with eight points behind the words. (Tried on 30 December: to let the edge shine from its
    front only, or to take only the face off the list, changes nothing.) The tiles to the left and right of it did the same: they
    stand in the list for a glow that is nought, and at press 1 they took half of its light. The collection can be hung on them too.
    """
    c = bpy.data.collections.new(ob.name + ".itself")
    c.objects.link(ob)
    c.collection_objects[0].light_linking.link_state = "EXCLUDE"
    c.use_fake_user = True          # (it is hung on and taken off: world.sam_pose)
    ob.light_linking.receiver_collection = c
    return c


def sam_mesh(face, name="sam", edge=None):
    """Sam's tile: its own face, and the amber edge all the way round."""
    return L.slab(name, W, H, D, r=0.058, bevel=0.015, seg=24, bseg=8, crown=0.005, mats=[face, edge or M.amber()], side_mat=1)


def shoe(name="shoe"):
    """The small brass foot that holds a tile up on the belt."""
    prof = [(-0.055, 0.0), (0.055, 0.0), (0.055, 0.022), (0.043, 0.040), (0.040, 0.062), (0.0325, 0.062), (0.0315, 0.020), (-0.0315, 0.020), (-0.0325, 0.062), (-0.040, 0.062), (-0.043, 0.040), (-0.055, 0.022)]
    me = L.extrude(name, prof, 0.22, 0.003, 2, axis="X", mats=[M.brass()])
    return me


# lying flat, print up / print down; standing, print to the camera
FLAT_UP = L.quat_axis([1.0, 0, 0], -np.pi / 2)
FLAT_DOWN = L.quat_axis([1.0, 0, 0], np.pi / 2)
STAND = np.array([1.0, 0, 0, 0])
