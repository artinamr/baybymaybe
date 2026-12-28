"""Other timings for the way in's four keys (on a copy, in memory): the fastest approach and turn, and how hard it brakes."""
import sys
sys.path.insert(0, "C:/Nerodyn/story-film/player")
import numpy as np, cam_load
C = cam_load.load()
base = list(C.K)
way = sorted(k for k in base if k[0] < 0)
rest = [k for k in base if k[0] >= 0]
def measure(times, extra=None, show=False):
    C.K[:] = [(t, *k[1:]) for t, k in zip(times, way)] + rest + (extra or [])
    C.T_, C.V_, C.M_ = C.build()
    def basis(e, l):
        f = (l - e) / np.linalg.norm(l - e); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r)
        return np.stack([r, np.cross(r, f), f])
    out = []
    dt = 1 / 60
    ts = np.arange(times[0], 1.5, 1 / 30)
    for t in ts:
        (e0, l0, f0), (e1, l1, f1) = [tuple(np.array(v, float) for v in C.at(q)) for q in (t, t + dt)]
        b0, b1 = basis(e0, l0), basis(e1, l1)
        k0, k1 = .5 / np.tan(np.radians(f0) / 2), .5 / np.tan(np.radians(f1) / 2)
        d = np.linalg.norm(l0 - e0); q = b1 @ (e0 + b0[2] * d - e1)
        out.append((((k1 / q[2]) / (k0 / d) - 1) / dt, np.degrees(np.arccos(np.clip(b0[2] @ b1[2], -1, 1))) / dt, np.hypot(q[0], q[1]) / q[2] * k1 / dt))
    o = np.array(out)
    acc = np.abs(np.diff(o, axis=0)) * 30
    if show:
        for t, v in zip(ts[::4], o[::4]): print(f"   {t:+.2f}  nearer {v[0]*100:+4.0f}%/s  turn {v[1]:4.1f} deg/s  slide {v[2]:.2f} widths/s")
    w = (ts > times[0]) & (ts < 0.5)
    return f"nearer at most {o[w,0].max()*100:.0f}%/s, turning {o[w,1].max():.0f} deg/s, sliding {o[w,2].max():.2f}; hardest change: {acc[w[1:],0].max()*100:.0f}%/s a second, turn {acc[w[1:],1].max():.0f} deg/s a second"
for name, t in [("now, 3.2", (-3.2, -2.2, -1.1)), ("3.6, end longer", (-3.6, -2.6, -1.4)), ("3.8, end longer", (-3.8, -2.8, -1.6)), ("4.0, end longer", (-4.0, -3.0, -1.7)), ("4.0, end longest", (-4.0, -3.1, -2.0)), ("4.4", (-4.4, -3.3, -2.0)), ("4.8 stretched", (-4.8, -3.3, -1.65)), ("4.8, end longer", (-4.8, -3.6, -2.1))]:
    print(f"{name:18s} {t}: {measure(t)}")
print("with one more key that turns early (at half the last leg: eye two thirds there, already looking straight at the board):")
a, b = np.array(way[2][1:]), np.array(rest[0][1:]) if rest[0][0] == 0 else None
z = [k for k in rest if k[0] == 0.0][0]
z = np.array(z[1:])
for T, u, f in [((-3.2, -2.2, -1.1), .5, .72), ((-3.6, -2.6, -1.4), .5, .72), ((-3.6, -2.6, -1.4), .55, .8), ((-4.0, -3.0, -1.7), .5, .75), ((-4.0, -3.0, -1.7), .55, .8), ((-4.8, -3.6, -2.1), .5, .75)]:
    tm = T[2] * (1 - u)
    m = a + (z - a) * f
    e = m[:3]
    look = np.array([e[0] + .25 * (1 - f) * -3, 12.7, 12.5])      # nearly square to the board
    k = (tm, *e, *look, m[6])
    print(f"   {T} + key at {tm:+.2f}: {measure(T, [k])}")
C.K[:] = base
