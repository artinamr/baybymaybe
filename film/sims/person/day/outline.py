"""Aroha's tray and the button as flat outlines, for a sketch without Blender (newline.py's own numbers)."""
import math

import numpy as np
import newline as NL

FLOOR, HAND = 0.9, NL.HAND
SHELF = (NL.SHELF_X, NL.SHELF_Y, NL.TOP)
tray = NL.tray
there = lambda t: NL._s5(t, 116.4, 117.6) * (1 - NL._s5(t, 132.0, 133.2))
button = lambda: (NL.BTN["right"], NL.BTN["up"], NL.BTN["out"], NL.BTN["c"])


def sketch(t):
    """[(points, fill, edge, text)]"""
    out = []
    if 113 < t < 134:
        x, y, z = SHELF
        z -= tray(t)
        a, b = x - 0.56, x + 0.56
        out.append(([(a, y - 0.24, z), (b, y - 0.24, z), (b, y + 0.33, z), (a, y + 0.33, z)], (214, 226, 232), (120, 150, 170), None))
        out.append(([(a, y - 0.24, z - 0.235), (b, y - 0.24, z - 0.235), (b, y - 0.24, z), (a, y - 0.24, z)], (200, 214, 224), (120, 150, 170), "For you"))
        out.append(([(x - 0.02, y + 0.03, FLOOR), (x + 0.02, y + 0.03, FLOOR), (x + 0.02, y + 0.03, z), (x - 0.02, y + 0.03, z)], (235, 235, 240), (150, 150, 160), None))
        if t > 115.6:
            c = np.array([x, y - 0.028, z + 0.25])
            out.append(([c + [-0.36, 0, -0.25], c + [0.36, 0, -0.25], c + [0.36, 0, 0.25], c + [-0.36, 0, 0.25]], (255, 236, 190) if t < 118 else (250, 250, 252), (90, 60, 200), "Aroha"))
        k = there(t)
        if k > 0:
            r, u, o, m = button()
            m = m - [0, 0, 1.25 * (1 - k)]
            th = np.linspace(0, 2 * math.pi, 28, endpoint=False)
            ring = lambda q: m + r * (q * np.cos(th))[:, None] + u * (q * np.sin(th))[:, None]
            f = m - o * 0.054
            out.append(([(f[0] - 0.02, f[1] - 0.04, max(FLOOR, FLOOR)), (f[0] + 0.02, f[1] - 0.04, FLOOR), (f[0] + 0.02, f[1], f[2]), (f[0] - 0.02, f[1], f[2])], (236, 236, 240), (150, 150, 160), None))
            out.append((ring(0.105) - o * 0.01, (240, 240, 244), (140, 140, 150), None))
            out.append((ring(0.092), (91, 61, 240), (50, 30, 160), None))
    return out
