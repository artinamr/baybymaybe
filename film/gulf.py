"""
WHAT THE GREAT DOOR OPENS ON, put together: the photographed evening sky, the island before it, and a sea that moves. numpy only.

    v = View()                      the sky and the land (film/tex/gulf.exr, made once: tools/gulfmake.py from gulfsky.py's parts)
    up = tone(v.pic)                everything over the horizon, rows from the top: linear light
    down = tone(sea(v, t))          the water under it, at the film's second t

The sea is worked out, not drawn: some hundred waves of a light evening wind, each at its own speed. What a point of the picture
can tell apart is a real slope and turns the light its own way; what is too fine for it becomes roughness (after Cox and Munk, and
Bruneton). So the sun's path is made of glints that come and go, and there is no noise in it.
"""
import math
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EYE = 8.0                      # metres over the water
HFOV = 50.0
SUN_AZ, SUN_EL = 2.3, 5.5      # evening.SUN
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)

_a, _e = math.radians(SUN_AZ), math.radians(SUN_EL)
SUN = np.array([math.sin(_a) * math.cos(_e), math.cos(_a) * math.cos(_e), math.sin(_e)], np.float32)


def read(name):
    try:
        import OpenImageIO as oiio

        return oiio.ImageBuf(name).get_pixels(oiio.FLOAT)
    except ImportError:
        os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
        import cv2

        a = cv2.imread(name, cv2.IMREAD_UNCHANGED)
        return a if a.ndim == 2 else a[..., [2, 1, 0, 3][: a.shape[2]]].astype(np.float32) if a.shape[2] > 1 else a


def mixer(a, b, k):
    return a + (b - a) * k


def med(a, r):
    """The middle value of the ring round a point (eight ways, r away)."""
    p = np.pad(a, r, mode="edge")
    h, w = a.shape
    at = lambda y, x: p[r + y:r + y + h, r + x:r + x + w]
    q = int(round(r * 0.707))
    return np.median(np.stack([at(0, r), at(0, -r), at(r, 0), at(-r, 0), at(q, q), at(q, -q), at(-q, q), at(-q, -q)]), 0)


def clean(s):
    """Birds: small dark specks, which would hang still in the air of a moving picture. Filled from round them."""
    l = np.log(np.maximum(s @ LUM, 1e-5))
    bad = np.zeros(l.shape, bool)
    for r in (5, 9):
        bad |= med(l, r) - l > 0.16
    n = bad.copy()
    for _ in range(4):
        q = np.pad(n, 1)
        n = q[1:-1, 1:-1] | q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]
    # (Only what is alone: a cloud's own edge is dark over a long way.)
    b = 48
    h, w = l.shape[0] // b * b, l.shape[1] // b * b
    much = n[:h, :w].reshape(h // b, b, w // b, b).mean((1, 3)) > 0.16
    much = np.kron(much, np.ones((b, b), bool))
    n[:h, :w] &= ~much
    fill = np.stack([med(s[..., i], 13) for i in range(3)], -1)
    return np.where(n[..., None], fill, s)


def soft(a, r):
    """A plain blur, r points either way (twice)."""
    for _ in range(2):
        for ax in (0, 1):
            p = np.cumsum(np.pad(a, [(r + 1, r) if q == ax else (0, 0) for q in range(3)], "edge"), ax, dtype=np.float64)
            n = a.shape[ax]
            a = ((p.take(range(2 * r + 1, 2 * r + 1 + n), ax) - p.take(range(n), ax)) / (2 * r + 1)).astype(np.float32)
    return a


def glow(ang):
    """The light round the sun in soft evening air: tight, then wide (radians in, a factor out)."""
    d = np.degrees(ang)
    return 22.0 * np.exp(-((d / 0.42) ** 1.15)) + 3.4 * np.exp(-d / 1.15) + 0.62 * np.exp(-d / 6.0) + 0.16 * np.exp(-d / 17.0)


class View:
    """What gulfmake.py kept, and what the water needs to know of it."""

    def __init__(self, pic=None, band=None, down=6.5):
        T = os.path.join(HERE, "tex")
        self.pic = (read(os.path.join(T, "gulf.exr")) if pic is None else pic)[..., :3].astype(np.float32)
        self.band = (np.load(os.path.join(T, "gulf_band.npy")) if band is None else band).astype(np.float32)
        self.up, self.W = self.pic.shape[:2]
        self.f = self.W / 2 / math.tan(math.radians(HFOV / 2))
        self.down = int(round(self.f * math.tan(math.radians(down))))
        # What the water sees: the same view, small, and the sky going on over it.
        q = self.q = max(1, self.W // 416)
        m = np.minimum(self.pic[: self.up // q * q, : self.W // q * q], 6.0)
        self.mir = m.reshape(self.up // q, q, self.W // q, q, 3).mean((1, 3))[::-1]         # (row 0 at the horizon)


class Still:
    """The sky and the land, put together (once: tools/gulfmake.py)."""

    def __init__(self, sky, land, landz, down=6.5, tone=None, mist=1.0):
        s = read(sky)[..., :3].astype(np.float32)
        self.W = W = s.shape[1]
        self.f = f = W / 2 / math.tan(math.radians(HFOV / 2))
        self.up = s.shape[0]
        self.down = int(round(f * math.tan(math.radians(down))))
        X = (np.arange(W, dtype=np.float32) + 0.5 - W / 2) / f
        Y = (self.up - np.arange(self.up, dtype=np.float32) - 0.5) / f
        n = 1 / np.sqrt(1 + X[None] ** 2 + Y[:, None] ** 2)
        ang = np.arccos(np.clip((X[None] * SUN[0] + SUN[1] + Y[:, None] * SUN[2]) * n, -1, 1))
        s = self.sky(s, ang, Y, **(tone or {}))
        self.band = s[max(0, self.up - int(0.050 * f)):self.up - int(0.020 * f)].mean(0)
        k = max(3, W // 20) | 1
        ker = np.hanning(k + 2)[1:-1]
        ker = (ker / ker.sum()).astype(np.float32)
        self.band = np.stack([np.convolve(np.pad(self.band[:, i], k // 2, "edge"), ker, "valid") for i in range(3)], -1)
        # The sun itself.
        disc = np.clip((0.33 - np.degrees(ang)) / 0.12 + 0.5, 0, 1)[..., None]
        disc = disc * disc * (3 - 2 * disc)
        s = s * (1 - disc) + disc * np.array([1.0, 0.86, 0.62], np.float32) * 60
        # The land, and the air before it.
        g = read(land).astype(np.float32)
        g[..., :3] = soft(g[..., :3], 3)
        z = read(landz).astype(np.float32)
        z = z[..., 0] if z.ndim == 3 else z
        top = int(round(f * math.tan(math.radians(6.0))))
        a = g[..., 3:4]
        h = g.shape[0]
        y0 = self.up - top
        X2 = X[None, :, None]
        yy = (top - np.arange(h, dtype=np.float32) - 0.5)[:, None, None] / f
        near = np.arccos(np.clip((X2 * SUN[0] + SUN[1] + yy * SUN[2]) / np.sqrt(1 + X2 ** 2 + yy ** 2), -1, 1))
        d = z[..., None] * 1000
        air = 1 - np.exp(-np.maximum(d - 60, 0) * mist / (21000 - 11500 * np.exp(-np.degrees(near) / 9.0)))
        fog = self.band[None] * np.array([0.80, 0.80, 0.94], np.float32) * (1 + 0.55 * np.exp(-np.degrees(near) / 5.0))
        # (premultiplied)
        lit = g[..., :3] * 0.55 * (1 - air) + fog * air * a
        rows = min(h, self.up - y0)
        s[y0:y0 + rows] = s[y0:y0 + rows] * (1 - a[:rows]) + lit[:rows]
        self.pic = s
        v = View(s, self.band, down)
        self.mir, self.q = v.mir, v.q

    def sky(self, s, ang, Y, warm=1.0, lift=1.0, base=0.66, own=0.5, calm=0.0, haze=0.35, thick=1.0):
        """
        The photograph's own light, brought to the film's: as bright as the hall expects the evening to be, its own sun (which
        stood on the horizon) taken down, ours put up, and the cloud round it lit by it.
        calm 0..1: how much of the clouds is let go, so that the sky is a quiet place behind whoever stands before it.
        haze 0..1: how golden and thick the air is low over the water.
        """
        f = self.f
        s = clean(s)
        l = s @ LUM
        k = np.percentile(l[: int(self.up * 0.75)], 60)
        s = s / k * base
        l = l / k * base
        # Their sun's place: a bright core on the horizon. Bend it over softly.
        m = np.maximum(l, 1e-6)
        knee = 1.15
        over = np.maximum(m - knee, 0)
        s = s * (np.where(m > knee, knee + 0.55 * np.log1p(over / 0.55), m) / m)[..., None]
        if calm > 0:
            a = np.log(np.maximum(s, 1e-4))
            b = soft(a, self.W // 30)
            b = 0.45 * b + 0.55 * b.mean(1, keepdims=True)
            s = np.exp(a + (b - a) * calm)
        g = glow(ang)[..., None]
        # (White at the sun, gold round it: nobody sees a disc with an edge in that light.)
        d = np.degrees(ang)[..., None]
        w = np.exp(-((d / 0.80) ** 1.6))
        tint = np.array([1.0, 0.72, 0.42], np.float32) * (1 - w) + np.array([1.0, 0.92, 0.76], np.float32) * w
        s = s * (1 + own * np.minimum(g, 2.2)) + tint * g * 0.36
        # Low over the water the air is thick and golden.
        e = np.exp(-np.maximum(Y, 0) / math.tan(math.radians(4.0)))[:, None, None]
        lum = (s @ LUM)[..., None]
        if calm > 0:
            # (On a still evening it is light down there, not murky: as light as the sky a little higher up.)
            y6 = max(0, self.up - int(self.f * math.tan(math.radians(8.0))))
            lum = lum * (1 - calm) + calm * float(np.mean((s[y6:y6 + max(4, self.W // 60)] @ LUM))) * thick
        s = s * (1 - haze * e) + haze * e * lum * np.array([1.28, 0.93, 0.60], np.float32)
        return s * np.array([1 + 0.055 * warm, 1 - 0.018 * warm, 1 - 0.06 * warm], np.float32) * lift


class Sea:
    """The waves: their directions, lengths and heights are drawn once."""

    def __init__(self, n=110, wind=2.2, seed=5):
        r = np.random.default_rng(seed)
        lam = np.geomspace(17.0, 0.20, n) * np.exp(r.normal(size=n) * 0.03)
        # Across the view from the left, a little towards us, spread the wider the shorter they are.
        way = np.radians(-38 + r.normal(size=n) * (17 + 24 * np.linspace(0, 1, n)))
        k = 2 * np.pi / lam
        self.kx, self.ky = (k * np.cos(way)).astype(np.float32), (k * np.sin(way)).astype(np.float32)
        self.w = np.sqrt(9.81 * k + 7.3e-5 * k ** 3).astype(np.float32)
        self.ph = (r.random(n) * 2 * np.pi).astype(np.float32)
        # Slopes: every octave of short waves brings about as much; the long ones little.
        s = np.minimum(1.0, (lam.min() / lam) ** 0.16) * np.where(lam > 9, 0.75, 1.0) * np.exp(r.normal(size=n) * 0.15)
        total = 0.0032 + 0.0041 * wind
        s = s * np.sqrt(2 * 0.80 * total / (s ** 2).sum())
        self.sx, self.sy = (s * np.cos(way)).astype(np.float32), (s * np.sin(way)).astype(np.float32)
        self.k2 = (k ** 2).astype(np.float32)
        self.fine = 0.20 * total / 2                # what is finer still, on each axis


SEA = None


def sea(st, t, threads=4, span=None):
    """The rows under the horizon at the second t."""
    global SEA
    SEA = SEA or Sea()
    S, f, W = SEA, st.f, st.W
    y0, y1 = span or (0, st.down)
    X = ((np.arange(W, dtype=np.float32) + 0.5 - W / 2) / f)[None]
    out = np.empty((y1 - y0, W, 3), np.float32)
    lanes = np.random.default_rng(3).random((6, 4)).astype(np.float32)

    def part(a, b):
        Yd = ((np.arange(a, b, dtype=np.float32) + 0.5) / f)[:, None]          # how far down
        r = EYE / Yd                                                         # out to sea, metres
        px, py = X * r, np.broadcast_to(r, (b - a, W))
        # One point of the picture on the water: across, and along the view.
        fx, fy = r / f, r * r / (EYE * f)
        zx = np.zeros((b - a, W), np.float32)
        zy = np.zeros((b - a, W), np.float32)
        vx, vy = np.zeros((b - a, 1), np.float32), np.zeros((b - a, 1), np.float32)
        for i in range(len(S.w)):
            keep = np.exp(-0.5 * ((S.kx[i] * fx * 0.55) ** 2 + (S.ky[i] * fy * 0.55) ** 2))
            vx += 0.5 * S.sx[i] ** 2 * (1 - keep ** 2)
            vy += 0.5 * S.sy[i] ** 2 * (1 - keep ** 2)
            if keep.max() < 0.02:
                continue
            c = np.cos(S.kx[i] * px + S.ky[i] * py - S.w[i] * t + S.ph[i])
            zx += (S.sx[i] * keep) * c
            zy += (S.sy[i] * keep) * c
        # Lanes where the wind is stiller.
        q = 0.0
        for l in lanes:
            kx, ky = 0.0016 + 0.002 * l[0], 0.0035 + 0.008 * l[1]
            q = q + np.sin(px * kx + py * ky + 6.283 * l[2] + 0.01 * t) * np.exp(-0.5 * (ky * fy * 5.0) ** 2)
        q = q / 2.4
        amp = 0.80 + 0.24 * np.clip(q, -1, 1)
        zx, zy = zx * amp, zy * amp
        vx, vy = (vx + S.fine) * amp ** 2, (vy + S.fine) * amp ** 2
        # The view, from the water to the eye.
        n = 1 / np.sqrt(1 + X ** 2 + Yd ** 2)
        ex, ey, ez = -X * n, -n, Yd * n
        ex, ey, ez = (np.broadcast_to(v, zx.shape) for v in (ex, ey, ez))
        m = 1 / np.sqrt(1 + zx ** 2 + zy ** 2)
        nx, ny, nz = -zx * m, -zy * m, m
        c = ex * nx + ey * ny + ez * nz
        # Slopes that face away are hidden by those before them: what is seen leans to the eye.
        sig = np.sqrt(vy)
        c = np.maximum(0.5 * (c + np.sqrt(c * c + (0.95 * sig) ** 2)), 0.004)
        F = 0.02 + 0.98 * np.power(1 - np.minimum(c, 1), 5 * np.exp(-2.69 * sig)) / (1 + 22.7 * sig ** 1.5)
        # What the sky is where it comes from.
        rx, ry, rz = 2 * c * nx - ex, 2 * c * ny - ey, 2 * c * nz - ez
        rz = np.sqrt(rz * rz + (1.0 * sig) ** 2)
        ry = np.maximum(ry, 0.15)
        u = np.clip((rx / ry * f + W / 2) / st.q - 0.5, 0, st.mir.shape[1] - 1.001)
        v = np.clip(rz / ry * f / st.q, 0, st.mir.shape[0] - 1.001)
        iu, iv = u.astype(np.int32), v.astype(np.int32)
        gu, gv = (u - iu)[..., None], (v - iv)[..., None]
        M = st.mir
        L = (M[iv, iu] * (1 - gu) + M[iv, iu + 1] * gu) * (1 - gv) + (M[iv + 1, iu] * (1 - gu) + M[iv + 1, iu + 1] * gu) * gv
        # The sun: how much of this water stands so that it throws it at the eye.
        hx, hy, hz = SUN[0] + ex, SUN[1] + ey, SUN[2] + ez
        hn = 1 / np.sqrt(hx * hx + hy * hy + hz * hz)
        hx, hy, hz = hx * hn, hy * hn, hz * hn
        tx, ty = -hx / hz, -hy / hz
        p = np.exp(-0.5 * ((tx - zx) ** 2 / vx + (ty - zy) ** 2 / vy)) / (2 * np.pi * np.sqrt(vx * vy))
        fh = 0.02 + 0.98 * np.maximum(1 - (ex * hx + ey * hy + ez * hz), 0) ** 5
        G = p * fh / (4 * hz ** 4 * np.maximum(ez, 0.012 + 0.6 * sig))
        water = np.array([0.012, 0.030, 0.036], np.float32)
        far = 1 - np.exp(-np.maximum(r - 200, 0) / 9000)
        rgb = L * F[..., None] + water * (1 - F[..., None]) + G[..., None] * np.array([1.0, 0.70, 0.40], np.float32) * 0.115
        rgb = rgb * (1 - 0.8 * far[..., None]) + st.band[None] * np.array([0.86, 0.84, 0.92], np.float32) * 0.8 * far[..., None]
        out[a - y0:b - y0] = rgb

    step = 48
    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(lambda a: part(a, min(y1, a + step)), range(y0, y1, step)))
    return out


def tone(x, knee=2.4, top=5.0):
    """The sun and its path run up to white and no further, so whoever stands before them keeps a clean outline."""
    m = np.maximum(x.max(-1, keepdims=True), 1e-6)
    n = np.where(m > knee, knee + (top - knee) * (1 - np.exp(-(m - knee) / (4 * (top - knee)))), m)
    w = np.clip((n - knee) / (top - knee), 0, 1) * 0.55
    y = x * (n / m)
    return y * (1 - w) + n * np.array([1.0, 0.93, 0.78], np.float32) * w


def picture(v, t, threads=4):
    return np.concatenate([tone(v.pic), tone(sea(v, t, threads))])
