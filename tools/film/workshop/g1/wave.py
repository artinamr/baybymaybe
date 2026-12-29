# wave.py: when each tile of the new line turns round itself in the year, and where it is in the picture then (reads the farm's newline.py as numbers only; Blender isn't needed)
import sys, types, re, math, json
import numpy as np
sys.dont_write_bytecode = True
src = open("C:/Nerodyn/wt/farm/film/newline.py", encoding="utf-8").read()
head = src[: src.index("# shapes\n")]
head = re.sub(r"(?m)^[A-Z_]+ *= *os\.path.*$", "", head)      # (its folders: not needed)
class Any(types.ModuleType):
    def __getattr__(self, k):
        if k.startswith("__"): raise AttributeError(k)
        return Any(k)
    def __call__(self, *a, **k): return Any("x")
def smoothstep(t, a, b):
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)
CONST = dict(H=float(sys.argv[1]), w=float(sys.argv[2]))      # the tile's height (tile.py) and the sheet's width (prints_new.py)
real = __import__
def imp(name, *a, **k):
    if name.split(".")[0] in ("math", "os", "sys", "numpy", "re", "json", "hashlib"): return real(name, *a, **k)
    m = Any(name)
    if name == "lib": m.smoothstep = smoothstep
    if name == "tile": m.H = CONST["H"]
    if name == "prints_new": m.SHEET = {"w": CONST["w"]}
    return m
g = {"__name__": "nl", "__file__": "C:/Nerodyn/wt/farm/film/newline.py", "__builtins__": dict(vars(__import__("builtins")), __import__=imp)}
exec(compile(head, "newline-head", "exec"), g)
s_at, sam_s, LOOP, PITCH, COUNT, ribbon = (g[k] for k in ("s_at", "sam_s", "LOOP", "PITCH", "COUNT", "ribbon"))
j = np.arange(1, COUNT)
arc = np.mod(sam_s(137.0) + j * PITCH - s_at(12.0), LOOP)
seen = arc < 23.8
o = np.argsort(arc[seen])
T = 136.55 + arc[seen][o] / 11.0
print("pitch", round(PITCH, 3), "tiles", seen.sum(), "sam at x", ribbon(sam_s(137.0))[0].round(2).tolist())
from bisect import bisect
meta = json.load(open("C:/Nerodyn/story-film/film.meta.json", encoding="utf-8"))
cam = meta.get("camera")
print("camera keys", type(cam), (cam[:1] if isinstance(cam, list) else list(cam)[:6]))
for t, a, k in zip(T, arc[seen][o], j[seen][o]):
    p, _ = ribbon(s_at(12.0) + a)
    print(f"  tile {k:3d} begins {t:7.3f} is round {t + 0.58:7.3f}  at x {p[0] if p.ndim == 1 else p[0][0]:6.2f} y {p[1] if p.ndim == 1 else p[0][1]:6.2f}")
