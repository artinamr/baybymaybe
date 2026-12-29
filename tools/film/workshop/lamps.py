"""lamps.py: which of the hall's lamps hang behind the words, and when. (Reads the film's numbers; changes nothing.)"""
import json, math
import numpy as np

M = json.load(open("C:/Nerodyn/story-film/film.meta.json"))
CAM = np.array(M["camera"], float)
LAMPS = [(-44.0, 6.6), (-36.5, 6.6), (-16.4, 6.6), (-10.9, 6.6), (-8.4, 12.0), (-5.4, 6.6), (0.0, 7.5), (5.4, 6.6), (10.9, 6.6), (16.4, 6.6), (22.0, 6.6), (28.5, 8.6)]


def s5(t, a, b):
    k = min(1, max(0, (t - a) / (b - a)))
    return k * k * k * (k * (k * 6 - 15) + 10)


def lift(i, t):
    if i == 1:
        return 3.6 * s5(t, 13.0, 15.2)
    if i == 3:
        return 7.6 * s5(t, 33.45, 35.4) * (1 - s5(t, 41.6, 44.6))
    return 0


def seen(t, p):
    i = min(len(CAM) - 2, max(0, int(np.searchsorted(CAM[:, 0], t, "right")) - 1))
    f = min(1, max(0, (t - CAM[i, 0]) / (CAM[i + 1, 0] - CAM[i, 0])))
    a, b = CAM[i, 1:], CAM[i + 1, 1:].copy()
    if a[3:7] @ b[3:7] < 0:
        b[3:7] *= -1
    c = a + (b - a) * f
    x, y, z, w = c[3:7] / np.linalg.norm(c[3:7])
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    q = (np.array(p) - c[:3]) @ r
    if q[2] > -0.1:
        return None
    k = 0.5 / math.tan(math.radians(c[7]) / 2)
    return 0.5 + q[0] / -q[2] * k * 9 / 16, 0.5 - q[1] / -q[2] * k, -q[2], 0.61 / -q[2] * k * 9 / 16


CARDS = [("open main", 9.9, 12.7), ("open beat", 13.0, 15.4), ("website main", 16.2, 22.8), ("website beat", 23.4, 27.0), ("inbox main", 29.6, 38.0), ("inbox beat", 40.5, 42.7), ("admin main", 45.0, 48.0), ("admin 2", 49.4, 51.55), ("admin 3", 52.9, 54.6), ("admin beat", 55.0, 57.7), ("followup main", 58.6, 63.4), ("followup beat", 65.6, 68.2), ("you main", 72.0, 74.4), ("you beat", 76.6, 78.9), ("turn main", 80.8, 82.7)]
for name, a, b in CARDS:
    for i, (x, z) in enumerate(LAMPS):
        run = []
        for k in range(int((b - a) * 10) + 1):
            t = a + k / 10
            s = seen(t, (x, -2.3 if x == 0 else -0.9, z + lift(i, t)))
            if s and s[0] + s[3] > 0.02 and s[0] - s[3] < 0.40 and 0.10 < s[1] < 0.40:
                run.append((t, s))
        if run:
            (t0, s0), (t1, s1) = run[0], run[-1]
            print(f"{name:14} lamp {i:2} at x {x:6.1f}: {t0:.1f} to {t1:.1f} s, from ({s0[0]:.2f}, {s0[1]:.2f}) to ({s1[0]:.2f}, {s1[1]:.2f}), {2 * s0[3] * 100:.0f} to {2 * s1[3] * 100:.0f}% of the width wide, {s0[2]:.0f} m away")
print()
import sys
for arg in sys.argv[1:]:
    i, a, b = arg.split(":")
    i, a, b = int(i), float(a), float(b)
    x, z = LAMPS[i]
    row = []
    for k in range(int((b - a) * 5) + 1):
        t = a + k / 5
        s = seen(t, (x, -2.3 if x == 0 else -0.9, z + lift(i, t)))
        inside = s and -s[3] < s[0] < 1 + s[3] and -0.08 < s[1] < 1.05
        row.append(f"{t:.1f}: " + (f"({s[0]:.2f},{s[1]:.2f})" if inside else "out"))
    print(f"lamp {i}:", "  ".join(row))
