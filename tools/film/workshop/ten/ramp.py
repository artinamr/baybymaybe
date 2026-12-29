"""A ramp of every one of the ten bits' levels, encoded so finely that it comes back as it was: what does a browser hand to the card?"""
import subprocess, numpy as np, os
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"; D = "C:/Nerodyn/story-film/player/ten/"
W, H = 1920, 1152
y = np.tile((64 + (np.arange(W) // 2) % 877).astype("<u2"), (H, 1))
c = np.full((H // 2, W // 2), 512, "<u2")
raw = (y.tobytes() + c.tobytes() + c.tobytes()) * 8
inp = [FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-s", f"{W}x{H}", "-r", "60", "-i", "-"]
tag = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
for name, a in {"av1-10": ["-c:v", "libsvtav1", "-preset", "6", "-crf", "1", "-g", "8", *tag, "-f", "ivf"], "hevc-10": ["-c:v", "libx265", "-preset", "fast", "-x265-params", "crf=0:qp=0:keyint=8:bframes=0:repeat-headers=1:aud=1:log-level=error", *tag, "-f", "hevc"],
                "h264-10": ["-c:v", "libx264", "-qp", "1", "-g", "8", "-bf", "0", "-x264-params", "aud=1:repeat-headers=1", *tag, "-f", "h264"], "h264-8": ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-qp", "1", "-g", "8", "-bf", "0", "-x264-params", "aud=1:repeat-headers=1", *tag, "-f", "h264"]}.items():
    f = f"{D}ramp-{name}." + ("ivf" if name.startswith("av1") else name.split("-")[0])
    r = subprocess.run([*inp, *a, f], input=raw, capture_output=True); print(name, r.returncode, r.stderr[-300:].decode(), os.path.getsize(f))
    q = subprocess.run([FF, "-v", "error", "-i", f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-"], capture_output=True).stdout
    b = np.frombuffer(q, "<u2")[: W]; print("   levels in a row:", len(np.unique(b)), "largest miss", int(np.abs(b.astype(int) - y[0]).max()))
