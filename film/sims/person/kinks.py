"""Where a joint's push changes at once: speed and acceleration of head, hips, wrists, finger tips, elbows, ankles at 120 a second: kinks.py t0 t1 [out.png]"""
import sys
from common import *
from PIL import Image, ImageDraw, ImageFont
t0, t1 = float(sys.argv[1]), float(sys.argv[2])
H = 1 / 120
T = np.arange(round(t0 / H), round(t1 / H) + 1) * H
J = [("head", True), ("spine5", False), ("pelvis", False), ("hand_r", False), ("hand_l", False), ("f33_r", True), ("f33_l", True), ("fore1_r", False), ("fore1_l", False), ("foot_r", False), ("foot_l", False)]
X = np.zeros((len(T), len(J), 3))
for i, t in enumerate(T):
    p = P.act(float(t))
    for j, (n, e) in enumerate(J):
        X[i, j] = P.joint(p, n, e)
V = np.gradient(X, H, axis=0)
A = np.gradient(V, H, axis=0)
jump = np.linalg.norm(A[4:] - A[:-4], axis=2)          # how much the push changes within a frame
for j, (n, _) in enumerate(J):
    k = np.argsort(-jump[:, j])
    pick = []
    for i in k:
        if all(abs(i - q) > 10 for q in pick):
            pick.append(i)
        if len(pick) == 4:
            break
    print("%-8s most %.2f m/s, %.1f m/s2 | the push changes most: " % (n, np.linalg.norm(V[:, j], axis=1).max(), np.linalg.norm(A[2:-2, j], axis=1).max()) + ", ".join("%.1f at %.2f" % (jump[i, j], T[i + 2]) for i in pick))
if len(sys.argv) > 3:
    W, h = 1500, 120
    im = Image.new("RGB", (W, h * len(J)), (24, 26, 32))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
    for j, (n, _) in enumerate(J):
        s = np.linalg.norm(V[:, j], axis=1)
        a = np.linalg.norm(A[:, j], axis=1)
        x = (T - t0) / (t1 - t0) * (W - 60) + 50
        for q, c, m in ((s, (110, 190, 255), max(s.max(), 0.1)), (a, (240, 150, 90), max(a[2:-2].max(), 1))):
            y = h * (j + 1) - 6 - np.minimum(q / m, 1) * (h - 24)
            d.line(list(zip(x, y)), fill=c, width=2)
        d.text((4, h * j + 4), "%s  speed to %.2f m/s, push to %.1f m/s2" % (n, s.max(), a[2:-2].max()), fill=(230, 230, 230), font=font)
        d.line([(0, h * (j + 1) - 1), (W, h * (j + 1) - 1)], fill=(60, 64, 72))
        for t in np.arange(np.ceil(t0 * 5) / 5, t1, 0.2):
            q = (t - t0) / (t1 - t0) * (W - 60) + 50
            d.line([(q, h * j), (q, h * (j + 1))], fill=(40, 43, 50))
            if j == len(J) - 1:
                d.text((q + 2, h * (j + 1) - 18), "%.1f" % t, fill=(150, 150, 150), font=font)
    im.save("C:/Nerodyn/story-film/out/person/" + sys.argv[3])
