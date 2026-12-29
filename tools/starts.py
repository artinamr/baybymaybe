"""
DOES IT MATTER WHERE A JOB BEGINS, OR WHICH MACHINE DRAWS? The film is drawn by hundreds of jobs, each beginning at a
moment of its own on a machine of its own. Here a machine goes through the film from its beginning and writes down
everything in the hall at some moments (where each thing is, how it is turned, every light, every number in every
material); then it begins afresh at each of those moments and holds the two against one another. What is left of each
moment (a few sums a group) goes into <out>/<at>.npz, to hold machines against one another.

    python tools/bl.py tools/starts.py -- out=DIR [deal=0/8] [ats=85.95,110.8]
    python tools/farm.py send s2 10 "tool=starts every=1.7"      on the free machines, a moment every 1.7 s besides the ones named here
    python tools/starts.py compare DIR DIR ...         (without Blender) machine against machine
"""
import os
import sys

ATS = [-3.5, -1.2, 0, 0.5, 8.4, 14.2, 19.0, 25.0, 30.8, 36.0, 44.0, 47.4, 51.0, 56.0, 63.0, 65.5, 69.5, 73.5, 78.4, 81.4, 82.3, 85.0, 85.95, 87.3, 88.3, 89.4, 90.5,
       91.6, 92.4, 93.5, 95.0, 96.4, 98.0, 101.0, 104.5, 107.0, 109.3, 110.8, 112.3, 114.5, 116.0, 117.5, 121.0, 123.0, 127.0, 131.5, 133.0, 135.6, 136.4, 137.2, 138.0,
       139.2, 141.5, 145.0, 148.2, 149.7, 150.2, 151.4, 152.0, 155.0, 158.3, 159.9]


def compare(dirs):
    import numpy as np

    first, bad = {}, 0
    for d in dirs:
        for f in sorted(os.listdir(d)):
            if not f.endswith(".npz"):
                continue
            z = dict(np.load(os.path.join(d, f)))
            if f not in first:
                first[f] = (d, z)
                continue
            d0, z0 = first[f]
            for k in sorted(set(z) | set(z0)):
                if k not in z or k not in z0:
                    print(f, k, "only in", d if k in z else d0)
                    bad += 1
                elif z[k].shape != z0[k].shape or np.abs(z[k] - z0[k]).max() > 0.02 + 2e-6 * np.abs(z0[k]).max():
                    print(f, k, "differs:", np.round(z0[k], 4)[:4], np.round(z[k], 4)[:4])
                    bad += 1
    print(len(first), "moments held against one another;", bad, "differences")


if len(sys.argv) > 1 and sys.argv[1] == "compare":
    compare(sys.argv[2:])
    raise SystemExit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import subprocess
import time

import bpy
import numpy as np

import lib as L

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
OUT = os.path.abspath(A["out"])
os.makedirs(OUT, exist_ok=True)
ats = [float(x) for x in A["ats"].split(",")] if "ats" in A else sorted({*ATS, *np.round(np.arange(-3.9, 160, float(A["every"])), 3).tolist()}) if "every" in A else ATS
if "deal" in A:
    i, n = map(int, A["deal"].split("/"))
    ats = ats[i::n]

COPIES = []
_init = L.Copies.__init__


def init(self, *a, **k):
    _init(self, *a, **k)
    COPIES.append(self)


L.Copies.__init__ = init


def seen():
    """Everything the lens could see: not hidden itself, and in no hidden group."""
    out = {}

    def go(c):
        if c.hide_render:
            return
        for o in c.objects:
            if not o.hide_render:
                out[o.name] = o
                if o.instance_collection:
                    go(o.instance_collection)
        for k in c.children:
            go(k)

    go(bpy.context.scene.collection)
    return out


def note():
    out = {}
    bpy.context.view_layer.update()
    see = seen()
    mats = {}
    for c in COPIES:
        if c.ob.name not in see:
            continue
        n, got = c.n, {}
        for k, kind, m in (("rot", "value", 4), ("size", "vector", 3), ("id", "value", 1), ("tone", "value", 1), ("glow", "value", 1)):
            got[k] = np.zeros(n * m, np.float32)
            c.me.attributes[k].data.foreach_get(kind, got[k])
        p = np.zeros(n * 3, np.float32)
        c.me.vertices.foreach_get("co", p)
        z = got["size"].reshape(-1, 3)
        on = z[:, 0] > 1e-4
        if not on.any():
            continue
        q = got["rot"].reshape(-1, 4)
        q = q * np.where(q[np.arange(n), np.abs(q).argmax(1)] < 0, -1, 1)[:, None]        # (a turn and its opposite are the same)
        w = on[:, None]
        out["copies " + c.ob.name] = np.concatenate([p.reshape(-1, 3) * w, q * w, z * w, got["id"][:, None] * w, got["tone"][:, None] * w, got["glow"][:, None] * w], 1)
        mats.update({m.name: m for m in c.src.data.materials if m})
    for o in see.values():
        if any(c.ob is o or c.ob == o for c in COPIES):
            continue
        out["object " + o.name] = np.array(o.matrix_world, np.float32)
        if o.type == "LIGHT":
            out["light " + o.name] = np.array([[*o.data.color, o.data.energy]], np.float32)
        if o.type == "MESH":
            v = np.zeros(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", v)
            out["mesh " + o.name] = v.reshape(-1, 3)
        mats.update({x.material.name: x.material for x in o.material_slots if x.material})
    for m in [*mats.values(), bpy.context.scene.world]:
        if m and m.node_tree:
            v = [x.default_value for nd in m.node_tree.nodes for x in [*nd.inputs, *nd.outputs] if x.type == "VALUE"]
            c = [y for nd in m.node_tree.nodes for x in [*nd.inputs, *nd.outputs] if x.type == "RGBA" for y in x.default_value]
            if v or c:
                out["material " + m.name] = np.array([v + c], np.float32)
    return out


def said(w):
    """What the finish of the picture is told besides (the air, the grade, where the sun and the blades of light are)."""
    n = []

    def go(v):
        if isinstance(v, dict):
            [go(v[k]) for k in sorted(v, key=str)]
        elif isinstance(v, (list, tuple, np.ndarray)):
            [go(x) for x in np.asarray(v, dtype=object).ravel()] if not isinstance(v, np.ndarray) else n.extend(np.asarray(v, float).ravel())
        elif isinstance(v, (int, float, np.floating, np.integer)):
            n.append(float(v))

    for v in (w.grade, w.air, w.sun, w.hall.blade_deg, w.hall.blade_x, w.hall.blade_w, w.evening.k):
        go(v)
    return {"air and grade": np.array([n], np.float32)}


def rest(v):
    """What is kept of an array to hold machines against one another: sums that move when any one of it moves."""
    v = np.asarray(v, float).reshape(len(v), -1)
    w = 0.5 + (np.arange(len(v)) % 97) / 97
    return np.concatenate([v.sum(0), (v * w[:, None]).sum(0)])


if "fresh" in A:             # one moment, straight away
    import world as WD

    w = WD.World()
    w.pose(float(A["fresh"]))
    np.savez(os.path.join(OUT, "fresh.npz"), **note(), **said(w))
    sys.stdout.flush()
    os._exit(0)

def against(a, z, one, other):
    """What is not the same in two notes of one moment."""
    d = []
    for k in sorted(set(z) | set(a)):
        if k not in z or k not in a:
            d.append(f"{k}: only {other if k in z else one}")
        elif z[k].shape != a[k].shape:
            d.append(f"{k}: {a[k].shape} {one}, {z[k].shape} {other}")
        else:
            x = np.abs(z[k] - a[k])
            if x.max() > 2e-4:
                m = x.reshape(len(x), -1).max(1)
                d.append(f"{k}: {int((m > 2e-4).sum())} of {len(m)}, most {x.max():.4f} (number {int(m.argmax())}, column {int(x.reshape(len(x), -1)[m.argmax()].argmax())})")
    return d


import world as WD

w = WD.World()
walk, back, t0 = {}, {}, time.time()
for t in sorted({*np.round(np.arange(-4, max(ats), 0.25), 4), *ats}):
    w.pose(float(t))
    if t in ats:
        walk[t] = {**note(), **said(w)}
w.pose(160.0)
for t in sorted(ats, reverse=True):          # (a job may also have an earlier moment to draw after a later one)
    w.pose(float(t))
    back[t] = against(walk[t], {**note(), **said(w)}, "coming from before", "coming from after")
print(f"walked through in {time.time() - t0:.0f} s, {len(ats)} moments", flush=True)
bad = 0
for t in ats:
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "-noaudio", "--python-exit-code", "3", "-P", os.path.abspath(__file__), "--", f"out={OUT}", f"fresh={t}"], capture_output=True, text=True, errors="replace")
    f = os.path.join(OUT, "fresh.npz")
    if r.returncode or not os.path.exists(f):
        d = ["BEGINNING THERE FAILS: " + " / ".join((r.stdout + r.stderr).strip().splitlines()[-6:])]
    else:
        d = against(walk[t], dict(np.load(f)), "coming from before", "beginning there")
        os.remove(f)
    d += back[t]
    bad += len(d)
    print(f"MOMENT {t:7.2f} {'the same' if not d else str(len(d)) + ' DIFFERENCES'}", *[f"MOMENT {t:7.2f}   {x}" for x in d[:14]], sep="\n", flush=True)
    np.savez_compressed(os.path.join(OUT, f"{t:07.2f}.npz"), **{k: rest(v) for k, v in walk[t].items()})
print("ALL THE SAME" if not bad else f"{bad} differences", flush=True)
open(os.path.join(OUT, f"said-{ats[0]:07.2f}.txt"), "w").write("ALL THE SAME\n" if not bad else f"{bad} differences\n")
