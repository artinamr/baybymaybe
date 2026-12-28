"""
STAND-IN FOOTAGE for the story's player, until the real film is there (and for trying the encoder
and the player on any machine):

    python tools/film/standin.py --out D:/film/standin
    python tools/film/encode.py --frames D:/film/standin/picture.mkv --depth D:/film/standin/depth.mkv --meta D:/film/standin/meta.json

It is ugly on purpose, and hard to encode where the real film is hard: a dark hall whose walls are
long, soft gradients (every step in them shows), fine lines and small lettering that move with the
camera, things at six distances with a matching depth picture, an evening, a white morning after the
middle, one more night, and the film's last sheet of paper. On top of it, in the same place for the
whole film, the frame's number and film time in large figures, and the number once more as a row of
black and white squares, which tools/qa/film-player.mjs reads back off the screen.

THE SQUARES: sixteen, 32 pixels wide, 40 apart, the first at x 640, all at y 28 (of 1920x1080). The
first is always white, the last always black; between them the number in Gray code, 14 bits, high bit
first (so two neighbouring frames differ in one square, and a mix of the two is still read right).

--png writes numbered PNGs instead (picture/000000.png, depth/000000.png): 2 MB a frame, so with
--count only.
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
DW, DH = 480, 270
NEAR, FAR = 1.5, 60.0
FOCAL = W / 2 / 0.62
FFMPEG = [os.environ.get("FFMPEG_DIR", ""), "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin"]
FILM_LEN = 29.6


def ffmpeg():
    exe = "ffmpeg" + (".exe" if os.name == "nt" else "")
    for d in FFMPEG:
        if d and (Path(d) / exe).exists():
            return str(Path(d) / exe)
    return shutil.which("ffmpeg") or sys.exit("ffmpeg not found: put it on the PATH or set FFMPEG_DIR")


def smooth(x, a=0.0, b=1.0):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def font(size):
    for f in ("C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def depth_of(z):
    """White is near: the logarithm of the distance, 1.5 to 60 metres."""
    return 255 * (1 - np.log(np.clip(z, NEAR, FAR) / NEAR) / math.log(FAR / NEAR))


def screen(light, r):
    """Light to the screen's scale (a square root is near enough), with noise under the last bit, as a renderer has it."""
    return (np.sqrt(np.clip(light, 0, 1)) * 255 + r.random((*light.shape[:2], 1), dtype=np.float32)).astype(np.uint8)


class Hall:
    """Everything that is drawn once, by night and by day: the wall and the floor (they repeat), the things."""

    WALL = 3840
    FLOOR = 4096
    TOP = 700  # the row the floor starts on
    HORIZON = 640.0

    def __init__(self):
        r = np.random.default_rng(5)
        # The wall, 34 m off: soft pools of light on near black, a grid of thin lines, bars of evening sun.
        n = self.WALL
        x = np.arange(n, dtype=np.float32)[None, :]
        y = np.arange(self.TOP, dtype=np.float32)[:, None]
        pool = lambda c, w, cy, h: np.exp(-(((np.abs(x - c + n / 2) % n) - n / 2) ** 2) / (2 * w * w) - (y - cy) ** 2 / (2 * h * h))
        lit = 0.02 + 0.10 * pool(700, 420, 330, 240) + 0.06 * pool(2600, 700, 120, 300)
        bars = 0.05 * (np.sin((x * 0.75 + y * 1.6) * 2 * np.pi / 480) > 0.55) * np.exp(-((y - 260) ** 2) / (2 * 180**2))
        lines = 0.012 * (((x % 48) < 1.5) | ((y % 48) < 1.5))
        l = lit + bars - np.minimum(lines, lit * 0.5)
        night = np.stack([l * 0.92, l * 0.96, l * 1.22], -1)
        day = np.stack([0.80 - lines * 6 + bars * 2.2, 0.77 - lines * 6 + bars * 2.0, 0.72 - lines * 6 + bars * 1.4], -1)
        # (Twice over, so any stretch of it is one piece.)
        self.wall = [np.concatenate([w, w], 1) for w in (screen(night * night, r), screen(day * day, r))]
        # The floor: boards, seen from 1.7 m up. Every row is a line across them at one distance, 16 boards long.
        z = 1.7 * FOCAL / (np.arange(self.TOP, H, dtype=np.float32) - self.HORIZON)
        self.floor_z = z
        u = np.arange(self.FLOOR, dtype=np.float32)[None, :] / self.FLOOR * 16
        board = np.floor(u)
        gap = ((u % 1) < 0.035) | (((z[:, None] + board * 1.7) % 4.2) < 0.03)
        tone = 0.055 + 0.03 * np.sin(board * 7.3)
        warm = np.array([1.12, 0.98, 0.86], np.float32)
        self.floor = [screen((np.where(gap, 0.45, 1) * f)[..., None] * warm, r) for f in (tone * np.exp(-z[:, None] / 30), 0.60 + tone * 0.9)]
        self.floor = [f.reshape(-1, 3) for f in self.floor]
        self.floor_at = ((np.arange(W, dtype=np.float32)[None, :] - W / 2) * z[:, None] / FOCAL * self.FLOOR / 16 * 2.2).astype(np.int32)
        self.floor_row = (np.arange(H - self.TOP, dtype=np.int32) * self.FLOOR)[:, None]
        self.depth = np.empty((DH, DW), np.uint8)
        self.depth[: self.TOP // 4] = depth_of(34.0)
        self.depth[self.TOP // 4 :] = depth_of(z[::4][: DH - self.TOP // 4, None])
        self.things = [self.thing(*t) for t in (
            (22.0, 5.2, 3.0, (150, 146, 138), "Still loading"),
            (14.0, 2.4, 1.5, (196, 188, 172), "Tess"),
            (9.0, 1.7, 1.1, (214, 205, 186), "Maia"),
            (6.0, 1.3, 0.86, (232, 224, 206), "Sam"),
            (3.4, 0.5, 2.6, (46, 40, 36), ""),
            (2.1, 0.16, 3.4, (20, 19, 22), ""),
        )]

    def thing(self, z, w, h, colour, text):
        """A card at a distance: its picture at that size (fine print and a grille on it), and its outline."""
        k = FOCAL / z
        pw, ph = max(4, round(w * k)), max(4, round(h * k))
        s = 2
        im = Image.new("RGB", (pw * s, ph * s), colour)
        d = ImageDraw.Draw(im)
        if text:
            f = font(round(ph * s * 0.24))
            d.text((pw * s * 0.07, ph * s * 0.06), text, font=f, fill=(24, 22, 26))
            small = font(max(8, round(ph * s * 0.05)))
            for i in range(9):
                d.text((pw * s * 0.07, ph * s * (0.42 + i * 0.058)), "New deck, 20 square metres. Can you call me back?" if i % 3 else "sam@example.com  021 555 0134", font=small, fill=(70, 66, 64))
        for i in range(0, pw * s, 10):
            d.line([(i, ph * s * 0.955), (i, ph * s)], fill=(30, 28, 30), width=3)
        mask = Image.new("L", (pw * s, ph * s), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw * s - 1, ph * s - 1], radius=round(min(pw, ph) * s * 0.07), fill=255)
        im = np.asarray(im.resize((pw, ph), Image.LANCZOS), np.float32)
        mask = np.asarray(mask.resize((pw, ph), Image.LANCZOS), np.float32)[..., None] / 255
        # (Repeats along the hall every `gap` metres. `lit`: its picture in each strength of light, made when first asked for.)
        return {"z": z, "w": w, "h": h, "im": im * mask, "hole": np.round((1 - mask) * 256).astype(np.uint16), "lit": {}, "gap": 3.2 + z * 0.62, "up": 1.1 if z < 12 and h < 2 else 0.0}


class Film:
    def __init__(self, count, fps):
        self.hall = Hall()
        self.count = count
        self.fps = fps
        big = font(64)
        self.glyph = {}
        for c in "0123456789.":
            im = Image.new("L", (44 if c != "." else 20, 70), 0)
            ImageDraw.Draw(im).text((im.width / 2, 34), c, font=big, fill=255, anchor="mm")
            self.glyph[c] = np.asarray(im)

    def camera(self, t):
        """Along the hall, with rests; the things rise and fall a little."""
        return 0.62 * t + 1.9 * math.sin(t * 0.31) + 0.5 * math.sin(t * 0.83 + 1), 26.0 * math.sin(t * 0.23)

    def frame(self, i):
        g = self.hall
        t = i / self.fps
        k = i / max(1, self.count - 1)
        cx, bob = self.camera(t)
        day = smooth(k, 0.57, 0.59) * (1 - 0.9 * smooth(k, 0.708, 0.716) * (1 - smooth(k, 0.734, 0.742)))
        pic = np.empty((H, W, 3), np.uint8)
        dep = g.depth.copy()

        def lay(to, night, light):
            if day <= 0 or day >= 1:
                to[:] = light if day >= 1 else night
            else:
                q = round(day * 256)
                to[:] = (night.astype(np.uint16) * (256 - q) + light.astype(np.uint16) * q) >> 8

        off = int(round(cx * FOCAL / 34)) % g.WALL
        lay(pic[: g.TOP], g.wall[0][:, off : off + W], g.wall[1][:, off : off + W])
        at = ((g.floor_at + np.int32(round(cx * g.FLOOR / 16 * 2.2))) & (g.FLOOR - 1)) + g.floor_row
        lay(pic[g.TOP :], np.take(g.floor[0], at, axis=0) if day < 1 else None, np.take(g.floor[1], at, axis=0) if day > 0 else None)
        # The things, far ones first, every kind again and again along the hall; the near ones slip across the glass.
        for n, q in enumerate(g.things):
            z, gap = q["z"], q["gap"]
            f = FOCAL / z
            first = math.floor((cx - 0.66 * z) / gap)
            for m in range(first, first + 6):
                wx = (m + 0.31 * n) * gap
                x0 = int(round((wx - cx) * f + W / 2))
                y1 = int(round(g.HORIZON + (1.7 - q["up"]) * f + bob * (4 / z) - (0.05 * f * (1 + math.sin(t * 0.9 + m * 2.1)) if z == 6 else 0)))
                ph, pw = q["im"].shape[:2]
                y0 = y1 - ph
                a, b, c, d = max(0, x0), min(W, x0 + pw), max(0, y0), min(H, y1)
                if a >= b or c >= d:
                    continue
                # Lit by the pools it passes through.
                l = 0.10 + 0.34 * math.exp(-(((wx * 0.9) % 17 - 8) ** 2) / 18)
                l = round(math.sqrt(l * (1 - day) + 0.92 * day) * 160)
                if l not in q["lit"]:
                    q["lit"][l] = np.round(q["im"] * (l / 160 * 256)).astype(np.uint16)
                cut = (slice(c - y0, d - y0), slice(a - x0, b - x0))
                pic[c:d, a:b] = (pic[c:d, a:b] * q["hole"][cut] + q["lit"][l][cut]) >> 8
                e = dep[c // 4 : max(c // 4 + 1, d // 4), a // 4 : max(a // 4 + 1, b // 4)]
                np.maximum(e, np.uint8(depth_of(z)), out=e)
        paper = smooth(k, 0.979, 0.993)
        if paper > 0:
            q = round(paper * 256)
            pic = ((pic.astype(np.uint16) * (256 - q) + np.array([246, 245, 242], np.uint16) * q) >> 8).astype(np.uint8)
        self.board(pic, i, t)
        dep[5:34, 158:322] = depth_of(8.0)
        return pic, dep

    def board(self, pic, i, t):
        pic[20:138, 632:1288] = 8
        code = i ^ (i >> 1)
        for b in range(16):
            on = b == 0 or (0 < b < 15 and (code >> (14 - b)) & 1)
            pic[28:60, 640 + 40 * b : 672 + 40 * b] = 255 if on else 0
        x = 644
        for c in f"{i:04d}  {t:06.2f}":
            if c == " ":
                x += 40
                continue
            m = self.glyph[c]
            pic[66:136, x : x + m.shape[1]] = np.maximum(pic[66:136, x : x + m.shape[1]], m[..., None])
            x += m.shape[1]


def tracks(film):
    """What goes with it: a few parts that can be pointed at, what to keep in view, the camera."""
    n, fps = film.count, film.fps
    keys = list(range(0, n, 15)) + [n - 1]
    spots = {"phone": [], "inbox": [], "you": []}
    for i in keys:
        t = i / fps
        cx, _ = film.camera(t)
        for part, k in (("phone", 3), ("inbox", 1), ("you", 0)):
            q = film.hall.things[k]
            z, gap = q["z"], q["gap"]
            m = round(cx / gap - 0.31 * k)
            x0 = ((m + 0.31 * k) * gap - cx) * FOCAL / z + W / 2
            y1 = Hall.HORIZON + (1.7 - q["up"]) * FOCAL / z
            box = [x0 / W, (y1 - q["h"] * FOCAL / z) / H, (x0 + q["w"] * FOCAL / z) / W, y1 / H]
            spots[part].append([t, *box])
    return {
        "depth": {"near": NEAR, "far": FAR, "curve": "log"},
        "focus": [[i / fps, 0.5 + 0.1 * math.sin(i / fps * 0.31), 0.5] for i in keys],
        "camera": [[i / fps, film.camera(i / fps)[0], 0, 1.7, math.sqrt(0.5), 0, 0, math.sqrt(0.5), math.degrees(2 * math.atan(0.62 * 9 / 16))] for i in range(0, n, 3)],
        "up": "z",
        # (Things leap to the next of their kind as they pass: no matter, they are only for trying it.)
        "spots": [{"part": p, "keys": k} for p, k in spots.items()],
    }


def main():
    p = argparse.ArgumentParser(description="Stand-in footage for the story's player.", formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--count", type=int, default=9600)
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--png", action="store_true", help="numbered PNGs instead of two video files")
    p.add_argument("--still", type=int, help="only this frame, as still.png and still-depth.png")
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    film = Film(a.count, a.fps)
    if a.still is not None:
        pic, dep = film.frame(a.still)
        Image.fromarray(pic).save(out / "still.png")
        Image.fromarray(dep).save(out / "still-depth.png")
        return
    (out / "meta.json").write_text(json.dumps(tracks(film)), encoding="utf-8")
    if a.png:
        for d in ("picture", "depth"):
            (out / d).mkdir(exist_ok=True)
        for i in range(a.count):
            pic, dep = film.frame(i)
            Image.fromarray(pic).save(out / "picture" / f"{i:06d}.png", compress_level=1)
            Image.fromarray(dep).save(out / "depth" / f"{i:06d}.png", compress_level=1)
        return
    bt = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
    pipe = lambda fmt, w, h, *args: subprocess.Popen(
        [ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", fmt, "-s", f"{w}x{h}", "-r", str(a.fps), "-i", "-", *args], stdin=subprocess.PIPE)
    pics = pipe("rgb24", W, H, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv444p", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "5", "-g", "30", *bt, str(out / "picture.mkv"))
    deps = pipe("gray", DW, DH, "-c:v", "ffv1", "-g", "30", str(out / "depth.mkv"))
    t = time.time()
    for i in range(a.count):
        pic, dep = film.frame(i)
        pics.stdin.write(pic.tobytes())
        deps.stdin.write(dep.tobytes())
        if i % 600 == 599:
            print(f"{(i + 1) / a.count * 100:5.1f}%  ({(i + 1) / (time.time() - t):.0f} frames a second)", flush=True)
    for q in (pics, deps):
        q.stdin.close()
        if q.wait():
            sys.exit("ffmpeg failed")


if __name__ == "__main__":
    main()
