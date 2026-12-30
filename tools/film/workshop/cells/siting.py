"""siting.py <folder> <stream name>: which of the neighbouring colours go into each pixel the browser hands over (least squares against ffmpeg's own decoding)."""
import sys, json, subprocess
import numpy as np
from pathlib import Path
box, name = Path(sys.argv[1]), sys.argv[2]
w = json.loads((box / f"{name}.json").read_text()); W, H, y0 = w["W"], w["H"], w["y0"]
FF = r"C:\Nerodyn\tools\ffmpeg\ffmpeg-n8.1-latest-win64-gpl-8.1\bin\ffmpeg.exe"
fmt = {"h": "h264", "e": "hevc", "a": "av1"}["e" if name.startswith("hevc") else "a" if name.startswith("av1") else "h"]
raw = subprocess.run([FF, "-v", "error", "-threads", "2", "-f", fmt, "-i", str(box / f"{name}.raw"), "-pix_fmt", "yuv420p10le" if fmt != "h264" else "yuv420p", "-f", "rawvideo", "-"], capture_output=True)
ten = fmt != "h264"
kind = "<u2" if ten else np.uint8
size = W * H * 3 // 2
a = np.frombuffer(raw.stdout, kind); a = a[-size:].astype(np.float64) / (4 if ten else 1)
cb = a[W * H: W * H + W * H // 4].reshape(H // 2, W // 2)[y0 // 2:]; cr = a[W * H + W * H // 4:].reshape(H // 2, W // 2)[y0 // 2:]
px = np.fromfile(box / f"{name}.rgba", np.uint8).reshape(H - y0, W, 4).astype(np.float64)
r, g, b = px[..., 0], px[..., 1], px[..., 2]
# out of BT.709 colours, back to the two colours in 8-bit studio range
y = 0.2126 * r + 0.7152 * g + 0.0722 * b
CB, CR = (b - y) / 1.8556 * 224 / 255 + 128, (r - y) / 1.5748 * 224 / 255 + 128
# (only where nothing was clipped)
good = (px[..., :3].min(-1) > 2) & (px[..., :3].max(-1) < 253)
for tag, C, P in (("blue", cb, CB), ("red", cr, CR)):
    for oy in (0, 1):
        for ox in (0, 1):
            t = P[oy::2, ox::2]; ok = good[oy::2, ox::2]
            h, ww = C.shape
            rows, cols = np.mgrid[2:h - 2, 2:ww - 2]
            sel = ok[2:h - 2, 2:ww - 2]
            # only where the colours differ round about
            var = np.max([np.abs(C[rows + dy, cols + dx] - C[rows, cols]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 0) > 3
            sel &= var
            A = np.stack([C[rows + dy, cols + dx][sel] for dy in (-1, 0, 1) for dx in (-1, 0, 1)] + [np.ones(sel.sum())], 1)
            x, res, *_ = np.linalg.lstsq(A, t[2:h - 2, 2:ww - 2][sel], rcond=None)
            e = A @ x - t[2:h - 2, 2:ww - 2][sel]
            print(f"{name} {tag} pixel ({ox},{oy}) of a square, from {sel.sum()} places: " + " | ".join(" ".join(f"{x[3 * j + i]:+.3f}" for i in range(3)) for j in range(3)) + f"  + {x[9]:+.2f};  off by {np.sqrt((e ** 2).mean()):.2f}")
