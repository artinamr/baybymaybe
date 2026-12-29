"""
codec.py <first> <last> <step> [codecs]: the motion carried in the colour planes of the depth strip, through the real encoders.
Pictures k, k+step, k+2 step ... of the final film are coded with their depth and the motion to the next; then taken apart again and
the picture half way made from what came out (step 2: held against the drawn one between).
"""
import sys; sys.path.append(r"C:\Nerodyn\tools\pylib")
import os, subprocess, time
import numpy as np, cv2
import motion as MO, shown2 as S2
from concurrent.futures import ProcessPoolExecutor
FF = r"C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
W, H, CW, CH = 1920, 1080, 1920, 1152
D = "C:/Nerodyn/Story film pictures/Final film, every frame/"; Z = "C:/Nerodyn/story-film/final/plates/"
T = "C:/Users/amrae/AppData/Local/Temp/claude/s/284192978710/scratchpad/p3/"
def load(p):
    a = cv2.imread(p); return (a if a.shape[1] == W else cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)).astype(np.float32)
def field(a):
    k, s = a; f = f"{T}v-{k:05d}-{s}.npy"
    if not os.path.exists(f):
        v, _ = MO.between(load(f"{D}{k:05d}.jpg"), load(f"{D}{k + s:05d}.jpg"), cv2.imread(f"{Z}{k:05d}.z.png", -1), cv2.imread(f"{Z}{k + s:05d}.z.png", -1), k / 60, (k + s) / 60); np.save(f, v)
    return np.load(f)
def yuv(a):
    """BGR 0..255 -> limited ten bits, planes"""
    b, g, r = [a[..., i] / 255 for i in range(3)]
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b; u = (b - y) / 1.8556; v = (r - y) / 1.5748
    s = lambda p: cv2.resize(p, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    return 64 + 876 * y, 512 + 896 * s(u), 512 + 896 * s(v)
def code(v, top): return np.sign(v) * np.sqrt(np.minimum(np.abs(v) / top, 1))
def decode(c, top): return np.sign(c) * c * c * top
def cut(p, rows, guard):
    """a small picture in four pieces side by side, its first row again above each"""
    h, w = p.shape; p = np.pad(p, ((0, rows * 4 - h), (0, 0)), "edge")
    q = np.hstack([p[i * rows:(i + 1) * rows] for i in range(4)]); return np.vstack([np.repeat(q[:1], guard, 0), q])
def join(q, rows, guard, h):
    w = q.shape[1] // 4; q = q[guard:guard + rows]; return np.vstack([q[:, i * w:(i + 1) * w] for i in range(4)])[:h]
def frame(pic, z, v, top):
    y, u, w = yuv(pic); d = cut(64 + 876 * z.astype(np.float32) / 255, 68, 4)
    if v is None: a = b = np.full((36, 960), 512, np.float32)
    else: a, b = [cut(512 + 448 * code(v[..., i] * W, top), 34, 2) for i in (0, 1)]
    return b"".join(np.clip(np.vstack(p) + 0.5, 0, 1023).astype("<u2").tobytes() for p in ((y, d), (u, a), (w, b)))
def rgb(y, u, v):
    y, u, v = (y - 64) / 876, (cv2.resize(u, (W, H), interpolation=cv2.INTER_LINEAR) - 512) / 896, (cv2.resize(v, (W, H), interpolation=cv2.INTER_LINEAR) - 512) / 896
    return np.dstack([y + 1.8556 * u, y - 0.187324 * u - 0.468124 * v, y + 1.5748 * v]).clip(0, 1) * 255
X = {"av1": ["-pix_fmt", "yuv420p10le", "-c:v", "libsvtav1", "-preset", "6", "-crf", "38", "-g", "96", "-svtav1-params", "tune=0:irefresh-type=2:scd=0:enable-overlays=0:film-grain=0:tile-columns=1:enable-variance-boost=1:variance-boost-strength=2:luminance-qp-bias=12:enable-qm=1:qm-min=6:lp=4"],
     "hevc": ["-pix_fmt", "yuv420p10le", "-c:v", "libx265", "-preset", "medium", "-crf", "24", "-x265-params", "log-level=error:keyint=96:min-keyint=96:scenecut=0:open-gop=0:bframes=0:ref=3:aq-mode=3:aq-strength=1.0:psy-rd=1.0:psy-rdoq=0.6:rdoq-level=2:deblock=-1,-1"],
     "h264": ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", "25", "-x264-params", "keyint=96:min-keyint=96:scenecut=0:open-gop=0:bframes=0:ref=3:aq-mode=3:aq-strength=1.0:psy-rd=0.9,0.0:deblock=-1,-1:trellis=2"]}
def through(name, raw, tag):
    f = f"{T}c-{name}-{tag}.mkv"
    subprocess.run([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-s", f"{CW}x{CH}", "-r", "60", "-i", "-", *X[name], f], input=raw, check=True, stderr=subprocess.DEVNULL)
    o = subprocess.run([FF, "-v", "error", "-i", f, "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-"], capture_output=True, check=True).stdout
    n = CW * CH * 3 // 2; a = np.frombuffer(o, "<u2").reshape(-1, n).astype(np.float32); R = []
    for p in a: R.append((p[:CW * CH].reshape(CH, CW), p[CW * CH:CW * CH * 5 // 4].reshape(CH // 2, CW // 2), p[CW * CH * 5 // 4:].reshape(CH // 2, CW // 2)))
    return os.path.getsize(f), R
def err(p, q): return float(np.sqrt(((p - q) ** 2).mean()))
if __name__ == "__main__":
    a, b, s = map(int, sys.argv[1:4]); names = sys.argv[4].split(",") if len(sys.argv) > 4 else ["av1", "hevc", "h264"]
    ks = list(range(a, b + 1, s))
    with ProcessPoolExecutor(4) as ex: V = list(ex.map(field, [(k, s) for k in ks[:-1]]))
    V.append(V[-1]); top = float(np.ceil(max(np.percentile(np.abs(v) * W, 99.7) for v in V) * 1.05)); print("vectors up to", top)
    P = [load(f"{D}{k:05d}.jpg") for k in ks]; Zs = [cv2.imread(f"{Z}{k:05d}.z.png", -1) for k in ks]
    with_ = b"".join(frame(p, z, v, top) for p, z, v in zip(P, Zs, V)); without = b"".join(frame(p, z, None, top) for p, z in zip(P, Zs))
    for n in names:
        t0 = time.time(); s0, _ = through(n, without, "plain"); s1, R = through(n, with_, "field")
        E, G = [], []
        for i in range(len(ks) - 1):
            v = np.dstack([decode((join(R[i][c][540:], 34, 2, 135) - 512) / 448, top) for c in (1, 2)]) / W
            d = np.hypot(*(np.moveaxis(v - V[i], -1, 0) * W)); E.append((d.mean(), np.percentile(d, 95), np.percentile(d, 99)))
            A, B = [rgb(r[0][:1080], r[1][:540], r[2][:540]) for r in (R[i], R[i + 1])]
            M, N, F = S2.shown(A, B, v, 0.5, False, 0, False), S2.shown(A, B, V[i], 0.5, False, 0, False), 0.5 * (A + B)
            if s == 2: t = load(f"{D}{ks[i] + 1:05d}.jpg"); G.append((err(F, t), err(N, t), err(M, t), err(M, N), err(A, P[i])))
            else: G.append((err(F, N), 0, err(M, N), err(M, N), err(A, P[i])))
        print(f"{n}: {s0 / len(ks) / 1024:.1f} KB a picture without, {s1 / len(ks) / 1024:.1f} with ({(s1 - s0) / len(ks) / 1024:+.1f});  vectors off by {np.mean(E, 0).round(2)} (mean, 95%, 99%) points;  from the truth: faded, exact field, coded field, (coded from exact), codec itself", np.mean(G, 0).round(2), f"{time.time() - t0:.0f}s")
