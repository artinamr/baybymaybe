"""Where the left hand stands in the film's picture against the head while it lets go: left_try.py [back=far,t0,t1] [t0 t1 step] (px of a 1920 picture)"""
import sys
from common import *
import timeline as TM
from strip import cam_at
for a in (sys.argv if __name__ == "__main__" else []):
    if a.startswith("back="):
        P.BACK = dict(P.BACK, l=tuple(float(v) for v in a[5:].split(",")))
ts = [float(a) for a in sys.argv[1:] if "=" not in a] if __name__ == "__main__" else []
t0, t1, st = ts if len(ts) == 3 else (81.0, 82.8, 0.1)
def px(x, c):
    e, a, fov = c[:3], c[3:6], c[6]
    d = a - e
    d = d / np.linalg.norm(d)
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, d)
    q = x - e
    f = 960 / np.tan(np.radians(fov) / 2)
    return np.array([960 + f * (q @ r) / (q @ d), 540 - f * (q @ u) / (q @ d)]), f / (q @ d)
if __name__ == "__main__":
  print("   t   | head x  y (half width) | left wrist x-head  y | wrist in the world | camera's right in the world")
for t in (np.arange(t0, t1 + 1e-9, st) if __name__ == "__main__" else []):
    p, c = P.act(float(t)), cam_at(float(t))
    h, k = px((P.joint(p, "head", False) + P.joint(p, "head", True)) / 2, c)
    w, _ = px(P.joint(p, "hand_l"), c)
    d = c[3:6] - c[:3]
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r)
    print(f"{t:6.2f} | {h[0]:6.0f} {h[1]:5.0f}  ({0.075 * k:4.0f}) | {w[0] - h[0]:6.0f} {w[1]:6.0f} | {np.round(P.joint(p, 'hand_l'), 3)} | {np.round(r, 2)}")
