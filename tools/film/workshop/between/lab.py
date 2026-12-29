"""
What the strip under the picture should look like, tried on the twelve test places: each pair of neighbours is coded as the film is
(picture and strip together: a key frame and the one after it), taken apart again as the page does it, and the moment between
the two is made of clean pictures with THESE depths and moves. Then the numbers say what the way through the codec costs.

    python -B lab.py <places> <name=codec:crf:sy:sc:dilate:soften:after:roi[:card]> ...
"""
import sys, os, subprocess, hashlib, json, math, time
sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Nerodyn\wt\farm\tools"); sys.path.append(r"C:\Nerodyn\tools\pylib"); sys.path.insert(0, r"C:\Nerodyn\wt\story\tools\film")
import numpy as np, cv2, between as B
import encode as E
D, M = "C:/Nerodyn/story-film/farm/y2", "C:/Nerodyn/story-film/out/mv1"
HERE = "C:/Nerodyn/story-film/player/between"
WORK = f"{HERE}/lab"; os.makedirs(WORK, exist_ok=True)
W, H, CH = 1920, 1080, 1152
DW, DH, ROWS, GUARD = 480, 270, 68, 4

RECIPE = {
    "h264": lambda crf: ["-c:v", "libx264", "-preset", "slower", "-profile:v", "high", "-level", "4.2", "-crf", crf, "-x264-params",
                         "aud=1:repeat-headers=1:keyint=24:min-keyint=24:scenecut=0:open-gop=0:bframes=0:ref=3:aq-mode=1:aq-strength=1.0:mbtree=0:ipratio=1.7:chroma-qp-offset=-2:psy-rd=0.9,0.0:deblock=-1,-1:rc-lookahead=48:me=umh:subme=9:trellis=2", *E.BT709, "-f", "h264"],
    "hevc": lambda crf: ["-c:v", "libx265", "-preset", "slow", "-crf", crf, "-x265-params",
                         "log-level=error:info=0:repeat-headers=1:aud=1:keyint=24:min-keyint=24:scenecut=0:open-gop=0:bframes=0:ref=3:aq-mode=1:aq-strength=1.0:cbqpoffs=-2:crqpoffs=-2:limit-sao=1:no-cutree=1:ipratio=2.0:frame-threads=2:rc-lookahead=24:psy-rd=1.0:psy-rdoq=0.6:rdoq-level=2:deblock=-1,-1", *E.BT709, "-f", "hevc"],
    "av1": lambda crf: ["-c:v", "libsvtav1", "-preset", "4", "-crf", crf, "-g", "32", "-svtav1-params",
                        "tune=0:irefresh-type=2:scd=0:enable-overlays=0:film-grain=0:tile-columns=1:enable-variance-boost=1:variance-boost-strength=2:luminance-qp-bias=12:enable-qm=1:qm-min=6:lp=4:enable-restoration=0:enable-cdef=0:ac-bias=1.0", *E.BT709, "-f", "ivf"],
}

def ff(args, data=None):
    r = subprocess.run([E.tool("ffmpeg"), "-hide_banner", "-loglevel", "error", *map(str, args)], input=data, capture_output=True, creationflags=0x4000)
    if r.returncode: sys.exit(r.stderr.decode(errors="replace")[-2000:])
    return r.stdout

def pic(n, bits):
    """The picture as the film has it (its shadows lifted), planes, once."""
    f = f"{WORK}/pic-{n}-{bits}.yuv"
    if not os.path.exists(f):
        g = E.picture_chain("[0:v]", (W, H), False, 1.0, (W, H), bits=bits) + "[o]"
        open(f, "wb").write(ff(["-i", f"{D}/{n}.jpg", "-filter_complex", g, "-map", "[o]", "-f", "rawvideo", "-"]))
    return np.fromfile(f, np.uint8 if bits == 8 else "<u2")

def raw(n):
    return cv2.imread(f"{D}/{n}.z.png", -1).astype(np.float32) / 255, B.read(f"{M}/{n}.m.png")

def strip(z, v, sy, sc, dilate, soften, bits):
    """Three planes, 72 rows of 1920 (light), 36 of 960 (colours)."""
    _, w = B.field(z, v)
    e = z
    for _ in range(dilate): e = cv2.dilate(e, np.ones((3, 3), np.uint8))
    if soften: e = cv2.GaussianBlur(e, (0, 0), soften, borderType=cv2.BORDER_REPLICATE)
    k = 1 if bits == 8 else 4
    y = (16 + 219 * ((1 - sy) / 2 + sy * e)) * k
    c = (128 + 112 * sc * B.code(w)) * k
    def lay(p, rows, guard, cols):
        out = np.zeros((rows + guard, cols * 4), np.float32) + (p.mean() if 0 else 0)
        h = p.shape[0]
        for i in range(4):
            a = p[i * rows:min(h, (i + 1) * rows)]
            block = np.concatenate([np.repeat(a[:1], guard, 0), a, np.repeat(a[-1:], rows - len(a), 0)])
            out[:, i * cols:(i + 1) * cols] = block
        return out
    q = [lay(y, ROWS, GUARD, DW), lay(c[..., 0], ROWS // 2, GUARD // 2, DW // 2), lay(c[..., 1], ROWS // 2, GUARD // 2, DW // 2)]
    return [np.uint8(np.clip(np.round(p), 0, 255)) if bits == 8 else np.uint16(np.clip(np.round(p), 0, 1023)) for p in q]

def through(n0, n1, codec, crf, sy, sc, dilate, soften, roi):
    """Both pictures coded with their strips, and what comes back of the strips; and the bytes of the two."""
    bits = 8 if codec == "h264" else 10
    key = hashlib.sha1(json.dumps([n0, n1, codec, crf, sy, sc, dilate, soften, roi, [os.stat(f"{M}/{n}.m.png").st_mtime_ns for n in (n0, n1)], 3]).encode()).hexdigest()[:14]
    f = f"{WORK}/{key}.{E.SUFFIX[codec]}"
    if not os.path.exists(f):
        data = b""
        for n in (n0, n1):
            p = pic(n, bits); s = strip(*raw(n), sy, sc, dilate, soften, bits)
            ny, nc = W * H, W * H // 4
            data += p[:ny].tobytes() + s[0].tobytes() + p[ny:ny + nc].tobytes() + s[1].tobytes() + p[ny + nc:].tobytes() + s[2].tobytes()
        vf = ["-vf", f"addroi=0:{H + GUARD}:{W}:{ROWS}:{roi}"] if roi else []
        ff(["-y", "-f", "rawvideo", "-pix_fmt", E.YUV[bits], "-s", f"{W}x{CH}", "-framerate", 60, *E.BT709, "-i", "-", *vf, *RECIPE[codec](crf), f], data)
    size = [s for _, s, _ in E.SPLIT[codec](open(f, "rb").read())]
    out = np.frombuffer(ff(["-i", f, "-f", "rawvideo", "-pix_fmt", E.YUV[bits], "-"]), np.uint8 if bits == 8 else "<u2")
    one = W * CH * 3 // 2
    res = []
    for i in range(2):
        q = out[i * one:(i + 1) * one].astype(np.float32) / (1 if bits == 8 else 4)
        y = q[:W * CH].reshape(CH, W)[H + GUARD:H + GUARD + ROWS]
        u = q[W * CH:W * CH * 5 // 4].reshape(CH // 2, W // 2)[(H + GUARD) // 2:][:ROWS // 2]
        v = q[W * CH * 5 // 4:].reshape(CH // 2, W // 2)[(H + GUARD) // 2:][:ROWS // 2]
        res.append((y, u, v))
    return res, size

def back(p, sy, sc, after, card):
    """What the page makes of a strip: depth 480 x 270 and moves 240 x 135."""
    y, u, v = p
    y, u, v = (y - 16) / 219, (u - 128) / 224, (v - 128) / 224
    if card:  # (red, green and blue of eight bits, cut off at both ends; the colour is there four times over)
        U, V = [np.repeat(np.repeat(q, 2, 0), 2, 1) for q in (u, v)]
        rgb = np.stack([y + 1.5748 * V, y - 0.187324 * U - 0.468124 * V, y + 1.8556 * U], -1)
        rgb = np.round(np.clip(rgb, 0, 1) * 255) / 255
        y = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        four = lambda q: q.reshape(ROWS // 2, 2, W // 2, 2).mean((1, 3))
        u, v = four((rgb[..., 2] - y) / 1.8556), four((rgb[..., 0] - y) / 1.5748)
    join = lambda q, rows, cols, h: np.concatenate([q[:rows, i * cols:(i + 1) * cols] for i in range(4)])[:h]
    e = (join(y, ROWS, DW, DH) - (1 - sy) / 2) / sy
    if after == 1:  # (the page's own nine looks)
        e = cv2.sepFilter2D(e, -1, np.array([1, 2, 1]) / 4, np.array([1, 2, 1]) / 4, borderType=cv2.BORDER_REPLICATE)
    elif after: e = cv2.GaussianBlur(e, (0, 0), after)
    c = np.dstack([join(q, ROWS // 2, DW // 2, DH // 2) for q in (u, v)]) * 2 / sc
    return np.clip(e, 0, 1).astype(np.float32), B.plain(np.clip(c, -1, 1)).astype(np.float32)

jpg = {}
def see(n):
    if n not in jpg: jpg[n] = cv2.imread(f"{D}/{n}.jpg").astype(np.float32)
    return jpg[n]
off = lambda p, q: float(np.sqrt(((np.clip(p, 0, 255) - q) ** 2).mean()))

if __name__ == "__main__":
    places = [float(x) for x in sys.argv[1].split(",")]
    print(" " * 26 + "".join(f"{t:8.1f}" for t in places) + "    all   bytes of the two (KB)", flush=True)
    for arg in sys.argv[2:]:
        name, how = arg.split("=")
        q = how.split(":")
        codec, crf = q[0], q[1]
        sy, sc, dilate, soften, after, roi = float(q[2]), float(q[3]), int(q[4]), float(q[5]), float(q[6]), float(q[7])
        card = "card" in q
        got, kb = [], [0, 0]
        for t in places:
            n0, nc, n1 = ["%06d" % round(x * 1000) for x in (t, t + 1 / 120, t + 1 / 60)]
            if codec == "none":
                res = []
                for n in (n0, n1):
                    z, v = raw(n)
                    s = strip(z, v, sy, sc, dilate, soften, 10)
                    p = [q[g:].astype(np.float32) / 4 for q, g in zip(s, (GUARD, GUARD // 2, GUARD // 2))]
                    res.append(p)
                size = [0, 0]
            else: res, size = through(n0, n1, codec, crf, sy, sc, dilate, soften, roi)
            (za, va), (zb, vb) = [back(p, sy, sc, after, card) for p in res]
            m = B.moment(see(n0), see(n1), za, zb, va, vb, t, t + 1 / 60, 0.5)
            got.append(off(m, see(nc)))
            kb = [a + b / 1024 for a, b in zip(kb, size)]
        print(f"{name:26s}" + "".join(f"{g:8.2f}" for g in got) + f"{np.mean(got):7.2f}   {kb[0]:6.1f} {kb[1]:6.1f}", flush=True)
