"""
ANY MOMENT BETWEEN TWO FILM PICTURES, made by moving both to it instead of fading one into the other. This is the
model of the page's own sum (components/story/film/glsl.ts): what it does here it has to do there.

For a point s of the screen, f of the way from picture a to picture b (neighbours): which thing of a has come to s by
then, and which thing of b was there? Both are found by asking three times over: from where I think it was, where does
it get to? The camera's part of the answer is worked out from how near the thing is (the depth picture) and the two
cameras; what the thing does by itself comes with the film (tools/moves.py), in the colour of the depth strip. If both
pictures know what is at s they are mixed; if one of them couldn't see it, the other alone; if they find two different
things, the nearer one hides the other.

    python tools/between.py <pictures> <moves> <out> 43.8,99.2     (t, t + 1/120, t + 1/60 of each, named in milliseconds:
                                                                    the one between, truly drawn, against the fade and this)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np

NEAR, FAR = 0.7, 90.0
DW, DH = 480, 270               # the depth picture; also what the page works out for itself, once a refresh
TOP = 256.0                     # the most a thing goes by itself in a sixtieth of a second, in points of 1920
TURNS = 3
LOST = 3.0                      # points: found it, or not
CLOSE = 0.08                    # (in doublings of the distance) nearer than that: another thing


# ---- what travels ---------------------------------------------------------------------------------------------------
def code(v):
    """Points in a sixtieth of a second -> -1..1, the finer the smaller it is. In the strip: 512 + 448 c in ten bits, 128 + 112 c in eight."""
    return np.sign(v) * np.sqrt(np.minimum(np.abs(v) / TOP, 1))


def plain(c):
    return np.sign(c) * c * c * TOP


def read(path):
    """A picture of tools/moves.py: across and down, points in a sixtieth of a second."""
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32)
    return np.dstack([a[..., 2] - 32768, a[..., 1] - 32768]) / 64


def field(z, v):
    """The light plane of the strip (0..1, one is near) and its two colour planes, 240 x 135: near things a little
    larger, and what they do with them; then of each four cells what the nearest one does."""
    z = z.astype(np.float32)
    best, o = z.copy(), v.copy()
    c, q = np.pad(z, 1, "edge"), np.pad(v, ((1, 1), (1, 1), (0, 0)), "edge")
    for y in range(3):
        for x in range(3):
            n = c[y:y + DH, x:x + DW]
            m = n > best + 0.004
            best = np.where(m, n, best)
            o[m] = q[y:y + DH, x:x + DW][m]
    a = best.reshape(DH // 2, 2, DW // 2, 2).transpose(0, 2, 1, 3).reshape(DH // 2, DW // 2, 4)
    b = o.reshape(DH // 2, 2, DW // 2, 2, 2).transpose(0, 2, 1, 3, 4).reshape(DH // 2, DW // 2, 4, 2)
    return best, np.take_along_axis(b, a.argmax(-1)[..., None, None], 2)[:, :, 0]


# ---- what the page does ---------------------------------------------------------------------------------------------
class Lens:
    """The camera at t: where it is, its right, up and forward, half the width and half the height it sees at one metre."""
    def __init__(self, t):
        import meta as M
        self.e, self.r, self.u, self.d, f = M.basis(t)
        self.k = math.tan(math.radians(f) / 2)
        self.kv = self.k * 9 / 16


def look(p, x, y, how=cv2.INTER_LINEAR):
    """The picture p at x, y (0..1)."""
    h, w = p.shape[:2]
    return cv2.remap(p, (x * w - 0.5).astype(np.float32), (y * h - 0.5).astype(np.float32), how, borderMode=cv2.BORDER_REPLICATE)


def find(z, v, p, q, f, back, sx, sy):
    """What is at s when the film is f of the way from picture p to picture q (back: q is the one before p):
    where it is in p, by how many points that is off, how far away it is."""
    R = np.array([[a @ b for b in (p.r, p.u, p.d)] for a in (q.r, q.u, q.d)])
    o = np.array([a @ (p.e - q.e) for a in (q.r, q.u, q.d)])
    x, y = sx.copy(), sy.copy()
    for i in range(TURNS + 1):
        m = FAR * np.exp2(-look(z, x, y) * math.log2(FAR / NEAR))               # how far away it is, metres
        own = look(v, x, y) * (-1 if back else 1)
        a, b = (2 * x - 1) * p.k * m, (1 - 2 * y) * p.kv * m                    # in p's space
        X, Y, Z = [R[j, 0] * a + R[j, 1] * b + R[j, 2] * m + o[j] for j in range(3)]     # in q's
        Z = np.maximum(Z, 0.05)
        gx = 0.5 + 0.5 * X / Z / q.k - x + own[..., 0] / 1920                   # so it goes this far, all the way to q
        gy = 0.5 - 0.5 * Y / Z / q.kv - y + own[..., 1] / 1080
        x1, y1 = sx - f * gx, sy - f * gy                                       # so it was here
        if i == TURNS:
            return x, y, np.hypot((x1 - x) * 1920, (y1 - y) * 1080), m
        x, y = x1, y1


def moment(A, B, za, zb, va, vb, ta, tb, f):
    """The picture f of the way from A to B. z, v: `field`, as they arrive; v for the time between the two pictures."""
    H, W = A.shape[:2]
    y, x = np.mgrid[0:DH, 0:DW].astype(np.float32)
    sx, sy = (x + 0.5) / DW, (y + 0.5) / DH
    a, b = Lens(ta), Lens(tb)
    # the small pass, 480 x 270: two offsets and the share of b
    ax, ay, am, az = find(za, va, a, b, f, False, sx, sy)
    bx, by, bm, bz = find(zb, vb, b, a, 1 - f, True, sx, sy)
    ga, gb = np.clip(1.5 - am / LOST, 0, 1), np.clip(1.5 - bm / LOST, 0, 1)
    r = np.log2(bz / az)
    behind_b, behind_a = np.clip(r / CLOSE - 1, 0, 1), np.clip(-r / CLOSE - 1, 0, 1)
    wa = (1 - f) * (ga * (1 - behind_a * gb) + 1e-4)
    wb = f * (gb * (1 - behind_b * ga) + 1e-4)
    g = wb / (wa + wb)
    # the large one: both pictures moved (a sharp, cubic look), mixed by the share
    up = lambda q: cv2.resize(q.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    U, V = (X + 0.5) / W, (Y + 0.5) / H
    pa = look(A, U + up(ax - sx), V + up(ay - sy), cv2.INTER_CUBIC)
    pb = look(B, U + up(bx - sx), V + up(by - sy), cv2.INTER_CUBIC)
    return pa + (pb - pa) * up(g)[..., None]


def main():
    D, M, OUT, T = sys.argv[1], sys.argv[2], sys.argv[3], [float(x) for x in sys.argv[4].split(",")]
    os.makedirs(OUT, exist_ok=True)
    pic = lambda n: cv2.imread(f"{D}/{n}.jpg").astype(np.float32)
    off = lambda p, q: (float(np.sqrt(((p - q) ** 2).mean())), float((cv2.blur(np.abs(p - q).mean(-1), (9, 9)) > 10).mean() * 100))
    for t in T:
        n = ["%06d" % round(x * 1000) for x in (t, t + 1 / 120, t + 1 / 60)]
        A, C, B = [pic(x) for x in n]
        (za, va), (zb, vb) = [field(cv2.imread(f"{D}/{x}.z.png", -1).astype(np.float32) / 255, read(f"{M}/{x}.m.png")) for x in (n[0], n[2])]
        # (as it arrives: the light plane softened, tools/film/encode.py)
        za, zb = [cv2.GaussianBlur(z, (0, 0), 0.6) for z in (za, zb)]
        P = dict(truth=C, fade=(A + B) / 2, moved=moment(A, B, za, zb, va, vb, t, t + 1 / 60, 0.5))
        print(f"{t:7.2f} s  " + "   ".join(f"{k}: {off(v, C)[0]:5.2f} off, {off(v, C)[1]:4.1f}% of the picture plainly wrong" for k, v in P.items() if k != "truth"), flush=True)
        for k, v in P.items():
            cv2.imwrite(f"{OUT}/{n[0]}-{k}.png", np.clip(v, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    main()
