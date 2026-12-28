"""How fast is this machine? The film's real ingredients: a hall, lamps, 20,000 glazed tiles."""
import json
import os
import platform
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import lib as L

a = L.argv()
out = a[0] if a else "bench"
W = int(a[1]) if len(a) > 1 else 1920
SPP = int(a[2]) if len(a) > 2 else 48
GPU = a[3] if len(a) > 3 else "CPU"
os.makedirs(out, exist_ok=True)

L.reset()
rng = np.random.default_rng(3)

m = L.Mat("china")
n = m.noise(3.0, 5)
tone = m.attr("tone")
col = m.mix(m.ramp(m.add(n, m.mul(tone, 0.5)), 0, 1, 0.3, 1.1), (0.80, 0.72, 0.60), (0.86, 0.82, 0.74))
m.bsdf(col, m.ramp(n, 0.28, 0.42, 0.3, 0.7), coat=0.6, coat_rough=0.12, normal=m.bump(m.noise(26, 3), 0.05, 0.004))
china = m.done()
tile = L.slab("tile", 0.72, 0.5, 0.05, 0.055, 0.014, seg=6, bseg=3, crown=0.004, mats=[china])

N = 20000
x = rng.uniform(-26, 26, N)
y = rng.uniform(-9, 12, N)
h = 0.9 + 0.8 * np.sin(x * 0.35 + 1) * np.cos(y * 0.4) + 0.5 * np.sin(x * 0.9) * np.sin(y * 0.8)
z = np.maximum(0.05, h * rng.uniform(0.55, 1.0, N))
lay = L.quat_axis(np.tile([1.0, 0, 0], (N, 1)), rng.normal(-np.pi / 2, 0.22, N))
spin = L.quat_axis(np.tile([0, 0, 1.0], (N, 1)), rng.uniform(0, 6.28, N))
tilt = L.quat_axis(np.tile([0, 1.0, 0], (N, 1)), rng.normal(0, 0.22, N))
c = L.Copies("sea", tile, N)
c.set(pos=np.stack([x, y, z], 1), rot=L.quat_mul(spin, L.quat_mul(tilt, lay)), id=rng.integers(0, 64, N), tone=rng.random(N), glow=np.zeros(N))

f = L.Mat("floor")
n = f.noise(1.3, 8, 0.6)
f.bsdf(f.mix(n, (0.05, 0.05, 0.055), (0.11, 0.105, 0.1)), f.ramp(n, 0.25, 0.6, 0.35, 0.7))
L.obj("floor", L.box("floor", 90, 60, 0.1, mats=[f.done()])).location = (0, 0, -0.05)
w = L.Mat("wall")
w.bsdf(w.mix(w.noise(0.4, 8), (0.035, 0.036, 0.042), (0.06, 0.06, 0.066)), 0.55)
L.obj("wall", L.box("wall", 90, 0.2, 24, mats=[w.done()])).location = (0, 14, 12)

warm = L.kelvin(2700)
for i in range(7):
    X = -18 + i * 6
    L.light(f"lamp{i}", "SPOT", (X, 1.0, 8.5), 2600, warm, 0.12, look=(X, 1.0, 0), spot=88, blend=0.7)
L.light("moon", "AREA", (-10, -6, 18), 900, L.kelvin(9000), 14, 6, look=(0, 6, 0))
L.sky_color((0.05, 0.07, 0.11), 0.05)
L.camera((-2, -17, 3.4), (1.5, 4, 2.6), 44)

names = []
if GPU != "CPU":
    names = L.device_gpu(GPU)
sc = L.cycles((W, W * 9 // 16), SPP, device=GPU)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 92
sc.view_settings.view_transform = "AgX"
res = {"host": platform.platform(), "cpu": platform.processor(), "cores": os.cpu_count(), "device": GPU, "gpu": names, "spp": SPP, "w": W}
for k in range(2):
    sc.render.filepath = os.path.join(out, f"{platform.system()}-{platform.machine()}-{GPU}-{k}.jpg")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    res[f"frame{k}"] = round(time.time() - t, 1)
    print("FRAME", k, res[f"frame{k}"], flush=True)
print("RESULT", json.dumps(res), flush=True)
open(os.path.join(out, f"{platform.system()}-{platform.machine()}-{GPU}.json"), "w").write(json.dumps(res))
