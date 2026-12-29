"""avif_test.py <picture number>: the surfaces as an AVIF: how small, and what the lamp makes of them, against the sixteen-bit ones.
Three ways for the depth: as it is (8 bits); with its fine part folded beside it; and that smoothed within a surface."""
import io, os, subprocess, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools"); sys.path.append("C:/Nerodyn/tools/pylib")
import handlamp as H, cv2, numpy as np
from PIL import Image
k = int(sys.argv[1]); t = k / 60; S = "C:/Nerodyn/story-film/surfaces/rests/%05d.g.jxl" % k
pic = "C:/Nerodyn/story-film/out/r2/%06d.jpg" % round(t * 1000)
if not os.path.exists(pic): pic = "C:/Nerodyn/story-film/farm/m2/%05d.jpg" % (k // 2)
FF = H.K.FF
raw = H.K.unpack(S).astype(np.float32) / 65535
h = raw.shape[0] // 4
FOLD = 16
def fold(z): return 1 - np.abs(((z * FOLD) % 2) - 1)
def unfold(c, f):
    """the fine part says where in its fold, the coarse one which fold"""
    k = np.floor(c * FOLD); up = np.mod(k, 2) == 0
    best = None
    for d in (-1, 0, 1):
        q = k + d; e = np.mod(q, 2) == 0
        v = (q + np.where(e, f, 1 - f)) / FOLD
        if best is None: best = v
        else: best = np.where(np.abs(v - c) < np.abs(best - c), v, best)
    return best
def avif(a, crf, sub="yuv444p", speed=4):
    q = np.uint8(np.clip(a * 255 + 0.5, 0, 255)); H_, W_ = q.shape[:2]
    out = f"C:/Nerodyn/story-film/player/lamp/t.avif"
    m = ["-colorspace", "bt709", "-color_range", "pc", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1"]
    r = subprocess.run([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_}x{H_}", "-i", "-", "-vf", f"scale=out_color_matrix=bt709:out_range=full:flags=accurate_rnd+full_chroma_int,format={sub}", "-c:v", "libaom-av1", "-still-picture", "1", "-crf", str(crf), "-b:v", "0", "-cpu-used", str(speed), *m, "-f", "avif", out], input=q.tobytes(), capture_output=True)
    if r.returncode: sys.exit(r.stderr.decode()[-800:])
    b = open(out, "rb").read(); return len(b), np.asarray(Image.open(io.BytesIO(b)).convert("RGB"), np.float32) / 255
class Sc(H.Scene):
    pass
def scene(a):
    """the model's scene from these numbers"""
    old = H.K.unpack; H.K.unpack = lambda p: a * 65535
    try: return H.Scene(pic, S, t)
    finally: H.K.unpack = old
truth = scene(raw)
at = [(0.44, 0.50), (0.80, 0.35), (0.2, 0.75)]
want = [truth.lit(*p) for p in at]
def smooth(z, n, rounds=4):
    """a slope's steps smoothed away: neighbours at growing distances, as long as they are nearly as deep and face the same way"""
    z = z.copy()
    for r in range(rounds):
        s = 2 ** r; acc = z * 2; w = np.full(z.shape, 2, np.float32)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m = np.float32([[1, 0, dx * s], [0, 1, dy * s]])
            zz = cv2.warpAffine(z, m, (z.shape[1], z.shape[0]), borderMode=cv2.BORDER_REPLICATE); nn = cv2.warpAffine(n, m, (z.shape[1], z.shape[0]), borderMode=cv2.BORDER_REPLICATE)
            k_ = (np.abs(zz - z) < 2.2 / 255) * np.clip((n * nn).sum(-1) * 8 - 7, 0, 1)
            acc += zz * k_; w += k_
        z = acc / w
    return z
def say(name, a, size=0):
    s = scene(a); e = [np.abs(s.lit(*p) - w) * 255 for p, w in zip(at, want)]
    print(f"{name:42s} {size/1024:6.0f} KB   the lit picture is off by " + "  ".join(f"{x.mean():.2f} (99% {np.quantile(x, .99):.1f})" for x in e), flush=True)
    return s
eight = np.round(raw * 255) / 255
sheets = {}
sheets["eight bits, no codec"] = (eight, 0)
for crf in (24, 30, 36):
    a = raw.copy(); a[3 * h:, :, 2] = fold(raw[3 * h:, :, 1])
    n, b = avif(a, crf)
    sheets[f"crf {crf}, depth as it is"] = (b, n)
    c = b.copy(); c[3 * h:, :, 1] = unfold(b[3 * h:, :, 1], b[3 * h:, :, 2])
    sheets[f"crf {crf}, depth from its fold"] = (c, n)
    d = c.copy(); d[3 * h:, :, 1] = smooth(c[3 * h:, :, 1], b[2 * h:3 * h] * 2 - 1); sheets[f"crf {crf}, and smoothed"] = (d, n)
rows = [want[0]]
for name, (a, n) in sheets.items():
    s = say(name, a, n)
    if name in ("eight bits, no codec", "crf 30, depth as it is", "crf 30, depth from its fold", "crf 30, and smoothed"): rows.append(s.lit(*at[0]))
W = 960
im = [cv2.resize(r, (W, W * 9 // 16), interpolation=cv2.INTER_AREA) for r in rows + [np.zeros_like(rows[0])] * (len(rows) % 2)]
sheet = np.concatenate([np.concatenate(im[i:i + 2], 1) for i in range(0, len(im), 2)])
Image.fromarray(np.uint8(sheet * 255)).save(f"C:/Nerodyn/story-film/player/lamp/avif-{k:05d}.jpg", quality=93)
