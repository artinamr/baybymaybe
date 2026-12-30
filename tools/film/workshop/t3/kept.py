"""kept.py <first> <width> <file or tag part> ...: how much of the picture's fine detail an encode keeps, by how faint it is and how bright its ground.
Detail = what a blur of 1.6 px takes away. In squares of 16: the share of the plate's own detail that is still there and in its place (1 = all of it).
Faint: 0.25 to 1.2% of white; clear: above that. Dark / middle / bright: the ground as the page shows it (the lift taken back)."""
import subprocess, sys, glob, json, re
import numpy as np
from pathlib import Path
sys.path.insert(0, "C:/Nerodyn/tools/pylib")
import cv2
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
first, w = sys.argv[1], int(sys.argv[2])
h = w * 9 // 16
PICK = [3, 9, 15, 21, 27, 33]

def luma(f):
    sel = "+".join(f"eq(n,{i})" for i in PICK)
    # (A smaller film in a larger window: enlarged as a good player does it.)
    c = 1920 if "-1920" in f else 2560
    up = "" if c == w else f",zscale=w={w}:h={h}:filter=bicubic:param_a=0:param_b=0.5"
    v = f"select='{sel}',crop={c}:{c * 9 // 16}:0:0{up},format=gray10le"
    raw = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-r", "60", "-i", f, "-vf", v, "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True, creationflags=0x4000).stdout
    return (np.frombuffer(raw, "<u2").reshape(-1, h, w).astype(np.float32) - 64) / 876

x = np.linspace(0, 1, 1025)
lifted = x * (1 + (1 - x) ** 3)
def shown(y):
    return np.interp(np.clip(y, 0, 1), lifted, x).astype(np.float32)
def fine(y):
    return y - cv2.GaussianBlur(y, (0, 0), 1.6)
def boxes(a):
    H, W = a.shape[0] // 16 * 16, a.shape[1] // 16 * 16
    return a[:H, :W].reshape(H // 16, 16, W // 16, 16).mean(axis=(1, 3))

S = [shown(p) for p in luma(f"m-{first}-{w}.mkv" if w == 1920 else f"m-{first}-2560.mkv")]
F = [fine(s) for s in S]
V = [boxes(f * f) for f in F]
G = [boxes(s) for s in S]
book = Path(f"study-{first}.json")
B = json.loads(book.read_text()) if book.exists() else {}
print(f"{'':34s}   KB     faint: dark  middle bright    clear: dark  middle bright")
for part in sys.argv[3:]:
    for f in sorted(glob.glob(f"*{part}*")):
        if f.endswith((".mkv", ".txt", ".json", ".py", ".log", ".jpg")):
            continue
        D = [fine(shown(p)) for p in luma(f)]
        cells = {}
        for s, d, v, g in zip(F, D, V, G):
            c = np.clip(boxes(s * d) / np.maximum(v, 1e-9), 0, 1)
            rms = np.sqrt(v)
            for kind, m in (("faint", (rms > 0.0025) & (rms <= 0.012)), ("clear", rms > 0.012)):
                for tone, n in (("dark", g < 0.18), ("middle", (g >= 0.18) & (g < 0.55)), ("bright", g >= 0.55)):
                    cells.setdefault((kind, tone), []).append(c[m & n])
        # Dirt: what is there that the plate doesn't have, on ground where it has nothing (in steps of 255), and how it changes from tone to tone.
        dirt = {}
        for s, d, v, g in zip(F, D, V, G):
            e = np.sqrt(boxes((d - s) ** 2)) * 255
            for tone, n in (("dark", g < 0.18), ("middle", (g >= 0.18) & (g < 0.55)), ("bright", g >= 0.55)):
                dirt.setdefault(tone, []).append(e[(np.sqrt(v) <= 0.0025) & n])
        dirt = {k: float(np.concatenate(v).mean()) for k, v in dirt.items()}
        # ...and round what is clear there: the part of its detail that has nothing to do with the plate's (mosquitoes round an edge).
        fly = {}
        for s, d, v, g in zip(F, D, V, G):
            c = boxes(s * d)
            e = np.sqrt(np.maximum(boxes(d * d) - c * c / np.maximum(v, 1e-9), 0)) * 255
            for tone, n in (("dark", g < 0.18), ("middle", (g >= 0.18) & (g < 0.55)), ("bright", g >= 0.55)):
                fly.setdefault(tone, []).append(e[(np.sqrt(v) > 0.006) & n])
        fly = {k: float(np.sqrt((np.concatenate(v) ** 2).mean())) for k, v in fly.items()}
        r = {k: float(np.concatenate(v).mean()) if sum(map(len, v)) else 0 for k, v in cells.items()}
        key = re.sub(r"^s-\d+-(.*)\.\w+$", r"\1", f)
        kb = B.get(key, {}).get("kb", 0)
        print(f"{key:34s} {kb:6.2f}          {r['faint', 'dark']:.3f}  {r['faint', 'middle']:.3f}  {r['faint', 'bright']:.3f}           {r['clear', 'dark']:.3f}  {r['clear', 'middle']:.3f}  {r['clear', 'bright']:.3f}      dirt {dirt['dark']:.2f} {dirt['middle']:.2f} {dirt['bright']:.2f}   flies {fly['dark']:.2f} {fly['middle']:.2f} {fly['bright']:.2f}", flush=True)
