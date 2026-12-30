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
from mathutils import Vector

import camera as CAM
import comp as C
import lamplist
import lib as L
import look
import mats as M
import tile as TL
import world as WD

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
OUT = os.path.abspath(A["out"])
os.makedirs(OUT, exist_ok=True)
# (second, what, how much of the picture: "tile" Sam's tile alone at the film's own size, else the whole picture that many pixels wide)
JOBS = [(51.0, "cure", "tile"), (54.2, "cure", "tile"), (47.4, "cure", "tile"),
        (56.25, "cure", "tile"), (50.6, "cure", "tile"), (59.0, "cure", "tile"),
        (101.1, "as", "tile"), (110.8, "as", "tile"), (125.6, "as", "tile"),
        (101.1, "new", "tile"), (110.8, "new", "tile"), (125.6, "new", "tile"),
        (23.0, "clean", 1440), (140.3, "as", "tile"), (59.0, "as", "tile"),
        (23.0, "as", 1440), (140.3, "new", "tile")]
WHOLE = {1: "w=640 spp=14 times=47.4,50.6,51.0,54.2,56.25 tag=_whole", 2: "w=1440 spp=40 times=51.0 tag=_big"}       # (and whole pictures, by shot.py itself)
if A.get("set") == "2":        # the seconds of the presses, with and without the other tiles in the list of lamps (which comes first changes about: the first one of a moment also pays for the scene)
    JOBS = [(38.6, "cure", 1440), (43.0, "clean", 1440), (38.6, "clean", 1440), (43.0, "cure", 1440), (47.4, "clean", 1440), (51.0, "cure", 1440),
            (47.4, "cure", 1440), (51.0, "clean", 1440), (59.0, "cure", 1440), (56.25, "clean", 1440), (59.0, "clean", 1440), (56.25, "cure", 1440)]
    WHOLE = {}
if A.get("set") == "3":        # the light half where the indigo is strongest: the film's own list (l0) and the short one (l1), as the film is drawn and slowly
    JOBS = [(111.2, "l0", 1440), (115.4, "l1", 1440), (122.9, "l0", 1440), (111.2, "l1", 1440), (115.4, "l0", 1440), (122.9, "l1", 1440),
            (111.2, "slow", 960), (115.4, "slow", 960), (122.9, "slow", 960), (134.4, "l0", 1440), (134.4, "l1", 1440), (134.4, "slow", 960)]
    WHOLE = {}
if A.get("set") == "4":        # do the tiles beside his take light from him too? cure: the code; itself: only his own edge left out; nob, nsrc: the one or the other of the two objects; nlist: they are off the list for everybody
    JOBS = [(47.4, "cure", "tile"), (47.4, "nlist", "tile"), (51.0, "cure", "tile"), (51.0, "nlist", "tile"), (47.4, "nsrc", "tile"), (59.0, "cure", "tile"),
            (47.4, "nob", "tile"), (54.2, "cure", "tile"), (44.0, "itself", "tile"), (56.25, "cure", "tile"), (44.0, "cure", "tile"), (50.6, "cure", "tile")]
    WHOLE = {0: "w=640 spp=14 times=42.4,43.0,44.0,45.0,47.4,50.6,51.0,54.2,56.25,59.0,100.0 tag=_whole try=camc:1", 1: "w=1440 spp=40 times=51.0,47.4 tag=_big"}
if A.get("set") == "5":        # Sam's tile in the light half: as it is, with the short list, with that and his own edge left out, and slowly
    JOBS = [(q, v, "tile") for q in (101.1, 110.8, 125.6, 140.3) for v in ("as", "l1", "l1new", "slow1")]
    WHOLE = {}
if A.get("set") == "6":        # on one machine, one after another: are the links really off again when they are taken off (none), or when another collection that means nobody is hung there (idle)?
    JOBS = [(47.4, "cure", "tile"), (47.4, "none", "tile"), (47.41, "cure", "tile"), (47.4, "idle", "tile"), (47.42, "cure", "tile"), (51.0, "idle", "tile"), (51.0, "cure", "tile"), (51.01, "none", "tile"), (47.43, "none", "tile"), (58.0, "cure", "tile"), (59.0, "cure", "tile")]
    WHOLE = {}
if A.get("set") == "7":        # the light half with the short list (l1: without the cure for Sam's tile, l1new: with it) against a slow reference that aims at everything that really glows
    near, far = (106.5, 108.0, 115.5, 121.5, 136.0, 139.0), (101.0, 105.0, 110.5, 118.2, 122.0, 125.3, 134.0, 141.5, 154.0)
    JOBS = [(q, v, "tile") for v in ("l1", "l1new", "ref") for q in near] + [(q, v, 720) for v in ("l1new", "ref") for q in far]
    WHOLE = {}
if A.get("set") == "8":        # the desk lamp and the open door: the film's own list (l0), the short one (l1), the short one with another cut-off for direct light (@) or with a weight of so many kilowatts (b), and slowly (ref)
    JOBS = [(q, v, 960 if v == "ref" else 1440) for v in ("l1", "l0", "ref", "l1b20", "l1@15", "l1b8", "l1b60", "l1@50", "l1@0") for q in (148.2, 154.6)]
    WHOLE = {}
if A.get("set") == "9":        # the dark half with the short list: as it is to be drawn, slowly without any cut-off, and with the cut-off for direct light at 30
    JOBS = [(q, v, 960 if v == "ref" else 1440) for v in ("l1", "ref", "l1@30") for q in (4.0, 13.0, 33.0, 43.0, 59.0, 64.5, 74.0, 88.4)]
    WHOLE = {}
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


def say(s):
    print(s, flush=True)
    open(os.path.join(OUT, f"log{i}.txt"), "a").write(s + "\n")


def sampling(m, how):
    m.cycles.emission_sampling = how
    m.update_tag()


def variant(v, size):
    """cure: as the code is. as: what the film had. new: the same cure for the new line's Sam. clean: and the other tiles, whose glow is nought, no lamps either."""
    for m in bpy.data.materials:
        if "was" not in m:
            m["was"] = m.cycles.emission_sampling
        how = m["was"]
        if m == w.face:
            how = "AUTO" if v == "as" or not 37.6 < t < 59.05 else "NONE"
        if (v in ("clean", "nlist", "ref") and m.name.startswith("china")) or ((v[:2] == "l1" or v == "slow1") and lamplist.aimless(m)):
            how = "NONE"
        if m.cycles.emission_sampling != how:
            sampling(m, how)
    for o in w.sam_near:
        mine = o == w.sam or v == "cure" or (v == "nsrc" and o.name.endswith(".src")) or (v == "nob" and not o.name.endswith(".src"))
        o.light_linking.receiver_collection = IDLE if v == "idle" else OWN if mine and v not in ("as", "none") and 37.6 < t < 59.05 else None
    if v in ("as", "l1") and w.new.sam.light_linking.receiver_collection:          # (these come first: whether it can be taken off again later is another question, set=6)
        w.new.sam.light_linking.receiver_collection = None
    elif v not in ("as", "l1") and w.new.sam.light_linking.receiver_collection is None:
        TL.not_itself(w.new.sam)
    # (The ray tracer first chooses between everything in the hall and the sun with the sky, by the hall's whole listed power. A lamp
    # under the floor that shines down into nothing weighs on the hall's side, and is itself never chosen: no place it could light.)
    k = float(v[3:]) if v[2:3] == "b" else 0.0
    WEIGHT.data.energy, WEIGHT.hide_render = 1000.0 * k, not k
    x = (1440 if v == "ref" else 2880) if size == "tile" else size
    sc.render.resolution_x, sc.render.resolution_y = x, x * 9 // 16


def frame(t):
    """The part of the picture that Sam's tile stands in: left, top, right, bottom (0..1)."""
    bpy.context.view_layer.update()
    o = w.sam if t < 92 else w.new.sam
    e, l, f = CAM.at(t)
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    c = np.array([tuple(o.matrix_world @ Vector((x, -0.03, z))) for x in (-.39, .39) for z in (-.28, .28)]) - e
    z = c @ d
    k = math.tan(math.radians(f) / 2)
    x, y = 0.5 * (1 + c @ r / z / k), 0.5 - 0.5 * 16 / 9 * (c @ np.cross(r, d)) / z / k
    return max(0, x.min()), max(0, y.min()), min(1, x.max()), min(1, y.max())


OWN = w.sam_own
WEIGHT = L.light("list.weight", "AREA", (0, 0, -9.0), 1.0, (1.0, 1.0, 1.0), 1.0, 1.0, look=(0, 0, -20.0), spread=90)
WEIGHT.visible_camera = WEIGHT.visible_glossy = False
IDLE = bpy.data.collections.new("idle")        # everybody but an empty: that is, everybody
IDLE.objects.link(w.works)
IDLE.collection_objects[0].light_linking.link_state = "EXCLUDE"
IDLE.use_fake_user = True
cy = sc.cycles
for t, v, size in JOBS:
    a = time.time()
    w.pose(t)
    e, l, f = CAM.at(t)
    L.camera(tuple(e), tuple(l), f)
    v, _, cut = v.partition("@")
    variant(v, size)
    r = sc.render
    b = frame(t) if size == "tile" else (0, 0, 1, 1)
    r.use_border = r.use_crop_to_border = size == "tile"
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0], b[2], 1 - b[3], 1 - b[1]
    if b[2] - b[0] < 0.02 or b[3] - b[1] < 0.02:
        say(f"NOT IN THE PICTURE {t} {b}")
        continue
    cy.sample_clamp_direct = 0.0 if v[:4] == "slow" or v == "ref" else 12.0 - 7.0 * w.grade.get("clean", 0.0)       # (as shot.py has it)
    if cut:
        cy.sample_clamp_direct = float(cut)
    cy.sample_clamp_indirect = 0.0 if v == "ref" and A.get("set") in ("8", "9") else 6.0
    cy.samples, cy.adaptive_threshold = (220, 0.003) if v == "ref" and A.get("set") in ("8", "9") else (160, 0.004) if v[:4] == "slow" else (120, 0.005) if v == "ref" else (14, 0.03)
    name = f"{int(round(t * 1000)):06d}_{v}" + ("c" + cut if cut else "")
    r.filepath = os.path.join(OUT, name + ".exr")
    bpy.ops.render.render(write_still=True)
    img = C.read(r.filepath)
    os.remove(r.filepath)
    x = img[next(k for k in img if k.lower() == "combined")][..., :3]
    np.save(os.path.join(OUT, name + ".npy"), np.asarray(x, np.float16))
    np.savetxt(os.path.join(OUT, name + ".txt"), np.array(b))
    C.write(os.path.join(OUT, name + ".jpg"), C.film(np.asarray(x, np.float32), **w.grade), quality=95)
    lit = sorted(m.name for m in bpy.data.materials if m.cycles.emission_sampling != "NONE" and m.node_tree and any(q.type == "BSDF_PRINCIPLED" and q.inputs["Emission Strength"].is_linked for q in m.node_tree.nodes))
    say(f"FRAME {name} {x.shape} {time.time() - a:.1f}s; wired glow in the list of lamps: {len(lit)} {lit}")
say(f"DONE in {time.time() - t0:.0f}s")
if i in WHOLE:
    import subprocess

    x = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "-P", os.path.join(HERE, "..", "film", "shot.py"), "--", "out=" + OUT, "deal=0/1"] + WHOLE[i].split(), capture_output=True, text=True)
    say(f"whole pictures: {x.returncode}, {time.time() - t0:.0f}s in all " + ("" if x.returncode == 0 else x.stdout[-1500:] + x.stderr[-1500:]))
