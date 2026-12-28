"""
THE BODY: MakeHuman's CC0 base mesh and targets, read straight from the data
files (no add-on). Gender 0.5, about 40, ordinary. Film axes: Z up, the person
faces +Y, their right hand is at +X. Writes body.npz.
"""
import gzip
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"C:\Nerodyn\story-film\person"
D = os.path.join(HERE, "source") if os.path.isdir(os.path.join(HERE, "source")) else os.path.join(ROOT, "mpfb", "data")
WORK = os.environ.get("WORKDIR", os.path.join(ROOT, "work"))
os.makedirs(WORK, exist_ok=True)

# ------------------------------------------------------------------ the mesh
V, groups, g = [], {}, None
for l in open(os.path.join(D, "3dobjs", "base.obj")):
    p = l.split()
    if not p:
        continue
    if p[0] == "v":
        V.append([float(c) for c in p[1:4]])
    elif p[0] == "g":
        g = p[1]
        groups.setdefault(g, [])
    elif p[0] == "f":
        groups[g].append([int(c.split("/")[0]) - 1 for c in p[1:]])
V = np.array(V)
print("base", V.shape, {k: len(v) for k, v in groups.items() if not k.startswith("joint")})


def target(name, k):
    if abs(k) < 1e-9:
        return
    f = os.path.join(D, "targets", name + ".target.gz")
    for l in gzip.open(f, "rt"):
        q = l.split()
        if len(q) == 4 and q[0].isdigit():
            V[int(q[0])] += k * np.array([float(c) for c in q[1:]])


sex = {"female": 0.47, "male": 0.53}
age = {"young": 0.74, "old": 0.26}
mus = {"averagemuscle": 0.80, "maxmuscle": 0.20}
wei = {"averageweight": 0.96, "maxweight": 0.04}
for s, a in sex.items():
    for y, b in age.items():
        for r in ("african", "asian", "caucasian"):
            target(f"macrodetails/{r}-{s}-{y}", a * b / 3)
        for m, c in mus.items():
            for w, d in wei.items():
                target(f"macrodetails/universal-{s}-{y}-{m}-{w}", a * b * c * d)
                # (a flat, neutral chest)
                for cup in ("mincup",):
                    n = f"breast/{s}-{y}-{m}-{w}-{cup}-averagefirmness"
                    if s == "female" and os.path.exists(os.path.join(D, "targets", n + ".target.gz")):
                        target(n, a * b * c * d * 1.0)
# Hands a touch bigger and stronger: they work.
for s in "lr":
    target(f"hands/{s}-hand-fingers-diameter-incr", 0.22)
    target(f"hands/{s}-hand-scale-incr", 0.10)

target("arms/measure-upperarm-length-incr", 0.50)
target("arms/measure-lowerarm-length-incr", 0.24)
target("torso/measure-shoulder-dist-incr", 0.22)
V *= 0.1
body = sorted({i for f in groups["body"] for i in f})
J = {n[6:]: V[sorted({i for f in fs for i in f})].mean(0) for n, fs in groups.items() if n.startswith("joint-")}
lo, hi = V[body][:, 1].min(), V[body][:, 1].max()
# (1.735 barefoot; the boots add the rest)
S = 1.725 / (hi - lo)
V[:, 1] -= lo
for k in J:
    J[k] = J[k] - np.array([0, lo, 0])
V *= S
for k in J:
    J[k] = J[k] * S


def film(p):
    p = np.asarray(p, float)
    return np.stack([-p[..., 0], p[..., 2], p[..., 1]], -1)


V = film(V)
J = {k: film(v) for k, v in J.items()}

# ------------------------------------------------------------------ the bones: joints from the rig's cubes
rig = json.load(open(os.path.join(D, "rigs", "standard", "rig.default.json")))
rig = rig.get("bones", rig)


def place(q):
    s = q["strategy"]
    if s == "CUBE":
        return J[q["cube_name"][6:]]
    if s == "VERTEX":
        return V[q["vertex_index"]]
    return V[q["vertex_indices"]].mean(0)


W = json.load(open(os.path.join(D, "rigs", "standard", "weights.default.json")))["weights"]

BONES, PARENT, HEAD, TAIL = [], [], [], []


def bone(n, parent, src_head, src_tail):
    BONES.append(n)
    PARENT.append(-1 if parent is None else BONES.index(parent))
    HEAD.append(src_head)
    TAIL.append(src_tail)


R = lambda n: (place(rig[n]["head"]), place(rig[n]["tail"]))
bone("pelvis", None, J["pelvis"], J["spine-4"])
for i, n in enumerate(("spine05", "spine04", "spine03", "spine02", "spine01")):
    bone(f"spine{i + 1}", "pelvis" if i == 0 else f"spine{i}", *R(n))
bone("neck1", "spine5", *R("neck01"))
bone("neck2", "neck1", *R("neck02"))
bone("neck3", "neck2", *R("neck03"))
bone("head", "neck3", *R("head"))
for s, Q in (("l", "L"), ("r", "R")):
    bone(f"clav_{s}", "spine5", *R(f"clavicle.{Q}"))
    bone(f"scap_{s}", f"clav_{s}", *R(f"shoulder01.{Q}"))
    bone(f"arm1_{s}", f"scap_{s}", *R(f"upperarm01.{Q}"))
    bone(f"arm2_{s}", f"arm1_{s}", *R(f"upperarm02.{Q}"))
    bone(f"fore1_{s}", f"arm2_{s}", *R(f"lowerarm01.{Q}"))
    bone(f"fore2_{s}", f"fore1_{s}", *R(f"lowerarm02.{Q}"))
    bone(f"hand_{s}", f"fore2_{s}", *R(f"wrist.{Q}"))
    for m in range(1, 5):
        bone(f"meta{m}_{s}", f"hand_{s}", *R(f"metacarpal{m}.{Q}"))
    for f in range(1, 6):
        for k in range(1, 4):
            par = f"f{f}{k - 1}_{s}" if k > 1 else (f"hand_{s}" if f == 1 else f"meta{f - 1}_{s}")
            bone(f"f{f}{k}_{s}", par, *R(f"finger{f}-{k}.{Q}"))
for s, Q in (("l", "L"), ("r", "R")):
    bone(f"leg1_{s}", "pelvis", *R(f"upperleg01.{Q}"))
    bone(f"leg2_{s}", f"leg1_{s}", *R(f"upperleg02.{Q}"))
    bone(f"shin1_{s}", f"leg2_{s}", *R(f"lowerleg01.{Q}"))
    bone(f"shin2_{s}", f"shin1_{s}", *R(f"lowerleg02.{Q}"))
    bone(f"foot_{s}", f"shin2_{s}", *R(f"foot.{Q}"))
    bone(f"toe_{s}", f"foot_{s}", (J[f"{s}-toe-1-1"] + J[f"{s}-toe-3-1"] * 2 + J[f"{s}-toe-5-1"]) / 4, J[f"{s}-toe-2-3"])
BI = {b: i for i, b in enumerate(BONES)}
HEAD, TAIL = np.array(HEAD), np.array(TAIL)
# The twist bones start exactly on the line of their limb, so a turn about it moves nothing below.
for s in "lr":
    for a, m, z in (("arm1", "arm2", "fore1"), ("fore1", "fore2", "hand"), ("leg1", "leg2", "shin1"), ("shin1", "shin2", "foot")):
        p, q = HEAD[BI[f"{a}_{s}"]], HEAD[BI[f"{z}_{s}"]]
        k = (HEAD[BI[f"{m}_{s}"]] - p) @ (q - p) / ((q - p) @ (q - p))
        HEAD[BI[f"{m}_{s}"]] = p + (q - p) * k
        TAIL[BI[f"{a}_{s}"]] = HEAD[BI[f"{m}_{s}"]]


def onto(b):
    s = "l" if b.endswith(".L") else "r" if b.endswith(".R") else ""
    n = b.split(".")[0]
    M = {"clavicle": "clav", "shoulder01": "scap", "upperarm01": "arm1", "upperarm02": "arm2", "lowerarm01": "fore1", "lowerarm02": "fore2", "wrist": "hand", "metacarpal1": "meta1", "metacarpal2": "meta2",
         "metacarpal3": "meta3", "metacarpal4": "meta4", "upperleg01": "leg1", "upperleg02": "leg2", "lowerleg01": "shin1", "lowerleg02": "shin2", "foot": "foot"}
    if n in M:
        return f"{M[n]}_{s}"
    if n.startswith("finger"):
        return f"f{n[6]}{n[8]}_{s}"
    if n.startswith("toe"):
        return f"toe_{s}"
    if n == "pelvis" or n == "root":
        return "pelvis"
    if n.startswith("spine"):
        return f"spine{6 - int(n[6])}"
    if n.startswith("breast"):
        return "spine4"
    if n.startswith("neck"):
        return f"neck{int(n[5])}"
    return "head"


bw = np.zeros((len(V), len(BONES)))
for b, ws in W.items():
    t = BI[onto(b)]
    for i, w in ws:
        bw[i, t] += w
rem = {v: i for i, v in enumerate(body)}
B = V[body]
F = [[rem[i] for i in f] for f in groups["body"]]
Fq = np.array([f if len(f) == 4 else f + [f[-1]] for f in F])
w = bw[body]
print("unweighted", (w.sum(1) < 1e-6).sum())
w /= np.maximum(w.sum(1, keepdims=True), 1e-9)

np.savez(os.path.join(WORK, "body.npz"), v=B, f=Fq, w=w, bones=np.array(BONES), parent=np.array(PARENT), head=HEAD, tail=TAIL, joints=json.dumps({k: v.tolist() for k, v in J.items()}))
FILM = os.path.join(os.environ["NEW"], "data", "person")
os.makedirs(FILM, exist_ok=True)
np.savez(os.path.join(FILM, "rig.npz"), bones=np.array(BONES), parent=np.array(PARENT), head=HEAD, tail=TAIL, sole=0.028)
print("body", B.shape, Fq.shape, "height", B[:, 2].max(), "bones", len(BONES))
for k in ("pelvis", "spine1", "spine2", "spine3", "spine4", "spine5", "neck1", "neck2", "neck3", "head", "clav_r", "scap_r", "arm1_r", "arm2_r", "fore1_r", "fore2_r", "hand_r", "meta1_r", "f11_r", "f21_r", "f31_r", "f51_r", "f33_r", "leg1_r", "leg2_r", "shin1_r", "shin2_r", "foot_r", "toe_r"):
    i = BI[k]
    print(f"{k:8s} {np.round(HEAD[i], 3)} -> {np.round(TAIL[i], 3)}  len {np.linalg.norm(TAIL[i] - HEAD[i]):.3f}")
ln = lambda a, b: np.linalg.norm(HEAD[BI[a]] - HEAD[BI[b]])
print("upper arm", ln("arm1_r", "fore1_r"), "forearm", ln("fore1_r", "hand_r"), "wrist to knuckle", ln("hand_r", "f31_r"), "thigh", ln("leg1_r", "shin1_r"), "shin", ln("shin1_r", "foot_r"), "shoulder half width", HEAD[BI["arm1_r"]][0])
