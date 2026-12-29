"""
THE STORY'S FILM: from a folder of frames to what the page plays.

    python tools/film/encode.py --frames D:/film/plates --depth D:/film/depth --meta D:/film/film.meta.json

--frames  numbered pictures, 1920x1080 (PNG or JPEG XL, 8 or 16 bits; JPEG; or a video file). Any other
          16:9 size is scaled to that, so a small rough cut goes the same way. The way in's pictures may
          lie in the same folder (--way names it again): the film is what is nothing but a number.
--fps     how many of them make a second (60, or what a video file says of itself). Any rate will do:
          the page fills in what lies between two pictures. Numbers may go up in steps (0, 3, 6...).
--depth   numbered grey pictures, 480x270, white = near (or a video file). Optional; left out, the
          pictures called <number>.z.png beside the frames are taken if there are any.
--quick   a first look: H.264 at full size and the small pictures only, easy settings, several parts at a time.
--meta    what the picture alone can't say (the map from scroll to film time, focus, the lamp, the
          parts you can point at...). Optional; see META below.
--way     the way in: what is seen between the start screen and the film's first frame. Numbered
          pictures, or named by the milliseconds before the film begins (n04000.jpg ... n00017.jpg).
          At the film's own rate, twice it, or half of it (--way-fps, unless their names say so);
          as long as it likes.
--way-depth  the depth pictures that go with them, if there are any.
--door    the start screen: the hall with its one lamp at every angle of its swing, evenly from one
          side to the other, the middle one hanging straight (door/00.jpg ... door/64.jpg).
--rest    sharp stills for the places where the film comes to rest: <milliseconds>.png, 2880x1620, each
          the film's own picture of that moment, without motion blur. The times to draw them at are
          in the table every run prints (--rests prints it and does nothing else).

It writes public/story/film.json and public/story/film/ (the chunks, the poster sheets, the
fallback MP4). Everything in that folder is named by its content, so browsers may keep it for good.
The start screen's still is written beside them as door/1920.avif, 1280.avif and 1600.jpg: the page
names those itself, to have them on the screen before any script runs.

WHAT A CODED FRAME LOOKS LIKE. 1920x1152: the picture in rows 0 to 1079; four rows to keep the two
apart (each piece's first row again); then, from row 1084, the depth picture in four pieces of
480x68 side by side. Colour and depth can never come apart.

TWO CODECS: AV1 (half the weight for the same picture) and H.264 (every browser, nearly always in
hardware). Closed groups of pictures of a fixed length: any frame is at most one group away from a
key frame, forward or backward. No B-frames in the H.264.

TWO SIZES: the film as it is, and one of 1280x720 ("h264-720", "av1-720") for windows that could not
show more, for phones and for slow lines: well under half the weight. Laid out the same way in
1280x768 (two rows between, the depth picture at 320x180 in pieces of 320x45 from row 722).

THE START SCREEN is a film of its own, a very short one: every angle of the lamp, in the order the
page can use them soonest (straight down, then every eighth, every fourth, the rest), each drawn from
the ones before it. The page decodes them all once and keeps them.

THE WORK IS KEPT (--work, by default a folder beside the frames): the film is encoded in parts of
19.2 seconds, and a part whose frames and settings have not changed is not encoded again. Stop it
whenever you like and run the same command to carry on; render one shot again and only its part is redone.

A REST (components/story/timeline.ts, STOPS) lives in one of two ways. With a still, the film stands,
and a big screen shows the still in place of the video's picture. Without one the film drifts a
little, forward and back; how far is worked out here from the camera and the depth pictures: never
more than about 45 pixels in all, and not at all where the camera is quick (it would go in steps).

META (JSON, every key optional). Times are in film seconds; add P to a name to give them in screens
of scroll instead (mapP makes no sense; focusP, lampP, dustP, creepP, parallaxP do).
  map       [[P, t], ...]          screens of scroll to film seconds, both rising. Left out: the
                                   story's own pace, stretched over the film.
  focus     [[t, x, y], ...]       what must stay in view when the window is not 16:9 (0..1)
  lamp      [[t, k], ...]          how much the light in the reader's hand does (0 by day, 1 by night)
  dust      [[t, k], ...]          how much dust hangs in the air
  parallax  [[t, k], ...]          how far the picture gives under the pointer (1 = as designed)
  creep     [[t, k], ...]          how far the film drifts by itself while you read (1 = as far as it may, 0 = it stands)
  spots     [{part, keys: [[t, x0, y0, x1, y1], ...]}, ...]   parts you can point at (content/story.ts PARTS)
  paper     [P0, P1]               where the picture turns to the page's paper at the end
  depth     {near, far, curve}     what the depth picture means: metres at white and at black, "log", "inverse" or "linear"
  camera    [[t, x, y, z, qx, qy, qz, qw, fov], ...]   the camera, looking down its -Z, fov top to bottom in degrees
  up        "z" or "y"             which way is up for that camera (Blender: "z")
  ungrade   [y0 ... yn]            if the frames were given lifted shadows: the curve that takes them back (0..1, evenly spaced)
  door      {reach, focus, lamp}   the start screen: how far the lamp swings each way (degrees, 16); what must stay in
                                   view ([x, y]); where the lamp hangs: {pivot: [x, y, z], hang: metres of cable}, or its
                                   place on every picture ("track", see door_track). `camera`: from where it was drawn,
                                   {eye: [x, y, z], at: [x, y, z], across: degrees from side to side}, or a line of
                                   "camera" without its time (the first of them, if left out: right if they begin with
                                   the way in).
"""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FF_DIRS = [os.environ.get("FFMPEG_DIR", ""), "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin"]

W, H = 1920, 1080
CW, CH = 1920, 1152
DW, DH = 480, 270
GUARD = 4
ROWS = 68
FILM_LEN = 29.6


class Shape:
    """How one size of the film is laid out: the picture, the coded frame, the depth picture and how it is cut."""

    def __init__(self, tag, size, coded, depth, guard, rows, level):
        self.tag, self.size, self.coded, self.depth, self.guard, self.rows = tag, size, coded, depth, guard, rows
        self.level = level  # H.264's, and the names a browser knows the two codecs by at this size

    @property
    def y(self):
        """The row the depth starts at."""
        return self.size[1] + self.guard


FULL = Shape("", (W, H), (CW, CH), (DW, DH), GUARD, ROWS, {"h264": "avc1.64002a", "av1": "av01.0.09M.08", "at": "4.2"})
LIGHT = Shape("-720", (1280, 720), (1280, 768), (320, 180), 2, 45, {"h264": "avc1.640028", "av1": "av01.0.08M.08", "at": "4.0"})
STREAMS = {c + s.tag: (c, s) for s in (FULL, LIGHT) for c in ("h264", "av1")}

# --quiet sets this: below normal, so whatever else the machine is doing goes first.
QUIET = {}


def tool(name):
    exe = name + (".exe" if os.name == "nt" else "")
    for d in FF_DIRS:
        if d and (Path(d) / exe).exists():
            return str(Path(d) / exe)
    found = shutil.which(name)
    if not found:
        sys.exit(f"{name} not found: put it on the PATH or set FFMPEG_DIR")
    return found


def say(*a):
    print(*a, flush=True)


# ---- where the frames come from ------------------------------------------------------


def to_sixteen(full, lift=0):
    """
    To sixteen bits a colour, the shadows drawn apart on the way (see lift_curve). ffmpeg makes 65280 of an eight bit
    picture's 255, and takes that for white in its `lutrgb`; left so, all of the film comes out a little darker than its
    frames, and its white paper is not the page's. (`full`: the frames have sixteen bits themselves.)
    """
    gain = lambda k: f"colorchannelmixer=rr={k:.9f}:gg={k:.9f}:bb={k:.9f},"
    up = 65535 / 65280
    if lift <= 0:
        return "format=gbrp16le," + ("" if full else gain(up))
    e = f"maxval*(val/maxval)*(1+{lift}*pow(1-val/maxval,3))"
    return "format=gbrp16le," + (gain(1 / up) if full else "") + f"lutrgb=r='{e}':g='{e}':b='{e}'," + gain(up)


# What a picture may be kept as (everything here is read by ffmpeg; sixteen bits stay sixteen).
KINDS = (".png", ".jxl", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".exr")


class Source:
    """A folder of numbered pictures, or a video file, read from any frame."""

    def __init__(self, path, fps, first=0, count=None, depth=False, shape=16 / 9):
        self.path = Path(path)
        self.first = first
        self.files = None
        self.pattern = None
        if self.path.is_dir():
            files = self.numbered(self.path, depth)
            if not files:
                sys.exit(f"no numbered {'depth ' if depth else ''}pictures in {self.path}")
            nums = [n for n, _ in files]
            files = [f for _, f in files]
            self.files = files
            step = nums[1] - nums[0] if len(nums) > 1 else 1
            gaps = [n for i, n in enumerate(nums) if n != nums[0] + i * step]
            if gaps:
                sys.exit(f"{self.path}: the numbers go up by {step}, but not at {gaps[0]} ({len(files)} pictures from {nums[0]}). Nothing encoded.")
            stem = files[0].name
            digits = re.search(r"(\d+)(?=\D*$)", files[0].stem).group(1)
            head, tail = stem.rsplit(digits, 1)
            if step == 1 and all(f.name == f"{head}{n:0{len(digits)}d}{tail}" for n, f in zip(nums, files)):
                self.pattern = str(self.path / f"{head.replace('%', '%%')}%0{len(digits)}d{tail.replace('%', '%%')}")
            self.n0 = nums[0]
            total = len(files)
            seen = self.look(files[0])
            own = None
        else:
            if not self.path.exists():
                sys.exit(f"{self.path} is not there")
            seen = self.look(self.path, count=True)
            total = int(seen["nb_read_packets"])
            up, down = map(int, seen["r_frame_rate"].split("/"))
            own = up / max(1, down)
        self.fps = fps or own or 60
        self.fps = int(self.fps) if self.fps == int(self.fps) else self.fps
        self.size = (int(seen["width"]), int(seen["height"]))
        self.full = self.deep(seen)
        if abs(self.size[0] / self.size[1] - shape) > 0.012:
            sys.exit(f"{self.path}: {self.size[0]}x{self.size[1]} is the wrong shape")
        self.count = min(total - first, count) if count else total - first

    @staticmethod
    def numbered(folder, depth):
        """
        The folder's pictures by number. Depth may lie beside the frames, as <number>.z.png; and the way in's pictures may
        too (n04000: so many milliseconds before the film): where there are names that are nothing but a number, only those count.
        """
        found = {False: [], True: []}
        for f in folder.iterdir():
            m = re.fullmatch(r"(.*?)(\d+)(\.z)?", f.stem)
            if m and f.suffix.lower() in KINDS:
                found[m.group(3) is not None].append((int(m.group(2)), m.group(1), f))
        some = (found[True] or found[False]) if depth else found[False]
        return sorted((n, f) for n, _, f in [x for x in some if not x[1]] or some)

    @staticmethod
    def listing(files, fps, shape=16 / 9):
        """A source made of just these files, in this order."""
        s = Source.__new__(Source)
        s.path, s.first, s.files, s.pattern, s.fps, s.count = files[0].parent, 0, files, None, fps, len(files)
        seen = Source.look(files[0])
        s.size = (int(seen["width"]), int(seen["height"]))
        s.full = Source.deep(seen)
        if abs(s.size[0] / s.size[1] - shape) > 0.012:
            sys.exit(f"{files[0]}: {s.size[0]}x{s.size[1]} is the wrong shape")
        return s

    @staticmethod
    def deep(seen):
        return bool(re.match(r"(rgb|bgr|rgba|bgra|gbrp|gbrap)(48|64|16)(le|be)$", seen["pix_fmt"]))

    @staticmethod
    def look(path, count=False):
        """What ffmpeg says of a file."""
        what = "width,height,r_frame_rate,pix_fmt" + (",nb_read_packets" if count else "")
        r = subprocess.run([tool("ffprobe"), "-v", "error", *(["-count_packets"] if count else []), "-select_streams", "v:0", "-show_entries", f"stream={what}", "-of", "json", str(path)],
                           capture_output=True, text=True)
        got = json.loads(r.stdout or "{}").get("streams")
        if not got:
            sys.exit(f"{path} can't be read: {r.stderr.strip()[-300:]}")
        return got[0]

    def args(self, a, n):
        """ffmpeg's input for frames a .. a+n-1."""
        a += self.first
        if self.pattern:
            return ["-framerate", str(self.fps), "-start_number", str(self.n0 + a), "-i", self.pattern]
        if self.files:
            return self.listed(self.files[a : a + n])
        seek = ["-ss", f"{(a - 0.5) / self.fps:.6f}"] if a else []
        return [*seek, "-i", str(self.path)]

    def listed(self, files):
        """ffmpeg's input for just these pictures."""
        lst = Path(tempfile.mkdtemp(prefix="film-")) / "list.txt"
        lst.write_text("".join(f"file '{f.as_posix()}'\nduration {1 / self.fps:.9f}\n" for f in files), encoding="utf-8")
        return ["-f", "concat", "-safe", "0", "-i", str(lst)]

    def stamp(self, a, n):
        """What these frames are, for the cache: names, sizes and dates."""
        a += self.first
        if self.files:
            h = hashlib.sha1()
            for f in self.files[a : a + n]:
                s = f.stat()
                h.update(f"{f.name}|{s.st_size}|{s.st_mtime_ns}\n".encode())
            return h.hexdigest()
        s = self.path.stat()
        return f"{self.path.name}|{s.st_size}|{s.st_mtime_ns}|{a}|{n}"


def way_in(folder, fps, own=None, depth=False):
    """The pictures of the way in, the first one first, as many a second as the film has."""
    early, plain = [], []
    all_ = [(m, f) for f in Path(folder).iterdir() if (m := re.fullmatch(r"(n?)(\d+)(\.z)?", f.stem)) and f.suffix.lower() in KINDS]
    # (A folder may hold the pictures and their depth: then it is the depth that is asked for, or the pictures.)
    deep = depth and any(m.group(3) for m, _ in all_)
    for m, f in all_:
        if bool(m.group(3)) == deep:
            (early if m.group(1) else plain).append((int(m.group(2)), f))
    if early:  # (named by the milliseconds before the film begins; what is not before it is the film's)
        early.sort(reverse=True)
        steps = sorted(a[0] - b[0] for a, b in zip(early, early[1:]))
        if steps[-1] - steps[0] > 1:
            sys.exit(f"{folder}: the pictures are {steps[0]} to {steps[-1]} ms apart: one is missing")
        rate = round((len(early) - 1) * 1000 / (early[0][0] - early[-1][0]))
        files = [f for _, f in early]
    else:
        plain.sort()
        files = [f for _, f in plain]
        rate = own or fps
    if not files:
        sys.exit(f"no numbered pictures in {folder}")
    k = rate / fps
    if abs(k - round(k)) > 1e-6 and abs(1 / k - round(1 / k)) > 1e-6:
        sys.exit(f"{folder}: {rate} pictures a second don't go into a film of {fps}")
    return [files[int(i * k + 1e-6)] for i in range(int(len(files) / k + 1e-6))]


# ---- the coded frame -----------------------------------------------------------------


def lift_curve(k, x):
    """Shadows drawn apart before the encoder sees them: steep at black, gone by the middle."""
    return x * (1 + k * (1 - x) ** 3)


def numbers(src, size, k=0):
    """Picture `k` of a source as numbers, 0..1, height x width x red, green and blue."""
    import numpy as np

    w, h = size
    fit = "" if src.size == (w, h) else f"zscale=w={w}:h={h}:filter=spline36,"
    r = subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", *src.args(k, 1), "-frames:v", "1", "-vf", f"{to_sixteen(src.full)}{fit}format=gbrp16le", "-f", "rawvideo", "-"], capture_output=True, **QUIET)
    if len(r.stdout) != w * h * 6:
        sys.exit(f"{src.path}: picture {k} can't be read: {r.stderr.decode(errors='replace')[-300:]}")
    g, b, r = np.frombuffer(r.stdout, "<u2").reshape(3, h, w).astype(np.float32) / 65535
    return np.stack([r, g, b], -1)


def avif(a, crf, dst, speed=3):
    """
    One picture (numbers) as an AVIF. Its light and its colour are worked out here, exact on the average and
    dithered: the libraries that take red, green and blue round the colour down, half a step in all of it, and
    then a still is not quite the colour of the film it lies on.
    """
    import numpy as np

    h, w = a.shape[:2]
    k = np.array([0.2126, 0.7152, 0.0722], np.float32)
    half = a.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3))
    y, y2 = a @ k, half @ k
    rng = np.random.default_rng(1)
    def eight(p):
        return np.uint8(np.clip(np.floor(p * 255 + 0.5 + (rng.random(p.shape, np.float32) - rng.random(p.shape, np.float32)) / 2), 0, 255)).tobytes()
    raw = eight(y) + eight((half[..., 2] - y2) / 1.8556 + 128 / 255) + eight((half[..., 0] - y2) / 1.5748 + 128 / 255)
    kind = ["-pix_fmt", "yuv420p", "-color_range", "pc", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1"]
    tmp = dst.with_name(dst.name + ".part")
    r = subprocess.run([tool("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", *kind, "-s", f"{w}x{h}", "-i", "-", "-frames:v", "1", "-c:v", "libaom-av1", "-still-picture", "1",
                        "-crf", str(crf), "-b:v", "0", "-cpu-used", str(speed), "-aom-params", "tune=ssim:enable-chroma-deltaq=0", *kind, "-f", "avif", str(tmp)], input=raw, capture_output=True, **QUIET)
    if r.returncode:
        sys.exit(f"ffmpeg failed on {dst.name}:\n{r.stderr.decode(errors='replace')[-2000:]}")
    tmp.replace(dst)


def ungrade_of(k, n=129):
    """The way back, evenly sampled."""
    out = []
    for i in range(n):
        y = i / (n - 1)
        a, b = 0.0, 1.0
        for _ in range(50):
            m = (a + b) / 2
            if lift_curve(k, m) < y:
                a = m
            else:
                b = m
        out.append(round((a + b) / 2, 5))
    return out


def picture_chain(src, full, lift, size=(W, H), curve=None):
    """The picture, in BT.709 studio range, dithered on the way to eight bits."""
    lut = to_sixteen(full, lift)
    if curve:  # the frames' own ungrade, as a list
        pts = " ".join(f"{i / (len(curve) - 1):.5f}/{y:.5f}" for i, y in enumerate(curve))
        lut += f"curves=all='{pts}',"
    return (
        f"{src}{lut}zscale=w={size[0]}:h={size[1]}:filter=spline36:matrixin=gbr:rangein=full:primariesin=709:transferin=709"
        f":matrix=709:range=limited:primaries=709:transfer=709:dither=error_diffusion,format=yuv420p,setsar=1"
    )


def coded_graph(shape, full, has_depth, lift, dilate, soften, rim=True):
    """
    Picture on top, the depth in four pieces underneath. What an encoder spills across the edge between
    them must not reach a piece (it would be a line right across the picture's middle): so each piece's
    own first and last rows are repeated above and below it (`rim`; else the picture is mirrored there).
    """
    (w, h), (cw, ch), (dw, dh) = shape.size, shape.coded, shape.depth
    rim = rim and has_depth
    room = ch - (h if rim else shape.y)
    g = [picture_chain("[0:v]", full, lift, shape.size) + ("[p]" if rim else ",split=2[p][q]")]
    if not rim:
        g.append(f"[q]crop={w}:{shape.guard}:0:{h - shape.guard},vflip[guard]")
    if has_depth:
        # What is near is given a little more ground than it has (the picture slides there), then
        # everything is softened, so the encoder has nothing hard to ring on.
        d = [f"[1:v]format=gray,scale={DW}:{DH}:flags=area"]
        d += ["dilation"] * dilate
        if soften > 0:
            d.append(f"gblur=sigma={soften}")
        if (dw, dh) != (DW, DH):
            d.append(f"scale={dw}:{dh}:flags=area")
        g.append(",".join(d) + ",split=4[d0][d1][d2][d3]")
        for i in range(4):
            rows = min(shape.rows, dh - i * shape.rows)
            pad = f",pad={dw}:{room}:0:0:black" if rows < room else ""
            if rim:
                pad = f",pad={dw}:{room}:0:{shape.guard}:black,fillborders=top={shape.guard}:bottom={room - shape.guard - rows}:mode=smear"
            g.append(f"[d{i}]crop={dw}:{rows}:0:{i * shape.rows}{pad}[s{i}]")
        g.append("[s0][s1][s2][s3]hstack=4,scale=in_range=pc:out_range=tv,format=yuv420p,setsar=1[depth]")
    else:
        g.append(f"color=black:s={cw}x{room}:r=60,format=yuv420p,setsar=1[depth]")
    g.append(("[p][depth]vstack=2" if rim else "[p][guard][depth]vstack=3") + ":shortest=1[out]")
    return ";".join(g)


BT709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def codec_args(codec, crf, gop, preset, level="4.2"):
    if codec == "h264" and preset == "quick":
        x = f"aud=1:repeat-headers=1:keyint={gop}:min-keyint={gop}:scenecut=0:open-gop=0:bframes=0:aq-mode=3:aq-strength=1.0"
        return ["-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", level, "-crf", str(crf), "-x264-params", x, *BT709, "-f", "h264"]
    if codec == "h264":
        # Every key frame carries its own headers (repeat-headers) and every picture starts with a
        # delimiter (aud), so the stream can be entered anywhere and cut apart without a parser.
        x = (
            f"aud=1:repeat-headers=1:keyint={gop}:min-keyint={gop}:scenecut=0:open-gop=0:bframes=0:ref=3"
            ":aq-mode=3:aq-strength=1.0:psy-rd=0.9,0.0:deblock=-1,-1:rc-lookahead=48:me=umh:subme=9:trellis=2"
        )
        return ["-c:v", "libx264", "-preset", preset or "slower", "-profile:v", "high", "-level", level, "-crf", str(crf), "-x264-params", x, *BT709, "-f", "h264"]
    p = (
        "tune=0:irefresh-type=2:scd=0:enable-overlays=0:film-grain=0:tile-columns=1"
        ":enable-variance-boost=1:variance-boost-strength=2:luminance-qp-bias=12:enable-qm=1:qm-min=6:lp=4"
    )
    return ["-c:v", "libsvtav1", "-preset", preset or "4", "-crf", str(crf), "-g", str(gop), "-svtav1-params", p, *BT709, "-f", "ivf"]


def door_args(codec, crf, n, quick, level):
    """The start screen's pictures: one key frame, and each of the others from those before it."""
    if codec == "h264":
        x = f"aud=1:repeat-headers=1:keyint={n}:min-keyint={n}:scenecut=0:bframes=0:ref=4:aq-mode=3:aq-strength=1.0:deblock=-1,-1:ipratio=1.2" + ("" if quick else ":me=umh:subme=9:trellis=2:psy-rd=0.9,0.0")
        return ["-c:v", "libx264", "-preset", "medium" if quick else "slower", "-profile:v", "high", "-level", level, "-crf", str(crf), "-x264-params", x, *BT709, "-f", "h264"]
    p = "tune=0:pred-struct=1:scd=0:enable-overlays=0:film-grain=0:enable-variance-boost=1:variance-boost-strength=2:luminance-qp-bias=12:lp=4"
    return ["-c:v", "libsvtav1", "-preset", "8" if quick else "3", "-crf", str(crf), "-g", str(n), "-svtav1-params", p, *BT709, "-f", "ivf"]


SUFFIX = {"h264": "h264", "av1": "ivf"}


# ---- streams, cut into the frames a decoder is fed -------------------------------------


def split_h264(data):
    """Annex B with delimiters: [(offset, size, key)] of every picture."""
    marks = [m.start() for m in re.finditer(rb"\x00\x00\x00\x01\x09", data)]
    if not marks:
        sys.exit("the H.264 has no delimiters")
    out = []
    for i, o in enumerate(marks):
        e = marks[i + 1] if i + 1 < len(marks) else len(data)
        key = re.search(rb"\x00\x00\x01[\x65\x45\x25]", data[o:e]) is not None
        out.append((o, e - o, key))
    return out


def split_ivf(data):
    head = struct.unpack_from("<H", data, 6)[0]
    out = []
    o = head
    while o + 12 <= len(data):
        size = struct.unpack_from("<I", data, o)[0]
        p, end, key = o + 12, o + 12 + size, False
        while p < end:
            h = data[p]
            kind, ext, sized = (h >> 3) & 15, h & 4, h & 2
            p += 2 if ext else 1
            n = end - p
            if sized:
                n = k = 0
                while True:
                    b = data[p]
                    p += 1
                    n |= (b & 127) << k
                    k += 7
                    if not b & 128:
                        break
            if kind == 1:
                key = True
                break
            p += n
        out.append((o + 12, size, key))
        o = end
    return out


SPLIT = {"h264": split_h264, "av1": split_ivf}


# ---- the job ---------------------------------------------------------------------------


class Road:
    """Screens of scroll to seconds of film, exactly as the page has it (components/story/film/curve.ts, road)."""

    def __init__(self, keys, reach=0.15):
        n = len(keys)
        run = [b[0] - a[0] for a, b in zip(keys, keys[1:])]
        slope = [(b[1] - a[1]) / r for a, b, r in zip(keys, keys[1:], run)]
        q = [(*keys[0], slope[0])]
        for i in range(1, n - 1):
            r = min(reach, run[i - 1] / 4, run[i] / 4)
            q += [(keys[i][0] - r, keys[i][1] - r * slope[i - 1], slope[i - 1]), (keys[i][0] + r, keys[i][1] + r * slope[i], slope[i])]
        self.q = [*q, (*keys[-1], slope[-1])]

    def at(self, P):
        q = self.q
        if P <= q[0][0]:
            return q[0][1]
        for (x0, y0, m0), (x1, y1, m1) in zip(q, q[1:]):
            if P <= x1:
                h = x1 - x0
                t = (P - x0) / h
                u = 1 - t
                return u * u * (1 + 2 * t) * y0 + t * u * u * h * m0 + t * t * (3 - 2 * t) * y1 - t * t * u * h * m1
        return q[-1][1]

    def back(self, t):
        a, b = self.q[0][0], self.q[-1][0]
        for _ in range(50):
            c = (a + b) / 2
            a, b = (c, b) if self.at(c) < t else (a, c)
        return (a + b) / 2


class Moves:
    """
    How the picture moves, in pixels of one 1920 wide: from where the film's camera is and how far everything is from it.
    (What moves in the hall by itself is not in it.)
    """

    def __init__(self, camera, depth, source):
        import numpy as np

        self.np, self.source = np, source
        self.cam = np.array(camera, float)
        self.near, self.far, self.curve = depth.get("near", 1.5), depth.get("far", 60), depth.get("curve", "log")
        self.z = {}
        if not source.files:  # (a video file: all of it once, small)
            cmd = [tool("ffmpeg"), "-hide_banner", "-loglevel", "error", *source.args(0, source.count), "-vf", "scale=96:54:flags=area,format=gray", "-f", "rawvideo", "-"]
            raw = np.frombuffer(subprocess.run(cmd, capture_output=True, **QUIET).stdout, np.uint8)
            self.z = {i: z for i, z in enumerate(raw.reshape(-1, 54, 96))}

    def away(self, t):
        """How far everything is, 96 x 54, in metres."""
        np = self.np
        k = min(self.source.count - 1, max(0, round(t * self.source.fps)))
        if k not in self.z:
            from PIL import Image

            self.z[k] = np.asarray(Image.open(self.source.files[self.source.first + k]).convert("L").resize((96, 54), Image.BOX))
        e = self.z[k].astype(float) / 255
        n, f = self.near, self.far
        return f * (n / f) ** e if self.curve == "log" else 1 / (1 / f + (1 / n - 1 / f) * e) if self.curve == "inverse" else f + (n - f) * e

    def pose(self, t):
        np, c = self.np, self.cam
        i = min(len(c) - 2, max(0, int(np.searchsorted(c[:, 0], t, "right")) - 1))
        f = min(1, max(0, (t - c[i, 0]) / (c[i + 1, 0] - c[i, 0])))
        a, b = c[i, 1:], c[i + 1, 1:].copy()
        if a[3:7] @ b[3:7] < 0:
            b[3:7] *= -1
        p = a + (b - a) * f
        x, y, z, w = p[3:7] / np.linalg.norm(p[3:7])
        turn = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        return p[:3], turn, 0.5 / math.tan(math.radians(p[7]) / 2)

    def shift(self, t, to):
        """What is seen at `t`: how far it has gone by `to` (half of the picture has moved less than the first number, three quarters less than the second)."""
        np = self.np
        away = self.away(t)
        v, u = np.mgrid[0:54, 0:96]
        u, v = (u + 0.5) / 96, (v + 0.5) / 54
        (p0, r0, f0), (p1, r1, f1) = self.pose(t), self.pose(to)
        X = np.stack([(u - 0.5) * (W / H) / f0 * away, (0.5 - v) / f0 * away, -away], -1)
        Y = (X @ r0.T + p0 - p1) @ r1
        z = np.maximum(1e-3, -Y[..., 2])
        px = np.hypot((0.5 + Y[..., 0] / z * f1 / (W / H) - u) * W, (0.5 - Y[..., 1] / z * f1 - v) * H)
        return float(np.median(px)), float(np.percentile(px, 75))

    def pace(self, t):
        """Pixels a second, just there."""
        a, b = self.shift(t, t - 0.03), self.shift(t, t + 0.03)
        return (a[0] + b[0]) / 0.06, (a[1] + b[1]) / 0.06

    def room(self, t, fps, reach=0.5, most=45, step=1.2):
        """How much of the drift this moment bears (0..1): `most` pixels in all; nothing where one picture is more than `step` from the next."""
        if self.pace(t)[1] / fps > step:
            return 0.0
        lo, hi = 0.0, 1.0
        far = lambda k: self.shift(t, t - reach * k)[1] + self.shift(t, t + reach * k)[1]
        if far(1.0) <= most:
            return 1.0
        for _ in range(7):
            k = (lo + hi) / 2
            lo, hi = (k, hi) if far(k) <= most else (lo, k)
        return round(lo, 3)


def timeline():
    """Where the film comes to rest, and when each card stands, from the page's own timeline."""
    src = (ROOT / "components" / "story" / "timeline.ts").read_text(encoding="utf-8")
    num = r"(\d+(?:\.\d+)?)"
    stops = src[src.index("const STOPS") : src.index("export const RESTS")]
    rests = [float(p) for p, _ in re.findall(rf"\[{num}, {num}\]", stops)]
    cards = [(m[0], m[1], float(m[2]), float(m[3])) for m in re.findall(rf'id: "([\w-]+)", part: "(\w+)", in: {num}, out: {num}', src)]
    return rests, cards


class Leg:
    """A run of the film out of one source: `at` is its first picture's place in the whole."""

    def __init__(self, pic, dep, at):
        self.pic, self.dep, self.at, self.n = pic, dep, at, pic.count


class Job:
    def __init__(self, a):
        self.a = a
        self.pic = Source(a.frames, a.fps, a.start, a.count, shape=CW / CH if a.coded else 16 / 9)
        self.fps = a.fps = self.pic.fps
        if not a.depth and not a.coded and self.pic.files and next(self.pic.path.glob("*.z.*"), None):
            a.depth = a.frames
        self.dep = Source(a.depth, a.fps, a.start, a.count, depth=True) if a.depth else None
        self.n = self.pic.count
        if self.dep and self.dep.count < self.n:
            sys.exit(f"{self.dep.count} depth pictures for {self.n} frames")
        self.meta = json.loads(Path(a.meta).read_text(encoding="utf-8")) if a.meta else {}
        self.out = Path(a.out)
        self.files = self.out / "film"
        base = self.pic.path if self.pic.path.is_dir() else self.pic.path.with_suffix("")
        self.work = Path(a.work) if a.work else base.parent / (base.name + ".encoded")
        self.work.mkdir(parents=True, exist_ok=True)
        self.files.mkdir(parents=True, exist_ok=True)
        self.kept = set()
        self.moves = None
        self.lift = 0 if self.meta.get("ungrade") else a.lift
        self.seconds = self.n / self.fps
        # Fewer frames a second cost less for the same picture (but not in proportion: more changes from one to the next).
        self.weight = self.seconds / 160 * min(1, self.fps / 60) ** 0.5
        # The way in comes before the film's first frame, in the same stream: from the one to the other there is no seam.
        self.lead = self.way = 0
        self.legs = []
        if a.way:
            files = way_in(a.way, self.fps, a.way_fps)
            # (Any length will do: its first picture stands before it until the groups of the film's own come out even. Nobody sees that.)
            self.way = len(files)
            pad = -self.way % math.lcm(a.gop_h264, a.gop_av1)
            files = [files[0]] * pad + files
            self.lead = len(files)
            deep = way_in(a.way_depth, self.fps, a.way_fps, depth=True) if a.way_depth else None
            if deep and len(deep) != self.way:
                sys.exit(f"{len(deep)} depth pictures for the {self.way} of the way in")
            dep = Source.listing([deep[0]] * pad + deep, self.fps) if deep else None
            self.legs.append(Leg(Source.listing(files, self.fps), dep, 0))
        self.legs.append(Leg(self.pic, self.dep, self.lead))
        self.all = self.lead + self.n

    # one encode of a stretch (`a`: counted from its leg's first picture), from the cache if it is there
    def stretch(self, codec, shape, crf, leg, a, n, preset=None, tag="part"):
        gop = self.a.gop_h264 if codec == "h264" else self.a.gop_av1
        if self.a.coded:
            graph = None
        else:
            graph = coded_graph(shape, leg.pic.full, leg.dep is not None, self.lift, self.a.dilate, self.a.soften, rim=not self.a.quick)
        cargs = codec_args(codec, crf, gop, preset, shape.level["at"])
        key = hashlib.sha1(json.dumps([leg.pic.stamp(a, n), leg.dep.stamp(a, n) if leg.dep else "", graph, cargs, n]).encode()).hexdigest()[:16]
        dst = self.work / f"{'way' if leg.pic is not self.pic else tag}-{codec}{shape.tag}-{a:06d}-{key}.{SUFFIX[codec]}"
        if dst.exists():
            return dst, 0
        tmp = dst.with_name(dst.name + ".part")
        cmd = [tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *leg.pic.args(a, n)]
        if graph and leg.dep:
            cmd += leg.dep.args(a, n)
        if graph:
            cmd += ["-filter_complex", graph, "-map", "[out]"]
        else:
            cmd += ["-map", "0:v", "-pix_fmt", "yuv420p"]
        cmd += ["-frames:v", str(n), "-fps_mode", "passthrough", *cargs, str(tmp)]
        t = time.time()
        env = {**os.environ, "SVT_LOG": "1"}
        r = subprocess.run(cmd, capture_output=True, text=True, env=env, **QUIET)
        if r.returncode:
            sys.exit(f"ffmpeg failed on frames {a} to {a + n}:\n{r.stderr[-3000:]}")
        got = len(SPLIT[codec](tmp.read_bytes()))
        if got != n:
            sys.exit(f"{codec}: {got} pictures came out of {n} (frames {a} to {a + n})\n{r.stderr[-2000:]}")
        tmp.replace(dst)
        return dst, time.time() - t

    def fit(self, codec, shape, mb):
        """The quality that brings the whole film to about `mb` megabytes, found on a tenth of it."""
        gop = self.a.gop_h264 if codec == "h264" else self.a.gop_av1
        run = gop * 4
        k = max(1, min(12, self.n // (run * 3)))
        at = [int((i + 0.5) / k * (self.n - run) / gop) * gop for i in range(k)]
        lo, hi, start = (17, 34, 26) if codec == "h264" else (24, 60, 42)
        what = codec + shape.tag
        seen = {}

        def size(crf):
            if crf not in seen:
                b = 0
                for a in at:
                    f, _ = self.stretch(codec, shape, crf, self.legs[-1], a, run, preset="medium" if codec == "h264" else "6", tag="try")
                    b += f.stat().st_size
                seen[crf] = b / (run * k) * self.n / 1e6
                say(f"  {what} at quality {crf}: about {seen[crf]:.0f} MB for the film")
            return seen[crf]

        crf = start
        for _ in range(4):
            s = size(crf)
            if len(seen) == 1:
                step = round(math.log(s / mb) / (0.115 if codec == "h264" else 0.062))
            else:
                (c0, s0), (c1, s1) = sorted(seen.items())[:2] if len(seen) == 2 else sorted(seen.items(), key=lambda q: abs(q[1] - mb))[:2]
                slope = (math.log(s1) - math.log(s0)) / (c1 - c0)
                step = round((math.log(mb) - math.log(s)) / slope) if slope else 0
            nxt = max(lo, min(hi, crf + step))
            if nxt in seen:
                break
            crf = nxt
        best = min(seen, key=lambda c: abs(math.log(seen[c] / mb)))
        say(f"  {what}: quality {best}")
        return best

    def name(self, stem, ext, data):
        """A file named by what is in it."""
        f = f"{stem}-{hashlib.sha1(data).hexdigest()[:10]}.{ext}"
        p = self.files / f
        if not p.exists() or p.stat().st_size != len(data):
            p.write_bytes(data)
        self.kept.add(f)
        return f"film/{f}"

    def stream(self, name):
        a = self.a
        codec, shape = STREAMS[name]
        gop = a.gop_h264 if codec == "h264" else a.gop_av1
        opt = codec + ("_720" if shape is LIGHT else "")
        crf = getattr(a, opt)
        say(f"{name}:")
        if crf is None:
            crf = self.fit(codec, shape, getattr(a, opt + "_mb") * self.weight)
        # Parts end on whole groups for either stream: 19.2 seconds is 48 groups of 24, 36 of 32.
        part = 1152 if gop in (12, 16, 24, 32, 36, 48) else gop * 40
        preset = "quick" if a.quick else None
        if a.jobs > 1:
            part = gop * 20
        parts = [(leg, p0, min(part, leg.n - p0)) for leg in self.legs for p0 in range(0, leg.n, part)]
        if a.jobs > 1:
            with ThreadPoolExecutor(a.jobs) as pool:
                for i, _ in enumerate(pool.map(lambda q: self.stretch(codec, shape, crf, *q, preset), parts)):
                    say(f"  part {i + 1} of {len(parts)}")
        chunks, cur, first, total = [], [], 0, 0
        # (The lighter film is for thin lines: there a landing waits for every byte that comes before its picture, and so
        # does a film that changes over to it midway. A second of film in each, more or less.)
        target = a.chunk * (0.25 if shape is LIGHT else 1) * 1e6

        def close():
            nonlocal cur, first
            if not cur:
                return
            head = struct.pack("<4sIII", b"NDF1", first, len(cur), 16 + 4 * len(cur))
            table = struct.pack(f"<{len(cur)}I", *[len(d) | (0x80000000 if k else 0) for d, k in cur])
            data = head + table + b"".join(d for d, _ in cur)
            chunks.append([self.name(f"{name}-{len(chunks):03d}", "bin", data), len(data), first])
            first += len(cur)
            cur = []

        for leg, p0, n in parts:
            f, took = self.stretch(codec, shape, crf, leg, p0, n, preset)
            data = f.read_bytes()
            for i, (o, s, key) in enumerate(SPLIT[codec](data)):
                if key != ((p0 + i) % gop == 0):
                    sys.exit(f"{name}: frame {leg.at + p0 + i} is {'a' if key else 'no'} key frame")
                # A new chunk on a key frame once this one is full (the first ones are shorter: a visit starts on them).
                full = target * min(1, 0.4 + 0.2 * len(chunks))
                if key and cur and sum(len(d) for d, _ in cur) + s > full:
                    close()
                cur.append((data[o : o + s], key))
                total += s
            say(f"  {(leg.at + p0 + n) / self.all * 100:5.1f}%  {total / 1e6:6.1f} MB" + (f"  ({n / took:.0f} frames a second)" if took else "  (kept)"))
        close()
        if first != self.all:
            sys.exit("frames went missing")
        out = {"name": name, "codec": shape.level[codec], "gop": gop, "crf": crf, "bytes": sum(c[1] for c in chunks)}
        if shape is not FULL:
            out |= {"size": shape.size, "coded": shape.coded, "depth": {"y": shape.y, "w": shape.depth[0], "h": shape.depth[1], "rows": shape.rows}}
        return {**out, "chunks": chunks}

    # the sheets of small pictures that stand in while the real ones are on their way
    def posters(self):
        from PIL import Image
        import io

        step, pw, ph, cols, rows = max(1, round(self.a.fps / 2)), 320, 180, 8, 5
        per = cols * rows
        n = (self.all + step - 1) // step
        sheets, sheet, k = [], None, 0

        def small():
            """One after another, through both legs."""
            for leg in self.legs:
                a = -leg.at % step
                lift = "[0:v]crop=1920:1080:0:0," if self.a.coded else "[0:v]"
                if leg.pic.files:
                    src = leg.pic.listed(leg.pic.files[leg.pic.first + a : leg.pic.first + leg.n : step])
                    lift += "settb=1/25,setpts=N,"
                else:
                    src = leg.pic.args(0, leg.n)
                    lift += f"select='eq(mod(n\\,{step})\\,{a})'," if a else f"select='not(mod(n\\,{step}))',"
                m = (leg.n - a + step - 1) // step
                cmd = [tool("ffmpeg"), "-hide_banner", "-loglevel", "error", *src, "-frames:v", str(m), "-filter_complex",
                       f"{lift}{self.grade_only()}scale={pw}:{ph}:flags=area,format=rgb24[out]", "-map", "[out]", "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
                p = subprocess.Popen(cmd, stdout=subprocess.PIPE, **QUIET)
                while len(b := p.stdout.read(pw * ph * 3)) == pw * ph * 3:
                    yield b
                p.wait()

        def done():
            buf = io.BytesIO()
            sheet.save(buf, "AVIF", quality=self.a.poster_quality, speed=4, subsampling="4:2:0")
            sheets.append(self.name(f"sheet-{len(sheets):02d}", "avif", buf.getvalue()))

        for b in small():
            if k % per == 0:
                sheet = Image.new("RGB", (cols * pw, rows * ph))
            sheet.paste(Image.frombytes("RGB", (pw, ph), b), ((k % per) % cols * pw, (k % per) // cols * ph))
            k += 1
            if k % per == 0:
                done()
        if k % per:
            done()
        if k != n:
            sys.exit(f"{k} small pictures of {n}")
        size = sum((self.out / s).stat().st_size for s in sheets)
        say(f"posters: {k} in {len(sheets)} sheets, {size / 1e6:.2f} MB")
        return {"step": step, "w": pw, "h": ph, "cols": cols, "rows": rows, "count": k, "sheets": sheets}

    def grade_only(self):
        """The lift alone (the sheets are shown through the same curve back as the film)."""
        if self.lift <= 0 or self.a.coded:
            return ""
        return to_sixteen(self.pic.full, self.lift)

    # for browsers that can only play a video: the picture alone, finished, in one file
    def tape(self):
        w, h = 1280, 720
        ung = self.meta.get("ungrade")
        crop = "crop=1920:1080:0:0," if self.a.coded else ""
        legs = self.legs
        if len(legs) == 1:
            graph = picture_chain(f"[0:v]{crop}", legs[0].pic.full, 0, (w, h), ung) + "[out]"
        else:
            graph = ";".join(picture_chain(f"[{i}:v]{crop}", legs[i].pic.full, 0, (w, h), ung) + f",settb=1/60000,setpts=N*{60000 / self.fps:g}[l{i}]" for i in range(2))
            graph += f";[l0][l1]concat=n=2:v=1:a=0,settb=1/60000,setpts=N*{60000 / self.fps:g}[out]"
        args = ["-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", str(self.a.tape), "-x264-params",
                "keyint=30:min-keyint=30:scenecut=0:open-gop=0:bframes=0:ref=3:aq-mode=3:aq-strength=1.0", *BT709, "-movflags", "+faststart", "-video_track_timescale", "60000", "-f", "mp4"]
        key = hashlib.sha1(json.dumps([*(g.pic.stamp(0, g.n) for g in legs), graph, args, self.all]).encode()).hexdigest()[:16]
        dst = self.work / f"tape-{key}.mp4"
        if not dst.exists():
            tmp = dst.with_name(dst.name + ".part")
            r = subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *(x for g in legs for x in g.pic.args(0, g.n)), "-filter_complex", graph, "-map", "[out]",
                                "-frames:v", str(self.all), "-fps_mode", "passthrough", *args, str(tmp)], capture_output=True, text=True, **QUIET)
            if r.returncode:
                sys.exit(f"ffmpeg failed on the fallback:\n{r.stderr[-3000:]}")
            tmp.replace(dst)
        data = dst.read_bytes()
        say(f"fallback MP4: {len(data) / 1e6:.0f} MB")
        if len(data) > 95e6:
            say("  WARNING: over 95 MB, and GitHub takes no file over 100: raise --tape")
        return {"file": self.name("tape", "mp4", data), "bytes": len(data), "size": [w, h]}

    # ---- the start screen ------------------------------------------------------------------

    def door(self, names):
        """The lamp at every angle, as short streams of their own (one beside each of the film's); and the still."""
        a = self.a
        src = Source(a.door, 60)
        n = src.count
        if n % 2 == 0 or n < 3:
            sys.exit(f"{a.door}: {n} pictures; there must be a middle one")
        mid = n // 2
        order, ends = door_order(n)
        files = [src.files[src.first + i] for i in order]
        say(f"door: {n} pictures")
        self.still(files[0])
        streams = []
        for name in names:
            codec, shape = STREAMS[name]
            crf = getattr(a, f"door_{codec}") + (1 if a.quick else 0)
            graph = picture_chain("[0:v]", src.full, self.lift, shape.size) + "[out]"
            cargs = door_args(codec, crf, n, a.quick, shape.level["at"])
            pics = Source.listing(files, 60)
            key = hashlib.sha1(json.dumps([pics.stamp(0, n), graph, cargs]).encode()).hexdigest()[:16]
            dst = self.work / f"door-{name}-{key}.{SUFFIX[codec]}"
            if not dst.exists():
                tmp = dst.with_name(dst.name + ".part")
                r = subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *pics.listed(files), "-filter_complex", graph, "-map", "[out]",
                                    "-frames:v", str(n), "-fps_mode", "passthrough", *cargs, str(tmp)], capture_output=True, text=True, env={**os.environ, "SVT_LOG": "1"}, **QUIET)
                if r.returncode:
                    sys.exit(f"ffmpeg failed on the start screen:\n{r.stderr[-3000:]}")
                tmp.replace(dst)
            data = dst.read_bytes()
            units = SPLIT[codec](data)
            if len(units) != n or not units[0][2]:
                sys.exit(f"door-{name}: {len(units)} pictures came out of {n}")
            chunks, first = [], 0
            for end in ends:
                part = units[first:end]
                head = struct.pack("<4sIII", b"NDF1", first, len(part), 16 + 4 * len(part)) + struct.pack(f"<{len(part)}I", *[z | (0x80000000 if k else 0) for _, z, k in part])
                blob = head + b"".join(data[o : o + z] for o, z, _ in part)
                chunks.append([self.name(f"door-{name}-{len(chunks)}", "bin", blob), len(blob), first])
                first = end
            streams.append({"name": name, "codec": shape.level[codec], "gop": n, "crf": crf, "bytes": sum(c[1] for c in chunks), "size": shape.size, "coded": shape.size, "chunks": chunks})
            say(f"  {name}: {streams[-1]['bytes'] / 1e6:.2f} MB ({', '.join(f'{c[1] / 1e6:.2f}' for c in chunks)})")
        m = self.meta.get("door", {})
        out = {"count": n, "reach": m.get("reach", 16), "order": order, "focus": m.get("focus", [0.6, 0.42]), "streams": streams}
        track = m.get("track") or door_track(m.get("lamp"), m.get("camera") or (self.meta.get("camera") or [[0] * 9])[0][1:], n, out["reach"])
        if track:
            out["track"] = [[round(float(v), 5) for v in q] for q in track]
            say(f"  the lamp hangs at {track[mid][0]:.3f}, {track[mid][1]:.3f} on the middle picture, and swings from {track[0][0]:.3f} to {track[-1][0]:.3f}")
        else:
            say("  WARNING: no door.lamp in the meta: between two pictures the lamp will be seen twice")
        return out

    def still(self, file):
        """What is on the screen before any script runs. Under fixed names: the page itself says them."""
        from PIL import Image
        import numpy as np

        to = self.out / "door"
        to.mkdir(exist_ok=True)
        src = Source.listing([file], 60)
        sizes = []
        for name, w in (("1920.avif", 1920), ("1280.avif", 1280), ("1600.jpg", 1600)):
            a = np.clip(numbers(src, (w, w * 9 // 16)), 0, 1)
            if name.endswith("avif"):
                avif(a, self.a.door_still, to / name, 2)
            else:
                Image.fromarray(np.uint8(a * 255 + 0.5)).save(to / name, quality=84, optimize=True, progressive=True)
            sizes.append(f"{name} {(to / name).stat().st_size / 1024:.0f} KB")
        say(f"  still: {', '.join(sizes)}")

    # ---- the joins ---------------------------------------------------------------------------

    def small(self, src, k):
        """Picture `k` of a source, 960 x 540, as it was given."""
        import numpy as np

        r = subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", *src.args(k, 1), "-frames:v", "1", "-vf", "scale=960:540:flags=area,format=rgb24", "-f", "rawvideo", "-"], capture_output=True, **QUIET)
        if len(r.stdout) != 960 * 540 * 3:
            sys.exit(f"{src.path}: picture {k} can't be read: {r.stderr.decode(errors='replace')[-300:]}")
        return np.frombuffer(r.stdout, np.uint8).reshape(540, 960, 3).astype(np.float32)

    def joins(self):
        """From the lamp to the way in, and from that to the film: is it one picture on both sides?"""
        if not self.lead:
            return
        way = self.legs[0].pic
        say("joins:")
        said = lambda what, d, far, k, bad: say(f"  {what}: {d:.1f} of 255 apart, {far:.1f} px beside each other, {k:.2f} times as light" + (f"   WARNING: {bad}" if bad else ""))
        if self.a.door:
            lamps = Source.numbered(Path(self.a.door), False)
            d, far, k = alike(self.small(Source.listing([lamps[len(lamps) // 2][1]], self.fps), 0), self.small(way, 0))
            said("the lamp hanging straight, and the way in's first", d, far, k, "it will show as a jump (another light, grade or camera?)" if d > 1.5 or far > 1.5 or abs(k - 1) > 0.05 else "")
        # The step into the film should be like the one before it and the one after.
        a, b, c, e = self.small(way, self.lead - 2), self.small(way, self.lead - 1), self.small(self.pic, 0), self.small(self.pic, 1)
        (d0, f0, _), (d1, f1, k1), (d2, f2, _) = alike(a, b), alike(b, c), alike(c, e)
        most = 1.6 * max(f0, f2) + 1.5
        said(f"the way in's last, and the film's first (a step before it: {f0:.1f} px, after it: {f2:.1f})", d1, f1, k1, "it will show as a jump (another camera or light?)" if f1 > most or abs(k1 - 1) > 0.05 or d1 > 2 * max(d0, d2) + 0.8 else "")
        # (If the way in goes on to the film's own first moment, that picture is not used; it should be the same one.)
        last = next((f for f in way.path.iterdir() if re.fullmatch(r"0+", f.stem) and f.suffix.lower() in KINDS), None)
        if last and way.files[0].stem.startswith("n"):
            d, far, k = alike(self.small(Source.listing([last], self.fps), 0), c)
            said("the film's first, drawn with the way in and with the film", d, far, k, "they are not the same picture" if d > 1.5 or far > 1.5 or abs(k - 1) > 0.05 else "")

    # ---- the sharp stills ------------------------------------------------------------------

    def stills(self, rests):
        """For the places where the film comes to rest: the same picture, larger. Each is held against the film's own first."""
        from PIL import Image
        import io
        import numpy as np

        size = tuple(map(int, self.a.rest_size.split("x")))
        items, gone = [], []
        found = Source.numbered(Path(self.a.rest), False)
        if not found:
            sys.exit(f"--rest: no pictures in {self.a.rest}")
        say(f"stills: {len(found)}")

        for ms, file in found:
            P, k, at, _ = min(rests, key=lambda r: abs(r[2] - ms))
            if abs(at - ms) > 25:
                gone.append(f"{file.name} (the nearest rest is at {at})")
                continue
            s = file.stat()
            how = [file.name, s.st_size, s.st_mtime_ns, size, self.lift, self.a.rest_crf, 2]
            made = self.work / f"rest-{ms}-{hashlib.sha1(json.dumps(how).encode()).hexdigest()[:16]}.avif"
            if not made.exists():
                avif(lift_curve(self.lift, np.clip(numbers(Source.listing([file], 60), size), 0, 1)), self.a.rest_crf, made)
            data = made.read_bytes()
            # The same picture? (In the light only, a quarter of the size: how much they differ, and whether one lies beside the other.)
            light = np.array([0.2126, 0.7152, 0.0722], np.float32)
            a = lift_curve(self.lift, np.clip(numbers(self.pic, (960, 540), k), 0, 1)) @ light * 255
            b = np.asarray(Image.open(io.BytesIO(data)).convert("RGB").resize((960, 540), Image.BOX), np.float32) @ light
            off = beside(a, b)
            differ = float(np.abs(a - b).mean())
            wide = self.moves.pace(k / self.fps)[1] / self.fps if self.moves else 0
            items.append([self.lead + k, self.name(f"rest-{ms}", "avif", data), len(data), round(wide, 2)])
            say(f"  P {P:5.2f}  {ms:6d}  {len(data) / 1024:4.0f} KB   differs from the film's picture by {differ:.1f} of 255, lies {off:.1f} px beside it"
                + ("   WARNING: not the same picture (another moment, camera or grade?)" if differ > 3 or off > 1.5 else ""))
        for g in gone:
            say(f"  WARNING: {g}: left out")
        items.sort()
        return {"size": size, "items": items} if items else None

    # ---- the tracks ----------------------------------------------------------------------

    def map(self):
        """The film's time, as it goes to the page."""
        table = self.meta.get("map") or default_map((self.n - 1) / self.fps)
        table = [[float(p), float(t)] for p, t in table]
        for (p0, t0), (p1, t1) in zip(table, table[1:]):
            if p1 <= p0 or t1 < t0:
                sys.exit(f"map: it must rise ({[p0, t0]} then {[p1, t1]})")
        if table[-1][1] > self.seconds + 0.02:
            say(f"  WARNING: the map runs to {table[-1][1]:.2f} s and the film is {self.seconds:.2f} s long")
        return [[round(p, 4), round(min(t, self.seconds), 4)] for p, t in table]

    def rests(self, show=True):
        """
        Every place the film comes to rest: [P, its picture, milliseconds, how much of the drift it bears]; and a table
        of them to work from: when to draw its still, how quickly the camera goes there, and, where it is quick, whether
        there is a calmer moment close by with the same words on the same picture.
        """
        road = Road(self.map())
        stops, cards = timeline()
        cam, dep = self.meta.get("camera"), self.dep
        moves = Moves(cam, self.meta.get("depth", {}), dep) if cam and dep else None
        words = lambda P: [c[:2] for c in cards if c[2] <= P <= c[3]]
        out = []
        if show:
            say("rests: draw a still for one at its ms (<ms>.png), if it is to have one")
            say("      P     ms   picture" + ("    the camera, px a second   without a still it" if moves else "   (no camera or no depth: how they move isn't known)"))
        for P in stops:
            t = min(self.seconds - 1 / self.fps, road.at(P))
            k = min(self.n - 1, round(t * self.fps))
            ms = round(k / self.fps * 1000)
            if not moves:
                out.append([P, k, ms, None])
                if show:
                    say(f"  {P:5.2f} {ms:6d}   {k:7d}")
                continue
            half, most = moves.pace(t)
            room = moves.room(t, self.fps)
            out.append([P, k, ms, room])
            if not show:
                continue
            far = sum(moves.shift(t, t + d * 0.5 * room)[1] for d in (-1, 1))
            line = f"  {P:5.2f} {ms:6d}   {k:7d}   {half:7.0f} (much of it {most:.0f})".ljust(52) + (f"drifts {0.5 * room:.2f} s each way, {far:.0f} px in all" if room else "stands")
            if most / self.fps > 1.2:
                near = [(moves.pace(t + j / 30)[1], t + j / 30) for j in range(-12, 13) if 0 <= t + j / 30 <= self.seconds]
                calm, at = min(near)
                Q = road.back(at)
                if calm < 0.6 * most and words(Q) == words(P):
                    line += f"   calmer at P {Q:.2f} (t {at:.2f}, {at - t:+.2f} s): {calm:.0f} px a second, {moves.shift(t, at)[0]:.0f} px from this picture"
            say(line)
        self.moves = moves
        return out

    def tracks(self):
        m = self.meta
        table = self.map()
        to_t = Road(table).at
        out = {"map": table}

        night = [[0, 1], [16.3, 1], [16.9, 0], [20.94, 0], [21.2, 0.8], [21.6, 0.8], [21.84, 0]]
        defaults = {"focus": [[0, 0.5, 0.5]], "lamp": None, "dust": [[0, 1]], "parallax": [[0, 1]], "creep": [[0, 1]]}
        for k, d in defaults.items():
            keys = m.get(k)
            if keys is None and m.get(k + "P") is not None:
                keys = [[to_t(q[0]), *q[1:]] for q in m[k + "P"]]
            if keys is None:
                keys = [[to_t(p), v] for p, v in night] if d is None else d
            out[k] = [[round(float(v), 4) for v in q] for q in thin(sorted(keys))]
        rests = self.rests()
        if self.moves:
            # How far it may drift, all along the film (what the meta says, within what the picture bears).
            own = lambda t: next((a[1] + (b[1] - a[1]) * (t - a[0]) / max(1e-9, b[0] - a[0]) for a, b in zip(out["creep"], out["creep"][1:]) if a[0] <= t <= b[0]), out["creep"][0 if t < out["creep"][0][0] else -1][1])
            at = {i / 4: None for i in range(int(self.seconds * 4) + 1)} | {k / self.fps: r for _, k, _, r in rests}
            keys = [[t, own(t) * (self.moves.room(t, self.fps) if r is None else r)] for t, r in sorted(at.items())]
            out["creep"] = [[round(t, 3), round(k, 3)] for t, k in thin(keys, 0.01)]
        still = self.stills(rests) if self.a.rest else None
        if still:
            out["rest"] = still
        if m.get("spots"):
            out["spots"] = [{"part": s["part"], "keys": [[round(float(v), 4) for v in q] for q in thin(sorted(s["keys"]), 0.004)]} for s in m["spots"]]
        if m.get("counts"):
            two = lambda v: [round(float(x), 2) for x in v]
            out["counts"] = {k: [two(q) for q in sorted(v)] if k == "clock" else two(sorted(v)) for k, v in m["counts"].items()}
        out["paper"] = m.get("paper", [29.0, 29.48])
        return out

    def json(self, streams, posters, tape, door=None):
        a = self.a
        doc = {"v": 1, "id": "", "fps": a.fps, "frames": self.all, "size": [W, H], "coded": [CW, CH]}
        if self.lead:
            doc["lead"] = self.lead
            doc["way"] = self.way
            doc["deep"] = self.legs[0].dep is not None
        if self.dep or a.coded:
            d = self.meta.get("depth", {})
            doc["depth"] = {"y": H + GUARD if not a.coded else a.coded_y, "w": DW, "h": DH, "rows": ROWS, "near": d.get("near", 1.5), "far": d.get("far", 60), "curve": d.get("curve", "log")}
        doc.update(self.tracks())
        if self.meta.get("camera"):
            cam = self.meta["camera"]
            flat = b"".join(struct.pack("<9f", *map(float, k)) for k in cam)
            doc["camera"] = {"file": self.name("camera", "bin", flat), "keys": len(cam), "up": self.meta.get("up", "z")}
        ung = self.meta.get("ungrade") or (ungrade_of(self.lift) if self.lift > 0 and not a.coded else None)
        if ung:
            doc["ungrade"] = ung
        if posters:
            doc["posters"] = posters
        doc["streams"] = streams
        if door:
            doc["door"] = door
        if tape:
            doc["tape"] = tape
        doc["id"] = hashlib.sha1(json.dumps(doc, sort_keys=True).encode()).hexdigest()[:10]
        text = json.dumps(doc, separators=(",", ":"))
        (self.out / "film.json").write_text(text, encoding="utf-8")
        # Files no film uses any more (they can be made again from the parts that are kept).
        for f in self.files.iterdir():
            if f.name not in self.kept:
                f.unlink()
        say(f"film.json: {len(text) / 1024:.0f} KB, {self.n} frames, {self.seconds:.1f} s, id {doc['id']}" + (f", and the way in: {self.way}, {self.way / self.fps:.2f} s" if self.lead else ""))


def beside(a, b):
    """How far picture `b` lies beside picture `a`, in pixels of one 1920 wide (by the phase of their spectra)."""
    import numpy as np

    h, w = a.shape
    win = np.outer(np.hanning(h), np.hanning(w))
    edge = lambda p: np.hypot(*np.gradient(np.sqrt(p + 1))) * win
    f = np.fft.rfft2(edge(a)) * np.conj(np.fft.rfft2(edge(b)))
    c = np.fft.irfft2(f / np.maximum(np.abs(f), 1e-6 * np.abs(f).max()), s=(h, w))
    y, x = np.unravel_index(int(np.argmax(c)), c.shape)
    top = lambda l, m, r: 0.0 if l - 2 * m + r == 0 else 0.5 * (l - r) / (l - 2 * m + r)
    dy = y + top(c[y - 1, x], c[y, x], c[(y + 1) % h, x])
    dx = x + top(c[y, x - 1], c[y, x], c[y, (x + 1) % w])
    return math.hypot(dx - w if dx > w / 2 else dx, dy - h if dy > h / 2 else dy) * 1920 / w


def alike(a, b):
    """
    Two pictures (960 x 540, RGB) that should be one: how much they differ once the noise is out of them (of 255), how
    far the one lies beside the other (pixels of one 1920 wide), and how many times as light the second is in its shadows.
    """
    import numpy as np

    soft = lambda x: x[: 540 // 9 * 9].reshape(60, 9, 96, 10, 3).mean((1, 3))
    lin = lambda v: np.where(v <= 10.3, v / 3294.6, ((v / 255 + 0.055) / 1.055) ** 2.4)
    y = np.array([0.2126, 0.7152, 0.0722], np.float32)
    p, q = soft(a), soft(b)
    dark = p @ y < 60
    return float(np.abs(p - q).mean()), beside(a @ y, b @ y), float((lin(q[dark]) @ y).mean() / max(1e-6, (lin(p[dark]) @ y).mean())) if dark.any() else 1.0


def door_order(n):
    """The order the lamp's pictures come in (straight down; every eighth; every fourth; the rest; each from the middle outward), and where each of those ends."""
    mid = n // 2
    order, ends = [mid], []
    for step in (8, 4, 1):
        order += sorted((i for i in range(n) if (i - mid) % step == 0 and i not in order), key=lambda i: (abs(i - mid), i))
        ends.append(len(order))
    return order, ends


def look(eye, at, across):
    """A camera at `eye`, looking at `at` with the horizon level, `across` degrees wide: as one of the meta's lines, without the time."""

    def unit(v):
        d = math.sqrt(sum(q * q for q in v))
        return [q / d for q in v]

    cross = lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    f = unit([b - a for a, b in zip(eye, at)])
    r = unit(cross(f, [0, 0, 1]))
    u = cross(r, f)
    m = [[r[i], u[i], -f[i]] for i in range(3)]
    w = math.sqrt(max(1e-12, 1 + m[0][0] + m[1][1] + m[2][2])) / 2
    turn = [(m[2][1] - m[1][2]) / (4 * w), (m[0][2] - m[2][0]) / (4 * w), (m[1][0] - m[0][1]) / (4 * w), w]
    return [*eye, *turn, math.degrees(2 * math.atan(math.tan(math.radians(across) / 2) * H / W))]


def door_track(lamp, cam, n, reach):
    """
    Where the lamp is on each picture: its middle [u, v], and how a metre along it and a metre up it lie there [ux, vx, uy, vy].
    (The pictures are half a degree apart. Its light and its shadows are soft enough to turn from one into the next; the lamp
    itself is not, so the page moves it that last little bit.)
    """
    if isinstance(cam, dict):
        cam = look(cam["eye"], cam["at"], cam["across"])
    if not lamp or not any(cam):
        return None
    x, y, z, qx, qy, qz, qw, fov = map(float, cam)
    px, py, pz = lamp["pivot"]
    hang = lamp["hang"]
    k = 0.5 / math.tan(math.radians(fov) / 2)

    def seen(p):
        v = (p[0] - x, p[1] - y, p[2] - z)
        # (Turned back by the camera's own turn.)
        a, b, c, w = -qx, -qy, -qz, qw
        t = (2 * (b * v[2] - c * v[1]), 2 * (c * v[0] - a * v[2]), 2 * (a * v[1] - b * v[0]))
        r = (v[0] + w * t[0] + b * t[2] - c * t[1], v[1] + w * t[1] + c * t[0] - a * t[2], v[2] + w * t[2] + a * t[1] - b * t[0])
        return 0.5 + k * r[0] / -r[2] * H / W, 0.5 - k * r[1] / -r[2]

    out = []
    for i in range(n):
        g = math.radians(reach * (2 * i / (n - 1) - 1))
        s, c = math.sin(g), math.cos(g)
        at = lambda along, up: seen((px + hang * s + along * c - up * s, py, pz - hang * c + along * s + up * c))
        (u, v), (x0, y0), (x1, y1), (x2, y2), (x3, y3) = at(0, 0), at(-0.4, 0), at(0.4, 0), at(0, -0.3), at(0, 0.3)
        out.append([u, v, (x1 - x0) / 0.8, (y1 - y0) / 0.8, (x3 - x2) / 0.6, (y3 - y2) / 0.6])
    return out


def thin(keys, eps=0.002):
    """Drop the keys a straight line between their neighbours already says."""
    if len(keys) < 3:
        return keys
    out = [keys[0]]
    i = 0
    while i < len(keys) - 1:
        j = i + 1
        while j + 1 < len(keys):
            a, b = keys[i], keys[j + 1]
            ok = True
            for q in keys[i + 1 : j + 1]:
                f = (q[0] - a[0]) / max(1e-9, b[0] - a[0])
                if any(abs(a[c] + (b[c] - a[c]) * f - q[c]) > eps for c in range(1, len(q))):
                    ok = False
                    break
            if not ok or j - i > 60:
                break
            j += 1
        out.append(keys[j])
        i = j
    return out


def default_map(seconds):
    """The story's own pace (components/story/timeline.ts paceAt), its corners rounded, over the film's length."""

    def pace(P):
        for a, b, s in ((5.0, 5.7, 6.2), (5.7, 7.0, 7.0), (16.36, 16.94, 11.0), (15.0, 17.4, 7.4), (9.0, 9.6, 6.4), (11.0, 12.0, 6.4), (26.4, 27.6, 6.6)):
            if a < P < b:
                return s
        return 5.4

    m = 1480
    h = FILM_LEN / m
    raw = [pace(i * h) for i in range(m + 1)]
    soft = []
    for i in range(m + 1):
        s = w = 0.0
        for k in range(-20, 21):
            g = math.exp(-(k * k) / 128)
            s += raw[min(m, max(0, i + k))] * g
            w += g
        soft.append(s / w)
    t = [0.0]
    for i in range(1, m + 1):
        t.append(t[-1] + (soft[i - 1] + soft[i]) / 2 * h)
    return [[round(i * h, 3), t[i] / t[-1] * seconds] for i in range(0, m + 1, 10)]


def main():
    p = argparse.ArgumentParser(description="The story's film: from a folder of frames to what the page plays.", formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("--frames", required=True, help="numbered pictures 1920x1080 (or any 16:9 size), or a video file")
    p.add_argument("--depth", help="numbered grey pictures 480x270 (white = near), or a video file")
    p.add_argument("--meta", help="the tracks (map, focus, lamp, spots...), JSON")
    p.add_argument("--out", default=str(ROOT / "public" / "story"))
    p.add_argument("--work", help="where finished parts are kept (default: beside the frames)")
    p.add_argument("--fps", type=float, help="pictures a second (default: 60, or a video file's own rate)")
    p.add_argument("--start", type=int, default=0, help="first picture used")
    p.add_argument("--count", type=int, help="how many are used")
    p.add_argument("--av1-mb", type=float, default=70, help="aim for this weight (MB for 160 s) unless --av1 is given")
    p.add_argument("--h264-mb", type=float, default=112, help="aim for this weight (MB for 160 s) unless --h264 is given")
    p.add_argument("--av1-720-mb", type=float, default=30, help="the same for the lighter film, 1280x720")
    p.add_argument("--h264-720-mb", type=float, default=45, help="the same for the lighter film, 1280x720")
    p.add_argument("--av1", type=int, help="AV1 quality (CRF), instead of a weight")
    p.add_argument("--h264", type=int, help="H.264 quality (CRF), instead of a weight")
    p.add_argument("--av1-720", type=int, help="the lighter film's, instead of a weight")
    p.add_argument("--h264-720", type=int, help="the lighter film's, instead of a weight")
    p.add_argument("--gop-av1", type=int, default=32)
    p.add_argument("--gop-h264", type=int, default=24)
    p.add_argument("--lift", type=float, default=1.0, help="how far shadows are drawn apart for the encoder (0: not at all); the page takes it back")
    p.add_argument("--dilate", type=int, default=2, help="how far what is near is widened in the depth picture (its own pixels)")
    p.add_argument("--soften", type=float, default=1.1, help="how much the depth picture is softened")
    p.add_argument("--chunk", type=float, default=1.2, help="size of a chunk, MB (of the lighter film a quarter of that)")
    p.add_argument("--poster-quality", type=int, default=48)
    p.add_argument("--tape", type=int, default=25, help="quality of the fallback MP4 (CRF)")
    p.add_argument("--way", help="the way in: the pictures before the film's first")
    p.add_argument("--way-depth", help="their depth pictures")
    p.add_argument("--way-fps", type=float, help="how many of them make a second, if it is not the film's rate and their names don't say")
    p.add_argument("--door", help="the start screen: the hall at every angle of its lamp, an odd number of them")
    p.add_argument("--door-h264", type=int, default=21, help="the start screen's quality (CRF) in H.264")
    p.add_argument("--door-av1", type=int, default=34, help="the same in AV1")
    p.add_argument("--door-still", type=int, default=24, help="the still's quality (AVIF, lower is better)")
    p.add_argument("--rest", help="sharp stills for the film's rests: <milliseconds>.png")
    p.add_argument("--rest-size", default="2880x1620", help="what they are encoded at")
    p.add_argument("--rest-crf", type=int, default=18, help="their quality (AVIF, lower is better)")
    p.add_argument("--rests", action="store_true", help="only print the rests: when to draw a still, and how the film moves there")
    p.add_argument("--quick", action="store_true", help="a first look: H.264 at full size and the small pictures only, easy settings, three parts at a time")
    p.add_argument("--jobs", type=int, help="parts encoded at a time (1; 3 for a quick look)")
    p.add_argument("--only", help="only these, comma separated: av1, h264, av1-720, h264-720, posters, tape (the rest is left out of film.json)")
    p.add_argument("--quiet", action="store_true", help="let everything else on the machine go first (slower)")
    p.add_argument("--coded", action="store_true", help="the source already is 1920x1152 coded frames")
    p.add_argument("--coded-y", type=int, default=H + GUARD, help="the row its depth starts at")
    a = p.parse_args()
    if a.quiet and os.name == "nt":
        QUIET["creationflags"] = 0x00004000
    a.jobs = a.jobs or (3 if a.quick else 1)
    if a.quick:
        a.only = a.only or "h264,posters"
        a.h264 = a.h264 or 23
        a.h264_720 = a.h264_720 or 23
    only = set(a.only.split(",")) if a.only else None
    if only and only - {*STREAMS, "posters", "tape"}:
        sys.exit(f"--only: there is no {', '.join(only - {*STREAMS, 'posters', 'tape'})}")
    want = lambda k: only is None or k in only
    job = Job(a)
    w, h = job.pic.size
    say(f"{job.n} frames, {job.fps:g} a second, {job.seconds:.1f} s"
        + ("" if a.coded or (w, h) == (W, H) else f", {w}x{h} scaled to {W}x{H}")
        + ("" if job.dep or a.coded else ", no depth") + f"; parts kept in {job.work}")
    if a.rests:
        job.rests()
        return
    job.joins()
    posters = job.posters() if want("posters") else None
    # H.264 first: it is quick, and with it the film can already be watched. (Frames that are coded already have the one size.)
    streams = [job.stream(c) for c in ("h264", "h264-720", "av1", "av1-720") if want(c) and not (a.coded and STREAMS[c][1] is LIGHT)]
    tape = job.tape() if want("tape") else None
    door = job.door([s["name"] for s in streams]) if a.door else None
    job.json(streams, posters, tape, door)
    for s in streams:
        say(f"{s['name']}: {s['bytes'] / 1e6:.1f} MB in {len(s['chunks'])} chunks, quality {s['crf']}, {s['bytes'] * 8 / (job.all / job.fps) / 1e6:.1f} Mbit/s")


if __name__ == "__main__":
    main()
