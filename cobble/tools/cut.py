#!/usr/bin/env python3
"""Cuts the moving clips the page uses out of two finished videos: the launch reel Sid and
Peter made (two phones on a desk, a video running on each) and Peter's reel. Only trims,
crops, resizes and packs. Nothing is generated or retouched.

usage: python3 tools/cut.py <the launch reel> [wall] [us] [talk] [voice] [song]

The launch reel is https://www.cobble.video/hero/main.mp4, 720 x 1280, 30 frames a second,
as their older page (cobble.video/classic) shows it. Peter's reel is public/video/reel.mp4.
Got the original footage? Point the shots below at it and run this again.
"""
import io
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "public" / "video"
LAUNCH, REEL = "launch", "reel"
FILE = {REEL: OUT / "reel.mp4"}

# Where a picture is in a file: its left, top and height in pixels, and how wide it can be.
# The two phones in the launch reel lie on their sides, one above the other.
UPPER, LOWER, PETER = (LAUNCH, 94, 192, 282, 532), (LAUNCH, 98, 530, 282, 520), (REEL, 0, 439, 402, 720)
ABOVE = (REEL, 0, 440, 254, 720)                     # Peter's, as far down as the captions on it
CLEAR = (REEL, 0, 440, 208, 720)

# The shots: where, the first frame, how many there are, and how far across to look (0 is the
# left, 1 the right). The first and last frames of a shot melt into the next one, so those
# are left out.
SHOTS = {
    "sid close": (LOWER, 808, 95, 0.70), "sid closer": (LOWER, 906, 11, 0.70), "sid mine": (LOWER, 299, 79, 0.59),
    "sid yet": (LOWER, 687, 43, 0.53), "sid together": (LOWER, 152, 58, 0.67), "sid points": (UPPER, 68, 46, 0.46),
    "selfie": (LOWER, 736, 66, 0.75), "digging": (LOWER, 557, 63, 0.22), "branches": (LOWER, 33, 29, 0.50),
    "timber": (LOWER, 384, 37, 0.36), "bench": (LOWER, 436, 57, 0.98), "shed": (LOWER, 495, 58, 0.50),
    "room": (UPPER, 214, 76, 0.55), "desk": (LOWER, 117, 30, 0.39), "sign": (LOWER, 921, 63, 0.98),
    "sky": (ABOVE, 461, 39, 0.16), "sort of": (ABOVE, 504, 12, 0.97), "hands": (ABOVE, 700, 43, 0.24), "red": (ABOVE, 747, 28, 0.45),
    "walk": (CLEAR, 352, 82, 0.25),
    # the same, for the three kinds of video
    "all in": (PETER, 367, 68, 0.5), "documenting": (PETER, 720, 25, 0.5), "everything": (PETER, 745, 32, 0.5), "who's right": (PETER, 777, 32, 0.5),
}

# A shot below is a name, or part of one: (name, how many frames in it starts, how many it has).

# Ten clips play in the wall at the top. This is the order in the picture: five across, two
# down. Each starts on a frame that is good to look at while it stands still.
WALL = [
    ["sid close", "sid closer"], [("selfie", 25), "branches"], ["digging", "sort of"], [("sid mine", 20), "sid yet"], [("sky", 6), ("shed", 14)],
    [("timber", 7), "bench"], [("room", 26), "desk"], [("sign", 8), "hands"], [("sid together", 15), "sid points"], [("red", 4), ("walk", 28)],
]
LONG = 70                       # frames: the wall never goes longer without a cut (BEATS in src/content/reel.mjs)

# The three kinds of video (src/content/kinds.mjs has the same numbers). In the first they say
# "We've never met (irl) but we're building a startup together. One week ago we both killed our
# startups." The voiceover's shots end where the next line of its captions would come on.
KINDS = {
    "talk": [("desk", 0, 30), ("sid together", 1, 56), ("room", 0, 63)],
    "voice": [("all in", 0, 58), ("documenting", 0, 25), ("everything", 0, 32), ("who's right", 0, 22)],
    "song": [("shed", 0, 12), ("selfie", 25, 12), ("digging", 20, 12), ("branches", 2, 12), ("red", 0, 24), ("timber", 6, 12), ("sky", 4, 12), ("sign", 34, 6), ("hands", 4, 6), ("shed", 42, 12)],
}


def part(shot):
    """What a shot stands for: its name, the first frame in the file, and how many there are."""
    name, skip, count = (shot, 0, None) if isinstance(shot, str) else (*shot, None)[:3]
    _, at, n, _ = SHOTS[name]
    return name, at + skip, count or n - skip


def box(name, w, h):
    """The crop for a shot at the shape w : h."""
    (file, x, y, tall, room), _, _, look = SHOTS[name]
    wide = round(tall * w / h / 2) * 2
    if wide > room: tall, wide = round(room * h / w / 2) * 2, room
    return f"crop={wide}:{tall}:{x + round((room - wide) * look)}:{y}"


def frame(file, at, how):
    """One frame of a file, as a picture."""
    from PIL import Image
    png = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, at - 0.5) / 30:.4f}", "-i", str(FILE[file]), "-frames:v", "1", "-vf", how, "-f", "image2pipe", "-c:v", "png", "-"], check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")


def first(shot, w, h):
    """The frame a shot starts on."""
    name, at, _ = part(shot)
    return frame(SHOTS[name][0][0], at, box(name, w, h))


class Graph:
    """A filter graph that asks for the same file as often as it likes."""
    def __init__(self): self.files, self.parts, self.uses, self.n = [], [], {}, 0
    def name(self): self.n += 1; return f"n{self.n}"
    def shot(self, shot, w, h):
        name, a, n = part(shot)
        into, out = self.name(), self.name()
        self.uses.setdefault(SHOTS[name][0][0], []).append(into)
        self.parts.append(f"[{into}]trim=start_frame={a}:end_frame={a + n},setpts=PTS-STARTPTS,{box(name, w, h)},scale={w}:{h}:flags=lanczos,setsar=1,format=yuv420p[{out}]")
        return out, n
    def row(self, shots, w, h):
        """Shots one after the other."""
        got = [self.shot(s, w, h) for s in shots]
        out = self.name()
        self.parts.append("".join(f"[{o}]" for o, _ in got) + f"concat=n={len(got)}:v=1:a=0,settb=1/30,setpts=N[{out}]")
        return out, sum(n for _, n in got)
    def then(self, into, what):
        out = self.name(); self.parts.append(f"[{into}]{what}[{out}]"); return out
    def write(self, last, name, crf, *how):
        files = list(self.uses)
        heads = [f"[{i}:v]settb=1/30,setpts=N,split={len(self.uses[f])}" + "".join(f"[{u}]" for u in self.uses[f]) for i, f in enumerate(files)]
        out = OUT / f"{name}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *(a for f in files for a in ("-i", str(FILE[f]))), "-filter_complex", ";".join(heads + self.parts), "-map", f"[{last}]", "-an", "-r", "30",
                        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-profile:v", "high", "-preset", "veryslow", "-tune", "film", "-crf", str(crf), "-g", "300", "-keyint_min", "300", "-movflags", "+faststart", *how, str(out)], check=True)
        print(f"{name}.mp4  {out.stat().st_size / 1024:.0f} KB")


def wall(name, w, h, crf):
    g, cells = Graph(), []
    for clip in WALL:
        out, n = g.row(clip, w, h)
        cells.append(g.then(out, f"trim=end_frame={min(n, LONG)},tpad=stop_mode=clone:stop={max(0, LONG - n)}"))
    all_ = g.name()
    g.parts.append("".join(f"[{c}]" for c in cells) + f"xstack=inputs={len(cells)}:layout=" + "|".join(f"{(i % 5) * w}_{(i // 5) * h}" for i in range(len(cells))) + f"[{all_}]")
    g.write(all_, name, crf)


def kind(name, w=528, h=296, crf=25):
    g = Graph()
    out, n = g.row(KINDS[name], w, h)
    print(f"{name}: {n} frames, cut at {', '.join(str(sum(s[2] for s in KINDS[name][:i])) for i in range(1, len(KINDS[name])))}")
    g.write(out, name, crf)


US, BOTH = 118, "crop=716:676:2:166"                 # its first frame, and the two phones in the picture
def us():
    """The launch reel from "We've never met" to where the story ends. The start says how old
    they are and the rest is about a launch that has been, so those are left out."""
    g = Graph()
    g.uses[LAUNCH] = ["a"]
    out = g.then("a", f"trim=start_frame={US}:end_frame=511,setpts=PTS-STARTPTS,{BOTH},setsar=1,format=yuv420p")
    g.write(out, "us", 27)


if __name__ == "__main__":
    FILE[LAUNCH] = Path(sys.argv[1])
    make = sys.argv[2:] or ["wall", "us", *KINDS]
    if "wall" in make: wall("wall", 384, 288, 28); wall("wall-small", 240, 180, 28)
    if "us" in make: us()
    for k in KINDS:
        if k in make: kind(k)
