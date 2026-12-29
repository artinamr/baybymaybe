"""How exactly the page's camera (keys every so often, read as camera.ts does) knows the move from one film picture to the next. In points of 1920."""
import sys, math; sys.path.append(r"C:\Nerodyn\tools\pylib"); sys.path.insert(0, "C:/Nerodyn/wt/farm/tools")
import numpy as np, meta as M
from move import Lens, link, go
def quat(R):
    # rows of R: camera axes right, up, back in the world, as columns
    m = R; t = np.trace(m)
    if t > 0: s = math.sqrt(t + 1) * 2; q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(max(1e-12, 1 + m[i, i] - m[j, j] - m[k, k])) * 2
        q = [0, 0, 0, (m[k, j] - m[j, k]) / s]; q[i] = s / 4; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s
    return np.array(q)
def turn(q):
    x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
class Fake: pass
def keys(step, bits=np.float32):
    K = []
    for t in np.arange(0, 160 + 1e-6, step):
        l = Lens(t); K.append([t, *l.e, *quat(np.column_stack([l.r, l.u, -l.d])), math.degrees(2 * math.atan(l.kv))])
    K = np.array(K)
    for i in range(1, len(K)):
        if K[i, 4:8] @ K[i - 1, 4:8] < 0: K[i, 4:8] *= -1
    return K.astype(bits).astype(float)
def pose(K, t, cubic):
    a = min(len(K) - 2, max(0, int(np.searchsorted(K[:, 0], t, "right")) - 1)); b = a + 1; h = K[b, 0] - K[a, 0]; f = min(1, max(0, (t - K[a, 0]) / h)); P, Q = max(0, a - 1), min(len(K) - 1, a + 2); g = 1 - f
    def cub(i): 
        m0 = (K[b, i] - K[P, i]) / (K[b, 0] - K[P, 0]) * h; m1 = (K[Q, i] - K[a, i]) / (K[Q, 0] - K[a, 0]) * h
        return g * g * (1 + 2 * f) * K[a, i] + f * g * g * m0 + f * f * (3 - 2 * f) * K[b, i] - f * f * g * m1
    lin = lambda i: K[a, i] * g + K[b, i] * f
    o = [cub(i) for i in (1, 2, 3)] + [(cub if cubic else lin)(i) for i in range(4, 9)]
    q = np.array(o[3:7]); q /= np.linalg.norm(q); R = turn(q); l = Fake(); l.e = np.array(o[:3]); l.r, l.u, l.d = R[:, 0], R[:, 1], -R[:, 2]; l.kv = math.tan(math.radians(o[7]) / 2); l.k = l.kv * 16 / 9; return l
gx, gy = np.meshgrid(np.linspace(.05, .95, 5), np.linspace(.08, .92, 4))
def move(p, m, z):
    x, y, _ = go(gx, gy, z, p, m, link(p, m)); return np.stack([(x - gx) * 1920, (y - gy) * 1080])
T = np.arange(0, 159.9, 1 / 60 * 7)
for step in (0.1, 0.05, 1 / 30):
    K = keys(step)
    for cubic in (False, True):
        E, V = [], []
        for t in T:
            a, m, A_, M_ = Lens(t), Lens(t + 1 / 120), pose(K, t, cubic), pose(K, t + 1 / 120, cubic)
            l = np.linalg.norm(np.array(M.CAM.at(t)[1]) - a.e); e = v = 0
            for z in (0.5 * l, l, 3 * l):
                g = move(a, m, z); h = move(A_, M_, z); e = max(e, 2 * np.hypot(*(g - h)).max()); v = max(v, 2 * np.hypot(*g).mean())
            E.append(e); V.append(v)
        E, V = np.array(E), np.array(V); i = E.argmax()
        print(f"keys every {step:.3f} s ({len(K) * 36 / 1024:.0f} KB), turns {'cubic' if cubic else 'straight'}: off by {E.mean():.3f} on average, 99% {np.percentile(E, 99):.2f}, most {E.max():.2f} points at {T[i]:.2f} s (moving {V[i]:.0f})")
