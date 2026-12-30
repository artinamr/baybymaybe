"""The same at the card: skin of the right forearm through the ironed sleeve, with and without the iron."""
import sys
sys.argv = sys.argv[:1]
from lefthand import *
RIGHT = -LEFT
def skin(t, elbow):
    p = P.act(float(t))
    if not elbow: p.cloth = [q for q in p.cloth if q[0] != "elbow"]
    x = P.shapes(p, fo); X = np.concatenate([x[k] for k in names]); c = np.asarray(cam_of(float(t)), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620)); r = vw.cast(q, X, T)
    i = r[2]; return (i >= 0) & (part[np.maximum(i, 0)] == names.index("hands")) & (side[T[np.maximum(i, 0), 0]] == RIGHT), i
if __name__ == "__main__":
    F0, E0 = g.H("fore1_r"), g.H("hand_r") - g.H("fore1_r")
    for t in (117.2, 117.5, 117.8, 118.0, 118.2, 118.3, 118.5, 118.8, 119.2, 119.8):
        a, i = skin(t, True); b, _ = skin(t, False); n = np.where(a & ~b)[0]
        if len(n): f = (rest_all[T[i[n], 0]] - F0) @ E0 / (E0 @ E0); print("%.1f  %d px new skin, x %d..%d y %d..%d, along the forearm %.2f..%.2f" % (t, len(n), (n % 2880).min(), (n % 2880).max(), (n // 2880).min(), (n // 2880).max(), f.min(), f.max()))
        else: print("%.1f  none" % t)
