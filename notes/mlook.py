"""mlook.py out.jpg <dir> names...: the moves as colours, and how near"""
import sys; sys.path.append(r"C:\Nerodyn\tools\pylib")
import numpy as np, cv2
def tint(v, top):
    m = np.hypot(v[..., 0], v[..., 1]); a = (np.arctan2(v[..., 1], v[..., 0]) / np.pi * 90) % 180
    return cv2.cvtColor(np.dstack([a, np.full(a.shape, 200), np.sqrt(np.clip(m / top, 0, 1)) * 255]).astype(np.uint8), cv2.COLOR_HSV2BGR)
SC = 64
def read(p):
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float32); return np.dstack([(a[..., 2] - 32768) / SC, (a[..., 1] - 32768) / SC]), a[..., 0] / 65535
if __name__ == "__main__":
    R = []
    for n in sys.argv[3:]:
        v, z = read(f"{sys.argv[2]}/{n}.m.png"); t = tint(v, 40); cv2.putText(t, n, (6, 18), 0, .5, (255, 255, 255), 1); R.append(np.vstack([t, np.repeat((z * 255).astype(np.uint8)[..., None], 3, 2)]))
    k = 4; R += [np.zeros_like(R[0])] * (-len(R) % k); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(R[i:i + k]) for i in range(0, len(R), k)]), [1, 88])
