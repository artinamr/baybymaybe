"""
FINISHING A FRAME. Cycles gives the surfaces; the air is worked out here, from
the depth, with no noise in it: every lamp's light standing in the haze, the
sun's blades coming through the roof, both stopped exactly where something
stands in front. Then exposure and a film curve.
"""
import math

import numpy as np

LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def read(path):
    """A multilayer EXR as {channel group: array (h, w, c)}."""
    import OpenImageIO as oiio

    f = oiio.ImageInput.open(path)
    if not f:
        raise RuntimeError(oiio.geterror())
    out = {}
    while True:
        s = f.spec()
        a = f.read_image(f.current_subimage(), 0, 0, s.nchannels, "float").reshape(s.height, s.width, s.nchannels)
        groups = {}
        for i, n in enumerate(s.channelnames):
            g, _, c = n.rpartition(".")
            groups.setdefault(g, []).append((("RGBAXYZV".find(c.upper()) if len(c) == 1 else 9), i))
        for g, idx in groups.items():
            out[g.split(".")[-1] if g else s.getattribute("name") or "image"] = a[:, :, [i for _, i in sorted(idx)]]
        if not f.seek_subimage(f.current_subimage() + 1, 0):
            break
    f.close()
    return out


def write(path, a, bits=8, quality=95):
    import OpenImageIO as oiio

    h, w = a.shape[:2]
    c = 1 if a.ndim == 2 else a.shape[2]
    a = a.reshape(h, w, c)
    if bits == 8:
        rng = np.random.default_rng(1)
        q = np.clip(a * 255 + rng.random(a.shape, dtype=np.float32), 0, 255).astype(np.uint8)
        s = oiio.ImageSpec(w, h, c, "uint8")
    elif bits == 16:
        q = np.clip(a * 65535 + 0.5, 0, 65535).astype(np.uint16)
        s = oiio.ImageSpec(w, h, c, "uint16")
    else:
        q = a.astype(np.float16)
        s = oiio.ImageSpec(w, h, c, "half")
        s.attribute("compression", "dwaa:60")
    if path.endswith(".jpg"):
        s.attribute("CompressionQuality", quality)
    s.attribute("oiio:ColorSpace", "sRGB")
    o = oiio.ImageOutput.create(path)
    o.open(path, s)
    o.write_image(np.ascontiguousarray(q))
    o.close()


# --------------------------------------------------------------------------
# the air
# --------------------------------------------------------------------------
class Cam:
    """The camera's rays, taken from Blender's own camera."""

    def __init__(self, cam, w, h):
        M = np.array(cam.matrix_world)
        self.o = M[:3, 3].astype(np.float32)
        self.R = M[:3, :3].astype(np.float32)
        self.w, self.h = w, h
        t = math.tan(cam.data.angle_x / 2)
        self.tx, self.ty = t, t * h / w

    def rays(self, nx, ny):
        """Directions scaled so that 1 is one metre of camera depth."""
        x = ((np.arange(nx) + 0.5) / nx * 2 - 1) * self.tx
        y = -((np.arange(ny) + 0.5) / ny * 2 - 1) * self.ty
        X, Y = np.meshgrid(x, y)
        d = np.stack([X, Y, -np.ones_like(X)], -1).astype(np.float32)
        return d @ self.R.T


CLOSE = 0.018 * 1.34 ** np.arange(17)       # how far from a lamp the air near it is cut: 1.8 cm, 2.4, 3.2 ... 2 m
NEARBY = 0.9, 2.05                          # the light nearer to a lamp than this is worked out by itself, in its own window


def _rho(P, sigma, seed, wisps):
    """How thick the air is: thinner higher up, and never quite even."""
    rho = sigma * (0.55 + 0.45 * np.exp(-np.maximum(P[..., 2], 0) / 9.0))
    if wisps:
        a = np.sin(P[..., 0] * 0.31 + 1.7 * np.sin(P[..., 2] * 0.42 + seed * 0.11) + seed * 0.17) * np.sin(P[..., 1] * 0.37 + 1.3 * np.sin(P[..., 0] * 0.23 - seed * 0.07))
        b = np.sin(P[..., 0] * 0.83 + P[..., 2] * 0.71 - seed * 0.23 + 2.1) * np.sin(P[..., 1] * 0.77 + P[..., 2] * 0.35 + 0.6)
        rho = rho * (1 + wisps * (0.65 * a + 0.35 * b))
    return rho


def _lamp(P, D, L, l, part):
    """What one lamp sends to P and on into the lens. part: "all", "far" or "by" (close to it), which together make all."""
    v = P - np.asarray(l["pos"], np.float32)
    d2 = np.sum(v * v, -1) + 0.02
    d = np.sqrt(d2)
    c = np.sum(v * np.asarray(l.get("axis", (0, 0, -1)), np.float32), -1) / d  # straight out of the shade is 1
    c0 = math.cos(math.radians(l.get("half", 56)))
    g = np.clip((c - c0) / (1 - c0) * l.get("soft", 3.0), 0, 1)
    g = g * g * (3 - 2 * g)
    # (Light heading for the lens scatters more.)
    cosv = np.sum(v * -D, -1) / (d * L)
    q = l["power"] * g * (0.75 + 0.55 * np.clip(cosv, 0, 1) ** 3) / d2
    if part != "all":
        a = np.clip((d - NEARBY[0]) / (NEARBY[1] - NEARBY[0]), 0, 1)
        a = a * a * (3 - 2 * a)
        q = q * (a if part == "far" else 1 - a)
    return q[..., None] * np.asarray(l["rgb"], np.float32)


def _read(acc, e, zz, X, Y):
    """The light up to every pixel's own depth: acc (cuts, ny, nx, 3) at the depths e, X and Y where the pixels stand on its grid."""
    n, ny, nx = acc.shape[:3]
    k0 = np.clip(np.searchsorted(e, zz.ravel(), side="right").reshape(zz.shape).astype(np.int32) - 1, 0, n - 2)
    fk = np.clip((zz - e[k0]) / (e[k0 + 1] - e[k0]), 0, 1)[..., None].astype(np.float32)
    x0 = np.clip(np.floor(X).astype(np.int32), 0, nx - 2)
    y0 = np.clip(np.floor(Y).astype(np.int32), 0, ny - 2)
    fx = np.clip(X - x0, 0, 1).astype(np.float32)[None, :, None]
    fy = np.clip(Y - y0, 0, 1).astype(np.float32)[:, None, None]
    x0 = np.broadcast_to(x0[None, :], zz.shape)
    y0 = np.broadcast_to(y0[:, None], zz.shape)
    out = 0
    for dk, wk in ((0, 1 - fk), (1, fk)):
        a = acc[k0 + dk, y0, x0] * (1 - fx) + acc[k0 + dk, y0, x0 + 1] * fx
        b = acc[k0 + dk, y0 + 1, x0] * (1 - fx) + acc[k0 + dk, y0 + 1, x0 + 1] * fx
        out = out + wk * (a * (1 - fy) + b * fy)
    return out


def _by(l, zz, cam, low, far, sigma, seed, wisps):
    """
    The light close to one lamp, on a fine grid of its own and in cuts that go with the lamp: (window, light), or None.
    (On the hall's wide grid, in cuts that stand still, the thin top of a cone fell now into a cut, now between two, as the
    camera came nearer: up to a third of full bright, another in every picture. tools/aircheck.py)
    """
    h, w = zz.shape
    r = NEARBY[1]
    p = (np.asarray(l["pos"], np.float32) - cam.o) @ cam.R           # in the camera's own axes: right, up, back
    at = -float(p[2])
    if at + r <= 0.02 or at - r >= far:
        return None
    x0, x1, y0, y1 = 0, w, 0, h
    if at - r > 0.05:
        a, b = at - r, at + r
        X = [(p[0] + s * r) / d / cam.tx * 0.5 + 0.5 for s in (-1, 1) for d in (a, b)]
        Y = [0.5 - (p[1] + s * r) / d / cam.ty * 0.5 for s in (-1, 1) for d in (a, b)]
        x0, x1 = (int(np.clip(v, 0, 1) * w) // low * low for v in (min(X), max(X) + (low + 1) / w))
        y0, y1 = (int(np.clip(v, 0, 1) * h) // low * low for v in (min(Y), max(Y) + (low + 1) / h))
        if x1 - x0 < 2 * low or y1 - y0 < 2 * low:
            return None
    e = np.unique(np.clip(np.concatenate([[at - r], at - CLOSE, [at], at + CLOSE, [at + r]]), 0, far)).astype(np.float32)
    e = e[np.concatenate([[True], np.diff(e) > 1e-3])]
    if len(e) < 2:
        return None
    nx, ny = (x1 - x0) // low, (y1 - y0) // low
    x = ((x0 + (np.arange(nx) + 0.5) * low) / w * 2 - 1) * cam.tx
    y = -((y0 + (np.arange(ny) + 0.5) * low) / h * 2 - 1) * cam.ty
    X, Y = np.meshgrid(x, y)
    D = np.stack([X, Y, -np.ones_like(X)], -1).astype(np.float32) @ cam.R.T
    L = np.linalg.norm(D, axis=-1)
    acc = np.zeros((len(e), ny, nx, 3), np.float32)
    for k in range(len(e) - 1):
        P = cam.o + D * ((e[k] + e[k + 1]) / 2)
        acc[k + 1] = acc[k] + _lamp(P, D, L, l, "by") * (_rho(P, sigma, seed, wisps) * (e[k + 1] - e[k]) * L)[..., None]
    ys, xs = slice(y0, y0 + ny * low), slice(x0, x0 + nx * low)
    X, Y = ((np.arange(n * low) + 0.5) / low - 0.5 for n in (nx, ny))
    return (ys, xs), _read(acc, e, zz[ys, xs], X, Y)


def air(rgb, z, cam, lamps=(), sun=None, sigma=0.012, ambient=(0.0, 0.0, 0.0), low=8, slices=216, far=95.0, seed=0.0, wisps=0.35, near=True):
    """
    rgb (h,w,3) linear, z (h,w) camera depth in metres.
    lamps: dicts(pos, rgb, power, half (deg, the shade's opening), soft)
    sun: dict(dir (towards the sun), rgb, power, gate(P)->0..1)
    near: the light close to a lamp is worked out by itself (_by), and only the wide, soft rest on this grid
    """
    suns = [u for u in (sun if isinstance(sun, (list, tuple)) else [sun]) if u is not None and u["power"] > 0]
    lamps = [l for l in lamps if l["power"] > 0]
    h, w = z.shape
    ny, nx = h // low, w // low
    D = cam.rays(nx, ny)  # (ny,nx,3)
    L = np.linalg.norm(D, axis=-1)
    # Slices packed near the lens, where parallax and lamps need them.
    e = np.linspace(0, 1, slices + 1, dtype=np.float32) ** 1.7 * far
    acc = np.zeros((slices + 1, ny, nx, 3), np.float32)
    amb = np.asarray(ambient, np.float32)
    for k in range(slices):
        P = cam.o + D * ((e[k] + e[k + 1]) / 2)
        S = np.broadcast_to(amb, P.shape).copy()
        for l in lamps:
            S += _lamp(P, D, L, l, "far" if near else "all")
        for u in suns:
            g = u["gate"](P)
            cosv = np.sum(np.asarray(u["dir"], np.float32) * D, -1) / L
            ph = 0.55 + 0.9 * np.clip(cosv * 0.5 + 0.5, 0, 1) ** 4
            S += (u["power"] * g * ph)[..., None] * np.asarray(u["rgb"], np.float32)
        acc[k + 1] = acc[k] + S * (_rho(P, sigma, seed, wisps) * (e[k + 1] - e[k]) * L)[..., None]
    # Read it back at every pixel's own depth.
    zz = np.clip(z, 0, far * 0.999)
    out = _read(acc, e, zz, (np.arange(w) + 0.5) / low - 0.5, (np.arange(h) + 0.5) / low - 0.5)
    if near:
        for l in lamps:
            q = _by(l, zz, cam, max(1, low // 3), far, sigma, seed, wisps)
            if q:
                out[q[0]] += q[1]
    trans = np.exp(-sigma * 0.8 * zz)[..., None]
    return rgb * trans + out


def smaller(a, w):
    """A finished picture made smaller, evenly, with its edges kept (Mitchell and Netravali's kernel, a little crisper)."""
    W = a.shape[1]
    if W <= w:
        return a
    B, C_ = 0.20, 0.40
    k = W / w
    for ax in (0, 1):
        n = a.shape[ax]
        m = int(round(n / k))
        c = (np.arange(m) + 0.5) * k - 0.5
        lo = np.floor(c - 2 * k).astype(int)
        out, tot = 0, 0
        for q in range(int(np.ceil(4 * k)) + 2):
            i = lo + q
            x = np.abs(i - c) / k
            v = np.where(x < 1, (12 - 9 * B - 6 * C_) * x ** 3 + (-18 + 12 * B + 6 * C_) * x ** 2 + 6 - 2 * B,
                         np.where(x < 2, (-B - 6 * C_) * x ** 3 + (6 * B + 30 * C_) * x ** 2 + (-12 * B - 48 * C_) * x + 8 * B + 24 * C_, 0)).astype(np.float32)
            s = [1] * a.ndim
            s[ax] = m
            v = v.reshape(s)
            out = out + np.take(a, np.clip(i, 0, n - 1), ax) * v
            tot = tot + v
        a = out / tot
    return np.clip(a, 0, 1)


def halation(rgb, amount=0.035, at=1.2, scale=1.0):
    """What a real lens does round a naked bulb, and only there."""
    h, w = rgb.shape[:2]
    # (Measured on how bright it is, not on each colour by itself: warm light would glow red.)
    y = rgb @ np.array([0.2126, 0.7152, 0.0722], rgb.dtype)
    hot = np.clip(rgb * (np.clip(y - at, 0, 12) / np.maximum(y, 1e-4))[..., None], 0, 16)
    k = 4
    s = hot[: h // k * k, : w // k * k].reshape(h // k, k, w // k, k, 3).mean((1, 3))
    acc = 0
    for r, g in ((2, 0.5), (6, 0.3), (18, 0.2)):
        r = max(1, int(round(r * scale)))
        b = s
        for _ in range(3):
            b = _box(_box(b, r, 0), r, 1)
        acc = acc + b * g
    up = np.repeat(np.repeat(acc, k, 0), k, 1)
    up = _box(_box(up, 2, 0), 2, 1)
    out = rgb.copy()
    out[: up.shape[0], : up.shape[1]] += up * amount * 4
    return out


def _box(a, r, ax):
    n = a.shape[ax]
    p = np.concatenate([np.repeat(np.take(a, [0], ax), r + 1, ax), a, np.repeat(np.take(a, [n - 1], ax), r, ax)], ax)
    c = np.cumsum(p, ax, dtype=np.float64)
    i = np.arange(n)
    return ((np.take(c, i + 2 * r + 1, ax) - np.take(c, i, ax)) / (2 * r + 1)).astype(np.float32)


# --------------------------------------------------------------------------
# the curve
# --------------------------------------------------------------------------
_IN = np.array([[0.842479062253094, 0.0784335999999992, 0.0792237451477643], [0.0423282422610123, 0.878468636469772, 0.0791661274605434], [0.0423756549057051, 0.0784336, 0.879142973793104]], np.float32)
_OUT = np.linalg.inv(_IN).astype(np.float32)


def _clean(rgb, contrast=1.0, sat=1.0, knee=0.70, top=1.9, split=None, white=0.0):
    """
    The day's curve: light goes to the picture nearly as it is, so white is white
    and indigo stays indigo; only the brightest part bends over towards white.
    `split`: the colour of the shade and the colour of the sun (what a painter
    does to white: cool where the sky lights it, warm where the sun does).
    `white`: how bright (in steps over the knee) is white at last: a long, gentle
    bend, so that a sunlit wall keeps its tiles. 0: the short one of before.
    """
    x = np.maximum(rgb, 0)
    if split is not None:
        l = (x @ LUM)[..., None]
        u = np.clip((l - split[2]) / (split[3] - split[2]), 0, 1)
        u = u * u * (3 - 2 * u)
        y = x * (np.float32(split[0]) * (1 - u) + np.float32(split[1]) * u)
        x = y * (l / np.maximum((y @ LUM)[..., None], 1e-6))
    if contrast != 1.0:
        l = np.maximum((x @ LUM)[..., None], 1e-6)
        x = x * (l / 0.30) ** (contrast - 1.0)
    m = np.maximum(x.max(-1, keepdims=True), 1e-6)
    over = np.maximum(m - knee, 0)
    room = 1.0 - knee
    if white > 0:
        o = np.minimum(over / room, white)
        n = np.where(m > knee, knee + room * o * (1 + o / (white * white)) / (1 + o), m)
    else:
        n = np.where(m > knee, knee + room * (1 - np.exp(-over / room * (1.0 / (1 + over / top)))), m)
    y = x * (n / m)
    g = 1 - 1 / (0.10 * np.maximum(m - n, 0) + 1)
    y = y * (1 - g) + n * g
    l = (y @ LUM)[..., None]
    y = np.clip(l + (y - l) * sat, 0, 1)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * np.power(np.maximum(y, 1e-8), 1 / 2.4) - 0.055)


def _red(rgb, k):
    """
    A strong, pure red (the badge of the inbox, as it comes up to its lamp) held where it still is red: film would
    bleach it to salmon. Its own colour comes down as one, so that it stays the same red; what lies over it (a
    highlight) stays as it is; and nothing that is merely warm (brass, amber, paper under a lamp) is touched.
    """
    r, o, a = rgb[..., 0], np.maximum(rgb[..., 1], rgb[..., 2]), np.maximum(rgb.min(-1), 0)
    e = np.maximum(r - o, 1e-6)
    q = np.clip((o / np.maximum(r, 1e-6) - 0.10) / 0.14, 0, 1)
    f = np.where(e > HELD, (e / HELD) ** -0.80, 1.0)
    f = 1 - k * (1 - q * q * (3 - 2 * q)) * (1 - f)
    over = np.maximum(a - 0.025 * r, 0)[..., None]           # (the light that lies on it)
    return (over + (rgb - over) * f[..., None]).astype(np.float32)


HELD = 0.50


def _amber(y, k):
    """
    Sam's tile is the one amber thing all through the film. By lamplight its edge is gold (hue 34 to 38); in the white
    hall the same light came out orange (25). A colourist's curve, on the finished colours: what is bright, full and
    orange goes up to amber, by ten degrees at most. Cream, oak in the shade, gold and the evening stay as they are.
    """
    ss = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
    mx = y.max(-1)
    c = np.maximum(mx - y.min(-1), 1e-4)
    hue = np.where(y[..., 0] >= mx, 60 * (y[..., 1] - y[..., 2]) / c, 999.0)           # (below nought it is pink)
    w = k * ss(hue, -6, 10) * ss(c / np.maximum(mx, 1e-4), 0.16, 0.44) * ss(mx, 0.80, 0.95)
    up = np.clip(34.0 - hue, 0, 10) * w / 60 * c
    return np.stack([y[..., 0], y[..., 1] + up, y[..., 2]], -1).astype(np.float32)


def film(rgb, ev=0.0, contrast=1.22, sat=1.12, toe=0.0, tint=(1, 1, 1), clean=0.0, cev=0.0, ccontrast=1.12, csat=1.08, shade=(1, 1, 1), sun=(1, 1, 1), knee=0.70, white=0.0, red=0.0, amber=0.0):
    """Linear light to a display picture (0..1, sRGB): AgX's curve, then a look; `clean` crosses over to the day's own curve."""
    if red:
        rgb = _red(rgb, red)
    e = 2.0 ** cev
    split = (shade, sun, 0.25 * e, 1.10 * e)

    def day():
        y = _clean(rgb * np.asarray(tint, np.float32) * e, ccontrast, csat, knee=knee, split=split, white=white)
        return _amber(y, amber) if amber else y

    if clean >= 1:
        return day()
    x = np.maximum(rgb * np.asarray(tint, np.float32) * 2.0 ** ev, 0) @ _IN.T
    x = np.clip(np.log2(np.maximum(x, 1e-10)), -12.47393, 4.026069)
    x = (x + 12.47393) / (4.026069 + 12.47393)
    x2 = x * x
    x4 = x2 * x2
    y = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232
    y = np.clip(y, 0, 1)
    y = y ** contrast
    l = (y @ LUM)[..., None]
    y = l + (y - l) * sat
    y = y @ _OUT.T
    y = np.clip(y, 0, 1)
    if toe:
        y = y + toe * (1 - y) ** 6
    if clean > 0:
        y = y * (1 - clean) + day() * clean
    return y


def log(rgb, ev=0.0, tint=(1, 1, 1)):
    """What the farm sends back: the curve's own input, before contrast and colour are decided (0..1)."""
    x = np.maximum(rgb * np.asarray(tint, np.float32) * 2.0 ** ev, 0) @ _IN.T
    x = np.clip(np.log2(np.maximum(x, 1e-10)), -12.47393, 4.026069)
    return (x + 12.47393) / (4.026069 + 12.47393)


def plate_gain(grade):
    return dict(ev=0.0, tint=(1, 1, 1))


NEAR, FAR = 0.7, 90.0


def surfaces(img, cam):
    """
    What the page needs to light a finished picture once more, by the reader's own hand: what everything is made
    of and which way it faces, at half the size it was drawn. Four pictures, one under the other (0..1, three
    channels each):
        1. its own matt colour (square root)           2. the colour of its shine (square root)
        3. which way it faces, in the camera's axes: right, up, towards us; each * 0.5 + 0.5 (the mean of the four
           points, so shorter where they differ)
        4. how rough it is; how near (as in depth_code, but the nearest of the four points); how far they are apart
    """
    def half(a):
        h, w = a.shape[0] // 2, a.shape[1] // 2
        return a[: h * 2, : w * 2].reshape(h, 2, w, 2, -1)

    low = {k.lower(): np.nan_to_num(v.astype(np.float32)) for k, v in img.items()}
    get = lambda *names: next(low[n] for n in names if n in low)
    mean = lambda a: half(a).mean((1, 3))
    matt, shine = get("diffuse color", "diffcol")[..., :3], get("glossy color", "glosscol")[..., :3]
    n = np.clip(get("normal")[..., :3], -1, 1) @ np.array(cam.matrix_world, np.float32)[:3, :3]      # (the world's axes into the camera's)
    z = get("depth", "z")[..., 0]
    near = half((np.log2(FAR / np.clip(z, NEAR, FAR)) / np.log2(FAR / NEAR))[..., None])
    top = near.max((1, 3))
    last = np.concatenate([mean(get("denoising roughness")[..., :1]), top, np.minimum((top - near.min((1, 3))) * 4, 1)], -1)
    return np.clip(np.concatenate([np.sqrt(np.clip(mean(matt), 0, 1)), np.sqrt(np.clip(mean(shine), 0, 1)), mean(n) * 0.5 + 0.5, last]), 0, 1)


def depth_code(z, w):
    """Depth as a picture a video can carry: 1 at NEAR, 0 at FAR, even steps in log z (the player's "log")."""
    k = z.shape[1] // w
    h = z.shape[0] // k
    a = z[: h * k, : w * k].reshape(h, k, w, k)
    a = a.min((1, 3)) * 0.5 + np.median(a.transpose(0, 2, 1, 3).reshape(h, w, k * k), -1) * 0.5 if k > 1 else z
    return np.log2(FAR / np.clip(a, NEAR, FAR)) / np.log2(FAR / NEAR)
