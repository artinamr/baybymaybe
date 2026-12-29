"""Does a run of finished 60-a-second pictures shimmer?  shimmer.py <dir of jpgs> <first> <last> <out prefix> [n worst]
Each picture against the mean of its two neighbours moved into its place (optical flow): what is left over is what comes and goes from one picture to the next."""
import sys, os
sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
d, a, b, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
N = int(sys.argv[5]) if len(sys.argv) > 5 else 6
W, H = 1920, 1080
cv2.setNumThreads(2)
names = [n for n in range(a, b + 1) if os.path.exists(f"{d}/{n:05d}.jpg")]
def load(n):
    return cv2.resize(cv2.imread(f"{d}/{n:05d}.jpg"), (W, H), interpolation=cv2.INTER_AREA)
with ThreadPoolExecutor(6) as ex: P = dict(zip(names, ex.map(load, names)))
G = {n: cv2.cvtColor(p, cv2.COLOR_BGR2GRAY) for n, p in P.items()}
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def move(k, j):
    f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(G[k], G[j], None)
    return cv2.remap(P[j].astype(np.float32), xx + f[..., 0], yy + f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), f
def one(k):
    if k - 1 not in P or k + 1 not in P: return None
    p, fp = move(k, k - 1); q, fq = move(k, k + 1)
    r = P[k].astype(np.float32) - 0.5 * (p + q)
    # only where the two neighbours agree with each other (elsewhere something came out from behind something)
    ok = (np.abs(p - q).mean(-1) < 6) & (np.hypot(*(fp + fq).transpose(2, 0, 1)) < 1.5)
    g = cv2.blur(np.abs(r).mean(-1) * ok, (9, 9))
    return k, g, float(np.abs(r).mean(-1)[ok].mean()), float(np.hypot(fp[..., 0], fp[..., 1]).mean()), float(ok.mean())
with ThreadPoolExecutor(4) as ex: R = [r for r in ex.map(one, names) if r]
if not R: sys.exit("nothing to compare")
M = np.max([r[1] for r in R], 0); A = np.mean([r[1] for r in R], 0)
print(f"{names[0]}..{names[-1]}: {len(R)} compared; left over, of 255: mean {np.mean([r[2] for r in R]):.2f} (worst picture {max(r[2] for r in R):.2f}); over a patch of 9: 99.9 in a hundred under {np.percentile(M, 99.9):.1f}, most {M.max():.1f}; moves {np.mean([r[3] for r in R]):.1f} points a picture; looked at {100 * np.mean([r[4] for r in R]):.0f} %")
# the worst places, one after another, as they stand in six pictures
m = A.copy(); rows = []
for _ in range(N):
    y, x = np.unravel_index(m.argmax(), m.shape); v = m[y, x]
    k = max(R, key=lambda r: r[1][y, x])[0]
    print(f"   ({x / W:.2f}, {y / H:.2f}) on average {v:.1f}, most {max(r[1][y, x] for r in R):.1f} at {k}")
    ks = [j for j in range(k - 2, k + 4) if j in P]
    y0, x0 = min(max(y - 45, 0), H - 90), min(max(x - 60, 0), W - 120)
    row = [cv2.resize(P[j][y0:y0 + 90, x0:x0 + 120], (360, 270), interpolation=cv2.INTER_NEAREST) for j in ks]
    while len(row) < 6: row.append(np.zeros((270, 360, 3), np.uint8))
    rows.append(np.hstack(row)); m[max(y - 80, 0):y + 80, max(x - 110, 0):x + 110] = 0
cv2.imwrite(out + "-worst.jpg", np.vstack(rows), [1, 92])
cv2.imwrite(out + "-map.jpg", cv2.resize(cv2.applyColorMap(np.clip(A * 20, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO), (960, 540)))
