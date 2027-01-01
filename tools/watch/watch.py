"""
watch.py : the film as one plain video to watch: the finished pictures, the page's own words, the sound, at the pace at which the film plays by itself.

  python watch.py <from s> <to s> <out.mp4> [fps=30] [h=1080] [crf=18] [threads=3]      (seconds of the video; 0 is the start screen)
  python watch.py stills <out.jpg> <s> <s> ... [cols=3]                                 (single moments of it, to look at)

Made from: sound.wav and sound.json (wt/story: node tools/qa/film-sound.mjs --how played), words/ (words.mjs, ends.mjs: taken from
the page), times.json (times.mjs: when each card is up). The start screen stands for INTRO seconds, then the sound's own clock runs.
"""
import json, os, subprocess, sys
from bisect import bisect_left
sys.path.append("C:/Nerodyn/tools/pylib")
import numpy as np
import cv2

HERE = "C:/Nerodyn/story-film/watch/"
PICS = "C:/Nerodyn/Story film pictures/Final film, every frame/"
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
INTRO = 3.4
S = json.load(open(HERE + "sound.json", encoding="utf8"))
TIMES = S["times"]
W = json.load(open(HERE + "words/words.json", encoding="utf8"))["cards"]
CARDS = json.load(open(HERE + "times.json", encoding="utf8"))["cards"]
WAY = sorted(int(f[1:6]) for f in os.listdir(PICS) if f[0] == "n")
LEN = INTRO + len(TIMES) / 60
OFFER = INTRO + next(i for i, t in enumerate(TIMES) if t >= 159.9) / 60 + 2.2          # the last screen comes up over the evening


def expo(x):
    """cubic-bezier(0.16, 1, 0.3, 1)"""
    return bez(x, 0.16, 1, 0.3, 1)


def bez(x, x1, y1, x2, y2):
    x = min(1.0, max(0.0, x))
    u = x
    for _ in range(12):
        f = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3 - x
        d = 3 * (1 - u) ** 2 * x1 + 6 * (1 - u) * u * (x2 - x1) + 3 * u * u * (1 - x2)
        u = min(1.0, max(0.0, u - f / max(d, 1e-4)))
    return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3


ease = lambda x: bez(x, 0.25, 0.1, 0.25, 1)
smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, x)))


def name(t):
    if t < 0:
        ms = -t * 1000
        k = min(len(WAY) - 1, bisect_left(WAY, ms))
        return "n%05d" % min(WAY[max(0, k - 1):k + 1], key=lambda w: abs(w - ms))
    return "%05d" % round(t * 60)


class Pics:
    def __init__(self, h):
        self.h, self.have, self.gone = h, {}, set()

    def get(self, n):
        if n not in self.have:
            if len(self.have) > 3: self.have.pop(next(iter(self.have)))
            im = cv2.imread(f"{PICS}{n}.jpg")
            if im is None:
                self.gone.add(n); im = next(reversed(self.have.values())) if self.have else np.zeros((self.h, self.h * 16 // 9, 3), np.uint8)
            self.have[n] = cv2.resize(im, (self.h * 16 // 9, self.h), interpolation=cv2.INTER_AREA) if im.shape[0] != self.h else im
        return self.have[n]


def rgba(f, h):
    """A layer of the page: premultiplied, BGR and how much it covers."""
    a = cv2.imread(HERE + "words/" + f + ".png", cv2.IMREAD_UNCHANGED).astype(np.float32)
    if a.shape[2] == 3: a = np.dstack([a, np.full(a.shape[:2], 255, np.float32)])          # (a full screen of the page: nothing shines through it)
    a[..., :3] *= a[..., 3:] / 255
    if h != 1080: a = cv2.resize(a, None, fx=h / 1080, fy=h / 1080, interpolation=cv2.INTER_AREA)
    return a


def over(im, a, x, y, k=1.0):
    """Layer a laid on the picture im (float) at x, y, as strongly as k."""
    H, B = im.shape[:2]; x, y = int(round(x)), int(round(y)); h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(B, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or k <= 0: return
    s = a[y0 - y:y1 - y, x0 - x:x1 - x]; r = im[y0:y1, x0:x1]
    r *= 1 - s[..., 3:] * (k / 255); r += s[..., :3] * k


class Words:
    """The page's cards, coming and going as the page lets them (story.css): each word rises from behind its own line."""
    def __init__(self, h):
        self.h, self.z, self.L = h, h / 1080, {}
        first = lambda t: INTRO + next((i for i, q in enumerate(TIMES) if q >= t), len(TIMES)) / 60
        self.cards = [dict(c, a=first(c["in"]), b=first(c["out"]), f=first(c["in"] + 0.76 * (c["out"] - c["in"]) / (c["P"][1] - c["P"][0])) if "f" in W[c["name"]]["at"] else None) for c in CARDS]

    def layer(self, f):
        if f not in self.L:
            if len(self.L) > 9: self.L.pop(next(iter(self.L)))
            self.L[f] = rgba(f, self.h)
        return self.L[f]

    def ground(self, f):
        if f + "!" not in self.L:
            a = self.layer(f); ys, xs = np.where(a[..., 3] > 0.5)
            self.L[f + "!"] = (a[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy(), xs.min(), ys.min()) if len(ys) else None
        return self.L[f + "!"]

    def lay(self, im, s):
        for c in self.cards:
            if not c["a"] <= s < c["b"] + 0.75: continue
            w, n, big, z, u = W[c["name"]], c["name"], c["name"] == "turn-main", self.z, s - c["a"]
            off = max(0.0, s - c["b"]); k = 1 - ease(off / 0.32); dy = -18 * bez(off / 0.46, 0.5, 0, 0.8, 0.4)
            g = self.ground(n + "-ground")
            if g: over(im, g[0], g[1], g[2], ease(u / 0.7) * (1 - ease(off / 0.7)))
            if k <= 0: continue
            T, at = self.layer(n + "-t"), w["at"]["t"]
            for i, (x0, y0, x1, y1) in enumerate(w["words"]):
                e = expo((u - (0.12 + 0.11 * i if big else 0.09 + 0.046 * i)) / (1.5 if big else 1.15))
                X0, Y0, X1, Y1 = [int(round(v)) for v in ((x0 - at["x"]) * z, (y0 - at["y"]) * z, (x1 - at["x"]) * z, (y1 - at["y"]) * z)]
                down = int(round(1.18 * (Y1 - Y0) * (1 - e) * 0.82))
                if down < Y1 - Y0: over(im, T[max(0, Y0):max(0, Y1 - down), max(0, X0):X1], (at["x"] * z) + max(0, X0), (at["y"] + dy) * z + max(0, Y0) + down, k)
            if "l" in w["at"]:
                q = ease((s - c["f"]) / 0.38) if c["f"] else 0; e = expo((u - 0.42) / 1.0)
                over(im, self.layer(n + "-l"), w["at"]["l"]["x"] * z, (w["at"]["l"]["y"] + dy + 16 * (1 - e) - 10 * q) * z, k * e * (1 - q))
            if c["f"] and s > c["f"]:
                v = s - c["f"] - 0.26
                over(im, self.layer(n + "-f"), w["at"]["f"]["x"] * z, (w["at"]["f"]["y"] + dy + 14 * (1 - expo(v))) * z, k * ease(v / 0.7))


def frame(s, P, L, h):
    i = min(len(TIMES) - 1, max(0, round((s - INTRO) * 60)))
    im = P.get(name(TIMES[i]))
    w = s < INTRO + 0.9 or s > OFFER
    if not (w or any(c["a"] <= s < c["b"] + 0.75 for c in L.cards)): return im
    f = im.astype(np.float32)
    L.lay(f, s)
    if s < INTRO + 0.9:
        k = smooth((s - 0.25) / 0.9) * (1 - smooth((s - INTRO + 0.1) / 0.8)); over(f, L.layer("door-t"), 0, 0, k); f *= smooth(s / 0.8)
    if s > OFFER:
        over(f, L.layer("end-a"), 0, 0, smooth((s - OFFER) / 1.8)); f *= 1 - smooth((s - LEN + 0.9) / 0.9)
    return np.uint8(np.clip(f + 0.5, 0, 255))


if __name__ == "__main__":
    opt = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x); A = [x for x in sys.argv[1:] if "=" not in x]
    if A[0] == "stills":
        h = 540; P, L = Pics(1080), Words(1080); cols = int(opt.get("cols", 3)); ims = [cv2.resize(frame(float(s), P, L, 1080), (960, 540), interpolation=cv2.INTER_AREA) for s in A[2:]]
        while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(A[1], np.vstack([np.hstack(ims[k:k + cols]) for k in range(0, len(ims), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print("missing:", sorted(P.gone)[:9]); sys.exit()
    a, b, out = float(A[0]), min(LEN, float(A[1])), A[2]; fps, h = int(opt.get("fps", 30)), int(opt.get("h", 1080)); n = round((b - a) * fps)
    P, L = Pics(h), Words(h); fade = [] if a <= 0 else [f"afade=t=in:d=0.35"]
    if b < LEN - 0.1: fade.append(f"afade=t=out:st={b - a - 0.6}:d=0.6")
    delay = max(0, INTRO - a); ss = max(0, a - INTRO)
    au = ",".join([f"adelay={round(delay * 1000)}:all=1"] * (delay > 0) + fade + ["apad"]) 
    cmd = [FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{h * 16 // 9}x{h}", "-r", str(fps), "-i", "-", "-ss", str(ss), "-t", str(b - a), "-i", HERE + "sound.wav",
           "-filter_complex", f"[0:v]scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p[v];[1:a]{au}[a]", "-map", "[v]", "-map", "[a]", "-t", str(n / fps),
           "-c:v", "libx264", "-preset", opt.get("preset", "medium"), "-crf", opt.get("crf", "18"), "-x264-params", "aq-mode=3:colorprim=bt709:transfer=bt709:colormatrix=bt709", "-profile:v", "high", "-threads", opt.get("threads", "3"),
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=0x00004000)
    for k in range(n): p.stdin.write(frame(a + k / fps, P, L, h).tobytes())
    p.stdin.close(); p.wait(); print(out, round(os.path.getsize(out) / 1e6, 1), "MB,", n, "pictures; missing:", len(P.gone), sorted(P.gone)[:6])
