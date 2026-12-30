"""How far things move on the screen from one film picture (1/60 s) to the next, by the camera alone, in points of 1920."""
import sys, math
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools")
import numpy as np, meta as M
def move(t, h=1 / 60):
    e, r, u, d, f = M.basis(t); k = math.tan(math.radians(f) / 2)
    l = np.linalg.norm(np.array(M.CAM.at(t)[1]) - e)
    P = [e + z * (d + x * k * r + y * k * 9 / 16 * u) for z in (0.5 * l, l, 2 * l) for x in (-.6, 0, .6) for y in (-.6, .6)]
    a, b = M.see(P, t), M.see(P, t + h)
    return np.hypot((b[:, 0] - a[:, 0]) * 1920, (b[:, 1] - a[:, 1]) * 1080)
T = np.arange(0, 159.9, 0.1); V = np.array([move(t) for t in T]); m = V.mean(1); x = V.max(1)
print("mean over the film %.1f, half of it under %.1f, nine in ten under %.1f, most %.1f (nearest things %.1f)" % (m.mean(), np.median(m), np.percentile(m, 90), m.max(), x.max()))
s = m.copy(); L = []
for _ in range(16):
    i = int(s.argmax()); L.append((T[i], m[i], x[i])); s[max(0, i - 15):i + 16] = 0
print("fastest:", "  ".join("%.1fs %.0f(%.0f)" % v for v in sorted(L)))
