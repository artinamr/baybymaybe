"""
THE STORY'S FILM: from a folder of frames to what the page plays.

    python tools/film/encode.py --frames D:/film/frames --depth D:/film/depth --meta D:/film/film.meta.json

or, from the plates themselves, as they come in (see STRETCH BY STRETCH):

    python tools/film/encode.py --frames plates:D:/film/plates --develop D:/studio/develop.py
                                --filler D:/preview --filler-fps 30 --meta D:/film/film.meta.json

--frames  numbered pictures, 1920x1080 (PNG or JPEG XL, 8 or 16 bits; JPEG; or a video file). Any other
          16:9 size is scaled to that, so a small rough cut goes the same way. The way in's pictures may
          lie in the same folder (--way names it again): the film is what is nothing but a number.
--fps     how many of them make a second (60, or what a video file says of itself). Any rate will do:
          the page fills in what lies between two pictures. Numbers may go up in steps (0, 3, 6...).
--depth   numbered grey pictures, 480x270, white = near (or a video file). Optional; left out, the
          pictures called <number>.z.png beside the frames are taken if there are any.
--moves   a folder that says how far each thing goes by itself in a sixtieth of a second: 480x270, sixteen bits, named
          <sixtieths>.m.png or n<milliseconds before the film>.m.png (the studio's tools/moves.py). With them the page
          moves two pictures to any moment between them; without them it fades the one into the other.
--develop a Python file that makes a picture of a plate (sixteen bits, log): read16(path), when(name) and
          develop(plate, seconds) -> 0..1. Any folder named here may be one of plates: write plates:<folder>.
          Its pictures then reach the encoders in sixteen bits and never see a JPEG. They may be larger than
          the film (2880x1620): each is developed as it is, and made smaller after.
--filler  another folder of the same film, a preview: it stands in wherever plates are still missing. Its names
          are numbers at --filler-fps a second (-0012 or n04000: before the film), depth beside them (.z.png).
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
--door-moves  the same for them: how far each thing goes until the next angle (00000.m.png ...). Their depth
          pictures lie beside them (00.z.png).
--rest    sharp stills for the places where the film comes to rest: <milliseconds>.png, 2880x1620, each
          the film's own picture of that moment, without motion blur. The times to draw them at are
          in the table every run prints (--rests prints it and does nothing else). From plates larger
          than the film they come by themselves: the still is the plate.

It writes public/story/film.json and public/story/film/ (the chunks, the poster sheets, the
fallback MP4). Everything in that folder is named by its content, so browsers may keep it for good.
The start screen's still is written beside them as door/1920.avif, 1280.avif and 1600.jpg: the page
names those itself, to have them on the screen before any script runs.

WHAT A CODED FRAME LOOKS LIKE. 1920x1152: the picture in rows 0 to 1079; four rows to keep the two
apart (each piece's first row again); then, from row 1084, the depth picture in four pieces of
480x68 side by side, and in the colours of that strip the moves (strip.py). So a picture, how near
everything in it is, and where it is going can never come apart.

THREE CODECS: AV1 (the best picture for the bytes; decoded by the cards of the last few years), HEVC (by
nearly every card since about 2017) and H.264 (by everything). The first two carry ten bits: in the same
bytes a dark wall or an evening sky has half the steps it has with eight. The page takes the best one that
the visitor's card decodes. Closed groups of pictures of a fixed length: any frame is at most one group away
from a key frame, forward or backward. No B-frames.

THREE SIZES: the film as it is; one of 1280x720 ("h264-720", "av1-720", "hevc-720") for windows that could
not show more, for phones and for slow lines, well under half the weight; and one of 2560x1440 ("hevc-1440")
for large screens whose card decodes it easily. Laid out the same way: 1280x768 (two rows between, the depth
picture at 320x180 in pieces of 320x46 from row 722) and 2560x1536 (the same strip as in 1920, from row 1444).

THE START SCREEN is a film of its own, a very short one: every angle of the lamp, in the order the
page can use them soonest (straight down, then every eighth, every fourth, the rest), each drawn from
the ones before it. The page decodes them all once and keeps them.

THE WORK IS KEPT (--work, by default a folder beside the frames): the film is encoded in parts of
19.2 seconds, and a part whose frames and settings have not changed is not encoded again. Stop it
whenever you like and run the same command to carry on; render one shot again and only its part is redone.

STRETCH BY STRETCH. A film takes days to render, in no particular order. From plates it is encoded in cells
of 96 pictures (1.6 s): a cell is done when all of its plates (and their depth) are there, and until then the
filler stands in, so the whole film can be watched at any time. Run the same command again as often as you
like: it does what is new, and says what is there and what is missing (film.json: "drafts"). A cell is
developed once, for all the streams. --minutes 30: no new cell after half an hour. A plate drawn again, or
another grade, and its cell is made again. (If the studio holds each plate's light against those beside it,
steady.py, its REACH on either side, a cell waits for these too: so what is made is final.)

A REST (components/story/timeline.ts, STOPS) lives in one of two ways. With a still, the film stands,
and a big screen shows the still in place of the video's picture. Without one the film drifts a
little, forward and back; how far is worked out here from the camera and the depth pictures: never
more than about 32 pixels in all, and not at all where the camera is quick (it would go in steps).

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
                                   (a key for every picture, at its very moment, 6 decimals, the rest with 7: the page
                                   works out from them how far things go from one picture to the next, to a hundredth of
                                   a point; with twenty a second a blow that shakes the camera was thirteen points off)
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
from bisect import bisect_right
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Thread

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import faith
import reading
import strip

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
        # (Even rows in every piece: the colours are half as fine.)
        self.tag, self.size, self.coded, self.depth, self.guard, self.rows = tag, size, coded, depth, guard, rows
        self.level = level  # H.264's, and the names a browser knows the codecs by at this size

    @property
    def y(self):
        """The row the depth starts at."""
        return self.size[1] + self.guard

    def where(self):
        """Where the page finds the strip."""
        return {"y": self.y, "w": self.depth[0], "h": self.depth[1], "rows": self.rows}


FULL = Shape("", (W, H), (CW, CH), (DW, DH), GUARD, ROWS, {"h264": "avc1.64002a", "hevc": "hvc1.2.4.L123.B0", "av1": "av01.0.09M.10", "at": "4.2"})
LIGHT = Shape("-720", (1280, 720), (1280, 768), (320, 180), 2, 46, {"h264": "avc1.640028", "hevc": "hvc1.2.4.L120.B0", "av1": "av01.0.08M.10", "at": "4.0"})
BIG = Shape("-1440", (2560, 1440), (2560, 1536), (DW, DH), GUARD, ROWS, {"hevc": "hvc1.2.4.L150.B0", "at": "5.1"})
SHAPES = (FULL, LIGHT, BIG)
STREAMS = {c + s.tag: (c, s) for s in SHAPES for c in ("h264", "hevc", "av1") if c in s.level}
BITS = {"h264": 8, "hevc": 10, "av1": 10}
YUV = {8: "yuv420p", 10: "yuv420p10le"}
# What is made if nothing else is asked for, the quickest first: with it the film can already be watched.
# (The light HEVC would serve few: a phone's card, or a small window's, takes the light H.264.)
USUAL = ("h264", "hevc", "av1", "h264-720", "av1-720", "hevc-1440", "posters", "tape")
# A cell: whole groups of any of the streams (24 and 32 pictures).
CELL = 96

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


def ffmpeg(args, feed=None):
    """Runs it. `feed`: raw pictures for its first input, one after another. Back: did it work, what it wrote to its output, what it complained of."""
    cmd = [tool("ffmpeg"), "-hide_banner", "-loglevel", "error", *(["-filter_threads", str(CORES), "-filter_complex_threads", str(CORES)] if CORES else []), *held(args)]
    env = {**os.environ, "SVT_LOG": "1"}
    if feed is None:
        r = subprocess.run(cmd, capture_output=True, env=env, **QUIET)
        return r.returncode == 0, r.stdout, r.stderr.decode(errors="replace")
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, **QUIET)
    got = {}
    ears = [Thread(target=lambda k, f: got.__setitem__(k, f.read()), args=(k, f)) for k, f in (("out", p.stdout), ("err", p.stderr))]
    for e in ears:
        e.start()
    try:
        for b in feed:
            p.stdin.write(b)
        p.stdin.close()
    except OSError:
        pass  # (it has stopped: why, it says itself)
    except BaseException:
        p.kill()
        raise
    for e in ears:
        e.join()
    return p.wait() == 0, got["out"], got["err"].decode(errors="replace")


MARKS = {}


def mark(file):
    """What a file is, by what is in it (of a large one its size, its beginning and its end): the same on every machine, whenever it got there."""
    s = os.stat(file)
    key = f"{file}|{s.st_size}|{s.st_mtime_ns}"
    if key not in MARKS:
        with open(file, "rb") as f:
            some = -1 if s.st_size < 262144 else 16384
            h = hashlib.sha1(f.read(some))
            if some > 0:
                f.seek(-some, 2)
                h.update(f.read())
        MARKS[key] = f"{s.st_size}-{h.hexdigest()[:12]}"
    return MARKS[key]


def digest(*a):
    return hashlib.sha1(json.dumps(a).encode()).hexdigest()[:16]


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
        """A source made of just these files, in this order (None: one that isn't there yet)."""
        s = Source.__new__(Source)
        s.take(next(f for f in files if f), fps, len(files), shape)
        s.files = files
        return s

    def take(self, one, fps, count, shape=16 / 9):
        """What every source knows of itself, from one of its pictures."""
        self.path, self.first, self.pattern, self.fps, self.count = one.parent, 0, None, fps, count
        seen = Source.look(one)
        self.size = (int(seen["width"]), int(seen["height"]))
        self.full = Source.deep(seen)
        if abs(self.size[0] / self.size[1] - shape) > 0.012:
            sys.exit(f"{one}: {self.size[0]}x{self.size[1]} is the wrong shape")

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
        # (With the film's own rate: a single picture says 25 a second of itself, and all the times are rounded to that. Then the
        # depth goes with the wrong pictures, and an encoder that looks at the time from one to the next gives every other one less.)
        # (Whole paths: ffmpeg looks for the others beside the list, not where we stand.)
        lst.write_text("".join(f"file '{f.absolute().as_posix()}'\noption framerate {self.fps:g}\nduration {1 / self.fps:.9f}\n" for f in files), encoding="utf-8")
        return ["-f", "concat", "-safe", "0", "-i", str(lst)]

    def feed(self, a, n):
        """What goes to ffmpeg by hand, if it can't read the pictures by itself."""
        return None

    def raw(self, a, n, pix, size=None):
        """Frames a .. a+n-1 as bytes, one after another."""
        fit = f"scale={size[0]}:{size[1]}:flags=area," if size and size != self.size else ""
        fine, out, why = ffmpeg([*self.args(a, n), "-frames:v", n, "-fps_mode", "passthrough", "-vf", f"{fit}format={pix}", "-f", "rawvideo", "-"])
        if not fine:
            sys.exit(f"{self.path}: frames {a} to {a + n} can't be read:\n{why[-800:]}")
        return out

    def some(self, ks):
        """A source of just these of its pictures (not of a video)."""
        return Source.listing([self.files[self.first + k] for k in ks], self.fps) if self.files else None

    def stamp(self, a, n):
        """What these frames are, for the cache: their names, and what is in them."""
        a += self.first
        if self.files:
            return digest([[f.name, mark(f)] for f in self.files[a : a + n]])
        return f"{self.path.name}|{mark(self.path)}|{a}|{n}"


class Develop:
    """Plates to pictures, by the studio's own hand (--develop)."""

    def __init__(self, file, threads):
        import importlib.util

        if not file:
            sys.exit("plates need --develop: the Python file that makes pictures of them")
        sys.dont_write_bytecode = True  # (nothing is left behind in its folder)
        sys.path.append(str(Path(file).resolve().parent))
        spec = importlib.util.spec_from_file_location("develop", file)
        self.by = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.by)
        self.threads = threads
        self.known = {}
        # Its read16 may hold a plate's light against the plates next to it (steady.py, REACH of them on either side).
        try:
            held = importlib.import_module("steady")
        except ImportError:
            held = None
        self.reach = getattr(held, "REACH", 0)
        self.how = [getattr(held, k, None) for k in ("WIDE", "REACH", "SIG", "MOST")] if held else []
        # A few rows at a time it takes less long and a fifth of the memory: if nothing but a place's own colour counts there.
        import numpy as np

        card = np.random.default_rng(1).random((36, 64, 3), np.float32)
        rows = [self.by.develop(card[i : i + self.ROWS], 1.0) for i in range(0, 36, self.ROWS)]
        self.apart = np.array_equal(self.by.develop(card, 1.0), np.concatenate(rows))

    ROWS = 12

    def picture(self, file, t):
        """One plate, as the film has it: 0..1, height x width x red, green and blue."""
        import numpy as np

        plate = self.by.read16(str(file))
        if not self.apart:
            return np.clip(self.by.develop(plate, t), 0, 1).astype(np.float32)
        out = np.empty(plate.shape, np.float32)
        for y in range(0, len(plate), self.ROWS):
            out[y : y + self.ROWS] = np.clip(self.by.develop(plate[y : y + self.ROWS], t), 0, 1)
        return out

    def grade(self, t):
        """How it develops at this moment: a card of colours, developed. (Two machines may differ in a card's last digits: it is compared, not named.)"""
        import numpy as np

        if t not in self.known:
            v = np.linspace(0, 1, 6, dtype=np.float32)
            card = np.stack(np.meshgrid(v, v, v, indexing="ij"), -1).reshape(12, 18, 3)
            self.known[t] = [round(float(x), 4) for x in np.clip(self.by.develop(card, t), 0, 1).reshape(-1)]
        return self.known[t]


class Plates(Source):
    """
    Plates, developed on their way to the encoders. `files`: one for every picture (the same may come again; None: not
    there yet); `times`: the film's second of each; `deps`: their depth pictures, if they have them; `beside(a, n)`: the
    plates next to that stretch, and their depth, whose light has a say in it.
    """

    def __init__(self, files, times, fps, dev, deps=None, beside=lambda a, n: []):
        there = [f for f in files if f]
        super().take(there[0], fps, len(files))
        self.files, self.times, self.dev, self.full = files, times, dev, True
        self.deps, self.beside = deps, beside

    def there(self, a, n):
        """Is all of this stretch there, and all that has a say in it?"""
        return all(self.files[a : a + n]) and all(f for f, _ in self.beside(a, n))

    def args(self, a, n):
        return ["-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{self.size[0]}x{self.size[1]}", "-framerate", str(self.fps), "-i", "-"]

    def feed(self, a, n):
        import numpy as np

        def one(f, t):
            return (self.dev.picture(f, t) * 65535 + 0.5).astype("<u2").tobytes()

        with ThreadPoolExecutor(self.dev.threads) as pool:
            ahead, last = deque(), None
            for f, t in zip(self.files[a : a + n], self.times[a : a + n]):
                if not last or last[0] != (f, t):
                    last = (f, t), pool.submit(one, f, t)
                ahead.append(last[1])
                if len(ahead) > self.dev.threads + 1:
                    yield ahead.popleft().result()
            while ahead:
                yield ahead.popleft().result()

    def some(self, ks):
        return Plates([self.files[k] for k in ks], [self.times[k] for k in ks], self.fps, self.dev,
                      self.deps and [self.deps[k] for k in ks], lambda a, n: [x for k in ks[a : a + n] for x in self.beside(k, 1)])

    def stamp(self, a, n):
        """Which drawing of them this is, and of those next to them that have a say in it. (How they are developed is not in it: see card.)"""
        near = [x for x in self.beside(a, n) if x[0]]
        files = [*self.files[a : a + n], *(f for f, _ in near)]
        deps = [*self.deps[a : a + n], *(z for _, z in near)] if self.deps else []
        return digest([[f.stem, mark(f)] for f in files], [mark(z) for z in deps], self.dev.how)

    def card(self, a, n):
        """How they are developed: at the first of them, the middle one and the last."""
        return [self.dev.grade(round(self.times[a + k], 2)) for k in (0, n // 2, n - 1)]


class Going:
    """How far each thing goes by itself, at every moment of the film (--moves): the studio's pictures of that, named as its plates are."""

    def __init__(self, folder):
        self.path, self.files = Path(folder), {}
        for f in os.scandir(folder):
            m = re.fullmatch(r"(n?)(\d+)\.m\.png", f.name)
            if m:
                self.files[round(-int(m[2]) / 1000 if m[1] else int(m[2]) / 60, 3)] = Path(f.path)
        if not self.files:
            sys.exit(f"--moves: no <number>.m.png in {folder}")

    def along(self, times, fps, whole=True):
        """A source of them for these moments (the film's very last picture may have none, for nothing comes after it: it gets the one before). `whole`: all of them must be there."""
        got = [self.files.get(round(t, 3)) for t in times]
        if not got[-1] and len(got) > 1:
            got[-1] = got[-2]
        gone = [t for t, f in zip(times, got) if not f]
        if whole and gone:
            sys.exit(f"--moves: {len(gone)} of {len(got)} pictures have none, the first at {gone[0]:.3f} s. Nothing encoded.")
        return Source.listing(got, fps) if any(got) else None


def moment(name):
    """The moment a plate's name stands for: so many sixtieths of a second; after an n so many milliseconds before the film."""
    return -int(name[1:]) / 1000 if name[0] == "n" else int(name) / 60


class Pile:
    """A folder the film's pictures arrive in, in any order, and their depth beside them. Before the film (n04000: milliseconds; -0012: a number) and in it."""

    # (One that is only just being written doesn't count yet.)
    SETTLES = 90

    def __init__(self, folder, second):
        """`second(name)`: the moment a name stands for."""
        self.pics, self.deps = {}, {}
        now = time.time()
        for f in os.scandir(folder):
            m = re.fullmatch(r"([n-]?\d+)(\.z)?(\.\w+)", f.name)
            if not m or m.group(3).lower() not in KINDS:
                continue
            t = round(second(m.group(1)), 4)
            if m.group(2):
                self.deps[t] = Path(f.path)
            elif m.group(3) == ".jxl" or t not in self.pics:
                self.pics[t] = Path(f.path)
        self.when = sorted(t for t in self.pics if t in self.deps)
        self.settled = lambda *fs: all(f.suffix.lower() != ".png" or now - f.stat().st_mtime > self.SETTLES for f in fs)

    def exact(self, t):
        """The picture of just this moment, and its depth."""
        for k in (round(t, 4), round(t + 1e-4, 4), round(t - 1e-4, 4), round(round(t, 3), 4)):
            if k in self.pics and k in self.deps:
                return (self.pics[k], self.deps[k]) if self.settled(self.pics[k], self.deps[k]) else (None, None)
        return None, None

    def near(self, t):
        """The last one up to this moment."""
        k = self.when[max(0, bisect_right(self.when, t + 1e-3) - 1)]
        return self.pics[k], self.deps[k]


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


def resized(was, to):
    """
    To another size, in ffmpeg's words. Smaller: Mitchell and Netravali's kernel, a little crisper than theirs, as wide as
    the step down asks for (the studio's own choice: the crispest that puts no rings round a brass line). Larger, for a
    preview: splines.
    """
    return f"zscale=w={to[0]}:h={to[1]}:filter=" + ("bicubic:param_a=0.2:param_b=0.4" if was[0] > to[0] else "spline36")


def lift_curve(k, x):
    """Shadows drawn apart before the encoder sees them: steep at black, gone by the middle."""
    return x * (1 + k * (1 - x) ** 3)


def numbers(src, size, k=0):
    """Picture `k` of a source as numbers, 0..1, height x width x red, green and blue."""
    import numpy as np

    w, h = size
    fit = "" if src.size == (w, h) else resized(src.size, size) + ","
    _, out, why = ffmpeg([*src.args(k, 1), "-frames:v", "1", "-vf", f"{to_sixteen(src.full)}{fit}format=gbrp16le", "-f", "rawvideo", "-"], src.feed(k, 1))
    if len(out) != w * h * 6:
        sys.exit(f"{src.path}: picture {k} can't be read: {why[-300:]}")
    g, b, r = np.frombuffer(out, "<u2").reshape(3, h, w).astype(np.float32) / 65535
    return np.stack([r, g, b], -1)


def avif(a, crf, dst, speed=3, data=False):
    """
    One picture (numbers) as an AVIF. Its light and its colour are worked out here, exact on the average and
    dithered: the libraries that take red, green and blue round the colour down, half a step in all of it, and
    then a still is not quite the colour of the film it lies on. (`data`: they are numbers and not colours; all
    three of them are kept at full size.)
    """
    import numpy as np

    h, w = a.shape[:2]
    k = np.array([0.2126, 0.7152, 0.0722], np.float32)
    half = a if data else a.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3))
    y, y2 = a @ k, half @ k
    rng = np.random.default_rng(1)
    def eight(p):
        return np.uint8(np.clip(np.floor(p * 255 + 0.5 + (rng.random(p.shape, np.float32) - rng.random(p.shape, np.float32)) / 2), 0, 255)).tobytes()
    raw = eight(y) + eight((half[..., 2] - y2) / 1.8556 + 128 / 255) + eight((half[..., 0] - y2) / 1.5748 + 128 / 255)
    kind = ["-pix_fmt", "yuv444p" if data else "yuv420p", "-color_range", "pc", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1"]
    tmp = dst.with_name(dst.name + ".part")
    r = subprocess.run([tool("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", *kind, "-s", f"{w}x{h}", "-i", "-", "-frames:v", "1", *(["-threads", str(CORES)] if CORES else []), "-c:v", "libaom-av1", "-still-picture", "1",
                        "-crf", str(crf), "-b:v", "0", "-cpu-used", str(speed), *([] if data else ["-aom-params", "tune=ssim:enable-chroma-deltaq=0"]), *kind, "-f", "avif", str(tmp)], input=raw, capture_output=True, **QUIET)
    if r.returncode:
        sys.exit(f"ffmpeg failed on {dst.name}:\n{r.stderr.decode(errors='replace')[-2000:]}")
    tmp.replace(dst)


def smaller(b, was, to):
    """A picture of sixteen bits (rgb48le) in the film's own size, made smaller as the film's own pictures are."""
    import numpy as np

    r = subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{was[0]}x{was[1]}", "-i", "-",
                        "-vf", f"format=gbrp16le,{resized(was, to)},format=rgb48le", "-frames:v", "1", "-f", "rawvideo", "-"], input=b, capture_output=True, **QUIET)
    if r.returncode or len(r.stdout) != to[0] * to[1] * 6:
        sys.exit(f"a still can't be made smaller:\n{r.stderr.decode(errors='replace')[-2000:]}")
    return np.frombuffer(r.stdout, "<u2").reshape(to[1], to[0], 3)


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


def picture_chain(src, was, full, lift, size=(W, H), curve=None, bits=8):
    """The picture (`was`: how large it comes), in BT.709 studio range, dithered on the way to eight bits (or ten)."""
    lut = to_sixteen(full, lift)
    if curve:  # the frames' own ungrade, as a list
        pts = " ".join(f"{i / (len(curve) - 1):.5f}/{y:.5f}" for i, y in enumerate(curve))
        lut += f"curves=all='{pts}',"
    return (
        f"{src}{lut}{resized(was, size)}:matrixin=gbr:rangein=full:primariesin=709:transferin=709"
        f":matrix=709:range=limited:primaries=709:transfer=709:dither=error_diffusion,format={YUV[bits]},setsar=1"
    )


# Coded frames of ten bits down to eight.
TO_EIGHT = "zscale=matrixin=709:matrix=709:rangein=limited:range=limited:dither=error_diffusion,format=yuv420p"


def coded_graph(shape, was, full, lift, bits):
    """The picture on top, the strip underneath (ffmpeg's second input: `under`)."""
    return f"{picture_chain('[0:v]', was, full, lift, shape.size, bits=bits)}[p];{UNDER};[p][s]vstack=2:shortest=1[out]"


# (The strip goes in as it is: not a number of it may be changed.)
UNDER = "[1:v]setsar=1[s]"


def under(shape, bits, fps):
    """ffmpeg's input for the strips, fed by hand."""
    return ["-f", "rawvideo", "-pix_fmt", YUV[bits], "-s", f"{shape.coded[0]}x{shape.coded[1] - shape.size[1]}", "-framerate", f"{fps:g}", *BT709, "-i", "-"]


def strips(dep, mov, a, n, want):
    """
    The strips of frames a .. a+n-1, one after another: for each a list, as many as `want` has: [(shape, bits), ...].
    `dep`: how near everything is; `mov`: how far each thing goes by itself (None: that isn't known).
    """
    import numpy as np

    was = last = None
    for b in range(a, a + n, CELL):
        m = min(CELL, a + n - b)
        z = np.frombuffer(dep.raw(b, m, "gray", (DW, DH)), np.uint8).reshape(m, DH, DW)
        v = np.frombuffer(mov.raw(b, m, "rgb48le"), "<u2").reshape(m, DH, DW, 3) if mov else [None] * m
        for q, w in zip(z, v):
            now = (q.tobytes(), w.tobytes() if mov else b"")
            if now != was:
                one = strip.Under(q.astype(np.float32) / 255, strip.points(w) if mov else None)
                was, last = now, [one.lay(*x) for x in want]
            yield last


BT709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def finer(gop, step=8, by=5.5):
    """Every eighth picture after a key frame so many steps finer than the others. (For x264 and x265, by the picture's number in its cell.)"""
    return "zones=" + "/".join(f"{k},{k},b={2 ** (by / 6):.2f}" for k in range(CELL) if k % gop and k % gop % step == 0)


def codec_args(codec, crf, gop, preset, level="4.2"):
    """
    How the film is encoded. Three things matter more here than elsewhere. Faint fine print and the grain of a wall are what
    an encoder drops first, and in a film that stands still at every rest they are what is looked at: so no more bits for what is
    flat than for what is not (aq-mode 1, not 3), no picture made poorer because the next ones can be made without it (no mbtree,
    no cutree). The shadows are taken care of by the lift. And the colours are finer than usual: the strip's carry the moves, and
    the warm white of a letter would get stains.

    What an encoder leaves behind along an edge is cleaned up afterwards (deblocking, SAO, CDEF). Without that, and with more
    grain of its own than it was given (psy-rd), the smooth ivory of the tiles got brush strokes and ragged rims as soon as they
    moved, seen at 42.4 s. So: cleaned, and two steps finer, which is what the little that the cleaning takes with it costs.

    And the film must not beat. Each picture leans on the one before it, a little of a wall's faint lines is lost at every
    step, and the next key frame brings all of them back at once, two and a half times a second. Measured on the joints of the
    white wall (6288 to 6359): 52% of them left just before a key frame and 68 at it with HEVC, 47 and 67 with H.264. So every
    eighth picture is made finer, and the others lean on it: three steps to the next key frame, not twenty-four; the jump
    is then 0 to 3 in a hundred. AV1 builds its pictures like that by itself; there the steps between its
    layers are evened out (qp-scale-compress-strength): the same lines are left with a sixth fewer bytes.
    """
    if codec == "h264" and preset == "quick":
        x = f"aud=1:repeat-headers=1:keyint={gop}:min-keyint={gop}:scenecut=0:open-gop=0:bframes=0:aq-mode=3:aq-strength=1.0"
        return ["-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", level, "-crf", str(crf), "-x264-params", x, *BT709, "-f", "h264"]
    if codec == "h264":
        # Every key frame carries its own headers (repeat-headers) and every picture starts with a
        # delimiter (aud), so the stream can be entered anywhere and cut apart without a parser.
        x = (
            f"aud=1:repeat-headers=1:keyint={gop}:min-keyint={gop}:scenecut=0:open-gop=0:bframes=0:ref=4"
            f":aq-mode=1:aq-strength=1.0:mbtree=0:ipratio=1.4:chroma-qp-offset=-5:psy-rd=0.4,0.0:deblock=0,0:rc-lookahead=48:me=umh:subme=9:trellis=2:{finer(gop)}"
        )
        return ["-c:v", "libx264", "-preset", preset or "slower", "-profile:v", "high", "-level", level, "-crf", str(crf), "-x264-params", x, *BT709, "-f", "h264"]
    if codec == "hevc":
        # (Its headers with every key frame, a delimiter before every picture: as with the H.264.)
        x = f"log-level=error:info=0:repeat-headers=1:aud=1:keyint={gop}:min-keyint={gop}:scenecut=0:open-gop=0:bframes=0:aq-strength=1.0:frame-threads=2"
        x += ":ref=3:aq-mode=3" if preset == "quick" else (
            f":ref=4:aq-mode=1:cbqpoffs=-6:crqpoffs=-6:limit-sao=1:no-cutree=1:ipratio=1.3:rc-lookahead={gop}:psy-rd=0.7:psy-rdoq=0.3:rdoq-level=2"
            f":deblock=-1,-1:no-strong-intra-smoothing=1:{finer(gop, by=3.2)}"
        )
        return ["-c:v", "libx265", "-preset", "veryfast" if preset == "quick" else preset or "slow", "-crf", str(crf), "-x265-params", x, *BT709, "-f", "hevc"]
    p = (
        "tune=0:irefresh-type=2:scd=0:enable-overlays=0:film-grain=0:tile-columns=1:qp-scale-compress-strength=2"
        ":enable-variance-boost=1:variance-boost-strength=2:luminance-qp-bias=12:enable-qm=1:qm-min=6:lp=4:enable-restoration=0:enable-cdef=1:ac-bias=1.0"
    )
    return ["-c:v", "libsvtav1", "-preset", "9" if preset == "quick" else preset or "4", "-crf", str(crf), "-g", str(gop), "-svtav1-params", p, *BT709, "-f", "ivf"]


def held(args):
    """The same, on no more cores than --cores says. (Not part of how a thing is made: the picture is the same.)"""
    args = [str(x) for x in args]
    if not CORES or "-c:v" not in args:
        return args
    k = args.index("-c:v")
    if args[k + 1] == "libx265":
        p = args.index("-x265-params") + 1
        args[p] += f":pools={CORES}"
    elif args[k + 1] == "libsvtav1":
        p = args.index("-svtav1-params") + 1
        args[p] = re.sub(r"\blp=\d", f"lp={max(1, min(4, CORES // 2))}", args[p])
    return [*args[:k], "-threads", str(CORES), *args[k:]]


CORES = 0


def door_args(codec, crf, n, quick, level):
    """The start screen's pictures: one key frame, and each of the others from those before it."""
    if codec == "h264":
        x = f"aud=1:repeat-headers=1:keyint={n}:min-keyint={n}:scenecut=0:bframes=0:ref=4:aq-mode=3:aq-strength=1.0:deblock=-1,-1:ipratio=1.2" + ("" if quick else ":me=umh:subme=9:trellis=2:psy-rd=0.9,0.0")
        return ["-c:v", "libx264", "-preset", "medium" if quick else "slower", "-profile:v", "high", "-level", level, "-crf", str(crf), "-x264-params", x, *BT709, "-f", "h264"]
    if codec == "hevc":
        x = f"log-level=error:info=0:repeat-headers=1:aud=1:keyint={n}:min-keyint={n}:scenecut=0:open-gop=0:bframes=0:ref=4:aq-mode=3:aq-strength=1.0:ipratio=1.2:frame-threads=1" + ("" if quick else ":psy-rd=1.0:psy-rdoq=0.6:rdoq-level=2:deblock=-1,-1")
        return ["-c:v", "libx265", "-preset", "fast" if quick else "slower", "-crf", str(crf), "-x265-params", x, *BT709, "-f", "hevc"]
    # (Without the film's own leaning to the dark, luminance-qp-bias: together with pred-struct=1 SVT-AV1 4.x makes fifty times the bytes of it.)
    p = "tune=0:pred-struct=1:scd=0:enable-overlays=0:film-grain=0:enable-variance-boost=1:variance-boost-strength=2:lp=4"
    return ["-c:v", "libsvtav1", "-preset", "8" if quick else "3", "-crf", str(crf), "-g", str(n), "-svtav1-params", p, *BT709, "-f", "ivf"]


SUFFIX = {"h264": "h264", "hevc": "hevc", "av1": "ivf"}
# The start screen's still: the names the page knows, and how wide they are.
STILLS = {"1920.avif": 1920, "1280.avif": 1280, "1600.jpg": 1600}
# The quality of the film itself, from its plates (settled on real ones, by eye: see --h264 and so on for others).
SETTLED = {"h264": 26, "hevc": 25.5, "av1": 39.5, "h264-720": 25, "hevc-720": 25, "av1-720": 38.5, "hevc-1440": 27.5}
# THE FLOOR (faith.py): where less than this is left of a cell's picture, where least is, the cell is made finer. Looked at on
# real plates: under it the tiles at the back of the storm are smears, and the blossom of the great tree in motion is wool; from here
# on they are what was drawn. Most of the hall, the night and the board lie above it. (It was 0.89: 3% lighter, and the storm was poorer for it.)
FLOOR = 0.94
# How much one step of quality brings there, and how many steps finer a cell is made at once, at most.
FINER = {"h264": (0.010, 5), "hevc": (0.0095, 5), "av1": (0.006, 6)}
# THE PRINT (reading.py): where less than this is left of the names on the cards, the blocks they stand in are made finer. Looked
# at on the crowd before the phone, at ten and a half seconds, where the camera is at its fastest: 0.89 is fluff, from here on they are read.
READS = 0.935
# What a step brings there, and how many there may be. (AV1's encoder takes no regions: there the whole picture gets finer.)
PRINT = {"h264": (0.0075, 8), "hevc": (0.0075, 8), "av1": (0.004, 3)}
# The quality a cell of the filler is given (it is only looked at until the plates are there).
ROUGH = {"h264": 24, "hevc": 26, "av1": 40}
# As long as a filler stands in anywhere, these are put together to be watched. (AV1 takes far longer to make, the filler
# too: its cells are made as their plates come, and it is put together when all of them are there. So is the fallback.)
WATCHED = ("h264", "hevc", "h264-720")


# ---- streams, cut into the frames a decoder is fed -------------------------------------


def split_annexb(data, mark, keys):
    """Annex B with delimiters (`mark`: how one begins; `keys`: how a key frame's data does): [(offset, size, key)] of every picture."""
    marks = [m.start() for m in re.finditer(b"\x00\x00\x00\x01" + mark, data)]
    if not marks:
        sys.exit("the stream has no delimiters")
    out = []
    for i, o in enumerate(marks):
        e = marks[i + 1] if i + 1 < len(marks) else len(data)
        out.append((o, e - o, re.search(b"\x00\x00\x01" + keys, data[o:e]) is not None))
    return out


def split_h264(data):
    return split_annexb(data, rb"\x09", rb"[\x65\x45\x25]")


def split_hevc(data):
    # (Their two bytes: the kind, 35 for a delimiter, 16 to 21 for a key frame, one bit to the left; then 1.)
    return split_annexb(data, rb"\x46\x01", rb"[\x20\x22\x24\x26\x28\x2a]\x01")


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


SPLIT = {"h264": split_h264, "hevc": split_hevc, "av1": split_ivf}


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


class Drift:
    """
    How the picture moves under the camera, in pixels of one 1920 wide: from where the film's camera is and how far everything
    is from it (`far`: 96 x 54 of a film picture). What moves in the hall by itself is not in it. It says how far the film may
    drift where it rests.
    """

    def __init__(self, camera, depth, far, count, fps):
        import numpy as np

        self.np, self.small, self.count, self.fps = np, far, count, fps
        self.cam = np.array(camera, float)
        self.near, self.far, self.curve = depth.get("near", 1.5), depth.get("far", 60), depth.get("curve", "log")
        self.z = {}

    def away(self, t):
        """How far everything is, 96 x 54, in metres."""
        np = self.np
        k = min(self.count - 1, max(0, round(t * self.fps)))
        if k not in self.z:
            self.z[k] = self.small(k)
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

    def room(self, t, fps, reach=0.5, most=32, step=1.2):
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
    """
    A run of the film out of one source: `at` is its first picture's place in the whole, `mov` how far each thing goes by itself.
    `rough`: it only stands in for plates to come. (A run of plates may have none here: `pic` None. Then its cells were made elsewhere.)
    """

    def __init__(self, pic, dep, at, n, rough=False, mov=None):
        self.pic, self.dep, self.at, self.n, self.rough, self.mov = pic, dep, at, n, rough, mov


class Cell:
    """
    A STRETCH OF THE FILM, FINISHED: everything the page gets of these 96 pictures, in a folder of its own (cell-017). Any
    machine that has their plates can make it (--make 17), and the film is put together of nothing but these.

      note.json         what it was made from, how, and what is in it
      hevc.hevc ...     the streams: whole groups of pictures, so they only have to be put one behind the other
      small.png         its pictures for the sheets, one under the other
      far.png           how far everything is, 96 x 54 for every picture, one under the other
      rest-8400.avif    the sharp still, where the film comes to rest; and rest-8400-own.avif, the same in the film's own size
      see-288.png       pictures at the film's joins: to see whether they fit

    (The start screen is one of these as well: "door".)
    """

    def __init__(self, path):
        self.path = Path(path)
        f = self.path / "note.json"
        self.note = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"files": {}}
        self.files = self.note["files"]

    def fits(self, what):
        """Was it made from these? (How they are developed may differ in the last digits from machine to machine.)"""
        own = self.note.get("what")
        same = lambda a, b: len(a) == len(b) and all(abs(x - y) <= 0.002 for p, q in zip(a, b) for x, y in zip(p, q))
        return bool(own) and all(own.get(k) == v for k, v in what.items() if k != "card") and same(own.get("card", []), what.get("card", []))

    def has(self, name, how):
        f = self.files.get(name)
        return bool(f) and f["how"] == how and (self.path / f["file"]).exists()

    def at(self, name):
        return self.path / self.files[name]["file"]

    def put(self, name, file, how, **more):
        """A finished file of it (written beside it before)."""
        self.files[name] = {"file": file, "how": how, "bytes": (self.path / file).stat().st_size, **more}
        self.save()

    def save(self):
        self.note["when"] = round(time.time())
        f = self.path / "note.json"
        f.with_suffix(".part").write_text(json.dumps(self.note), encoding="utf-8")
        f.with_suffix(".part").replace(f)

    def begin(self, what, **about):
        """What it is made from now: if that is something else than before, nothing that was there counts."""
        self.path.mkdir(parents=True, exist_ok=True)
        if not self.fits(what):
            for f in self.path.iterdir():
                f.unlink()
            self.files = {}
        self.note = {"v": 1, **about, "what": what, "files": self.files}


def of_plates(arg):
    """A folder named on the command line, and whether it is one of plates."""
    return (arg[7:], True) if arg.startswith("plates:") else (arg, False)


class Job:
    def __init__(self, a):
        self.a = a
        self.meta = json.loads(Path(a.meta).read_text(encoding="utf-8")) if a.meta else {}
        named = [of_plates(f) for f in (a.frames, a.door, a.rest) if f]
        self.live = named[0][1]
        self.dev = Develop(a.develop, a.threads) if any(p for _, p in named) and (a.develop or not a.join) else None
        self.going = Going(a.moves) if a.moves else None
        # Whole groups of every stream.
        self.base = math.lcm(a.gop_h264, a.gop_hevc, a.gop_av1)
        self.lead = self.way = 0
        self.sides, self.made, self.crf, self.stood = [], {}, {}, []
        folder = Path(named[0][0])
        base = folder if self.live or folder.is_dir() else folder.with_suffix("")
        self.work = Path(a.work) if a.work else base.parent / (base.name + ".encoded")
        self.work.mkdir(parents=True, exist_ok=True)
        self.lock()
        known = self.work / "marks.json"
        if known.exists():
            MARKS.update(json.loads(known.read_text()))
        if a.shelves:
            self.gather(a.shelves)
        (self.from_plates if self.live else self.from_frames)(folder)
        self.fps = a.fps
        self.out = Path(a.out)
        self.files = self.out / "film"
        if not a.make:
            self.files.mkdir(parents=True, exist_ok=True)
        self.kept = set()
        self.drift = None
        self.lift = 0 if self.meta.get("ungrade") else a.lift
        self.seconds = self.n / self.fps
        # Fewer frames a second cost less for the same picture (but not in proportion: more changes from one to the next).
        self.weight = self.seconds / 160 * min(1, self.fps / 60) ** 0.5
        self.all = self.lead + self.n
        size = CELL if self.live else self.base * max(1, round((480 if a.jobs > 1 else 1152) / self.base))
        self.cells = [(real, rough, p0, min(size, n - p0)) for real, rough, n in self.sides for p0 in range(0, n, size)]

    def from_frames(self, folder):
        a = self.a
        self.pic = Source(folder, a.fps, a.start, a.count, shape=CW / CH if a.coded else 16 / 9)
        a.fps = self.pic.fps
        if not a.depth and not a.coded and self.pic.files and next(self.pic.path.glob("*.z.*"), None):
            a.depth = a.frames
        self.dep = Source(a.depth, a.fps, a.start, a.count, depth=True) if a.depth else None
        self.n = self.pic.count
        if self.dep and self.dep.count < self.n:
            sys.exit(f"{self.dep.count} depth pictures for {self.n} frames")
        if self.going and not self.dep:
            sys.exit("--moves are nothing without the depth (--depth): the page has to know how near a thing is, too")
        # The way in comes before the film's first frame, in the same stream: from the one to the other there is no seam.
        if a.way:
            files = way_in(a.way, a.fps, a.way_fps)
            # (Any length will do: its first picture stands before it until the groups of the film's own come out even. Nobody sees that.)
            self.way = len(files)
            pad = -self.way % self.base
            files = [files[0]] * pad + files
            self.lead = len(files)
            deep = way_in(a.way_depth, a.fps, a.way_fps, depth=True) if a.way_depth else None
            if deep and len(deep) != self.way:
                sys.exit(f"{len(deep)} depth pictures for the {self.way} of the way in")
            dep = Source.listing([deep[0]] * pad + deep, a.fps) if deep else None
            mov = self.going.along([-min(self.way, self.lead - i) / a.fps for i in range(self.lead)], a.fps) if self.going and dep else None
            self.sides.append((Leg(Source.listing(files, a.fps), dep, 0, self.lead, mov=mov), None, self.lead))
        mov = self.going.along([(a.start + i) / a.fps for i in range(self.n)], a.fps) if self.going else None
        self.sides.append((Leg(self.pic, self.dep, self.lead, self.n, mov=mov), None, self.n))

    def from_plates(self, folder):
        """The film as it comes in: what is there of it, and the filler for the rest."""
        a = self.a
        if a.depth or a.way or a.way_depth or a.start or a.coded:
            sys.exit("plates: their depth, and the way in, lie in the same folder; --depth, --way and --start are not for them")
        if CELL % self.base:
            sys.exit(f"plates: groups of {a.gop_h264}, {a.gop_hevc} and {a.gop_av1} don't fit into cells of {CELL}")
        a.fps = a.fps or 60
        a.fps = int(a.fps) if a.fps == int(a.fps) else a.fps
        if not folder.is_dir() and not (a.join or a.make == "tape"):
            sys.exit(f"{folder} is not there")
        pile = Pile(folder, self.dev.by.when if self.dev else moment) if folder.is_dir() else None
        spare = None
        if a.filler:
            spare = Pile(a.filler, lambda n: -int(n[1:]) / 1000 if n[0] == "n" else int(n) / a.filler_fps)
            if not spare.when:
                sys.exit(f"{a.filler}: no pictures with their depth")
        # How long the way in is: as it is said, or as the cells have it that are finished, or as far as the pictures go back.
        told = [Cell(f).note.get("way", 0) for f in self.work.glob("cell-*")]
        early = min([0, *(pile.when[:1] if pile else []), *(spare.when[:1] if spare else [])])
        self.way = round(a.before * a.fps) if a.before is not None else max(told) if told else round(-early * a.fps)
        self.lead = self.way + -self.way % self.base
        if not a.count and not self.meta.get("map"):
            sys.exit("plates: how long is the film? (a map in the --meta, or --count)")
        self.n = a.count or round(float(self.meta["map"][-1][1]) * a.fps) + 1
        ways = [-min(self.way, self.lead - i) / a.fps for i in range(self.lead)]
        film = [i / a.fps for i in range(self.n)]
        whole, reach = [], self.dev.reach if self.dev else 0
        for times, at in ((ways, 0), (film, self.lead)):
            if not times:
                continue
            got = [pile.exact(t) if pile else (None, None) for t in times]
            whole += got
            # (Before the way in's first picture and after the film's last there is nothing to wait for.)
            beside = lambda b, n, at=at: [whole[i] for i in (*range(at + b - reach, at + b), *range(at + b + n, at + b + n + reach)) if self.lead - self.way <= i < len(whole)]
            some = any(p for p, _ in got)
            real = Leg(Plates([p for p, _ in got], times, a.fps, self.dev, [z for _, z in got], beside) if some else None, Source.listing([z for _, z in got], a.fps) if some else None,
                       at, len(times), mov=self.going.along(times, a.fps, whole=False) if self.going else None)
            near = [spare.near(t) for t in times] if spare else []
            rough = Leg(Source.listing([p for p, _ in near], a.fps), Source.listing([z for _, z in near], a.fps), at, len(times), True) if spare else None
            self.sides.append((real, rough, len(times)))

    def lock(self):
        """One at a time in a work folder (the lock goes with the process)."""
        self.held = open(self.work / "busy", "w")
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self.held.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            sys.exit(f"another one is at work in {self.work}: let it finish")
        # (One that was broken off may have left an ffmpeg behind, writing on for a while.)
        for f in [*self.work.glob("master-*"), *self.work.glob("*.part"), *self.work.glob("*/*.part")]:
            for wait in range(60):
                try:
                    f.unlink()
                    break
                except PermissionError:
                    if not wait:
                        say("waiting for what an earlier run has left behind")
                    time.sleep(2)
            else:
                sys.exit(f"{f} is still being written, by a run that was broken off: stop its ffmpeg, or wait")

    def gather(self, shelves):
        """What other machines have finished (--shelves: folders with cells anywhere in them) comes to the rest."""

        def bring(f, to):
            to.parent.mkdir(parents=True, exist_ok=True)
            part = to.with_name(to.name + ".part")
            try:
                os.link(f, part)
            except OSError:
                shutil.copyfile(f, part)
            part.replace(to)

        n = 0
        for shelf in map(Path, shelves):
            if not shelf.is_dir():
                sys.exit(f"--shelves: {shelf} is not there")
            for note in sorted(shelf.rglob("note.json")):
                new, old = Cell(note.parent), Cell(self.work / note.parent.name)
                if old.note.get("when", 0) >= new.note.get("when", 0):
                    continue
                # (One of the same plates may have other streams in it: they come together.)
                if old.note.get("what") and not old.fits(new.note["what"]):
                    old.begin(new.note["what"])
                for f in new.files.values():
                    bring(new.path / f["file"], old.path / f["file"])
                old.note = {**new.note, "files": {**old.files, **new.files}}
                old.path.mkdir(parents=True, exist_ok=True)
                (old.path / "note.json").write_text(json.dumps(old.note), encoding="utf-8")
                n += 1
            for f in shelf.rglob("tape-*.mp4"):
                if not (self.work / f.name).exists():
                    bring(f, self.work / f.name)
        say(f"from the shelves: {n} cells")

    # ---- the cells ------------------------------------------------------------------------------

    def cell(self, i):
        """The finished stretch picture `i` of the stream is in, or will be."""
        k = i // CELL
        if k not in self.made:
            self.made[k] = Cell(self.work / f"cell-{k:03d}")
        return self.made[k]

    def how(self, name):
        """In a word, how a file of a cell is made."""
        if name == "small":
            return digest(self.step, self.lift, 320, 180)
        if name == "rest":
            return digest(self.a.rest_size, self.lift, self.a.rest_crf, 2)
        if name == "own":
            return digest([W, H], self.lift, self.a.own_crf, 1)
        if name not in STREAMS:
            return "1"
        codec, shape = STREAMS[name]
        chain = picture_chain("", (2880, 1620), True, self.lift, shape.size, bits=10) + (TO_EIGHT if BITS[codec] == 8 else "")
        floor = [self.a.floor, faith.MADE, FINER[codec], self.a.reads, reading.MADE, PRINT[codec]] if self.a.floor else 0
        return digest(chain, UNDER, strip.MADE, bool(self.going), [shape.size, shape.coded, shape.depth, shape.guard, shape.rows], codec_args(codec, self.crf[name], self.gop(codec), None, shape.level["at"]), floor)

    @property
    def deep(self):
        """Is it known how far everything is?"""
        return self.live or self.dep is not None

    @property
    def step(self):
        """Every so many pictures there is a small one."""
        return max(1, round(self.fps / 2))

    def what(self, leg, a, n):
        """What a cell is made from."""
        return {"plates": leg.pic.stamp(a, n), "moves": leg.mov.stamp(a, n) if leg.mov else "", "card": leg.pic.card(a, n)}

    def whole(self, leg, a, n, names):
        """Is it finished, and of the plates that are here? (Where they are not, it is taken as it came.)"""
        c = self.cell(leg.at + a)
        if not all(c.has(x, self.how(x)) for x in (*names, "small", "far")):
            return False
        here = self.dev and leg.pic and leg.pic.there(a, n) and (not leg.mov or all(leg.mov.files[a : a + n]))
        return not here or c.fits(self.what(leg, a, n)) and not self.owed(leg, a, n)

    def owed(self, leg, a, n):
        """The sharp stills this cell is to bring and hasn't (a stop may be moved after it was packed): {which of its pictures: milliseconds}."""
        if not leg.pic or leg.pic.size[0] < 1.2 * W:
            return {}
        i0, c = leg.at + a, self.cell(leg.at + a)
        own = lambda ms: c.has(f"rest-{ms}", self.how("rest")) and c.has(f"rest-{ms}-own", self.how("own"))
        return {self.lead + k - i0: ms for _, _, k, ms in self.stands() if i0 <= self.lead + k < i0 + n and not own(ms)}

    def deal(self, names=()):
        """For every cell what it is made of: its plates, if it is finished (here or elsewhere), or the filler. [(leg, first, how many)]"""
        self.parts, self.gone = [], []
        for real, rough, a, n in self.cells:
            part = real
            if self.live and not self.whole(real, a, n, names):
                self.gone.append((real.at + a) // CELL)
                part = rough or real
            self.parts.append((part, a, n))
        self.starts = [leg.at + a for leg, a, _ in self.parts]
        (self.work / "marks.json").write_text(json.dumps(MARKS))

    def part(self, i):
        """Where the source picture `i` comes from is (counted from the very first)."""
        return self.parts[bisect_right(self.starts, i) - 1]

    def at(self, i):
        """The source picture `i` comes from, and its number there."""
        leg = self.part(i)[0]
        return leg.pic, i - leg.at

    def span(self, k):
        """A cell, in seconds of the film."""
        real, _, a, n = self.cells[k]
        s = (real.at + a - self.lead) / self.fps
        return f"{s:.1f} to {s + n / self.fps:.1f} s"

    def gop(self, codec):
        return getattr(self.a, "gop_" + codec)

    def code(self, name, args, pic, low, n, cargs, dst, most=None):
        """
        One encode: pictures (`args`: ffmpeg's input of them; `pic`: what is done to them) with their strips (`low`, as bytes)
        underneath. `most`: boxes of them that count for more, and by how many steps (reading.py). What comes out is counted.
        """
        codec, shape = STREAMS[name]
        tmp = dst.with_name(dst.name + ".part")
        graph = f"[0:v]{pic}[p];{UNDER};[p][s]vstack=2:shortest=1" + (f"[all];{reading.graph('[all]', '[out]', *most, BITS[codec])}" if most else "[out]")
        # (By way of a file: with its boxes it is too long for a command line.)
        said = dst.with_name(dst.name + ".graph")
        said.write_text(graph, encoding="utf-8")
        fine, _, why = ffmpeg(["-y", *args, *under(shape, BITS[codec], self.fps), "-/filter_complex", said, "-map", "[out]",
                               "-frames:v", n, "-fps_mode", "passthrough", *cargs, tmp], low)
        said.unlink()
        if not fine:
            sys.exit(f"ffmpeg failed on {dst.name}:\n{why[-3000:]}")
        got = len(SPLIT[codec](tmp.read_bytes()))
        if got != n:
            sys.exit(f"{dst.name}: {got} pictures came out of {n}\n{why[-2000:]}")
        tmp.replace(dst)

    # one encode of a stretch (`a`: counted from its leg's first picture), from the cache if it is there
    def stretch(self, name, crf, leg, a, n, preset=None, tag="part"):
        codec, shape = STREAMS[name]
        if self.live and not leg.rough:
            return self.cell(leg.at + a).at(name), 0
        gop = self.gop(codec)
        if leg.rough:
            crf, preset, tag = ROUGH[codec], "quick", "rough"
        cargs = codec_args(codec, crf, gop, preset, shape.level["at"])
        pic = None if self.a.coded else picture_chain("", leg.pic.size, leg.pic.full, self.lift, shape.size, bits=BITS[codec])
        key = digest(leg.pic.stamp(a, n), leg.dep.stamp(a, n) if leg.dep else "", leg.mov.stamp(a, n) if leg.mov else "", pic, strip.MADE, [shape.coded, shape.rows], cargs, n)
        dst = self.work / f"{'way' if self.lead and not leg.at else tag}-{name}-{a:06d}-{key}.{SUFFIX[codec]}"
        if dst.exists():
            return dst, 0
        t = time.time()
        if pic:
            self.code(name, leg.pic.args(a, n), pic, (s[0] for s in strips(leg.dep, leg.mov, a, n, [(shape, BITS[codec])])), n, cargs, dst)
        else:
            tmp = dst.with_name(dst.name + ".part")
            fine, _, why = ffmpeg(["-y", *leg.pic.args(a, n), "-map", "0:v", "-pix_fmt", YUV[BITS[codec]], "-frames:v", n, "-fps_mode", "passthrough", *cargs, tmp])
            if not fine or len(SPLIT[codec](tmp.read_bytes())) != n:
                sys.exit(f"ffmpeg failed on frames {a} to {a + n} ({name}):\n{why[-3000:]}")
            tmp.replace(dst)
        return dst, time.time() - t

    # ---- from plates ----------------------------------------------------------------------------

    def master(self, args, feed, was, n, tag, shapes):
        """Pictures as the film has them (`args`, `feed`: ffmpeg's input of them, `was`: how large they come), in ten bits, one file for each size, for the encoders to read."""
        shapes = sorted(shapes, key=lambda s: s.size)
        g = [f"[0:v]split={len(shapes)}" + "".join(f"[v{i}]" for i in range(len(shapes)))]
        out, made = [], {}
        for i, shape in enumerate(shapes):
            g.append(f"{picture_chain(f'[v{i}]', was, True, self.lift, shape.size, bits=10)}[o{i}]")
            made[shape.tag] = self.work / f"master-{tag}{shape.tag}.mkv"
            out += ["-map", f"[o{i}]", "-frames:v", n, "-fps_mode", "passthrough", "-c:v", "ffv1", "-level", "3", "-g", "1", "-slices", "16", "-slicecrc", "0", *BT709, made[shape.tag]]
        if shutil.disk_usage(self.work).free < 3e9:
            sys.exit(f"less than 3 GB free on the disk of {self.work}: nothing more is encoded")
        fine, _, why = ffmpeg(["-y", *args, "-filter_complex", ";".join(g), *out], feed)
        if not fine:
            sys.exit(f"ffmpeg failed on the plates of {tag}:\n{why[-3000:]}")
        return made

    def from_master(self, x, master, rows, want, n, cargs, dst, most=None):
        """One of the streams, from there."""
        codec, shape = STREAMS[x]
        j = want.index((shape, BITS[codec]))
        self.code(x, ["-r", f"{self.fps:g}", "-i", master[shape.tag]], TO_EIGHT if BITS[codec] == 8 else "setsar=1", (r[j] for r in rows), n, cargs, dst, most)

    def bright(self, files, size, every=1):
        """The brightness of these films' pictures, every so many of them, in ten bits: one of each at a time."""
        import numpy as np

        w, h = size
        one = f"crop={w}:{h}:0:0,select='not(mod(n\\,{every}))',format=gray10le"
        some = ["-threads", str(CORES or 4), "-r", f"{self.fps:g}"]
        inputs = [x for f in files for x in (*some, "-i", str(f))]
        graph = ";".join(f"[{i}:v]{one}[v{i}]" for i in range(len(files))) + (";" + "".join(f"[v{i}]" for i in range(len(files))) + f"vstack={len(files)}[o]" if len(files) > 1 else "")
        p = subprocess.Popen([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-filter_complex_threads", "2", *inputs,
                              "-filter_complex", graph, "-map", "[o]" if len(files) > 1 else "[v0]", "-fps_mode", "passthrough", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, **QUIET)
        size = 2 * w * h * len(files)
        while len(b := p.stdout.read(size)) == size:
            yield np.frombuffer(b, "<u2").reshape(len(files), h, w)
        if p.wait():
            sys.exit(f"{files[-1]} can't be looked at")

    def printed(self, shape, master):
        """In which blocks of a cell's pictures there is print, in this size (reading.py). Looked for once."""
        if shape.tag not in self.print:
            with ThreadPoolExecutor(max(1, min(4, CORES or 4))) as ex:
                self.print[shape.tag] = list(ex.map(lambda v: reading.where(v[0]), self.bright([master[shape.tag]], shape.size)))
        return self.print[shape.tag]

    def left(self, x, master, dst, every=3):
        """How much is left of the picture where least is (faith.py), and how much of the print (reading.py), against its master: of every third of its pictures."""
        shape = STREAMS[x][1]
        has, reads, at = [], [], self.printed(shape, master)
        for i, (a, b) in enumerate(self.bright([master[shape.tag], dst], shape.size, every)):
            has.append(faith.worst(faith.fields(a, b)))
            m = at[i * every]
            reads.append(reading.kept(a, b, m) if m.sum() >= 12 else None)
        if not has:
            sys.exit(f"{dst.name} can't be compared with its master")
        return faith.worst(has, 0.25), reading.left(reads)

    def fine(self, x, master, rows, want, n, dst):
        """
        One of a cell's streams, in the quality that was settled on, or a finer one where that leaves too little of the picture
        (--floor) or of the print on the cards (--reads): as much finer as it seems to need, and once more if that wasn't enough.
        Returns the quality, by how many steps the print is finer than that, and what is left of the picture and of the print.
        """
        codec, shape = STREAMS[x]
        q, floor, read, went, most = self.crf[x], self.a.floor, self.a.reads, [], 0
        finest = q - PRINT[codec][1]
        for last in (False, False, True):
            boxes = (reading.boxes(self.printed(shape, master)), most) if most else None
            self.from_master(x, master, rows, want, n, codec_args(codec, q, self.gop(codec), None, shape.level["at"]), dst, boxes)
            if not floor:
                return q, 0, None, None
            has, reads = self.left(x, master, dst)
            went.append(f"{q:g}{f' (print {most} finer)' if most else ''}: {has:.3f}, {reads:.3f}")
            # (A hair under it is near enough.)
            low, faint = has < floor - 0.004, read and reads < read - 0.004
            if last or not (low or faint):
                break
            was, by = (q, most), 0
            if low:
                gain, top = FINER[codec]
                by = min(top, max(1, math.ceil((floor - has) / gain * (1 if codec == "av1" else 2)) / (1 if codec == "av1" else 2)))
                q -= by
            if faint:
                gain, top = PRINT[codec]
                need = math.ceil((read - reads) / gain)
                if codec == "av1":
                    q = min(q, max(finest, was[0] - max(1, need)))
                else:
                    # (A step for the whole picture does as much for its print as two and a half of its own. Where tiles fly everywhere
                    # print is everywhere too, and made finer by itself it takes the bytes that the tiles behind it need.)
                    most = min(top, most + max(0 if by else 1, math.ceil(need - 2.5 * by)))
            if (q, most) == was:
                break
        if len(went) > 1:
            say(f"    {x}, what is left where least is, and of the print: " + "; then ".join(went))
        return q, most, round(has, 4), round(reads, 4)

    def seams(self):
        """The pictures beside the film's joins."""
        return {0, self.lead - 2, self.lead - 1, self.lead, self.lead + 1} if self.lead else set()

    def make(self, leg, a, n, names):
        """A cell: its plates are developed once, and everything the page gets of them is made of that."""
        import numpy as np
        from PIL import Image

        i0, c, t0 = leg.at + a, self.cell(leg.at + a), time.time()
        if self.going and not (leg.mov and all(leg.mov.files[a : a + n])):
            sys.exit(f"--moves: they are not all there for {self.span(i0 // CELL)}. Nothing encoded.")
        c.begin(self.what(leg, a, n), first=i0, n=n, way=self.way, fps=self.fps)
        todo = [x for x in names if not c.has(x, self.how(x))]
        # Some of them are wanted by themselves, too: the small ones for the sheets, the stills, and those beside the film's joins.
        small = [] if c.has("small", self.how("small")) else [i for i in range(n) if (i0 + i) % self.step == 0]
        still = self.owed(leg, a, n)
        see = [i for i in range(n) if i0 + i in self.seams() and not c.has(f"see-{i0 + i}", "1")]
        alone, kept = {*small, *still, *see}, {}

        def tap():
            for i, b in enumerate(leg.pic.feed(a, n)):
                if i in alone:
                    kept[i] = b
                yield b

        master = self.master(leg.pic.args(a, n), tap(), leg.pic.size, n, f"{i0 // CELL:03d}", {STREAMS[x][1] for x in todo}) if todo else {}
        for i in alone - {*kept}:
            kept[i] = next(iter(leg.pic.feed(a + i, 1)))
        times = {"develop": time.time() - t0}
        size = leg.pic.size

        def raw(ks, chain, w, h):
            fine, out, why = ffmpeg([*leg.pic.args(a, n), "-frames:v", len(ks), "-vf", f"{chain}scale={w}:{h}:flags=area,format=rgb24", "-fps_mode", "passthrough", "-f", "rawvideo", "-"], [kept[k] for k in ks])
            if not fine or len(out) != len(ks) * w * h * 3:
                sys.exit(f"the small pictures of {self.span(i0 // CELL)}: {why[-800:]}")
            return Image.frombytes("RGB", (w, h * len(ks)), out)

        if small:
            raw(small, to_sixteen(True, self.lift) if self.lift > 0 else "", 320, 180).save(c.path / "small.png")
        if not c.has("small", self.how("small")):
            if not small:
                (c.path / "small.png").write_bytes(b"")
            c.put("small", "small.png", self.how("small"), n=len(small))
        for i in see:
            raw([i], "", 960, 540).save(c.path / f"see-{i0 + i}.png")
            c.put(f"see-{i0 + i}", f"see-{i0 + i}.png", "1")
        if not c.has("far", "1"):
            z = np.frombuffer(leg.dep.raw(a, n, "gray", (DW, DH)), np.uint8).reshape(n * 54, 5, 96, 5)
            Image.fromarray(np.uint8(z.mean((1, 3)) + 0.5)).save(c.path / "far.png", optimize=True)
            c.put("far", "far.png", "1")
        for i, ms in still.items():
            t = time.time()
            to = tuple(map(int, self.a.rest_size.split("x")))
            if to != size:
                sys.exit(f"plates: {size[0]}x{size[1]}, and the stills are to be {to[0]}x{to[1]} (--rest-size)")
            avif(lift_curve(self.lift, np.frombuffer(kept[i], "<u2").reshape(size[1], size[0], 3).astype(np.float32) / 65535), self.a.rest_crf, c.path / f"rest-{ms}.avif")
            c.put(f"rest-{ms}", f"rest-{ms}.avif", self.how("rest"))
            avif(lift_curve(self.lift, smaller(kept[i], size, (W, H)).astype(np.float32) / 65535), self.a.own_crf, c.path / f"rest-{ms}-own.avif")
            c.put(f"rest-{ms}-own", f"rest-{ms}-own.avif", self.how("own"))
            times["still"] = time.time() - t
        kept.clear()
        if todo:
            self.print = {}
            want = list(dict.fromkeys((STREAMS[x][1], BITS[STREAMS[x][0]]) for x in todo))
            rows = list(strips(leg.dep, leg.mov, a, n, want))
            for x in todo:
                t = time.time()
                dst = c.path / f"{x}.{SUFFIX[STREAMS[x][0]]}"
                q, most, left, reads = self.fine(x, master, rows, want, n, dst)
                c.put(x, dst.name, self.how(x), crf=q, left=left, print=most, reads=reads)
                times[x] = time.time() - t
            for f in master.values():
                f.unlink()
        return times

    def fill(self, names, only=None):
        """What is new among the plates, cell by cell. (`only`: just these cells, and everything they need must be here.)"""
        start, new = time.time(), []
        for k, (real, _, a, n) in enumerate(self.cells):
            if only is not None and k not in only or self.whole(real, a, n, names):
                continue
            if real.pic and real.pic.there(a, n):
                new.append(k)
            elif only is not None:
                sys.exit(f"cell {k}, {self.span(k)}: its plates (and the {self.dev.reach} on either side) are not all here")
        for i, k in enumerate(new):
            took = time.time() - start
            if self.a.minutes and took > self.a.minutes * 60:
                say(f"  {len(new) - i} cells are left for the next time")
                break
            real, _, a, n = self.cells[k]
            times = self.make(real, a, n, names)
            size = sum(f["bytes"] for x, f in self.cell(real.at + a).files.items())
            say(f"  cell {k} ({i + 1} of {len(new)}): {self.span(k)}, {size / 1e6:.1f} MB; seconds: " + ", ".join(f"{x} {t:.0f}" for x, t in times.items()))
        self.deal(names)

    def said(self):
        """What is there of the film and what is still the filler, in seconds of film: [[from, to], ...] of the latter."""
        drafts = []
        for leg, a, n in self.parts:
            if leg.rough:
                s, e = (leg.at + a - self.lead) / self.fps, (leg.at + a + n - self.lead) / self.fps
                if drafts and drafts[-1][1] == s:
                    drafts[-1][1] = e
                else:
                    drafts.append([s, e])
        return [[round(s, 3), round(e, 3)] for s, e in drafts]

    def fit(self, name, mb):
        """The quality that brings the whole film to about `mb` megabytes, found on a tenth of it."""
        codec = STREAMS[name][0]
        gop = self.gop(codec)
        leg = self.parts[-1][0]
        run = gop * 4
        k = max(1, min(12, self.n // (run * 3)))
        at = [int((i + 0.5) / k * (self.n - run) / gop) * gop for i in range(k)]
        lo, hi, start = {"h264": (17, 34, 26), "hevc": (17, 36, 26), "av1": (24, 60, 42)}[codec]
        seen = {}

        def size(crf):
            if crf not in seen:
                b = 0
                for a in at:
                    f, _ = self.stretch(name, crf, leg, a, run, preset="6" if codec == "av1" else "medium", tag="try")
                    b += f.stat().st_size
                seen[crf] = b / (run * k) * self.n / 1e6
                say(f"  {name} at quality {crf}: about {seen[crf]:.0f} MB for the film")
            return seen[crf]

        crf = start
        for _ in range(4):
            s = size(crf)
            if len(seen) == 1:
                step = round(math.log(s / mb) / (0.062 if codec == "av1" else 0.115))
            else:
                (c0, s0), (c1, s1) = sorted(seen.items())[:2] if len(seen) == 2 else sorted(seen.items(), key=lambda q: abs(q[1] - mb))[:2]
                slope = (math.log(s1) - math.log(s0)) / (c1 - c0)
                step = round((math.log(mb) - math.log(s)) / slope) if slope else 0
            nxt = max(lo, min(hi, crf + step))
            if nxt in seen:
                break
            crf = nxt
        best = min(seen, key=lambda c: abs(math.log(seen[c] / mb)))
        say(f"  {name}: quality {best}")
        return best

    def choose(self, names):
        """The quality of every stream: as it was asked for; for plates the settled one (they come over days: what is made today must fit what comes tomorrow); else what brings it to its weight."""
        for name in names:
            opt = name.replace("-", "_")
            self.crf[name] = getattr(self.a, opt) or (SETTLED[name] if self.live else self.fit(name, getattr(self.a, opt + "_mb") * self.weight))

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
        gop, crf = self.gop(codec), self.crf[name]
        say(f"{name}:")
        preset = "quick" if a.quick else None
        if a.jobs > 1:
            with ThreadPoolExecutor(a.jobs) as pool:
                for i, _ in enumerate(pool.map(lambda q: self.stretch(name, crf, *q, preset), self.parts)):
                    if i % 5 == 4 or i + 1 == len(self.parts):
                        say(f"  part {i + 1} of {len(self.parts)}")
        chunks, cur, first, total = [], [], 0, 0
        # (The lighter film is for thin lines: there a landing waits for every byte that comes before its picture, and so
        # does a film that changes over to it midway. A second of film in each, more or less.)
        target = a.chunk * (0.25 if shape is LIGHT else 1.6 if shape is BIG else 1) * 1e6

        def close():
            nonlocal cur, first
            if not cur:
                return
            head = struct.pack("<4sIII", b"NDF1", first, len(cur), 16 + 4 * len(cur))
            table = struct.pack(f"<{len(cur)}I", *[len(d) | (0x80000000 if k else 0) for d, k in cur])
            data = head + table + b"".join(d for d, _ in cur)
            chunks.append([self.name(f"{name}-{first:05d}", "bin", data), len(data), first])
            first += len(cur)
            cur = []

        for leg, p0, n in self.parts:
            f, took = self.stretch(name, crf, leg, p0, n, preset)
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
            # (And at the end of every part: what is made anew there leaves the files after it as they are.)
            close()
            if took and not a.jobs > 1:
                say(f"  {(leg.at + p0 + n) / self.all * 100:5.1f}%  {total / 1e6:6.1f} MB  ({n / took:.0f} frames a second)")
        if first != self.all:
            sys.exit("frames went missing")
        # (What the floor did: --floor.)
        own = [(self.cell(leg.at + p0).files[name], leg.at + p0) for leg, p0, _ in self.parts if self.live and not leg.rough]
        finer = [at for f, at in own if f.get("crf", crf) < crf]
        if any(f.get("left") for f, _ in own):
            low = min((f["left"], at) for f, at in own if f.get("left"))
            say(f"  {len(finer)} of {len(own)} stretches are finer than {crf:g}" + (f" (cells {ranges(sorted(k // CELL for k in finer))})" if finer else "") + f"; least is left at {(low[1] - self.lead) / self.fps:.1f} s: {low[0]:.3f}")
        if any(f.get("reads") for f, _ in own):
            low, more = min((f["reads"], at) for f, at in own if f.get("reads")), [at for f, at in own if f.get("print")]
            say(f"  the print is made finer in {len(more)} of them" + (f" (cells {ranges(sorted(k // CELL for k in more))})" if more else "") + f"; least of it is left at {(low[1] - self.lead) / self.fps:.1f} s: {low[0]:.3f}")
        out = {"name": name, "codec": shape.level[codec], "gop": gop, "crf": crf, "bytes": sum(c[1] for c in chunks)}
        if shape is not FULL:
            out |= {"size": shape.size, "coded": shape.coded, "depth": shape.where()}
        return {**out, "chunks": chunks}

    def weigh(self, name):
        """Megabytes: what there is of a stream from the plates, and what the whole of it will weigh: every cell's share, as the same cells of the filler have it."""
        sizes = [0 if leg.rough else self.stretch(name, self.crf[name], leg, a, n)[0].stat().st_size for leg, a, n in self.parts]
        if not any(sizes):
            return None
        share = [self.stretch("h264", 0, rough, a, n)[0].stat().st_size for _, rough, a, n in self.cells]
        return sum(sizes) / 1e6, sum(sizes) / sum(q for q, z in zip(share, sizes) if z) * sum(share) / 1e6

    # the sheets of small pictures that stand in while the real ones are on their way
    def posters(self):
        from PIL import Image
        import io

        step, pw, ph, cols, rows = self.step, 320, 180, 8, 5
        per = cols * rows
        n = (self.all + step - 1) // step

        def small(leg, a, m):
            """Those of one part, from the cache if they are there."""
            ks = [k for k in range(a, a + m) if (leg.at + k) % step == 0]
            if not ks:
                return b""
            if self.live and not leg.rough:
                return Image.open(self.cell(leg.at + a).at("small")).convert("RGB").tobytes()
            crop = "crop=1920:1080:0:0," if self.a.coded else ""
            src, pick = leg.pic.some(ks), ""
            if src is None:  # (a video: all of the part goes by)
                src, pick = leg.pic, f"select='eq(mod(n\\,{step})\\,{ks[0] - a})',"
            graph = f"{crop}{pick}{self.grade_only(leg.pic)}scale={pw}:{ph}:flags=area,format=rgb24"
            f = self.work / f"small-{leg.at + a:06d}-{hashlib.sha1(json.dumps([leg.pic.stamp(a, m), graph, len(ks)]).encode()).hexdigest()[:16]}.rgb"
            if not f.exists():
                src_args, feed = (src.args(0, len(ks)), src.feed(0, len(ks))) if not pick else (src.args(a, m), None)
                fine, out, why = ffmpeg([*src_args, "-frames:v", len(ks), "-vf", graph, "-fps_mode", "passthrough", "-f", "rawvideo", "-"], feed)
                if not fine or len(out) != len(ks) * pw * ph * 3:
                    sys.exit(f"the small pictures from {a} on: {len(out) // (pw * ph * 3)} of {len(ks)}\n{why[-800:]}")
                f.write_bytes(out)
            return f.read_bytes()

        with ThreadPoolExecutor(max(1, self.a.jobs)) as pool:
            all_ = b"".join(pool.map(lambda q: small(*q), self.parts))
        one = pw * ph * 3
        if len(all_) != n * one:
            sys.exit(f"{len(all_) // one} small pictures of {n}")
        sheets = []
        for i in range(0, n, per):
            some = all_[i * one : (i + per) * one]
            f = self.work / f"sheet-{hashlib.sha1(some + bytes([self.a.poster_quality])).hexdigest()[:16]}.avif"
            if not f.exists():
                sheet = Image.new("RGB", (cols * pw, rows * ph))
                for k in range(len(some) // one):
                    sheet.paste(Image.frombytes("RGB", (pw, ph), some[k * one : (k + 1) * one]), (k % cols * pw, k // cols * ph))
                buf = io.BytesIO()
                sheet.save(buf, "AVIF", quality=self.a.poster_quality, speed=4, subsampling="4:2:0")
                f.write_bytes(buf.getvalue())
            sheets.append(self.name(f"sheet-{len(sheets):02d}", "avif", f.read_bytes()))
        size = sum((self.out / s).stat().st_size for s in sheets)
        say(f"posters: {n} in {len(sheets)} sheets, {size / 1e6:.2f} MB")
        return {"step": step, "w": pw, "h": ph, "cols": cols, "rows": rows, "count": n, "sheets": sheets}

    def grade_only(self, src):
        """The lift alone (the sheets are shown through the same curve back as the film)."""
        if self.lift <= 0 or self.a.coded:
            return ""
        return to_sixteen(src.full, self.lift)

    # for browsers that can only play a video: the picture alone, finished, in one file
    def tape(self, names):
        """The film as plain videos, for browsers that can do no better: made of the finished stream, in pieces of some sixteen seconds (the page fetches one whole before it shows it)."""
        name = next((x for x in ("hevc", "h264") if x in names), None)
        if not name:
            sys.exit("the fallback is made of the film's HEVC or H.264: --only must have one of them")
        parts = [self.stretch(name, self.crf[name], leg, a, n, "quick" if self.a.quick else None)[0] for leg, a, n in self.parts]
        chain = picture_chain(f"[0:v]crop={W}:{H}:0:0,", (W, H), False, 0, (1280, 720), self.back()) + "[out]"
        # (Every second picture will do for it: few will ever see it, and it weighs half.)
        half = 2 if self.fps > 40 else 1
        if half > 1:
            chain = "[0:v]select='not(mod(n\\,2))'," + chain[len("[0:v]") :]
        gop = 48 // half
        x = f"keyint={gop}:min-keyint={gop}:scenecut=0:open-gop=0:bframes=0:ref=3:aq-mode=3:aq-strength=1.0"
        cargs = ["-c:v", "libx264", "-preset", "veryfast" if self.a.quick else "slow", "-profile:v", "high", "-crf", str(self.a.tape), "-maxrate", "6000k", "-bufsize", "12000k", "-x264-params", x, *BT709]
        per = max(1, round(16 * self.fps / 48)) * 48
        firsts = list(range(0, self.all, per))
        if len(firsts) > 1 and self.all - firsts[-1] < per / 4:
            firsts.pop()  # (a short end goes with the piece before it)
        key = digest([mark(f) for f in parts], chain, cargs, firsts)
        made = [self.work / f"tape-{key}-{i:02d}.mp4" for i in range(len(firsts))]
        if not all(f.exists() for f in made):
            if self.a.join:
                say("  WARNING: no fallback: --make tape makes it (minutes of all the cores there are)")
                return None
            room = self.work / "tape.new"
            shutil.rmtree(room, ignore_errors=True)
            room.mkdir()
            cut = ["-segment_frames", ",".join(str(k // half) for k in firsts[1:])] if len(firsts) > 1 else ["-segment_time", "100000"]
            fine, _, why = ffmpeg(["-y", "-framerate", f"{self.fps:g}", "-f", STREAMS[name][0], "-i", "-", "-filter_complex", chain, "-map", "[out]", "-r", f"{self.fps / half:g}", *cargs,
                                   "-f", "segment", "-segment_format", "mp4", "-segment_format_options", "movflags=+faststart:video_track_timescale=60000", *cut, "-reset_timestamps", "1", room / "%02d.mp4"],
                                  (f.read_bytes() for f in parts))
            if not fine:
                sys.exit(f"ffmpeg failed on the fallback:\n{why[-3000:]}")
            for i, f in enumerate(made):
                n, want = int(Source.look(room / f"{i:02d}.mp4", count=True)["nb_read_packets"]), -(-((firsts[i + 1] if i + 1 < len(firsts) else self.all) - firsts[i]) // half)
                if n != want:
                    sys.exit(f"piece {i} of the fallback has {n} pictures of {want}")
            for f in self.work.glob("tape-*.mp4"):
                f.unlink()
            for i, f in enumerate(made):
                (room / f"{i:02d}.mp4").replace(f)
            shutil.rmtree(room)
        pieces = []
        for i, f in enumerate(made):
            data = f.read_bytes()
            pieces.append([self.name(f"tape-{i:02d}", "mp4", data), len(data), firsts[i]])
        size = sum(p[1] for p in pieces)
        say(f"fallback: {len(pieces)} MP4s, {size / 1e6:.1f} MB, the heaviest {max(p[1] for p in pieces) / 1e6:.1f}")
        return {"size": [1280, 720], "bytes": size, "pieces": pieces}

    def back(self):
        """The curve that takes back the lift the streams were given (or the frames themselves)."""
        return self.meta.get("ungrade") or (ungrade_of(self.lift) if self.lift > 0 and not self.a.coded else None)

    # ---- the start screen ------------------------------------------------------------------

    def door(self, names):
        """The lamp at every angle, as short streams of their own (one beside each of the film's), each with its depth and its moves underneath; and the still."""
        a = self.a
        box = Cell(self.work / "door")
        folder, plates = of_plates(a.door)
        if Path(folder).is_dir():
            src = Source(folder, 60)
            n = src.count
            if n % 2 == 0 or n < 3:
                sys.exit(f"{folder}: {n} pictures; there must be a middle one")
            order, ends = door_order(n)
            files = [src.files[i] for i in order]
            # (The light in them is that of the way in's first moment.)
            pics = Plates(files, [-self.way / self.fps] * n, 60, self.dev) if plates else Source.listing(files, 60)
            deps = [f.with_name(f.name[: -len(f.suffix)] + ".z.png") for f in files]
            dep = Source.listing(deps, 60) if all(f.exists() for f in deps) else None
            going = [Path(a.door_moves) / f"{i:05d}.m.png" for i in order] if a.door_moves else []
            if going and not (dep and all(f.exists() for f in going)):
                sys.exit(f"--door-moves: {sum(not f.exists() for f in going)} of {n} are not in {a.door_moves}" if dep else f"--door-moves: no depth pictures beside those in {folder}")
            mov = Source.listing(going, 60) if going else None
            what = {"plates": pics.stamp(0, n), "depth": dep.stamp(0, n) if mov else "", "moves": mov.stamp(0, n) if mov else "", **({"card": pics.card(0, n)} if plates else {})}
            if not box.fits(what) and a.join:
                sys.exit("the start screen that was made is not of these pictures: --make door")
            if not a.join:
                box.begin(what, count=n, deep=bool(mov))
                self.lamp_pictures(box, pics, dep if mov else None, mov, n, names)
        elif not box.note.get("what"):
            sys.exit(f"--door: {folder} is not there, and no machine has made it")
        n, deep = box.note["count"], box.note["deep"]
        order, ends = door_order(n)
        mid = n // 2
        say(f"door: {n} pictures" + ("" if deep else ", without their depth or their moves: the lamp's light will fade from one into the next"))
        if a.make:
            return None
        to = self.out / "door"
        to.mkdir(parents=True, exist_ok=True)
        for name in STILLS:
            if not (to / name).exists() or (to / name).read_bytes() != box.at(name).read_bytes():
                shutil.copyfile(box.at(name), to / name)
        say("  still: " + ", ".join(f"{name} {(to / name).stat().st_size / 1024:.0f} KB" for name in STILLS))
        streams = []
        for name in names:
            codec, shape = STREAMS[name]
            data = box.at(name).read_bytes()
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
            streams.append({"name": name, "codec": shape.level[codec], "gop": n, "crf": box.files[name]["crf"], "bytes": sum(c[1] for c in chunks), "size": shape.size, "coded": shape.coded if deep else shape.size, **({"depth": shape.where()} if deep else {}), "chunks": chunks})
            much = streams[-1]["bytes"] / n > 60e3 * (shape.size[1] / H) ** 2 + 10e3
            say(f"  {name}: {streams[-1]['bytes'] / 1e6:.2f} MB ({', '.join(f'{c[1] / 1e6:.2f}' for c in chunks)})" + ("   WARNING: far too much: the start screen should come in a second or two" if much else ""))
        m = self.meta.get("door", {})
        out = {"count": n, "reach": m.get("reach", 16), "order": order, "focus": m.get("focus", [0.6, 0.42]), "streams": streams}
        track = m.get("track") or door_track(m.get("lamp"), m.get("camera") or (self.meta.get("camera") or [[0] * 9])[0][1:], n, out["reach"])
        if track:
            out["track"] = [[round(float(v), 5) for v in q] for q in track]
            say(f"  the lamp hangs at {track[mid][0]:.3f}, {track[mid][1]:.3f} on the middle picture, and swings from {track[0][0]:.3f} to {track[-1][0]:.3f}")
        elif not deep:
            say("  WARNING: no door.lamp in the meta: between two pictures the lamp will be seen twice")
        return out

    def lamp_pictures(self, box, pics, dep, mov, n, names):
        """What the start screen is made of, into its folder: developed once, for all of them."""
        import numpy as np
        from PIL import Image

        a = self.a
        size = pics.size
        crf = lambda x: getattr(a, f"door_{STREAMS[x][0]}") + (1 if a.quick else 0)

        def how(x):
            codec, shape = STREAMS[x]
            chain = picture_chain("", size, pics.full, self.lift, shape.size, bits=10)
            return digest(chain, strip.MADE, bool(mov), [shape.coded, shape.rows], door_args(codec, crf(x), n, a.quick, shape.level["at"]))

        # What is on the screen before any script runs. Under fixed names: the page itself says them.
        for name, w in STILLS.items():
            if box.has(name, digest(w, a.door_still)):
                continue
            p = np.clip(numbers(pics, (w, w * 9 // 16)), 0, 1)
            if name.endswith("avif"):
                avif(p, a.door_still, box.path / name, 2)
            else:
                Image.fromarray(np.uint8(p * 255 + 0.5)).save(box.path / name, quality=84, optimize=True, progressive=True)
            box.put(name, name, digest(w, a.door_still))
        if not box.has("see", "1"):
            Image.fromarray(np.uint8(self.small(pics, 0) + 0.5)).save(box.path / "see.png")
            box.put("see", "see.png", "1")
        todo = [x for x in names if not box.has(x, how(x))]
        if not todo:
            return
        t = time.time()
        if isinstance(pics, Plates):
            args, feed = pics.args(0, n), pics.feed(0, n)
        else:
            args, feed = pics.listed(pics.files), None
        master = self.master(args, feed, size, n, "door", {STREAMS[x][1] for x in todo})
        want = list(dict.fromkeys((STREAMS[x][1], BITS[STREAMS[x][0]]) for x in todo))
        rows = list(strips(dep, mov, 0, n, want)) if dep else None
        say(f"  door: {time.time() - t:.0f} s to develop")
        for x in todo:
            t = time.time()
            codec, shape = STREAMS[x]
            dst = box.path / f"{x}.{SUFFIX[codec]}"
            cargs = door_args(codec, crf(x), n, a.quick, shape.level["at"])
            if rows:
                self.from_master(x, master, rows, want, n, cargs, dst)
            else:
                tmp = dst.with_name(dst.name + ".part")
                fine, _, why = ffmpeg(["-y", "-i", master[shape.tag], *(["-vf", TO_EIGHT] if BITS[codec] == 8 else []), "-frames:v", n, "-fps_mode", "passthrough", *cargs, tmp])
                if not fine:
                    sys.exit(f"ffmpeg failed on the start screen:\n{why[-3000:]}")
                tmp.replace(dst)
            box.put(x, dst.name, how(x), crf=crf(x))
            say(f"  door, {x}: {dst.stat().st_size / 1e6:.2f} MB in {time.time() - t:.0f} s")
        for f in master.values():
            f.unlink()

    # ---- the joins ---------------------------------------------------------------------------

    def small(self, src, k):
        """Picture `k` of a source, 960 x 540, as it was given."""
        import numpy as np

        _, out, why = ffmpeg([*src.args(k, 1), "-frames:v", 1, "-vf", "scale=960:540:flags=area,format=rgb24", "-f", "rawvideo", "-"], src.feed(k, 1))
        if len(out) != 960 * 540 * 3:
            sys.exit(f"{src.path}: picture {k} can't be read: {why[-300:]}")
        return np.frombuffer(out, np.uint8).reshape(540, 960, 3).astype(np.float32)

    def read(self, file, size=None):
        """A small picture that was kept, as numbers."""
        from PIL import Image
        import numpy as np

        im = Image.open(file).convert("RGB")
        return np.asarray(im.resize(size, Image.BOX) if size else im, np.float32)

    def view(self, i):
        """Picture `i` of the stream, 960 x 540 (of a finished cell only those that were kept: those at the joins)."""
        leg, a, _ = self.part(i)
        if not self.live or leg.rough:
            return self.small(leg.pic, i - leg.at)
        c = self.cell(leg.at + a)
        return self.read(c.at(f"see-{i}")) if f"see-{i}" in c.files else None

    def far(self, k):
        """How far everything is on the film's picture `k`, very small (96 x 54)."""
        from PIL import Image
        import numpy as np

        leg, a, n = self.part(self.lead + k)
        i = self.lead + k - leg.at
        if self.live and not leg.rough:
            key = leg.at + a
            if self.page[0] != key:
                self.page = key, np.asarray(Image.open(self.cell(key).at("far")).convert("L")).reshape(-1, 54, 96)
            return self.page[1][i - a]
        if leg.dep.files:
            return np.asarray(Image.open(leg.dep.files[leg.dep.first + i]).convert("L").resize((96, 54), Image.BOX))
        if self.page[0] != "all":  # (a video file: all of it once, small)
            self.page = "all", np.frombuffer(leg.dep.raw(0, leg.dep.count, "gray", (96, 54)), np.uint8).reshape(-1, 54, 96)
        return self.page[1][i]

    page = (None, None)

    def joins(self):
        """From the lamp to the way in, and from that to the film: is it one picture on both sides?"""
        if not self.lead:
            return
        see = lambda i: self.view(self.lead + i)
        kind = lambda i: self.part(self.lead + i)[0].rough
        say("joins:")
        said = lambda what, d, far, k, bad: say(f"  {what}: {d:.1f} of 255 apart, {far:.1f} px beside each other, {k:.2f} times as light" + (f"   WARNING: {bad}" if bad else ""))
        lamp = Cell(self.work / "door")
        if self.a.door and "see" in lamp.files:
            d, far, k = alike(self.read(lamp.at("see")), see(-self.lead))
            said("the lamp hanging straight, and the way in's first", d, far, k, "it will show as a jump (another light, grade or camera?)" if d > 1.5 or far > 1.5 or abs(k - 1) > 0.05 else "")
        # The step into the film should be like the one before it and the one after.
        if kind(-1) != kind(0) or any(see(i) is None for i in (-2, -1, 0, 1)):
            return  # (one of them is still the filler, or isn't there)
        a, b, c, e = map(see, (-2, -1, 0, 1))
        (d0, f0, _), (d1, f1, k1), (d2, f2, _) = alike(a, b), alike(b, c), alike(c, e)
        most = 1.6 * max(f0, f2) + 1.5
        said(f"the way in's last, and the film's first (a step before it: {f0:.1f} px, after it: {f2:.1f})", d1, f1, k1, "it will show as a jump (another camera or light?)" if f1 > most or abs(k1 - 1) > 0.05 or d1 > 2 * max(d0, d2) + 0.8 else "")
        # (If the way in goes on to the film's own first moment, that picture is not used; it should be the same one.)
        way = self.sides[0][0].pic if not self.live else None
        last = way and way.files and next((f for f in way.path.iterdir() if re.fullmatch(r"0+", f.stem) and f.suffix.lower() in KINDS), None)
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
        items, gone, found = [], [], []
        if self.live:
            # (Each cell brings its own: the very plate the film's picture is made of.)
            for P, k, ms, _ in rests:
                leg, a, _ = self.part(self.lead + k)
                c = self.cell(leg.at + a)
                if not leg.rough and f"rest-{ms}" in c.files:
                    data = c.at(f"rest-{ms}").read_bytes()
                    items.append([self.lead + k, self.name(f"rest-{ms}", "avif", data), len(data), round(self.drift.pace(k / self.fps)[1] / self.fps if self.drift else 0, 2)])
                    if f"rest-{ms}-own" in c.files:
                        data = c.at(f"rest-{ms}-own").read_bytes()
                        items[-1] += [self.name(f"rest-{ms}-own", "avif", data), len(data)]
                elif not leg.rough:
                    say(f"  WARNING: P {P:5.2f}  {ms:6d}: no still in its cell")
            say(f"stills: {len(items)} of {len(rests)}, {size[0]}x{size[1]}, {sum(q[2] for q in items) / 1e6:.1f} MB; in the film's own size {sum(q[5] for q in items if len(q) > 5) / 1e6:.1f} MB")
            return {"size": size, "items": sorted(items)} if items else None
        if self.a.rest:
            folder, plates = of_plates(self.a.rest)
            for ms, file in Source.numbered(Path(folder), False):
                P, k, at, _ = min(rests, key=lambda r: abs(r[2] - ms))
                if abs(at - ms) > 25:
                    gone.append(f"{file.name} (the nearest rest is at {at})")
                else:
                    found.append((P, k, ms, Plates([file], [ms / 1000], 60, self.dev) if plates else Source.listing([file], 60)))
            if not found:
                say(f"  WARNING: --rest: no pictures of the rests in {folder}")
        if not found:
            return None
        say(f"stills: {len(found)}, {size[0]}x{size[1]}")

        for P, k, ms, src in found:
            how = [src.stamp(0, 1), size, self.lift, self.a.rest_crf, 2]
            made = self.work / f"rest-{ms}-{hashlib.sha1(json.dumps(how).encode()).hexdigest()[:16]}.avif"
            if not made.exists():
                avif(lift_curve(self.lift, np.clip(numbers(src, size), 0, 1)), self.a.rest_crf, made)
            data = made.read_bytes()
            # The same picture? (In the light only, a quarter of the size: how much they differ, and whether one lies beside the other.)
            film, j = self.at(self.lead + k)
            note = self.work / f"rest-{ms}-{hashlib.sha1(json.dumps([how, film.stamp(j, 1)]).encode()).hexdigest()[:16]}.json"
            if note.exists():
                differ, off = json.loads(note.read_text())
            else:
                light = np.array([0.2126, 0.7152, 0.0722], np.float32)
                a = lift_curve(self.lift, np.clip(numbers(film, (960, 540), j), 0, 1)) @ light * 255
                b = np.asarray(Image.open(io.BytesIO(data)).convert("RGB").resize((960, 540), Image.BOX), np.float32) @ light
                differ, off = round(float(np.abs(a - b).mean()), 2), round(float(beside(a, b)), 2)
                note.write_text(json.dumps([differ, off]))
            wide = self.drift.pace(k / self.fps)[1] / self.fps if self.drift else 0
            items.append([self.lead + k, self.name(f"rest-{ms}", "avif", data), len(data), round(wide, 2)])
            say(f"  P {P:5.2f}  {ms:6d}  {len(data) / 1024:4.0f} KB   differs from the film's picture by {differ:.1f} of 255, lies {off:.1f} px beside it"
                + ("   WARNING: not the same picture (another moment, camera or grade?)" if differ > 3 or off > 1.5 else ""))
        for g in gone:
            say(f"  WARNING: {g}: left out")
        items.sort()
        return {"size": size, "items": items} if items else None

    def lamps(self, rests, track):
        """
        THE LAMP IN THE READER'S HAND, at the places where the film comes to rest by night. Of each such picture the
        studio has the "surfaces" (--lamp, <sixtieths of a second>.g.jxl: what everything in it is made of, which way it
        faces, how near it is; its film/comp.py), and with them the page lights the finished picture once more, truly.
        How the lamp goes (where it hangs, how warm it is, the film's own curve) comes from the studio's model of it, so
        that the page and the model are one.
        One file each: the four pictures, one under the other, as an AVIF; behind it how near everything is, very small
        and soft: that is what the lamp in the hand goes by (the page needn't ask the graphics card for it).
        """
        import importlib.util
        import numpy as np

        folder = Path(self.a.lamp)
        model = Path(self.a.lamp_model or Path(self.a.develop or "").parent / "handlamp.py")
        if not folder.is_dir() or not model.is_file():
            sys.exit(f"--lamp: {folder if not folder.is_dir() else str(model) + ' (--lamp-model: the studio`s model of the lamp)'} is not there")
        sys.dont_write_bytecode = True
        sys.path.append(str(model.resolve().parent))
        spec = importlib.util.spec_from_file_location("handlamp", model)
        by = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(by)
        # (The night is over when nobody holds a lamp any more.)
        dark = next((t for t, v in track if v <= 0), math.inf)
        folds, (sw, sh) = 16, (80, 45)
        have = {int(f.name[:-6]) / 60: f for f in folder.glob("*.g.jxl") if f.name[:-6].isdigit()}
        items, gone, size, tones = [], [], None, []
        for P, k, ms, _ in rests:
            t = k / self.fps
            if t >= dark:
                continue
            # (A preview has fewer pictures a second: then it is the nearest.)
            at = min(have, key=lambda q: abs(q - t), default=math.inf)
            if abs(at - t) > 0.6 / min(self.fps, 60):
                gone.append(f"{round(t * 60):05d}.g.jxl")
                continue
            file = have[at]
            st = file.stat()
            made = self.work / f"lamp-{ms}-{hashlib.sha1(json.dumps([st.st_size, st.st_mtime_ns, self.a.lamp_crf, folds, sw, sh, 1]).encode()).hexdigest()[:16]}.bin"
            note = made.with_suffix(".json")
            if not made.exists() or not note.exists():
                a = by.K.unpack(str(file)).astype(np.float32) / 65535
                h, w = a.shape[0] // 4, a.shape[1]
                near = a[3 * h :, :, 1].copy()
                # (Eight bits, and less once it is encoded, are coarse for a distance: beside it goes the fine part, folded to and fro.)
                a[3 * h :, :, 2] = 1 - np.abs((near * folds) % 2 - 1)
                pic = made.with_suffix(".avif")
                avif(np.clip(a, 0, 1), self.a.lamp_crf, pic, data=True)
                soft = by.cv2.resize(by.cv2.GaussianBlur(near, (0, 0), w * 0.02), (sw, sh), interpolation=by.cv2.INTER_AREA)
                data = pic.read_bytes()
                made.write_bytes(data + np.uint8(np.clip(soft * 255 + 0.5, 0, 255)).tobytes())
                pic.unlink()
                # The same picture as the film's? (The colours of its things against the film's light: does the one lie beside the other?)
                light = np.array([0.2126, 0.7152, 0.0722], np.float32)
                leg, a0, _ = self.part(self.lead + k)
                c = self.cell(leg.at + a0) if self.live and not leg.rough else None
                own = by.cv2.resize(np.maximum(a[:h], a[h : 2 * h]) @ light, (960, 540), interpolation=by.cv2.INTER_AREA) * 255
                if c and f"rest-{ms}" not in c.files:
                    off = None  # (Its cell brought no still: nothing to hold it against.)
                else:
                    seen = self.read(c.at(f"rest-{ms}"), (960, 540)) @ light if c else numbers(leg.pic, (960, 540), self.lead + k - leg.at) @ light * 255
                    off = round(float(beside(seen, own)), 1)
                note.write_text(json.dumps([len(data), w, h, off]))
            n, w, h, off = json.loads(note.read_text())
            if size and size != [w, h]:
                sys.exit(f"--lamp: {file.name} is {w}x{h}, the others {size[0]}x{size[1]}")
            size = [w, h]
            data = made.read_bytes()
            # (Half the picture's width, a metre away.)
            lens = 0.5 * W / H / self.drift.pose(t)[2] if self.drift else math.tan(math.radians(float(by.CAM.at(t)[2])) / 2)
            items.append([self.lead + k, self.name(f"lamp-{ms}", "bin", data), n, len(data), round(lens, 5)])
            tones.append(by.curve(t))
            say(f"  P {P:5.2f}  {file.stem[:5]}  the hand's lamp: {len(data) / 1024:4.0f} KB, " + ("   WARNING: no still in its cell to hold it against" if off is None else f"lies {off:.1f} px beside the film" + ("   WARNING: not the same picture?" if off > 6 else "")))
        for g in gone:
            say(f"  WARNING: --lamp: no {g}")
        if not items:
            return None
        # The film's curve on grey, and what the lamp's own colour is before it.
        x, y = tones[0]
        for (_, z), q in zip(tones, items):
            # (By so little nobody sees it: the lamp never adds more than a seventh of white.)
            if np.abs(z - y).max() > 0.04:
                say(f"  WARNING: the film's curve is another one at {q[0]}: the lamp has the first one's everywhere")
        stops = np.linspace(math.log2(x[0]), math.log2(x[-1]), 129)
        grade = by.look.grade_at((items[0][0] - self.lead) / self.fps)
        bulb = by.C.film(np.array(by.BULB, np.float32)[None, None] * 0.18, **grade)
        warm = np.interp(np.clip(bulb, 0, 1)[0, 0], y, x) / 0.18
        say(f"the hand's lamp: {len(items)} pictures, {sum(q[3] for q in items) / 1e6:.1f} MB")
        return {
            "size": size, "folds": folds, "soft": [sw, sh], "near": by.C.NEAR, "far": by.C.FAR,
            "at": by.AT, "off": list(by.OFF), "pool": by.POOL, "warm": [round(float(v), 4) for v in warm],
            "span": [round(float(stops[0]), 3), round(float(stops[-1]), 3)],
            "curve": [round(float(v), 5) for v in np.interp(stops, np.log2(x), y)],
            "items": items,
        }

    # ---- the tracks ----------------------------------------------------------------------

    def map(self, quiet=False):
        """The film's time, as it goes to the page."""
        table = self.meta.get("map") or default_map((self.n - 1) / self.fps)
        table = [[float(p), float(t)] for p, t in table]
        for (p0, t0), (p1, t1) in zip(table, table[1:]):
            if p1 <= p0 or t1 < t0:
                sys.exit(f"map: it must rise ({[p0, t0]} then {[p1, t1]})")
        if table[-1][1] > self.seconds + 0.02 and not quiet:
            say(f"  WARNING: the map runs to {table[-1][1]:.2f} s and the film is {self.seconds:.2f} s long")
        return [[round(p, 4), round(min(t, self.seconds), 4)] for p, t in table]

    def stands(self):
        """Where the film comes to rest: [(screens of scroll, seconds, its picture, milliseconds)]."""
        if self.stood:
            return self.stood
        road, out = Road(self.map(quiet=True)), []
        for P in timeline()[0]:
            t = min(self.seconds - 1 / self.fps, road.at(P))
            k = min(self.n - 1, round(t * self.fps))
            out.append((P, t, k, round(k / self.fps * 1000)))
        self.stood = out
        return out

    def rests(self, show=True):
        """
        Every place the film comes to rest: [P, its picture, milliseconds, how much of the drift it bears]; and a table
        of them to work from: when to draw its still, how quickly the camera goes there, and, where it is quick, whether
        there is a calmer moment close by with the same words on the same picture.
        """
        road = Road(self.map())
        cards = timeline()[1]
        cam = self.meta.get("camera")
        moves = Drift(cam, self.meta.get("depth", {}), self.far, self.n, self.fps) if cam and self.deep else None
        words = lambda P: [c[:2] for c in cards if c[2] <= P <= c[3]]
        out = []
        if show:
            say("rests: draw a still for one at its ms (<ms>.png), if it is to have one")
            say("      P     ms   picture" + ("    the camera, px a second   without a still it" if moves else "   (no camera or no depth: how they move isn't known)"))
        for P, t, k, ms in self.stands():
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
        self.drift = moves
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
        if self.drift:
            # How far it may drift, all along the film (what the meta says, within what the picture bears).
            own = lambda t: next((a[1] + (b[1] - a[1]) * (t - a[0]) / max(1e-9, b[0] - a[0]) for a, b in zip(out["creep"], out["creep"][1:]) if a[0] <= t <= b[0]), out["creep"][0 if t < out["creep"][0][0] else -1][1])
            at = {i / 4: None for i in range(int(self.seconds * 4) + 1)} | {k / self.fps: r for _, k, _, r in rests}
            keys = [[t, own(t) * (self.drift.room(t, self.fps) if r is None else r)] for t, r in sorted(at.items())]
            out["creep"] = [[round(t, 3), round(k, 3)] for t, k in thin(keys, 0.01)]
        still = self.stills(rests) if self.a.rest or self.live else None
        if still:
            out["rest"] = still
        lamps = self.lamps(rests, out["lamp"]) if self.a.lamp else None
        if lamps:
            out["lamps"] = lamps
        if m.get("spots"):
            out["spots"] = [{"part": s["part"], "keys": [[round(float(v), 4) for v in q] for q in thin(sorted(s["keys"]), 0.004)]} for s in m["spots"]]
        if m.get("counts"):
            two = lambda v: [round(float(x), 2) for x in v]
            out["counts"] = {k: [two(q) for q in sorted(v)] if k == "clock" else two(sorted(v)) for k, v in m["counts"].items()}
        # Words in the picture, and how much of its width they need (a phone held upright sees less: script.ts, WHOLE).
        if m.get("whole"):
            out["whole"] = [[round(float(v), 3) for v in q] for q in sorted(m["whole"])]
        out["paper"] = m.get("paper", [29.0, 29.48])
        return out

    def json(self, streams, posters, tape, door=None):
        a = self.a
        doc = {"v": 1, "id": "", "fps": a.fps, "frames": self.all, "size": [W, H], "coded": [CW, CH]}
        if self.lead:
            doc["lead"] = self.lead
            doc["way"] = self.way
            doc["deep"] = self.live or self.sides[0][0].dep is not None
        if self.deep or a.coded:
            d = self.meta.get("depth", {})
            doc["depth"] = {"y": H + GUARD if not a.coded else a.coded_y, "w": DW, "h": DH, "rows": ROWS, "near": d.get("near", 1.5), "far": d.get("far", 60), "curve": d.get("curve", "log")}
        if self.going:
            doc["moves"] = {"per": 60, "top": strip.TOP}  # (the strip's colours: how far each thing goes in a sixtieth of a second)
        doc.update(self.tracks())
        if self.meta.get("camera"):
            cam = self.meta["camera"]
            flat = b"".join(struct.pack("<9f", *map(float, k)) for k in cam)
            doc["camera"] = {"file": self.name("camera", "bin", flat), "keys": len(cam), "up": self.meta.get("up", "z")}
        ung = self.back()
        if ung:
            doc["ungrade"] = ung
        if posters:
            doc["posters"] = posters
        doc["streams"] = streams
        drafts = self.said()
        if drafts:
            doc["drafts"] = drafts  # (seconds of film that are still the filler's)
        if door:
            doc["door"] = door
        if tape:
            doc["tape"] = tape
        doc["id"] = hashlib.sha1(json.dumps(doc, sort_keys=True).encode()).hexdigest()[:10]
        text = json.dumps(doc, separators=(",", ":"))
        (self.out / "film.json").write_text(text, encoding="utf-8")
        # Files no film uses any more (they can be made again from the parts that are kept). While it is still coming in,
        # someone may be looking at the one before: that one's files go a day later.
        for f in self.files.iterdir():
            if f.name not in self.kept and (not drafts or time.time() - f.stat().st_mtime > 86400):
                f.unlink()
        say(f"film.json: {len(text) / 1024:.0f} KB, {self.n} frames, {self.seconds:.1f} s, id {doc['id']}" + (f", and the way in: {self.way}, {self.way / self.fps:.2f} s" if self.lead else ""))
        if self.live:
            left = sum(b - a for a, b in drafts)
            whole = self.all / self.fps
            say(f"of the film itself: {100 * (1 - left / whole):.1f}%" + ("" if not drafts else "; still the filler: " + ", ".join(f"{a:.1f} to {b:.1f}" for a, b in drafts) + " s"))
        # What the page's folder weighs, and its heaviest file (free hosts often take none over 25 MB; GitHub none over 100, and publishes a site of up to 1 GB).
        used = [f for f in self.out.rglob("*") if f.is_file() and (f.parent != self.files or f.name in self.kept)]
        big = max(used, key=lambda f: f.stat().st_size)
        full = sum(f.stat().st_size for f in used) / 1e6
        say(f"{self.out}: {full:.0f} MB, the heaviest file {big.name} {big.stat().st_size / 1e6:.0f} MB" + ("   WARNING: more than 900 MB: take the H.264 down first" if full > 900 else "") + ("   WARNING: a file over 25 MB" if big.stat().st_size > 25e6 else ""))


def beside(a, b):
    """How far picture `b` lies beside picture `a`, in pixels of one 1920 wide (by the phase of their spectra)."""
    import numpy as np

    h, w = a.shape
    win = np.outer(np.hanning(h), np.hanning(w))
    edge = lambda p: np.hypot(*np.gradient(np.sqrt(p + 1))) * win
    f = np.fft.rfft2(edge(a)) * np.conj(np.fft.rfft2(edge(b)))
    c = np.fft.irfft2(f / np.maximum(np.abs(f), max(1e-9, 1e-6 * np.abs(f).max())), s=(h, w))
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


def crf(s):
    """A quality, half steps and all. (A whole one stays a whole number: it is part of how a cell is made.)"""
    x = float(s)
    return int(x) if x == int(x) else x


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
    p.add_argument("--develop", help="plates: the Python file that makes pictures of them")
    p.add_argument("--threads", type=int, default=3, help="plates: how many are developed at a time (a hundred megabytes each)")
    p.add_argument("--moves", help="how far each thing goes by itself in a sixtieth of a second: <sixtieths>.m.png, n<milliseconds>.m.png")
    p.add_argument("--door-moves", help="the same for the start screen: how far everything goes from one angle of the lamp to the next, 00000.m.png ...")
    p.add_argument("--make", help="plates: only finish these cells of the film, and put nothing together: 17,20-23,door,tape (any machine can: its --work folder then holds them)")
    p.add_argument("--shelves", action="append", help="plates: folders with cells that other machines have finished; they are taken in first")
    p.add_argument("--join", action="store_true", help="plates: only put together what is finished, and make nothing (then not even the plates have to be here)")
    p.add_argument("--before", type=float, help="plates: how many seconds the way in is long (default: as far as the pictures go back)")
    p.add_argument("--cores", type=int, default=0, help="keep to about so many of the machine's cores (0: all of them)")
    p.add_argument("--filler", help="plates: a preview of the whole film, to stand in for what isn't there yet")
    p.add_argument("--filler-fps", type=float, default=30, help="what its numbers count")
    p.add_argument("--minutes", type=float, help="plates: no new cell after so long")
    p.add_argument("--hevc-mb", type=float, default=90, help="aim for this weight (MB for 160 s) unless --hevc is given")
    p.add_argument("--hevc-720-mb", type=float, default=35, help="the same for the lighter film, 1280x720")
    p.add_argument("--hevc", type=crf, help="HEVC quality (CRF), instead of a weight")
    p.add_argument("--hevc-1440-mb", type=float, default=140, help="the same for the large one, 2560x1440")
    p.add_argument("--hevc-1440", type=crf, help="the large film's quality, instead of a weight")
    p.add_argument("--hevc-720", type=crf, help="the lighter film's, instead of a weight")
    p.add_argument("--gop-hevc", type=int, default=24)
    p.add_argument("--av1-mb", type=float, default=70, help="aim for this weight (MB for 160 s) unless --av1 is given")
    p.add_argument("--h264-mb", type=float, default=112, help="aim for this weight (MB for 160 s) unless --h264 is given")
    p.add_argument("--av1-720-mb", type=float, default=30, help="the same for the lighter film, 1280x720")
    p.add_argument("--h264-720-mb", type=float, default=45, help="the same for the lighter film, 1280x720")
    p.add_argument("--av1", type=crf, help="AV1 quality (CRF), instead of a weight")
    p.add_argument("--h264", type=crf, help="H.264 quality (CRF), instead of a weight")
    p.add_argument("--av1-720", type=crf, help="the lighter film's, instead of a weight")
    p.add_argument("--h264-720", type=crf, help="the lighter film's, instead of a weight")
    p.add_argument("--floor", type=float, default=FLOOR, help="plates: a cell is made finer where less than this is left of the picture (faith.py; 1: all of it, 0: never)")
    p.add_argument("--reads", type=float, default=READS, help="plates: the print on the cards is made finer in a cell where less than this is left of it (reading.py; 0: never)")
    p.add_argument("--gop-av1", type=int, default=32)
    p.add_argument("--gop-h264", type=int, default=24)
    p.add_argument("--lift", type=float, default=1.0, help="how far shadows are drawn apart for the encoder (0: not at all); the page takes it back")
    p.add_argument("--dilate", type=int, default=2, help="how far what is near is widened in the depth picture (its own pixels)")
    p.add_argument("--soften", type=float, default=1.1, help="how much the depth picture is softened")
    p.add_argument("--chunk", type=float, default=1.2, help="size of a chunk, MB (of the lighter film a quarter of that)")
    p.add_argument("--poster-quality", type=int, default=48)
    p.add_argument("--tape", type=int, default=26, help="quality of the fallback video (CRF, 1280x720, every second picture)")
    p.add_argument("--way", help="the way in: the pictures before the film's first")
    p.add_argument("--way-depth", help="their depth pictures")
    p.add_argument("--way-fps", type=float, help="how many of them make a second, if it is not the film's rate and their names don't say")
    p.add_argument("--door", help="the start screen: the hall at every angle of its lamp, an odd number of them")
    p.add_argument("--door-h264", type=int, default=21, help="the start screen's quality (CRF) in H.264")
    p.add_argument("--door-hevc", type=int, default=20, help="the same in HEVC")
    p.add_argument("--door-av1", type=int, default=34, help="the same in AV1")
    p.add_argument("--door-still", type=int, default=24, help="the still's quality (AVIF, lower is better)")
    p.add_argument("--rest", help="sharp stills for the film's rests: <milliseconds>.png (from plates they come by themselves)")
    p.add_argument("--rest-size", default="2880x1620", help="what they are encoded at")
    p.add_argument("--rest-crf", type=int, default=15, help="their quality (AVIF, lower is better)")
    p.add_argument("--own-crf", type=int, default=12, help="and that of the same in the film's own size")
    p.add_argument("--lamp", help="the lamp in the reader's hand: the surfaces of the night's rests, <sixtieths>.g.jxl")
    p.add_argument("--lamp-model", help="the studio's model of it, a Python file (default: handlamp.py beside --develop)")
    p.add_argument("--lamp-crf", type=int, default=26, help="how finely the surfaces are kept (AVIF, lower is better)")
    p.add_argument("--rests", action="store_true", help="only print the rests: when to draw a still, and how the film moves there")
    p.add_argument("--quick", action="store_true", help="a first look: H.264 at full size and the small pictures only, easy settings, three parts at a time")
    p.add_argument("--jobs", type=int, help="parts encoded at a time (1; 3 for a quick look)")
    p.add_argument("--only", help="only these, comma separated: h264, hevc, av1, h264-720, hevc-720, av1-720, posters, tape (the rest is left out of film.json); usually all but hevc-720")
    p.add_argument("--quiet", action="store_true", help="let everything else on the machine go first (slower; plates: always)")
    p.add_argument("--coded", action="store_true", help="the source already is 1920x1152 coded frames")
    p.add_argument("--coded-y", type=int, default=H + GUARD, help="the row its depth starts at")
    a = p.parse_args()
    a.jobs = a.jobs or (3 if a.quick else 1)
    # (For all that runs at once: a part of them each.)
    global CORES
    CORES = max(1, round(a.cores / a.jobs)) if a.cores else 0
    live = a.frames.startswith("plates:")
    if (a.quiet or live) and os.name == "nt":
        QUIET["creationflags"] = 0x00004000
    if a.quick:
        a.only = a.only or "h264,posters"
        a.h264 = a.h264 or 23
        a.h264_720 = a.h264_720 or 23
    only = a.only.split(",") if a.only else list(USUAL)
    if set(only) - {*STREAMS, "posters", "tape"}:
        sys.exit(f"--only: there is no {', '.join(set(only) - {*STREAMS, 'posters', 'tape'})}")
    if (a.make or a.shelves or a.join) and not live:
        sys.exit("--make, --shelves and --join are for plates (--frames plates:<folder>)")
    job = Job(a)
    # (Frames that are coded already have the one size.)
    names = [x for x in (*[u for u in USUAL if u in STREAMS], "hevc-720") if x in only and not (a.coded and STREAMS[x][1] is not FULL)]
    if a.make:
        return finish(job, names, a.make)
    if a.rests:
        job.deal()
        job.rests()
        return
    if not live:
        w, h = job.pic.size
        say(f"{job.n} frames, {job.fps:g} a second, {job.seconds:.1f} s"
            + ("" if a.coded or (w, h) == (W, H) else f", {w}x{h} scaled to {W}x{H}")
            + ("" if job.dep or a.coded else ", no depth") + ("" if job.going or a.coded else ", no moves") + f"; parts kept in {job.work}")
        job.deal()
    job.choose(names)
    if live:
        job.deal(names)
        say(f"{job.n} frames, {job.fps:g} a second, {job.seconds:.1f} s, and the way in, {job.way / job.fps:g} s; finished: {len(job.cells) - len(job.gone)} of {len(job.cells)} cells; kept in {job.work}")
        if not a.join and job.gone:
            job.fill(names)
        gone = [k for k in job.gone if not job.cells[k][1]]
        if gone:
            sys.exit(f"{len(gone)} cells are not finished, and there is no --filler: {ranges(gone)}  (the first: {job.span(gone[0])})")
    job.joins()
    posters = job.posters() if "posters" in only else None
    drafts = live and job.said()
    shown = drafts and [x for x in names if x in WATCHED] or names
    streams = [job.stream(x) for x in shown]
    tape = job.tape(names) if "tape" in only and not drafts else None
    door = job.door(shown) if a.door else None
    job.json(streams, posters, tape, door)
    whole = 0
    for x in names:
        s = next((s for s in streams if s["name"] == x), None)
        w = drafts and job.weigh(x)
        whole += w[1] if w else s["bytes"] / 1e6 if s else 0
        say(f"{x}: " + (f"{s['bytes'] / 1e6:.1f} MB in {len(s['chunks'])} chunks, {s['bytes'] * 8 / (job.all / job.fps) / 1e6:.1f} Mbit/s" if s else "not put together yet")
            + f", quality {job.crf[x]}" + (f"; of its plates {w[0]:.1f} MB so far: the whole of it will be about {w[1]:.0f}" if w else ""))
    if drafts and whole:
        say(f"all of them together, when the film is whole: about {whole:.0f} MB")


def ranges(ks):
    """0-3, 7, 9-12"""
    out = []
    for k in ks:
        if out and out[-1][1] == k - 1:
            out[-1][1] = k
        else:
            out.append([k, k])
    return ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)


def finish(job, names, what):
    """Only some cells of the film, or its start screen, or its fallback (--make): for the shelf."""
    job.choose(names)
    ks, rest = [], []
    for x in what.split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", x.strip())
        if m:
            ks += range(int(m[1]), int(m[2] or m[1]) + 1)
        else:
            rest.append(x.strip())
    if set(rest) - {"door", "tape"} or any(k >= len(job.cells) for k in ks):
        sys.exit(f"--make {what}: the film has cells 0 to {len(job.cells) - 1}, a door and a tape")
    if ks:
        say(f"cells {ranges(ks)} of {len(job.cells)}")
        job.fill(names, set(ks))
    if "door" in rest:
        if not job.a.door:
            sys.exit("--make door: which pictures? (--door)")
        job.door(names)
    if "tape" in rest:
        job.deal(names)
        if job.gone:
            sys.exit(f"--make tape: all cells must be there; {ranges(job.gone)} are not")
        job.tape(names)


if __name__ == "__main__":
    main()
