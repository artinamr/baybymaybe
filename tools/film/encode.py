"""
THE STORY'S FILM: from a folder of frames to what the page plays.

    python tools/film/encode.py --frames D:/film/plates --depth D:/film/depth --meta D:/film/film.meta.json

--frames  numbered pictures, 1920x1080 (PNG, 8 or 16 bits; or a video file). Any other 16:9 size is
          scaled to that, so a small rough cut goes the same way.
--fps     how many of them make a second (60, or what a video file says of itself). Any rate will do:
          the page fills in what lies between two pictures. Numbers may go up in steps (0, 3, 6...).
--depth   numbered grey pictures, 480x270, white = near (or a video file). Optional; left out, the
          pictures called <number>.z.png beside the frames are taken if there are any.
--quick   a first look: H.264 at full size and the small pictures only, easy settings, several parts at a time.
--meta    what the picture alone can't say (the map from scroll to film time, focus, the lamp, the
          parts you can point at...). Optional; see META below.

It writes public/story/film.json and public/story/film/ (the chunks, the poster sheets, the
fallback MP4). Everything in that folder is named by its content, so browsers may keep it for good.

WHAT A CODED FRAME LOOKS LIKE. 1920x1152: the picture in rows 0 to 1079; four rows to keep the two
apart (each piece's first row again); then, from row 1084, the depth picture in four pieces of
480x68 side by side. Colour and depth can never come apart.

TWO CODECS: AV1 (half the weight for the same picture) and H.264 (every browser, nearly always in
hardware). Closed groups of pictures of a fixed length: any frame is at most one group away from a
key frame, forward or backward. No B-frames in the H.264.

TWO SIZES: the film as it is, and one of 1280x720 ("h264-720", "av1-720") for windows that could not
show more, for phones and for slow lines: well under half the weight. Laid out the same way in
1280x768 (two rows between, the depth picture at 320x180 in pieces of 320x45 from row 722).

THE WORK IS KEPT (--work, by default a folder beside the frames): the film is encoded in parts of
19.2 seconds, and a part whose frames and settings have not changed is not encoded again. Stop it
whenever you like and run the same command to carry on; render one shot again and only its part is redone.

META (JSON, every key optional). Times are in film seconds; add P to a name to give them in screens
of scroll instead (mapP makes no sense; focusP, lampP, dustP, creepP, parallaxP do).
  map       [[P, t], ...]          screens of scroll to film seconds, both rising. Left out: the
                                   story's own pace, stretched over the film.
  focus     [[t, x, y], ...]       what must stay in view when the window is not 16:9 (0..1)
  lamp      [[t, k], ...]          how much the light in the reader's hand does (0 by day, 1 by night)
  dust      [[t, k], ...]          how much dust hangs in the air
  parallax  [[t, k], ...]          how far the picture gives under the pointer (1 = as designed)
  creep     [[t, k], ...]          how far the picture moves by itself while you read (1 = half a second either way)
  spots     [{part, keys: [[t, x0, y0, x1, y1], ...]}, ...]   parts you can point at (content/story.ts PARTS)
  paper     [P0, P1]               where the picture turns to the page's paper at the end
  depth     {near, far, curve}     what the depth picture means: metres at white and at black, "log", "inverse" or "linear"
  camera    [[t, x, y, z, qx, qy, qz, qw, fov], ...]   the camera, looking down its -Z, fov top to bottom in degrees
  up        "z" or "y"             which way is up for that camera (Blender: "z")
  ungrade   [y0 ... yn]            if the frames were given lifted shadows: the curve that takes them back (0..1, evenly spaced)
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
        if abs(self.size[0] / self.size[1] - shape) > 0.012:
            sys.exit(f"{self.path}: {self.size[0]}x{self.size[1]} is the wrong shape")
        self.count = min(total - first, count) if count else total - first

    @staticmethod
    def numbered(folder, depth):
        """The folder's pictures by number. Depth may lie beside the frames, as <number>.z.png."""
        kinds = (".png", ".tif", ".tiff", ".webp", ".jpg", ".jpeg", ".exr")
        found = {False: [], True: []}
        for f in folder.iterdir():
            m = re.fullmatch(r".*?(\d+)(\.z)?", f.stem)
            if m and f.suffix.lower() in kinds:
                found[m.group(2) is not None].append((int(m.group(1)), f))
        return sorted((found[True] or found[False]) if depth else found[False])

    @staticmethod
    def look(path, count=False):
        """What ffmpeg says of a file."""
        what = "width,height,r_frame_rate" + (",nb_read_packets" if count else "")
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


# ---- the coded frame -----------------------------------------------------------------


def lift_curve(k, x):
    """Shadows drawn apart before the encoder sees them: steep at black, gone by the middle."""
    return x * (1 + k * (1 - x) ** 3)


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


def picture_chain(src, lift, size=(W, H), curve=None):
    """The picture, in BT.709 studio range, dithered on the way to eight bits."""
    lut = ""
    if lift > 0:
        e = f"maxval*(val/maxval)*(1+{lift}*pow(1-val/maxval,3))"
        lut = f"lutrgb=r='{e}':g='{e}':b='{e}',"
    if curve:  # the frames' own ungrade, as a list
        pts = " ".join(f"{i / (len(curve) - 1):.5f}/{y:.5f}" for i, y in enumerate(curve))
        lut = f"curves=all='{pts}',"
    return (
        f"{src}format=gbrp16le,{lut}zscale=w={size[0]}:h={size[1]}:filter=spline36:matrixin=gbr:rangein=full:primariesin=709:transferin=709"
        f":matrix=709:range=limited:primaries=709:transfer=709:dither=error_diffusion,format=yuv420p,setsar=1"
    )


def coded_graph(shape, has_depth, lift, dilate, soften, rim=True):
    """
    Picture on top, the depth in four pieces underneath. What an encoder spills across the edge between
    them must not reach a piece (it would be a line right across the picture's middle): so each piece's
    own first and last rows are repeated above and below it (`rim`; else the picture is mirrored there).
    """
    (w, h), (cw, ch), (dw, dh) = shape.size, shape.coded, shape.depth
    rim = rim and has_depth
    room = ch - (h if rim else shape.y)
    g = [picture_chain("[0:v]", lift, shape.size) + ("[p]" if rim else ",split=2[p][q]")]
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
        self.lift = 0 if self.meta.get("ungrade") else a.lift
        self.seconds = self.n / self.fps
        # Fewer frames a second cost less for the same picture (but not in proportion: more changes from one to the next).
        self.weight = self.seconds / 160 * min(1, self.fps / 60) ** 0.5

    # one encode of a stretch, from the cache if it is there
    def stretch(self, codec, shape, crf, a, n, preset=None, tag="part"):
        gop = self.a.gop_h264 if codec == "h264" else self.a.gop_av1
        if self.a.coded:
            graph = None
        else:
            graph = coded_graph(shape, self.dep is not None, self.lift, self.a.dilate, self.a.soften, rim=not self.a.quick)
        cargs = codec_args(codec, crf, gop, preset, shape.level["at"])
        key = hashlib.sha1(json.dumps([self.pic.stamp(a, n), self.dep.stamp(a, n) if self.dep else "", graph, cargs, n]).encode()).hexdigest()[:16]
        dst = self.work / f"{tag}-{codec}{shape.tag}-{a:06d}-{key}.{SUFFIX[codec]}"
        if dst.exists():
            return dst, 0
        tmp = dst.with_name(dst.name + ".part")
        cmd = [tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *self.pic.args(a, n)]
        if graph and self.dep:
            cmd += self.dep.args(a, n)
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
                    f, _ = self.stretch(codec, shape, crf, a, run, preset="medium" if codec == "h264" else "6", tag="try")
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
            starts = range(0, self.n, part)
            with ThreadPoolExecutor(a.jobs) as pool:
                for i, _ in enumerate(pool.map(lambda p0: self.stretch(codec, shape, crf, p0, min(part, self.n - p0), preset), starts)):
                    say(f"  part {i + 1} of {len(starts)}")
        chunks, cur, first, total = [], [], 0, 0
        target = a.chunk * 1e6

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

        for p0 in range(0, self.n, part):
            n = min(part, self.n - p0)
            f, took = self.stretch(codec, shape, crf, p0, n, preset)
            data = f.read_bytes()
            for i, (o, s, key) in enumerate(SPLIT[codec](data)):
                if key != ((p0 + i) % gop == 0):
                    sys.exit(f"{name}: frame {p0 + i} is {'a' if key else 'no'} key frame")
                # A new chunk on a key frame once this one is full (the first ones are shorter: a visit starts on them).
                full = target * min(1, 0.4 + 0.2 * len(chunks))
                if key and cur and sum(len(d) for d, _ in cur) + s > full:
                    close()
                cur.append((data[o : o + s], key))
                total += s
            say(f"  {(p0 + n) / self.n * 100:5.1f}%  {total / 1e6:6.1f} MB" + (f"  ({n / took:.0f} frames a second)" if took else "  (kept)"))
        close()
        if len(chunks) and sum(1 for _ in chunks) and first != self.n:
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
        n = (self.n + step - 1) // step
        lift = "[0:v]crop=1920:1080:0:0," if self.a.coded else "[0:v]"
        if self.pic.files:
            src = self.pic.listed(self.pic.files[self.pic.first : self.pic.first + self.n : step])
            lift += "settb=1/25,setpts=N,"
        else:
            src = self.pic.args(0, self.n)
            lift += f"select='not(mod(n\\,{step}))',"
        cmd = [tool("ffmpeg"), "-hide_banner", "-loglevel", "error", *src, "-frames:v", str(n), "-filter_complex",
               f"{lift}{self.grade_only()}scale={pw}:{ph}:flags=area,format=rgb24[out]", "-map", "[out]", "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, **QUIET)
        sheets, sheet, k = [], None, 0

        def done():
            buf = io.BytesIO()
            sheet.save(buf, "AVIF", quality=self.a.poster_quality, speed=4, subsampling="4:2:0")
            sheets.append(self.name(f"sheet-{len(sheets):02d}", "avif", buf.getvalue()))

        while True:
            b = p.stdout.read(pw * ph * 3)
            if len(b) < pw * ph * 3:
                break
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
        e = f"maxval*(val/maxval)*(1+{self.lift}*pow(1-val/maxval,3))"
        return f"format=gbrp16le,lutrgb=r='{e}':g='{e}':b='{e}',"

    # for browsers that can only play a video: the picture alone, finished, in one file
    def tape(self):
        w, h = 1280, 720
        ung = self.meta.get("ungrade")
        crop = "crop=1920:1080:0:0," if self.a.coded else ""
        graph = picture_chain(f"[0:v]{crop}", 0, (w, h), ung) + "[out]"
        args = ["-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", str(self.a.tape), "-x264-params",
                "keyint=30:min-keyint=30:scenecut=0:open-gop=0:bframes=0:ref=3:aq-mode=3:aq-strength=1.0", *BT709, "-movflags", "+faststart", "-video_track_timescale", "60000", "-f", "mp4"]
        key = hashlib.sha1(json.dumps([self.pic.stamp(0, self.n), graph, args, self.n]).encode()).hexdigest()[:16]
        dst = self.work / f"tape-{key}.mp4"
        if not dst.exists():
            tmp = dst.with_name(dst.name + ".part")
            r = subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *self.pic.args(0, self.n), "-filter_complex", graph, "-map", "[out]",
                                "-frames:v", str(self.n), "-fps_mode", "passthrough", *args, str(tmp)], capture_output=True, text=True, **QUIET)
            if r.returncode:
                sys.exit(f"ffmpeg failed on the fallback:\n{r.stderr[-3000:]}")
            tmp.replace(dst)
        data = dst.read_bytes()
        say(f"fallback MP4: {len(data) / 1e6:.0f} MB")
        if len(data) > 95e6:
            say("  WARNING: over 95 MB, and GitHub takes no file over 100: raise --tape")
        return {"file": self.name("tape", "mp4", data), "bytes": len(data), "size": [w, h]}

    # ---- the tracks ----------------------------------------------------------------------

    def tracks(self):
        m = self.meta
        table = m.get("map") or default_map((self.n - 1) / self.fps)
        table = [[float(p), float(t)] for p, t in table]
        for (p0, t0), (p1, t1) in zip(table, table[1:]):
            if p1 <= p0 or t1 < t0:
                sys.exit(f"map: it must rise ({[p0, t0]} then {[p1, t1]})")
        if table[-1][1] > self.seconds + 0.02:
            say(f"  WARNING: the map runs to {table[-1][1]:.2f} s and the film is {self.seconds:.2f} s long")
        out = {"map": [[round(p, 4), round(min(t, self.seconds), 4)] for p, t in table]}

        def to_t(P):
            for (p0, t0), (p1, t1) in zip(table, table[1:]):
                if P <= p1:
                    return t0 + (t1 - t0) * max(0, (P - p0) / (p1 - p0))
            return table[-1][1]

        night = [[0, 1], [16.3, 1], [16.9, 0], [20.94, 0], [21.2, 0.8], [21.6, 0.8], [21.84, 0]]
        defaults = {"focus": [[0, 0.5, 0.5]], "lamp": None, "dust": [[0, 1]], "parallax": [[0, 1]], "creep": [[0, 1]]}
        for k, d in defaults.items():
            keys = m.get(k)
            if keys is None and m.get(k + "P") is not None:
                keys = [[to_t(q[0]), *q[1:]] for q in m[k + "P"]]
            if keys is None:
                keys = [[to_t(p), v] for p, v in night] if d is None else d
            out[k] = [[round(float(v), 4) for v in q] for q in thin(sorted(keys))]
        if m.get("spots"):
            out["spots"] = [{"part": s["part"], "keys": [[round(float(v), 4) for v in q] for q in thin(sorted(s["keys"]), 0.004)]} for s in m["spots"]]
        out["paper"] = m.get("paper", [29.0, 29.48])
        return out

    def json(self, streams, posters, tape):
        a = self.a
        doc = {"v": 1, "id": "", "fps": a.fps, "frames": self.n, "size": [W, H], "coded": [CW, CH]}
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
        if tape:
            doc["tape"] = tape
        doc["id"] = hashlib.sha1(json.dumps(doc, sort_keys=True).encode()).hexdigest()[:10]
        text = json.dumps(doc, separators=(",", ":"))
        (self.out / "film.json").write_text(text, encoding="utf-8")
        # Files no film uses any more (they can be made again from the parts that are kept).
        for f in self.files.iterdir():
            if f.name not in self.kept:
                f.unlink()
        say(f"film.json: {len(text) / 1024:.0f} KB, {self.n} frames, {self.seconds:.1f} s, id {doc['id']}")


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
    p.add_argument("--chunk", type=float, default=1.6, help="size of a chunk, MB")
    p.add_argument("--poster-quality", type=int, default=48)
    p.add_argument("--tape", type=int, default=25, help="quality of the fallback MP4 (CRF)")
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
    posters = job.posters() if want("posters") else None
    # H.264 first: it is quick, and with it the film can already be watched. (Frames that are coded already have the one size.)
    streams = [job.stream(c) for c in ("h264", "h264-720", "av1", "av1-720") if want(c) and not (a.coded and STREAMS[c][1] is LIGHT)]
    tape = job.tape() if want("tape") else None
    job.json(streams, posters, tape)
    for s in streams:
        say(f"{s['name']}: {s['bytes'] / 1e6:.1f} MB in {len(s['chunks'])} chunks, quality {s['crf']}, {s['bytes'] * 8 / job.seconds / 1e6:.1f} Mbit/s")


if __name__ == "__main__":
    main()
