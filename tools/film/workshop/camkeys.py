"""camkeys.py: how exactly the page's cubic gives the film's camera back, with twenty keys a second and with sixty, and with only the keys it needs."""
import math, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools")
import numpy as np
import meta as M

def keys(ts, rt=6, rq=7):
    out, last = [], None
    for t in ts:
        e, r, u, d, f = M.basis(t)
        q = M.quat(np.stack([r, u, -d], 1))
        if last is not None and q @ last < 0: q = -q
        last = q
        v = 2 * math.degrees(math.atan(math.tan(math.radians(f) / 2) * 9 / 16))
        out.append([round(float(t), rt), *[round(float(x), 7) for x in e], *[round(float(x), rq) for x in q], round(v, 3 if rq == 5 else 4)])
    return np.array(out, np.float32).astype(float)

def pose(k, t):
    """The page's reader (camera.ts), for many moments at once."""
    T = k[:, 0]; n = len(k)
    a = np.clip(np.searchsorted(T, t, "right") - 1, 0, n - 1); b = np.minimum(a + 1, n - 1)
    p, q = np.maximum(a - 1, 0), np.minimum(a + 2, n - 1)
    h = T[b] - T[a]; f = np.where(h > 0, np.clip((t - T[a]) / np.where(h > 0, h, 1), 0, 1), 0); g = 1 - f
    wa, wb = g * g * (1 + 2 * f), f * f * (3 - 2 * f)
    wp = np.where(T[b] > T[p], f * g * g * h / np.where(T[b] > T[p], T[b] - T[p], 1), 0)
    wq = np.where(T[q] > T[a], -f * f * g * h / np.where(T[q] > T[a], T[q] - T[a], 1), 0)
    V = k[:, 1:]
    s = lambda i: np.where((V[a, 3:7] * V[i, 3:7]).sum(1) < 0, -1, 1)
    def side(i):
        v = V[i].copy(); v[:, 3:7] *= s(i)[:, None]; return v
    A, B, P, Q = V[a], side(b), side(p), side(q)
    out = wa[:, None] * A + wp[:, None] * (B - P) + wb[:, None] * B + wq[:, None] * (Q - A)
    out[:, 3:7] /= np.linalg.norm(out[:, 3:7], axis=1)[:, None]
    return out

def off(x, y):
    """How far apart two lists of poses are: points of 1920, for what is 1.5 m away (nothing in this film is often nearer) and for what is far."""
    f = 960 / (np.tan(np.radians(y[:, 7]) / 2) * 16 / 9)
    turn = 2 * np.arccos(np.clip(np.abs((x[:, 3:7] * y[:, 3:7]).sum(1)), 0, 1)) * f
    # (acos is coarse near 1: from the difference of the four numbers instead.)
    s = np.where((x[:, 3:7] * y[:, 3:7]).sum(1) < 0, -1, 1)[:, None]
    turn = 2 * np.linalg.norm(x[:, 3:7] * s - y[:, 3:7], axis=1) * f
    lens = np.abs(np.tan(np.radians(x[:, 7]) / 2) / np.tan(np.radians(y[:, 7]) / 2) - 1) * 960
    move = np.linalg.norm(x[:, :3] - y[:, :3], axis=1) * f
    return turn + lens, move / 1.5

if __name__ == "__main__":
    t0 = time.time()
    half = np.arange(-4 * 120 + 1, 160 * 120, 2) / 120            # the moments between the pictures
    k20 = keys(np.arange(-4.05, 160.0001, 0.05), 2, 5)
    k60 = keys(np.arange(-241, 9601) / 60)
    true = np.array([r[1:] for r in keys(half)])
    print(f"{len(k20)} and {len(k60)} keys, {time.time() - t0:.0f} s")
    for name, k in (("twenty", k20), ("sixty", k60)):
        far, near = off(pose(k, half), true)
        s = far + near
        i = np.argsort(-s)[:1]
        blows = np.zeros(len(half), bool)
        for ts in (46.75, 50.25, 53.75, 55.25): blows |= (half > ts - 0.1) & (half < ts + 0.8)
        print(f"{name}: at the moments between two pictures at most {s[blows].max():.3f} points off in the blows (far things {far[blows].max():.3f}), {s[~blows].max():.3f} elsewhere (at {half[~blows][np.argmax(s[~blows])]:.2f} s), mean {s.mean():.4f}")
    np.save("C:/Nerodyn/story-film/player/k60.npy", k60)
