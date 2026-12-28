"""The way in's camera (read from the film's own camera file, nothing written): metres and degrees a second, and what that is on the screen."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
import numpy as np
sys.path.insert(0, "C:/Nerodyn/story-film/player")
import cam_load; C = cam_load.load()
def basis(e, l):
    f = (l - e) / np.linalg.norm(l - e); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r)
    return np.stack([r, np.cross(r, f), f])
def look(t):
    e, l, f = C.at(t); return np.array(e, float), np.array(l, float), float(f)
def screen(t, dt=1 / 60):
    """How a point at the distance of what is looked at moves on the screen: widths a second (sideways / down), and how much larger it gets a second."""
    (e0, l0, f0), (e1, l1, f1) = look(t), look(t + dt)
    b0, b1 = basis(e0, l0), basis(e1, l1)
    k0, k1 = .5 / np.tan(np.radians(f0) / 2), .5 / np.tan(np.radians(f1) / 2)     # (across)
    d = np.linalg.norm(l0 - e0)
    p = e0 + b0[2] * d
    q = b1 @ (p - e1)
    side = np.array([q[0], -q[1]]) / q[2] * k1
    return side / dt, ((k1 / q[2]) / (k0 / d) - 1) / dt, np.linalg.norm(e1 - e0) / dt, np.degrees(np.arccos(np.clip(b0[2] @ b1[2], -1, 1))) / dt
for t in np.arange(-3.2, 3.01, .2):
    s, g, v, a = screen(t)
    print(f"{t:+.1f} s  {v:5.1f} m/s  turns {a:5.1f} deg/s   on the screen {np.hypot(*s):.2f} widths a second (right {s[0]:+.2f}, down {s[1]:+.2f}), nearer {g * 100:+4.0f}% a second   fov {look(t)[2]:.1f}")
e, l, f = look(0); print("at 0:", e.round(3), l.round(3), round(f, 2))
