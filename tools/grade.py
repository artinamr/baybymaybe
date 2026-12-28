"""Balance the lights of split frames by hand: sheet of variants. Run with Blender's own Python."""
import os, pickle, sys
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules[k] = MagicMock()
import numpy as np
import comp as C
import look

D = "C:/Nerodyn/story-film/farm/"


class HallLike:
    def __init__(s, q):
        s.blade_deg, s.blade_x, s.blade_w = q["deg"], q["bx"], q["bw"]


def load(run, name):
    out = {}
    for k in "abc":
        img = C.read(f"{D}{run}/{name}.{k}.exr")
        key = next(x for x in img if x.lower() == "combined")
        out[k] = img[key][..., :3].astype(np.float32)
        if k == "a":
            dk = next(x for x in img if x.lower() in ("depth", "z"))
            out["z"] = img[dk][..., 0]
    q = pickle.load(open(f"{D}{run}/{name}.pkl", "rb"))
    out["q"] = q
    out["sun"] = np.maximum(out["a"] - out["b"], 0)
    out["sky"] = np.maximum(out["b"] - out["c"], 0)
    out["rest"] = out["c"]
    return out


def mix(f, sun=1.0, sky=1.0, rest=1.0, suncol=(1, 1, 1), skycol=(1, 1, 1), sigma=None, ambient=None, shaft=None, **grade):
    q = f["q"]
    x = f["sun"] * sun * np.float32(suncol) + f["sky"] * sky * np.float32(skycol) + f["rest"] * rest
    a = dict(q["air"])
    if sigma is not None:
        a["sigma"] = sigma
    if ambient is not None:
        a["ambient"] = ambient
    suns = []
    for i, u in enumerate(q["suns"]):
        u = dict(u)
        if i == 0 and len(q["suns"]) >= 1 and abs(u["dir"][1] - 0.976) > 0.01:
            u["gate"] = look.gate(HallLike(q), u["dir"], 1.0)
            if shaft is not None:
                u["power"] = u["power"] * shaft
            u["rgb"] = tuple(np.array(u["rgb"]) * np.array(suncol))
        else:
            continue
        suns.append(u)
    x = C.air(x, f["z"], q["cam"], q["lamps"], suns, seed=q["t"], low=4, **a)
    x = C.halation(x)
    return C.film(x, **{**q["grade"], **grade})
