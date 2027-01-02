"""
RENDER FRAMES OF THE FILM. The same on the laptop and in the cloud:

    shot.py -- out=DIR w=1920 spp=48 frames=0:4800:1        (film frames, 30 a second)
    shot.py -- out=DIR w=480 spp=3 times=0:79:0.5           (seconds)
    shot.py -- out=DIR w=1920 plan=film/plan.txt from=10 to=43.5   (the list tools/plan.py wrote: 60 a second)

out: <frame>.jpg (graded, to look at), or with plates=1 <frame>.png (16 bit,
log, before the grade) and <frame>.z.png (depth, a quarter size).
THE FILM ITSELF: w=1920 ss=1.5 spp=14 plates=1 z=1 full=1 pack=1, which is <frame>.jxl, 2880 x 1620.
THE SURFACES (for the light in the reader's hand): w=1440 ss=2 spp=2 g=1, which is <frame>.g.jxl, 1440 x 3240: what
everything is made of and which way it faces (comp.surfaces). No light in it, so it takes seconds.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if any(a.startswith("run=") for a in sys.argv):
    # Another of the studio's scripts, on the free machines: run=film/gulfsky.py (deal=i/n is its own business).
    import runpy

    runpy.run_path(next(a for a in sys.argv if a.startswith("run="))[4:], run_name="__main__")
    sys.exit(0)
import bpy
import numpy as np

import camera as CAM
import comp as C
import lib as L
import look
import pack as K
import timeline as TM
import world as WD

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
if "tool" in A:          # (the farm runs only this file: tool=jolts hands over to tools/jolts.py)
    import runpy

    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", A["tool"] + ".py"), run_name="__main__")
    sys.exit(0)
if "table" in A:         # table=film/light.txt: every machine reads its own line of settings (key=value ...), one picture or a few
    A.update(q.split("=", 1) for q in open(A["table"]).read().splitlines()[int(A.pop("deal").split("/")[0])].split())
L.TRY.update(q.split(":", 1) for q in A.get("try", "").split("/") if q)
if "full" in A:          # (the film itself: a machine that cannot build some part of the scene stops, and does not draw it without)
    os.environ.setdefault("FILM_STRICT", "1")
OUT = os.path.abspath(A["out"])
W = int(A.get("w", 960))
SPP = int(A.get("spp", 16))
PLATES = A.get("plates", "0") == "1"
DEPTH = A.get("z", "0") == "1"
THR = float(A.get("thr", 0.03 if SPP > 8 else 0.2))
# ss=1.5: drawn that much larger and made smaller again after the film curve, where an eye would do it: a white
# edge against a dark one is then even, and small print holds. (With fewer rays a point it costs the same.)
WR = int(round(W * float(A.get("ss", 1)) / 32)) * 32
HR = WR * 9 // 16
os.makedirs(OUT, exist_ok=True)


def parse(s, f):
    out = []
    for p in s.split(","):
        q = p.split(":")
        if len(q) == 1:
            out.append(f(q[0]))
        else:
            a, b, st = f(q[0]), f(q[1]), f(q[2]) if len(q) > 2 else f(1)
            out += [a + st * i for i in range(int(np.ceil((b - a) / st - 1e-9)))]
    return out


if "door" in A:
    import door as DR

    todo = [(f"{i:05d}", i) for i in parse(A["door"], int)]
elif "plan" in A:
    # (A line is a sixtieth's number, or a name and its moment.)
    n0, n1 = (int(round(float(A.get(k, d)) * 60)) for k, d in (("from", 0), ("to", 160)))
    todo = []
    for q in map(str.split, open(A["plan"])):
        if len(q) == 2:
            todo.append((q[0], round(float(q[1]) * 60) / 60))
        elif q and (n0 <= int(q[0]) < n1 or int(q[0]) == n1 == 9600):
            todo.append((f"{int(q[0]):05d}", int(q[0]) / 60))
elif "times" in A:
    todo = [(f"{int(round(t * 1000)):06d}".replace("-", "n"), t) for t in parse(A["times"], float)]
else:
    todo = [(f"{f:05d}", f / TM.FPS) for f in parse(A["frames"], int)]
# To try a framing: cams=149.01@ex,ey,ez,ax,ay,az,fov/150.01@...
TRY = {f"{int(round(float(k) * 1000)):06d}": [float(x) for x in v.split(",")] for k, v in (q.split("@") for q in A.get("cams", "").split("/") if q)}
if "deal" in A:  # deal=3/20: every 20th, from the 3rd (with per=40: the 40 from number 120 on)
    i, n = map(int, A["deal"].split("/"))
    todo = todo[i * int(A["per"]):(i + 1) * int(A["per"])] if "per" in A else todo[i::n]

todo = [(n + A.get("tag", ""), t) for n, t in todo]
s0 = time.time()
L.reset()
w = WD.World(tuple(A["parts"].split(","))) if "parts" in A else WD.World()
sc = L.cycles((WR, HR), SPP, denoise=A.get("den", "1") == "1", threshold=THR, device=A.get("device", "CPU"))
if "guide" in A:         # guide=1: the light's paths are learnt while drawing
    sc.cycles.use_guiding = sc.cycles.use_surface_guiding = True
    sc.cycles.guiding_training_samples = int(A.get("train", 32))
if "least" in A:
    sc.cycles.adaptive_min_samples = int(A["least"])
if A.get("device", "CPU") != "CPU":
    got = L.device_gpu(A["device"]) or L.device_gpu("CUDA")
    print("GPU", got, flush=True)
    if not got:
        raise SystemExit("no graphics card to draw on")
    sc.cycles.denoising_use_gpu = True
PART = [float(v) for v in A["part"].split(",")] if "part" in A else None     # part=0.4,0.5,0.7,0.9: only this much of the picture (from the left, from the top)
if PART:
    r = sc.render
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = PART[0], PART[2], 1 - PART[3], 1 - PART[1]
look.passes()
SURF = "g" in A
if SURF:
    vl = bpy.context.view_layer
    vl.use_pass_diffuse_color = vl.use_pass_glossy_color = vl.use_pass_normal = True
    vl.cycles.denoising_store_passes = True         # (the roughness is among them)
    sc.cycles.use_denoising = sc.cycles.use_adaptive_sampling = False
    sc.cycles.max_bounces = 0
st = sc.render.image_settings
st.media_type = "MULTI_LAYER_IMAGE"
st.file_format = "OPEN_EXR_MULTILAYER"
st.color_depth = "16"
st.exr_codec = "DWAA"
print(f"BUILT {time.time() - s0:.1f}s, {len(todo)} frames", flush=True)
MOST = float(A.get("most", 1e9)) * 60       # most=318: after so many minutes no new picture is begun
for name, t in todo:
    if time.time() - s0 > MOST:
        print("time is up", flush=True)
        break
    done = os.path.join(OUT, name + (".g.png" if SURF else ".png" if PLATES else ".jpg"))
    if os.path.exists(done) or os.path.exists(done[:-4] + ".jxl"):
        continue
    a = time.time()
    if "door" in A:
        w.pose(DR.T0)
        DR.pose(w, t)
        t = DR.T0
        e, l, f = CAM.at(t)
    else:
        w.pose(t)
        e, l, f = CAM.at(t)
    if name in TRY:
        c = TRY[name]
        e, l, f = c[:3], c[3:6], c[6]
    cam = L.camera(tuple(e), tuple(l), f)
    # Nothing is let shine brighter than the film can show: one ray of a bulb or of the sun would else fill its whole point.
    sc.cycles.sample_clamp_direct = 12.0 - 7.0 * w.grade.get("clean", 0.0)
    exr = os.path.join(OUT, name + ".exr")
    sc.render.filepath = exr
    if "split" in A:
        # For balancing by hand: everything, then without the sun, then without the sky as well.
        r = look._rig
        for k, off in (("a", ()), ("b", (r.sun,)), ("c", (r.sun, r.sky))):
            for o in off:
                o.hide_render = True
            if k == "c":
                r.bg.inputs[1].default_value = 0.0
            sc.render.filepath = os.path.join(OUT, f"{name}.{k}.exr")
            bpy.ops.render.render(write_still=True)
        bpy.context.view_layer.update()
        cm = C.Cam(cam, WR, HR)
        import pickle
        lights = dict(cam=cm, lamps=look.lamps_of(w.hall), deg=w.hall.blade_deg, bx=w.hall.blade_x, bw=w.hall.blade_w, grade=w.grade, air=w.air, t=t,
                      suns=[{q: v for q, v in u.items() if q != "gate"} for u in (w.sun if isinstance(w.sun, list) else [w.sun]) if u], k=w.evening.k)
        pickle.dump(lights, open(os.path.join(OUT, name + ".pkl"), "wb"))
        print(f"SPLIT {name} {time.time() - a:.1f}s", flush=True)
        continue
    bpy.ops.render.render(write_still=True)
    b = time.time()
    img = C.read(exr)
    if SURF:
        os.remove(exr)
        bpy.context.view_layer.update()
        y = C.surfaces(img, cam)
        if A["g"] == "raw":
            np.save(done[:-4] + ".npy", y.astype(np.float16))
        elif not K.pack(y, done[:-4] + ".jxl", close=A.get("close", "1.5")):
            C.write(done, y, 16)
        print(f"FRAME {name} t={t:.2f} render {b - a:.1f}s finish {time.time() - b:.1f}s", flush=True)
        continue
    key = next(k for k in img if k.lower() == "combined")
    dk = next(k for k in img if k.lower() in ("depth", "z"))
    rgb, z = img[key][..., :3], img[dk][..., 0]
    os.remove(exr)
    bpy.context.view_layer.update()
    cm = C.Cam(cam, rgb.shape[1], rgb.shape[0])
    x = C.air(rgb, z, cm, look.lamps_of(w.hall), w.sun, seed=t, low=max(2, WR // 240), **w.air)
    x = C.halation(x, at=2.4 + 2.6 * w.grade.get("clean", 0.0), scale=WR / W)
    if PART:
        h_, w_ = x.shape[:2]
        x = x[int(PART[1] * h_):int(PART[3] * h_), int(PART[0] * w_):int(PART[2] * w_)]
    if PLATES:
        y = C.log(x, **C.plate_gain(w.grade))
        if "full" not in A:             # (full=1: the plate stays as large as it was drawn)
            y = C.smaller(y, x.shape[1] * W // WR)
        # (pack=1: kept as jxl, a tenth of the size; if that does not work, as png like before.)
        if "pack" not in A or not K.pack(y, done[:-4] + ".jxl"):
            C.write(done + ".tmp.png", y, 16)
            os.replace(done + ".tmp.png", done)
        C.write(os.path.join(OUT, name + ".z.png"), C.depth_code(z, 480), 8)
    else:
        C.write(done, C.smaller(C.film(x, **w.grade), x.shape[1] * W // WR), quality=95 if DEPTH else 92)
        if DEPTH:
            C.write(os.path.join(OUT, name + ".z.png"), C.depth_code(z, 480), 8)
    print(f"FRAME {name} t={t:.2f} render {b - a:.1f}s finish {time.time() - b:.1f}s", flush=True)
    if PLATES:
        open(os.path.join(OUT, "shard%s.log" % A.get("deal", "").split("/")[0]), "a").write(f"took {time.time() - a:.1f} {name}\n")
print(f"DONE {len(todo)} in {time.time() - s0:.0f}s", flush=True)
