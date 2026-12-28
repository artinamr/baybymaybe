"""
Quick pictures without Blender: numpy + a small C rasteriser. One warm lamp
with a shadow, a cool sky, a little screen-space occlusion. For judging poses
and folds, not for the film.
"""
import ctypes
import os

import numpy as np
from PIL import Image, ImageDraw

_d = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), "c", "rast.dll"))
fp, ip = ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_int)
_d.raster.argtypes = [fp, ip, ctypes.c_int, ctypes.c_int, ctypes.c_int, fp, ip, fp, fp]
_d.raster.restype = None


def tris(f):
    f = np.asarray(f)
    if f.shape[1] == 3:
        return f.astype(np.int32)
    a, b = f[:, [0, 1, 2]], f[:, [0, 2, 3]]
    b = b[(b[:, 1] != b[:, 2])]
    return np.concatenate([a, b]).astype(np.int32)


def normals(v, t):
    n = np.zeros_like(v)
    c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    for i in range(3):
        for k in range(3):
            n[:, k] += np.bincount(t[:, i], c[:, k], len(v))
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


class Cam:
    def __init__(self, eye, at, fov=30, res=(640, 640), up=(0, 0, 1)):
        self.eye = np.array(eye, float)
        f = np.array(at, float) - self.eye
        f /= np.linalg.norm(f)
        r = np.cross(f, up)
        r /= np.linalg.norm(r)
        self.R = np.stack([r, np.cross(r, f), f])
        self.W, self.H = res
        self.k = self.W / 2 / np.tan(np.radians(fov) / 2)

    def px(self, v):
        p = (np.asarray(v, float) - self.eye) @ self.R.T
        z = np.maximum(p[:, 2], 1e-3)
        o = np.stack([self.W / 2 + p[:, 0] * self.k / z, self.H / 2 - p[:, 1] * self.k / z, np.where(p[:, 2] > 0.02, 1 / z, -1)], 1)
        return np.ascontiguousarray(o, np.float32)


def cast(cam, v, t):
    n = cam.W * cam.H
    iz, tid, b0, b1 = np.zeros(n, np.float32), np.full(n, -1, np.int32), np.zeros(n, np.float32), np.zeros(n, np.float32)
    p = cam.px(v)
    _d.raster(p.ctypes.data_as(fp), t.ctypes.data_as(ip), len(t), cam.W, cam.H, iz.ctypes.data_as(fp), tid.ctypes.data_as(ip), b0.ctypes.data_as(fp), b1.ctypes.data_as(fp))
    return p, iz, tid, b0, b1


def box_blur(a, r):
    c = np.cumsum(np.pad(a, ((r + 1, r), (0, 0)), mode="edge"), 0)
    a = (c[2 * r + 1:] - c[: -2 * r - 1]) / (2 * r + 1)
    c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r)), mode="edge"), 1)
    return (c[:, 2 * r + 1:] - c[:, : -2 * r - 1]) / (2 * r + 1)


def draw(cam, parts, lamp=(0.6, -3.2, 5.2), lampat=(0, -1.9, 1.7), bg=(0.05, 0.05, 0.06), floor=0.9, warm=(1.0, 0.80, 0.58), cool=(0.55, 0.68, 1.0), flat=False, shadow=1400, amb=0.16, key=2.6, rimdir=(-0.75, 0.35, 0.55)):
    """parts: [(verts, faces)] or [(verts, faces, colour)]."""
    vs, ts, cs, n = [], [], [], 0
    for p in parts:
        v, f = np.asarray(p[0], float), tris(p[1])
        c = p[2] if len(p) > 2 else (0.8, 0.785, 0.755)
        vs.append(v)
        ts.append(f + n)
        cs.append(np.tile(np.asarray(c, float), (len(v), 1)) if np.ndim(c) == 1 else np.asarray(c, float))
        n += len(v)
    if floor is not None:
        q = 12
        g = np.linspace(-6, 6, q + 1)
        X, Y = np.meshgrid(g + lampat[0], g + lampat[1])
        vs.append(np.stack([X.ravel(), Y.ravel(), np.full(X.size, floor)], 1))
        i, j = np.meshgrid(np.arange(q), np.arange(q), indexing="ij")
        a = (i * (q + 1) + j).ravel()
        ts.append(np.concatenate([np.stack([a, a + 1, a + q + 2], 1), np.stack([a, a + q + 2, a + q + 1], 1)]).astype(np.int32) + n)
        cs.append(np.tile([0.16, 0.13, 0.11], (X.size, 1)))
    V, T, C = np.concatenate(vs), np.concatenate(ts).astype(np.int32), np.concatenate(cs)
    T = np.ascontiguousarray(T)
    N = normals(V, T)
    p, iz, tid, b0, b1 = cast(cam, V, T)
    ok = tid >= 0
    t = T[tid[ok]]
    w = np.stack([b0[ok] * p[t[:, 0], 2], b1[ok] * p[t[:, 1], 2], (1 - b0[ok] - b1[ok]) * p[t[:, 2], 2]], 1)
    w /= w.sum(1, keepdims=True)
    P = (V[t] * w[:, :, None]).sum(1)
    if flat:
        nn = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    else:
        nn = (N[t] * w[:, :, None]).sum(1)
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    view = cam.eye - P
    view /= np.linalg.norm(view, axis=1, keepdims=True)
    back = (nn * view).sum(1) < 0
    nn[back] *= -1
    col = (C[t] * w[:, :, None]).sum(1)
    lamp = np.array(lamp, float)
    L = lamp - P
    d = np.linalg.norm(L, axis=1)
    L /= d[:, None]
    lc = Cam(lamp, lampat, 70, (shadow, shadow), up=(0, 1, 0.01))
    _, siz, _, _, _ = cast(lc, V, T)
    q = lc.px(P + nn * 0.006)
    sh = np.zeros(len(P))
    m = 0
    for dx, dy in ((0, 0), (1.5, 0.5), (-0.5, 1.5), (-1.5, -0.5), (0.5, -1.5)):
        x, y = np.clip(q[:, 0] + dx, 0, shadow - 1).astype(int), np.clip(q[:, 1] + dy, 0, shadow - 1).astype(int)
        z = siz[y * shadow + x]
        sh += (z <= q[:, 2] * 1.004)
        m += 1
    sh /= m
    I = np.clip((nn * L).sum(1), 0, 1) * sh * (3.4 / d) ** 2 * key
    rim = np.clip((nn * np.array(rimdir)).sum(1), 0, 1) ** 1.5
    sky = 0.5 + 0.5 * nn[:, 2]
    z = np.full(cam.W * cam.H, np.nan)
    z[ok] = 1 / iz[ok]
    far = np.nanmax(z) if ok.any() else 1
    Z = np.where(np.isnan(z), far, z).reshape(cam.H, cam.W)
    ao = 0
    for r, s in ((3, 0.012), (9, 0.035), (24, 0.10)):
        rr = max(2, int(r * cam.W / 640))
        ao = ao + np.clip((Z - box_blur(Z, rr)) / s, 0, 1)
    ao = np.exp(-0.55 * ao).ravel()[ok]
    out = np.zeros((cam.W * cam.H, 3)) + np.array(bg)
    warm, cool = np.array(warm), np.array(cool)
    out[ok] = col * (I[:, None] * warm * 0.95 + (amb * sky * ao)[:, None] * np.array([0.9, 0.95, 1.1]) + (0.30 * rim * ao)[:, None] * cool + amb * 0.35 * ao[:, None])
    x = np.clip(out, 0, None)
    x = x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14)
    x = np.clip(x, 0, 1) ** (1 / 2.2)
    return Image.fromarray((x.reshape(cam.H, cam.W, 3) * 255).astype(np.uint8))


def sheet(ims, cols, path, labels=None):
    w, h = ims[0].size
    r = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * w, r * h))
    for i, im in enumerate(ims):
        if labels:
            ImageDraw.Draw(im).text((6, 6), str(labels[i]), fill=(255, 210, 120))
        S.paste(im, ((i % cols) * w, (i // cols) * h))
    S.save(path)
    return path


OUT = "C:/Nerodyn/story-film/out/person/"
