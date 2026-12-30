"""
What makes the star on Sam's tile? The tile alone, at the film's own size and samples, with one possible cause after another taken away.
    shot.py -- tool=startest out=... deal=0/4        (a trial of 30 December; goes again when it has answered)
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import bpy
import numpy as np

import camera as CAM
import comp as C
import lib as L
import look
import mats as M
import world as WD

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
OUT = os.path.abspath(A["out"])
os.makedirs(OUT, exist_ok=True)
JOBS = [(51.0, "as"), (51.0, "face"), (51.0, "link"), (51.0, "truth"),
        (51.0, "both"), (51.0, "all"), (56.25, "link"), (47.4, "truth"),
        (51.0, "noclamp"), (56.25, "face"), (47.4, "as"), (56.25, "truth"),
        (54.2, "face"), (54.2, "link"), (47.4, "face"), (50.6, "link"),
        (47.4, "link"), (50.6, "face"), (54.2, "truth"), (50.6, "as")]
i, n = map(int, A.get("deal", "0/1").split("/"))
JOBS = JOBS[i::n]
t0 = time.time()
L.reset()
w = WD.World()
sc = L.cycles((2880, 1620), 14, denoise=True, threshold=0.03)
look.passes()
st = sc.render.image_settings
st.media_type, st.file_format, st.color_depth, st.exr_codec = "MULTI_LAYER_IMAGE", "OPEN_EXR_MULTILAYER", "16", "DWAA"
print(f"BUILT {time.time() - t0:.1f}s", flush=True)
own = None


def say(s):
    print(s, flush=True)
    open(os.path.join(OUT, f"log{i}.txt"), "a").write(s + "\n")


def sampling(m, how):
    m.cycles.emission_sampling = how
    m.update_tag()


def variant(v):
    """Everything back to what the film has, then one thing taken away."""
    global own
    for m in bpy.data.materials:
        if "was" not in m:
            m["was"] = m.cycles.emission_sampling
        if m.cycles.emission_sampling != m["was"]:
            sampling(m, m["was"])
    if own is None:
        own = bpy.data.collections.new("not.itself")
        own.objects.link(w.sam)
        try:
            own.collection_objects[0].light_linking.link_state = "EXCLUDE"
        except Exception as x:
            say("no exclusion: " + repr(x))
    w.sam.light_linking.receiver_collection = own if v == "link" else None
    if v in ("face", "both", "all"):
        sampling(w.face, "NONE")
    if v in ("both", "all"):
        sampling(M.amber(), "NONE")
    if v == "all":
        for m in bpy.data.materials:
            for q in (m.node_tree.nodes if m.node_tree else ()):
                if q.type == "BSDF_PRINCIPLED" and q.inputs["Emission Strength"].is_linked:
                    sampling(m, "NONE")
    cy = sc.cycles
    cy.sample_clamp_direct = 0.0 if v in ("noclamp", "truth") else 12.0 - 7.0 * w.grade.get("clean", 0.0)
    cy.sample_clamp_indirect = 6.0
    cy.samples = {"truth": 400, "noclamp": 64}.get(v, 14)
    cy.adaptive_min_samples = min(16, cy.samples)
    cy.adaptive_threshold = 0.01 if v == "truth" else 0.03
    k = 0.5 if v == "truth" else 1.0
    sc.render.resolution_x, sc.render.resolution_y = int(2880 * k), int(1620 * k)


def frame(t):
    """The part of the picture that the tile stands in: left, top, right, bottom (0..1)."""
    e, l, f = CAM.at(t)
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    p, q = w.SM.at(t)
    c = L.quat_rot(np.tile(np.array(q, float), (4, 1)), np.array([(x, -0.03, z) for x in (-.39, .39) for z in (-.28, .28)])) + np.array(p, float) - e
    z = c @ d
    k = math.tan(math.radians(f) / 2)
    x, y = 0.5 * (1 + c @ r / z / k), 0.5 - 0.5 * 16 / 9 * (c @ np.cross(r, d)) / z / k
    return max(0, x.min()), max(0, y.min()), min(1, x.max()), min(1, y.max())


for t, v in JOBS:
    a = time.time()
    w.pose(t)
    e, l, f = CAM.at(t)
    L.camera(tuple(e), tuple(l), f)
    variant(v)
    r = sc.render
    b = frame(t)
    r.use_border, r.use_crop_to_border = True, True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0], b[2], 1 - b[3], 1 - b[1]
    name = f"{int(round(t * 1000)):06d}_{v}"
    r.filepath = os.path.join(OUT, name + ".exr")
    bpy.ops.render.render(write_still=True)
    img = C.read(r.filepath)
    os.remove(r.filepath)
    x = img[next(k for k in img if k.lower() == "combined")][..., :3]
    np.save(os.path.join(OUT, name + ".npy"), np.asarray(x, np.float16))
    np.savetxt(os.path.join(OUT, name + ".txt"), np.array(b))
    C.write(os.path.join(OUT, name + ".jpg"), C.film(np.asarray(x, np.float32), **w.grade), quality=95)
    lit = [m.name for m in bpy.data.materials if m.cycles.emission_sampling != "NONE" and m.node_tree and any(q.type == "BSDF_PRINCIPLED" and q.inputs["Emission Strength"].is_linked for q in m.node_tree.nodes)]
    say(f"FRAME {name} {x.shape} {time.time() - a:.1f}s; wired glow in the list of lamps: {len(lit)} {lit[:12]}")
print(f"DONE in {time.time() - t0:.0f}s", flush=True)
