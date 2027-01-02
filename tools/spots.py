"""
DUST AT A STOP. What the stamp shakes loose belongs in the air while the film runs. Where it stands for seconds, a grain
close to the lens hangs there like a dead pixel. So of the ONE picture a stop stands on, the grains are taken out: each
one's place is filled with what the pictures just before and after show there, where that grain has moved on. (Real
pixels, lined up to a fraction of a point. The film on either side keeps its dust: it fades as the film comes to rest.)

    python tools/spots.py <picture> [least=2.0] [sheet=<before and after.png>]     writes film/data/spots/<picture>.npz

develop.read16 puts them in (`mend`); nothing of Blender is needed for that.
"""
import os
import sys
import time

sys.path.append(r"C:\Nerodyn\tools\pylib")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "film")]
import numpy as np

SPOTS = os.path.join(HERE, "..", "film", "data", "spots")


def mend(path, plate):
    """The plate without its grains, if this is one that has been looked through (and has the size it was looked through at)."""
    f = os.path.join(SPOTS, os.path.basename(path).split(".")[0] + ".npz")
    if not os.path.exists(f):
        return plate
    with np.load(f) as z:
        if tuple(z["size"]) != plate.shape[:2]:
            return plate
        out, a = plate.copy(), 0
        for y, x, h, w in z["at"]:
            n = h * w
            patch = z["patch"][a : a + n].reshape(h, w, 3).astype(np.float32) / 65535
            k = z["much"][a : a + n].reshape(h, w, 1).astype(np.float32) / 255
            q = out[y : y + h, x : x + w]
            out[y : y + h, x : x + w] = q + (patch - q) * k
            a += n
    return out


def grains():
    """grains(n): where the stamp's dust stands in picture n (x, y, size, in points of 2880), from the film's own sum."""
    from unittest.mock import MagicMock

    for m in ("bpy", "bmesh", "mathutils", "mathutils.noise", "openvdb"):
        sys.modules.setdefault(m, MagicMock())
    import camera
    import lib
    import presses as P

    kept = {}

    class Copies:
        def __init__(self, *a): pass
        def set(self, **k): kept.update(k)

    lib.Copies, lib.mesh_from, lib.flat = Copies, lambda *a, **k: None, lambda *a, **k: None
    press = next(v for v in vars(P).values() if isinstance(v, type) and hasattr(v, "_dust_pose"))

    class Me: pass
    me = Me()
    me.N_DUST, me.N_FALL, me.x = press.N_DUST, press.N_FALL, list(P.TM.PRESS_X)
    me.dust = press._dust_make(me, None)

    def at(n):
        t = n / 60
        press._dust_pose(me, t)
        p, z = np.asarray(kept["pos"]), np.asarray(kept["size"])[:, 0]
        e, a, fov = camera.at(t)
        e, a = np.array(e, float), np.array(a, float)
        f = (a - e) / np.linalg.norm(a - e)
        r = np.cross(f, [0, 0, 1])
        r /= np.linalg.norm(r)
        d, k = p - e, 1440 / np.tan(np.radians(fov) / 2)
        w = np.maximum(d @ f, 1e-6)
        x, y, s = 1440 + d @ r / w * k, 810 - d @ np.cross(r, f) / w * k, z / w * k
        on = (z > 0) & (d @ f > 0.3) & (x > -20) & (x < 2900) & (y > -20) & (y < 1640)
        return np.stack([x, y, s], 1)[on]

    return at


def main():
    import cv2
    import develop as D

    n = int(sys.argv[1])
    a = dict(q.split("=", 1) for q in sys.argv[2:])
    least, root = float(a.get("least", 2.0)), a.get("plates", "C:/Nerodyn/story-film/final/plates")
    import steady

    def plate(k):
        p = os.path.join(root, f"{k:05d}.jxl")
        return steady.held(p).astype(np.float32) if os.path.exists(p) else None

    at = grains()
    t0 = time.time()
    was = plate(n)
    H, W = was.shape[:2]
    here = at(n)
    rad = lambda s: 0.62 * s + 2.2
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def mask(gs, x0, y0, x1, y1, more=0.0):
        m = np.zeros((y1 - y0, x1 - x0), np.float32)
        for x, y, s in gs:
            r = rad(s) + more
            if x + r > x0 and x - r < x1 and y + r > y0 and y - r < y1:
                m = np.maximum(m, (np.hypot(xx[y0:y1, x0:x1] - x, yy[y0:y1, x0:x1] - y) <= r).astype(np.float32))
        return m

    big = sorted((g for g in here if g[2] >= least and 0 < g[0] < W and 0 < g[1] < H), key=lambda g: -g[2])
    near = {k: (plate(n + k), at(n + k)) for k in (-6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6)}
    near = {k: v for k, v in near.items() if v[0] is not None}
    print(f"{n}: {len(big)} grains of {least} points and more; {len(near)} pictures beside it, read in {time.time() - t0:.0f} s", flush=True)
    # (Only round each grain: the whole picture over and over would take minutes.)
    def whole(gs):
        m = np.zeros((H, W), np.float32)
        for g in gs:
            b = int(rad(g[2]) + 4)
            x0, x1, y0, y1 = max(0, int(g[0]) - b), min(W, int(g[0]) + b + 1), max(0, int(g[1]) - b), min(H, int(g[1]) + b + 1)
            if x1 > x0 and y1 > y0:
                m[y0:y1, x0:x1] = np.maximum(m[y0:y1, x0:x1], mask([g], x0, y0, x1, y1, 1.0))
        return m

    dots = {k: whole(v[1]) for k, v in near.items()}
    grey = lambda p: p.mean(-1).astype(np.float32)
    g0, gn = grey(was), {k: grey(v[0]) for k, v in near.items()}
    spots, out = [], was.copy()
    for x, y, s in big:
        r = rad(s)
        b = int(round(r + 5))
        cx, cy = int(round(x)), int(round(y))
        x0, x1, y0, y1 = max(0, cx - b), min(W, cx + b + 1), max(0, cy - b), min(H, cy + b + 1)
        best = None
        for half in (44, 26):
            u0, u1, v0, v1 = max(0, cx - half), min(W, cx + half + 1), max(0, cy - half), min(H, cy + half + 1)
            T, ok = g0[v0:v1, u0:u1], 1 - mask(here, u0, v0, u1, v1, 1.5)
            for k, (pic, _) in near.items():
                m = 14 + 7 * abs(k)
                U0, U1, V0, V1 = max(0, u0 - m), min(W, u1 + m), max(0, v0 - m), min(H, v1 + m)
                if U1 - U0 < u1 - u0 or V1 - V0 < v1 - v0:
                    continue
                e = cv2.matchTemplate(gn[k][V0:V1, U0:U1], T, cv2.TM_SQDIFF, mask=ok)
                j = np.unravel_index(np.argmin(np.where(np.isfinite(e), e, 1e9)), e.shape)
                M = np.float32([[1, 0, U0 + j[1]], [0, 1, V0 + j[0]]])
                try:
                    _, M = cv2.findTransformECC(T, gn[k], M, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-6), (ok * 255).astype(np.uint8), 3)
                except cv2.error:
                    pass
                if abs(M[0, 2] - U0 - j[1]) > 4 or abs(M[1, 2] - V0 - j[0]) > 4:
                    continue
                size = (u1 - u0, v1 - v0)
                there = cv2.warpAffine(dots[k][max(0, V0 - 9) : V1 + 9, max(0, U0 - 9) : U1 + 9], M - np.float32([[0, 0, max(0, U0 - 9)], [0, 0, max(0, V0 - 9)]]), size, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
                hole = mask([(x, y, s)], u0, v0, u1, v1, 3.5)
                if (there * hole).max() > 0.02:
                    continue  # (there a grain stands as well)
                P = cv2.warpAffine(pic, M, size, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
                ring = mask([(x, y, s)], u0, v0, u1, v1, 11) * ok * (there < 0.02)
                if ring.sum() < 40:
                    continue
                d = was[v0:v1, u0:u1] - P
                shift = (d * ring[..., None]).sum((0, 1)) / ring.sum()
                off = float((np.abs(d - shift).mean(-1) * ring).sum() / ring.sum())
                if best is None or off < best[0]:
                    best = off, k, P + shift, (u0, v0)
        if best is None:
            print(f"  ({x:.0f}, {y:.0f}), {s:.1f} points: nothing found to fill it with")
            continue
        off, k, P, (u0, v0) = best
        # A grain nobody can tell from what is behind it stays.
        q, p = was[y0:y1, x0:x1], P[y0 - v0 : y1 - v0, x0 - u0 : x1 - u0]
        dist = np.hypot(xx[y0:y1, x0:x1] - x, yy[y0:y1, x0:x1] - y)
        much = np.clip((r + 3 - dist) / 3, 0, 1)
        most = float((np.abs(q - p).max(-1) * (dist <= r)).max())
        if most < 0.02:
            continue
        spots.append((y0, x0, y1 - y0, x1 - x0, np.clip(p * 65535 + 0.5, 0, 65535).astype(np.uint16), (much * 255 + 0.5).astype(np.uint8)))
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] + (p - out[y0:y1, x0:x1]) * much[..., None]
        print(f"  ({x:.0f}, {y:.0f}), {s:.1f} points, {most * 100:.0f} of 100 apart: from picture {n + k}, {off * 100:.2f} off round about")
    if not spots:
        print(f"{n}: nothing to take out")
        return
    os.makedirs(SPOTS, exist_ok=True)
    np.savez_compressed(os.path.join(SPOTS, f"{n:05d}.npz"), size=np.int32([H, W]), at=np.int32([q[:4] for q in spots]),
                        patch=np.concatenate([q[4].reshape(-1, 3) for q in spots]), much=np.concatenate([q[5].reshape(-1) for q in spots]))
    print(f"{n}: {len(spots)} grains of {len(big)} taken out")
    assert np.abs(mend(f"{n:05d}.jxl", was) - out).max() < 2e-4
    if a.get("sheet"):
        t = D.when(f"{n:05d}")
        rows = []
        for y0, x0, h, w, *_ in spots[:12]:
            cy, cx = min(max(y0 + h // 2, 70), H - 70), min(max(x0 + w // 2, 150), W - 150)
            rows.append(np.concatenate([np.clip(D.develop(p[cy - 70 : cy + 70, cx - 150 : cx + 150], t), 0, 1) for p in (was, out)], 1))
        cols = [np.concatenate(rows[i::2], 0) for i in (0, 1) if rows[i::2]]
        hh = max(c.shape[0] for c in cols)
        sheet = np.concatenate([np.pad(c, ((0, hh - c.shape[0]), (0, 8), (0, 0))) for c in cols], 1)
        cv2.imwrite(a["sheet"], (sheet[..., ::-1] * 255 + 0.5).astype(np.uint8))


if __name__ == "__main__":
    main()
