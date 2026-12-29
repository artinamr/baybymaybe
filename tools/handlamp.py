"""
THE LAMP IN THE READER'S HAND, as the page should light it: the model, on the laptop, for its shader to be held against.

A finished picture is lit once more, truly: from what everything in it is made of and which way it faces (the
"surfaces", film/comp.py; made by `shot.py -- g=1`), with shadows found in the depth. It only ever adds light, so
with no lamp the picture is the finished picture to the last bit.

    python tools/handlamp.py <picture> <surfaces .g.jxl> <film second> <out.jpg> 0.44,0.50 0.80,0.35    (stills, side by side; the first is without)
    python tools/handlamp.py <picture> <surfaces .g.jxl> <film second> <out.mp4> path=0.1,0.6/0.5,0.4/0.9,0.3 s=5 [w=960]

What the page needs for it, a picture: the four surfaces (1440 x 810 each; as one AVIF at quality 55, 4:4:4, about
0.3 MB), the camera's horizontal field of view (it is in film.meta.json), and the film's grey curve of that moment
as a small table (`curve(t)`, the same for the whole night).

How it goes:
  1. The lamp hangs on the pointer's ray, in front of what is pointed at: at 0.70 of its depth, a little up and to
     the left. "What is pointed at" is a soft depth (blurred over about 2 % of the width), and it FOLLOWS with
     a delay (a spring of about 0.25 s): from the wheel to the wall behind it the lamp travels back into the room.
  2. As bright as makes the thing pointed at look the same everywhere: the lamp's strength goes with the square of
     how far it hangs from it. Beyond its own pool it is soon gone: the hall stays the hall.
  3. Matt colour by how it faces the lamp; shine by GGX with the surface's own roughness (at least 0.2: a hand's
     lamp is no point) and its own shine's colour, which is what makes brass brass.
  4. Shadows: from each point 24 to 32 steps towards the lamp through the depth picture, closer together near the
     point; something is in the way if it is nearer than the step, and not by more than a tenth of the lamp's
     depth (so that a post does not throw a wall's shadow). On a half-size picture, then softened.
  5. A tenth of the light from all round, unshadowed, so that nothing falls to black. The matt light is held back
     softly where it is strong (x / (1 + 1.1 x)), so that names on white tiles stay easy to read; the shine is
     not. And the air: a small glow about the lamp itself.
     (The nearness in a small picture of eight bits is coarse: spread it over the picture's own nearest and
     farthest, and start the shadows a little further off the surface.)
  6. Added before the film curve: finished = curve(uncurve(picture) + light). (`curve` on grey, each colour by itself;
     the lamp's colour is corrected once for the difference, see `Scene.warm`.)
"""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np
from PIL import Image

import develop as D          # (puts film/ on the path, and stands in for Blender's own modules)
import camera as CAM
import comp as C
import look
import pack as K

BULB = (1.0, 0.56, 0.27)     # the hall's own lamps, as light
AT = 0.70                    # how far along the pointer's ray it hangs
OFF = (-0.05, 0.10)          # to the left and up, in parts of the depth
POOL = 26.0                  # how soon it is gone beyond what it is held to (a larger number: later)
STEPS = 28


def curve(t, n=2048):
    """The film's curve on grey at `t`: (light, what is seen), both rising."""
    x = np.exp2(np.linspace(-14, 6, n)).astype(np.float32)
    y = C.film(np.repeat(x[None, :, None], 3, -1), **look.grade_at(t))[0].mean(-1)
    return x, np.maximum.accumulate(y + np.linspace(0, 1e-5, n))


class Scene:
    def __init__(self, picture, surfaces, t, w=1440, fov=None):
        a = K.unpack(surfaces).astype(np.float32) / 65535
        h = a.shape[0] // 4
        tiles = [a[i * h:(i + 1) * h] for i in range(4)]
        if w != a.shape[1]:
            tiles = [cv2.resize(k, (w, w * 9 // 16), interpolation=cv2.INTER_AREA) for k in tiles]
        matt, shine, n, last = tiles
        self.h, self.w = matt.shape[:2]
        self.matt, self.shine = matt ** 2, shine ** 2
        n = n * 2 - 1
        self.n = n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6)
        self.rough = last[..., 0]
        self.z = C.FAR / (C.FAR / C.NEAR) ** last[..., 1]
        self.base = np.array(Image.open(picture).convert("RGB").resize((self.w, self.h), Image.LANCZOS)).astype(np.float32) / 255
        self.x, self.y = curve(t)
        self.lin = self.back(self.base)
        q = np.array(BULB, np.float32)[None, None] * 0.18
        self.warm = self.back(np.clip(C.film(q, **look.grade_at(t)), 0, 1)[0, 0]) / 0.18
        self.k = self.w / 2 / math.tan(math.radians(fov or float(CAM.at(t)[2])) / 2)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.px, self.py = xx, yy
        self.p = np.stack([(xx + 0.5 - self.w / 2) / self.k * self.z, -(yy + 0.5 - self.h / 2) / self.k * self.z, -self.z], -1)
        self.v = -self.p / np.linalg.norm(self.p, axis=-1, keepdims=True)
        self.soft = cv2.GaussianBlur(np.log(self.z), (0, 0), self.w * 0.02)
        self.grain = np.random.default_rng(1).random((self.h, self.w)).astype(np.float32)

    def fwd(self, a):
        return np.interp(a, self.x, self.y).astype(np.float32)

    def back(self, a):
        return np.interp(a, self.y, self.x).astype(np.float32)

    def depth(self, x, y):
        """How far away what is pointed at is (0..1 from the picture's top left corner), softly."""
        return math.exp(float(self.soft[min(self.h - 1, max(0, int(y * self.h))), min(self.w - 1, max(0, int(x * self.w)))]))

    def light(self, x, y, z, power=1.0):
        """The light a lamp held at (x, y) before something `z` metres away adds, before the film curve."""
        X, Y = x * self.w, y * self.h
        aim = np.array([(X - self.w / 2) / self.k, -(Y - self.h / 2) / self.k, -1], np.float32) * z
        lamp = aim * AT + np.array([OFF[0] * z, OFF[1] * z, 0], np.float32)
        d = lamp - self.p
        r2 = (d ** 2).sum(-1)
        l = d / np.sqrt(r2)[..., None]
        far2 = float(((aim - lamp) ** 2).sum())
        nl = (self.n * l).sum(-1)
        wrap, nl = np.clip(nl * 0.5 + 0.5, 0, 1), np.clip(nl, 0, 1)
        half = l + self.v
        half /= np.linalg.norm(half, axis=-1, keepdims=True)
        nh, nv, vh = np.clip((self.n * half).sum(-1), 0, 1), np.clip((self.n * self.v).sum(-1), 0.08, 1), np.clip((self.v * half).sum(-1), 0, 1)
        a = np.clip(self.rough, 0.20, 1) ** 2
        g = a / 2
        spec = np.minimum(a ** 2 / ((nh ** 2) * (a ** 2 - 1) + 1) ** 2 / ((nl * (1 - g) + g) * (nv * (1 - g) + g) * 4 + 1e-4), 9.0)
        fres = self.shine + (1 - self.shine) * (1 - vh)[..., None] ** 5 * 0.4 * (1 - self.rough[..., None])
        e = power * 1.7 * far2 / (r2 + 0.35 * far2) * np.exp(-r2 / (far2 * POOL))
        s = self.shadow(d, z)
        # (What is white is held back, so that a name on a tile stays as easy to read under the lamp as without it.)
        matt = self.matt * (nl * e * s + wrap * e * 0.10)[..., None]
        matt = matt / (1 + 1.1 * matt.max(-1, keepdims=True))
        add = matt + (spec * nl * e * s)[..., None] * fres
        q = np.hypot(self.px - X, self.py - Y) / self.h
        glow = 0.020 * np.exp(-q / 0.055) + 0.05 * np.exp(-(q / 0.012) ** 2)
        return (add + power * glow[..., None]) * self.warm

    def shadow(self, d, z):
        s = np.ones((self.h, self.w), np.float32)
        start = self.p + self.n * (0.004 * self.z + 0.012)[..., None]
        for i in range(1, STEPS + 1):
            q = start + d * (((i - self.grain) / STEPS) ** 1.5 * 0.94)[..., None]
            sx = q[..., 0] / -q[..., 2] * self.k + self.w / 2
            sy = -q[..., 1] / -q[..., 2] * self.k + self.h / 2
            zz = cv2.remap(self.z.astype(np.float32), sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
            gap = -q[..., 2] - zz
            s[(gap > 0.015 + 0.004 * self.z) & (gap < 0.10 * z)] = 0
        return cv2.GaussianBlur(s, (0, 0), self.w / 700)

    def lit(self, x, y, z=None, power=1.0):
        return np.clip(self.fwd(self.lin + self.light(x, y, z or self.depth(x, y), power)), 0, 1)


def main():
    pic, surf, t, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
    opt = dict(a.split("=", 1) for a in sys.argv[5:] if "=" in a)
    if out.endswith(".mp4"):
        s = Scene(pic, surf, t, w=int(opt.get("w", 960)))
        way = np.array([[float(v) for v in p.split(",")] for p in opt["path"].split("/")])
        n = int(float(opt.get("s", 5)) * 30)
        u = np.linspace(0, len(way) - 1, n)
        import scipy.interpolate as I
        xy = I.CubicSpline(np.arange(len(way)), way)(u)
        ff = subprocess.Popen([K.FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{s.w}x{s.h}", "-r", "30", "-i", "-",
                               "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        z, v = math.log(s.depth(*xy[0])), 0.0
        for i, (x, y) in enumerate(xy):
            for _ in range(4):                      # the lamp's depth on a spring, critically damped
                v += ((math.log(s.depth(x, y)) - z) * 81 - 18 * v) / 120
                z += v / 120
            on = min(1.0, i / 12, (n - 1 - i) / 12)
            ff.stdin.write((s.lit(x, y, math.exp(z), on) * 255 + 0.5).astype(np.uint8).tobytes())
        ff.stdin.close()
        ff.wait()
        return
    s = Scene(pic, surf, t)
    rows = [s.base] + [s.lit(*map(float, a.split(","))) for a in sys.argv[5:] if "=" not in a]
    rows += [np.zeros_like(s.base)] * (len(rows) % 2)
    a = np.concatenate([np.concatenate(rows[i:i + 2], 1) for i in range(0, len(rows), 2)])
    Image.fromarray((a * 255).astype(np.uint8)).resize((1920, 1920 * a.shape[0] // a.shape[1]), Image.LANCZOS).save(out, quality=92)


if __name__ == "__main__":
    main()
