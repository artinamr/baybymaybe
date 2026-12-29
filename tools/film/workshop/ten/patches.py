"""Flat patches of exactly known colours (Y, Cb, Cr of ten bits), in every codec: what does a browser make of them? -> patches-<codec>.*, patches.json"""
import json, subprocess, numpy as np
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"; D = "C:/Nerodyn/story-film/player/ten/"
W, H, S = 1920, 1152, 192
def ycc(r, g, b):
    y = .2126 * r + .7152 * g + .0722 * b
    return round((64 + 876 * y) / 4) * 4, round((512 + 896 * (b - y) / 1.8556) / 4) * 4, round((512 + 896 * (r - y) / 1.5748) / 4) * 4
cols = [ycc(v, v, v) for v in (0, .02, .05, .1, .2, .35, .5, .7, .85, 1)] + [ycc(*[k * x for x in c]) for k in (.5, .9) for c in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (0, 1, 1), (1, 0, 1), (.9, .6, .3), (.3, .5, .9))] + [ycc(.985, .985, .975), ycc(1, .99, .97), ycc(.2, .19, .23)]
y, u, v = (np.zeros((H // k, W // k), "<u2") for k in (1, 2, 2))
u[:] = v[:] = 512; y[:] = 64
at = []
for i, (a, b, c) in enumerate(cols):
    x0, y0 = i % (W // S) * S, i // (W // S) * S
    y[y0:y0 + S, x0:x0 + S] = a; u[y0 // 2:(y0 + S) // 2, x0 // 2:(x0 + S) // 2] = b; v[y0 // 2:(y0 + S) // 2, x0 // 2:(x0 + S) // 2] = c
    Y, B, R = (a - 64) / 876, (b - 512) / 896, (c - 512) / 896
    at.append([x0 + S // 2, y0 + S // 2, *[round(float(np.clip(q, 0, 1)) * 255, 3) for q in (Y + 1.5748 * R, Y - .187324 * B - .468124 * R, Y + 1.8556 * B)]])
json.dump(at, open(D + "patches.json", "w"))
raw = (y.tobytes() + u.tobytes() + v.tobytes()) * 8
inp = [FF, "-v", "error", "-y", "-colorspace", "bt709", "-color_range", "tv", "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-s", f"{W}x{H}", "-r", "60", "-i", "-"]
tag = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
x4 = "aud=1:repeat-headers=1"
for f, a in {"patches-av1-10.ivf": ["-c:v", "libsvtav1", "-preset", "6", "-crf", "2", "-g", "8", *tag, "-f", "ivf"], "patches-av1-8.ivf": ["-pix_fmt", "yuv420p", "-c:v", "libsvtav1", "-preset", "6", "-crf", "2", "-g", "8", *tag, "-f", "ivf"],
             "patches-hevc-10.hevc": ["-c:v", "libx265", "-preset", "fast", "-x265-params", "qp=2:keyint=8:bframes=0:repeat-headers=1:aud=1:log-level=error", *tag, "-f", "hevc"],
             "patches-hevc-8.hevc": ["-pix_fmt", "yuv420p", "-c:v", "libx265", "-preset", "fast", "-x265-params", "qp=2:keyint=8:bframes=0:repeat-headers=1:aud=1:log-level=error", *tag, "-f", "hevc"],
             "patches-h264-8.h264": ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-qp", "2", "-g", "8", "-bf", "0", "-x264-params", x4, *tag, "-f", "h264"]}.items():
    r = subprocess.run([*inp, *a, D + f], input=raw, capture_output=True); assert r.returncode == 0, r.stderr[-300:]
    q = np.frombuffer(subprocess.run([FF, "-v", "error", "-i", D + f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-"], capture_output=True).stdout, "<u2")
    e = max(abs(int(q[: W * H].reshape(H, W)[p[1], p[0]]) - int(y[p[1], p[0]])) for p in at); ec = max(abs(int(q[W * H : W * H * 5 // 4].reshape(H // 2, W // 2)[p[1] // 2, p[0] // 2]) - int(u[p[1] // 2, p[0] // 2])) for p in at)
    print(f, "largest miss of the coded values themselves (tenth bit steps):", e, ec)
