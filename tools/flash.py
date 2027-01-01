"""
DOES THE SUNLIGHT FLASH? (WCAG 2.3.1: no more than three flashes in any one second, over more than a quarter of any
third by third of the picture; a flash is two opposing turns of a tenth of full light or more, the darker under 0.8.)
Works the light on the bare wall and floor out from the louvres, the sun and the camera, without drawing anything.

    python tools/flash.py <from> <to> [pictures a second of film: 30]
"""
import math
import os
import sys
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))
import numpy as np

import camera as CAM
import hall as H
import look

PACE = 1.0                        # seconds of film in a second of life, as it plays by itself (timeline.ts: "as it was shot")
BX = (np.arange(70) - 35) * 1.52 + 0.76
NX, NY, SUB = 16, 9, 6


class Roof:
    blade_x, blade_w = BX, 1.52


def picture(t):
    """Light on the wall and the floor in the picture at t, by cells (0..1)."""
    e, l, f = CAM.at(float(t))
    e, l = np.asarray(e, float), np.asarray(l, float)
    d = l - e
    d /= np.linalg.norm(d)
    r = np.cross(d, [0, 0, 1])
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    k = math.tan(math.radians(f / 2))
    w, h = NX * SUB, NY * SUB
    X, Y = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, (np.arange(h) + 0.5) / h * 2 - 1)
    q = d + r * (X * k)[..., None] - u * (Y * k * 9 / 16)[..., None]
    sw = (H.WALL_Y - e[1]) / np.maximum(q[..., 1], 1e-6)
    sf = np.where(q[..., 2] < 0, -e[2] / np.minimum(q[..., 2], -1e-6), 1e9)
    wall = sw < sf
    P = (e + q * np.minimum(sw, sf)[..., None]).astype(np.float32)
    sd, _, en = look.sun_at(t)
    dark = look.night_at(t)
    roof = Roof()
    roof.blade_deg = look.roof_at(t, BX, sd, dark)
    soft = 1.0 + 4.0 * look.year_at(t)[1]
    g = look.gate(roof, sd, soft)(P)
    lit = np.where(wall, -sd[1], sd[2]) * en / look.SUN_E * (1 - dark)
    L = 0.24 + 0.85 * g * lit
    return np.clip(L, 0, 1).reshape(NY, SUB, NX, SUB).mean((1, 3))


def turns(pics):
    hi, lo, way, out = pics[0].copy(), pics[0].copy(), np.zeros(pics[0].shape, np.int8), [np.zeros(pics[0].shape, bool)]
    for L in pics[1:]:
        hi, lo = np.maximum(hi, L), np.minimum(lo, L)
        down = (way >= 0) & (hi - L >= 0.1) & (L < 0.8)
        up = (way <= 0) & (L - lo >= 0.1) & (lo < 0.8) & ~down
        way[down], way[up] = -1, 1
        for q in (down, up):
            lo[q], hi[q] = L[q], L[q]
        out.append(down | up)
    return np.array(out)


def part(m):
    """The share of the points, in the worst third by third of the picture."""
    w, h = NX // 3, NY // 3
    c = np.pad(m.astype(np.float32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return ((c[h:, w:] - c[:-h, w:] - c[h:, :-w] + c[:-h, :-w]) / (w * h)).max()


def report(T, t0, fps):
    c = np.pad(T.astype(np.int16).cumsum(0), ((1, 0), (0, 0), (0, 0)))
    for speed in (1.0, 1.6, 2.6):
        n = max(1, round(fps * PACE * speed))
        worst = []
        for i in range(len(T)):
            d = c[i + 1] - c[max(0, i + 1 - n)]
            worst.append((max((q for q in range(1, 40) if part(d >= q) > 0.25), default=0) / 2, t0 + i / fps))
        top = sorted(worst, reverse=True)
        seen = []
        for v, t in top:
            if all(abs(t - s) > 0.8 for _, s in seen):
                seen.append((v, t))
            if len(seen) == 4:
                break
        print(f"at {speed} times its pace, flashes in the worst seconds: " + ", ".join(f"{v:.1f} at {t:.1f}" for v, t in seen))


if __name__ == "__main__":
    a, b = float(sys.argv[1]), float(sys.argv[2])
    fps = float(sys.argv[3]) if len(sys.argv) > 3 else 30
    pics = [picture(t) for t in np.arange(a, b, 1 / fps)]
    m = np.array([p.mean() for p in pics])
    print("light of the whole picture every half second:", " ".join(f"{v:.2f}" for v in m[:: int(fps / 2)]))
    report(turns(pics), a, fps)
