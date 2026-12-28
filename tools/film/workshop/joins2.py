"""What kind of difference the two joins are: a level, a gain, a shift, a zoom."""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image
T = "C:/Nerodyn/story-film/door-test/"
load = lambda f, s=(960, 540): np.asarray(Image.open(f).convert("RGB").resize(s, Image.LANCZOS), np.float32)
L = np.array([0.2126, 0.7152, 0.0722], np.float32)
soft = lambda a: np.asarray(Image.fromarray(np.uint8(np.clip(a, 0, 255))).resize((120, 68), Image.BOX), np.float32)
a, b = soft(load(T + "00032.jpg")), soft(load(T + "way/n03200.jpg"))
lin = lambda v: np.where(v <= 0.04045 * 255, v / 255 / 12.92, ((v / 255 + 0.055) / 1.055) ** 2.4)
print("lamp 32 against the way in's first, by how light the picture is there:")
ya = a @ L
for lo, hi in [(0, 12), (12, 20), (20, 30), (30, 45), (45, 70), (70, 110), (110, 255)]:
    m = (ya >= lo) & (ya < hi)
    if m.sum() < 8: continue
    print(f"  {lo:3d} to {hi:3d}: {m.sum():5d} places, {a[m].mean(0).round(1)} -> {b[m].mean(0).round(1)}   linear: +{(lin(b[m]) - lin(a[m])).mean(0).round(4)}, x{(lin(b[m]).mean(0) / np.maximum(1e-5, lin(a[m]).mean(0))).round(2)}")
q = b @ L - ya
print("  where:", *(f"\n   {r}: " + " ".join(f"{q[int(68*r/4):int(68*(r+1)/4), int(120*c/6):int(120*(c+1)/6)].mean():5.1f}" for c in range(6)) for r in range(4)))
# is it only this picture? the second and the last of the way in against their neighbours; the lamp's neighbours
for x, y in [("00031.jpg", "00032.jpg"), ("00032.jpg", "00033.jpg"), ("way/n03200.jpg", "way/n03167.jpg"), ("way/n03167.jpg", "way/n03133.jpg")]:
    p, r = load(T + x) @ L, load(T + y) @ L
    print(f"  {x} -> {y}: brightness {p.mean():.2f} -> {r.mean():.2f}")
