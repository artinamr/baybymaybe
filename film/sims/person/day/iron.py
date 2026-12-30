"""Ironing the fold across the right upper arm (81.4 to 82.4): a trial.   iron.py out cols width t t ... [zoom=] [core=0.01] [plain=1]"""
import os, sys, time
os.environ["NEW"] = "C:/Nerodyn/wt/farm-day/film"
os.environ.setdefault("WORKDIR", "C:/Nerodyn/story-film/person/work/final/")
sys.path.insert(0, "C:/Nerodyn/story-film/person/dev")
sys.path.insert(0, "C:/Nerodyn/story-film/person/dev/day")
from common import *
from PIL import Image, ImageDraw
import base
from camera import at as lens
kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
av = [a for a in sys.argv[1:] if "=" not in a]
CORE = float(kw.get("core", 0.01))
S0, S1, S2, S3 = (float(x) for x in kw.get("where", "-0.10,0.12,0.78,0.98").split(","))
T0, T1, T2, T3 = (float(x) for x in kw.get("when", "0.38,0.55,1.15,1.45").split(","))
fg, fo = P.figure(), P.Folds()
q = fg["cloth"]
V, F = q["V"], q["F"]
g = P.rig()
a, b = g.H("arm1_r"), g.H("fore1_r")
ax = (b - a) / np.linalg.norm(b - a)
s = (V - a) @ ax / np.linalg.norm(b - a)
W = np.zeros(len(V))
for n in ("arm1_r", "arm2_r", "fore1_r", "scap_r", "clav_r"):
    W += (q["W"] * (q["I"] == g.i[n])).sum(1)
arm = np.zeros(len(V))
for n in ("arm1_r", "arm2_r", "fore1_r"):
    arm += (q["W"] * (q["I"] == g.i[n])).sum(1)
ss = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
m = ss(s, S0, S1) * ss(s, S3, S2) * ss(arm, 0.15, 0.6)
C0, C1 = (float(x) for x in kw.get("side", "-0.8,-0.2").split(","))
TURN = np.radians(float(kw.get("turn", 0)))
oo = np.array([1.0, 0, 0.8]); oo -= oo @ ax * ax; oo /= np.linalg.norm(oo)
oo = oo * np.cos(TURN) + np.cross(ax, oo) * np.sin(TURN)
rad = V - a - ((V - a) @ ax)[:, None] * ax
rad /= np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-6)
m = m * ss(rad @ oo, C0, C1)
idx = np.where(m > 0)[0]
print("ironed points", len(idx))
E = np.unique(np.sort(np.concatenate([F[:, [i, (i + 1) % F.shape[1]]] for i in range(F.shape[1])]), 1), axis=0)
E = E[E[:, 0] != E[:, 1]]
at = np.full(len(V), -1)
at[idx] = np.arange(len(idx))
n = len(idx)
A = np.zeros((n, n))
fid = CORE + 6.0 * (1 - m[idx]) ** 3
A[np.arange(n), np.arange(n)] = fid
rim = []                                 # (edges that leave the region: their far ends stay)
for x, y in E:
    i, j = at[x], at[y]
    if i >= 0 and j >= 0:
        A[i, i] += 1; A[j, j] += 1; A[i, j] -= 1; A[j, i] -= 1
    elif i >= 0 or j >= 0:
        if i < 0: i, y = j, x
        A[i, i] += 1
        rim.append((i, y))
t0 = time.time()
Ai = np.linalg.inv(A)
print("inverse", round(time.time() - t0, 2), "s")
rim = np.array(rim)
old = fo.at
def ironed(cloth, hung):
    v = old(cloth, hung)
    whole = sum(w for _, _, w in cloth) or 1.0
    k = sum(w / whole * float(P.smooth(x, T0, T1) * P.smooth(x, T3, T2)) for nme, x, w in cloth if nme == "off")
    if k < 1e-4:
        return v
    u = (v - hung)[idx]
    r = u * fid[:, None]
    np.add.at(r, rim[:, 0], (v - hung)[rim[:, 1]])
    out = v.copy()
    out[idx] = v[idx] + k * (Ai @ r - u)
    return out
if __name__ == "__main__":
    out, cols, w = av[0], int(av[1]), int(av[2])
    Z = [float(x) for x in kw.get("zoom", "0.28,0.55,0.70,1.0").split(",")]
    ims = []
    for f in ((old, ironed) if "both" in kw else (ironed,)):
        fo.at = f
        for t in av[3:]:
            t = float(t)
            p = P.act(t)
            sh = P.shapes(p, fo)
            eye, look, fov = lens(t)
            Wd = int(w / (Z[2] - Z[0]))
            c = vw.Cam(eye, look, fov, (Wd, round(Wd * 9 / 16)))
            im = vw.draw(c, [(sh[k], fg[k]["F"]) for k in fg], lamp=(2.2, -4.5, 4.6), lampat=tuple(p.root + [0, 0, 0.4]), floor=None, key=2.2, shadow=1800)
            im = im.crop((int(Z[0] * Wd), int(Z[1] * im.size[1]), int(Z[0] * Wd) + w, int(Z[3] * im.size[1])))
            ImageDraw.Draw(im).text((5, 3), f"{t:.3f}", fill=(255, 150, 60))
            ims.append(im)
    h = ims[0].size[1]
    o = Image.new("RGB", (cols * w, (len(ims) + cols - 1) // cols * h))
    for i, x in enumerate(ims):
        o.paste(x, (i % cols * w, i // cols * h))
    o.save("C:/Nerodyn/story-film/out/day/" + out, quality=93)
    print(o.size)
