"""
WHO LIES THERE, WHO FLIES PAST: names dealt so that nobody reads the same one twice in a picture. The heaps have 32 prints among 55,527 tiles: wherever fifty
of them can be read at once, five have the same name. There are 64 prints. Twice in the film one comes close enough to read them:

    python tools/deal.py storm      the storm, from picture 5288 on, when hardly a name can be read; film/data/dealt.npz, taken by storm.py (`names`)
    python tools/deal.py heap       the heap Sam's falls on, 3465 to 4163; film/data/dealt_heap.npz, taken by lost.py (`names`)
    ... check                       only says how it stands

A name changes only where nobody sees it: whoever shows so much as a letter at the moment of the change keeps theirs, and in the heap also all that can be seen
from 3666 to 3807 (pictures that were finished). About a minute each, no Blender. Run it again whenever the storm's ways, the heaps, or the camera there change.
(Needs C:/Nerodyn/story-film/out/storm_in.npz.)
"""
import collections
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import namesakes as N

np, cv2, ST, CAM = N.np, N.cv2, N.ST, N.CAM
DATA = os.path.join(HERE, "..", "film", "data")
HALF = np.array([[x, y, z] for x in (-0.36, 0.36) for y in (-0.028, 0.028) for z in (-0.25, 0.25)])
OLD = "C:/Nerodyn/story-film/farm/p3"          # the preview: its depth stands in where a picture is not drawn yet


def depths(s, f, w=480, h=270):
    """What stands in the way on a picture not drawn yet: the tiles alone, each as its own outline, the near over the far."""
    t = f / 60
    e, l, fov = (np.asarray(v, float) for v in CAM.at(t))
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r)
    B, k = np.stack([r, np.cross(r, d), d], 1), math.tan(math.radians(float(fov)) / 2)
    p, q = s.at(t)
    c = (p - e) @ B
    ok = np.flatnonzero((c[:, 2] > 0.35) & (c[:, 2] < 40) & (np.abs(c[:, 0]) < c[:, 2] * k * 1.1 + 0.5) & (np.abs(c[:, 1]) < c[:, 2] * k * 0.65 + 0.5))
    ok = ok[np.argsort(-c[ok, 2])]
    C = (N.turn(q[ok], HALF) + p[ok][:, None] - e) @ B
    z = np.full((h, w), N.FAR, np.float32)
    x, y = w / 2 * (1 + C[..., 0] / np.maximum(C[..., 2], 0.05) / k), h / 2 - w / 2 * C[..., 1] / np.maximum(C[..., 2], 0.05) / k
    P = np.stack([x, y], -1).clip(-4000, 4000).astype(np.float32)
    for i in range(len(ok)):
        cv2.fillConvexPoly(z, cv2.convexHull(P[i]).astype(np.int32), float(C[i, :, 2].max()))
    return z


def way(s, f):
    """None if the picture's own depth is there; else what comes nearest to it."""
    if os.path.exists(f"{N.PLATES}/{f:05d}.z.png"):
        return None
    if isinstance(s, ST.Storm):
        return depths(s, f)
    z = cv2.imread(f"{OLD}/{f // 2:05d}.z.png", cv2.IMREAD_UNCHANGED)
    return N.FAR * 2.0 ** (-((z if z.ndim == 2 else z[..., 0]) / 255.0) * math.log2(N.FAR / N.NEAR))


def readers(s, pics, least):
    """{picture: {tile: how tall}}"""
    return {f: {a: h for a, h, *_ in N.seen(s, f, least, way(s, f))[0]} for f in pics}


def shown(s, pics, least=4.0):
    """Every tile of which so much as a letter shows."""
    return set().union(*[{a for a, *_ in N.seen(s, f, least, way(s, f), any=True)[0]} for f in pics])


def say(R, ids, title, tall=13):
    worst = []
    for f, r in R.items():
        c = collections.Counter(int(ids[a]) for a in r)
        big = collections.Counter(int(ids[a]) for a, h in r.items() if h >= tall)
        worst.append((max(c.values(), default=0), max(big.values(), default=0), f, len(r)))
    print(title, f"{len(R)} pictures, up to {max(w[3] for w in worst)} names at once; the same one",
          ", ".join(f"{k}x in {sum(w[0] == k for w in worst)}" for k in range(2, 12) if any(w[0] == k for w in worst)),
          f"| of those {tall} points tall or more:", ", ".join(f"{k}x in {sum(w[1] == k for w in worst)}" for k in range(2, 12) if any(w[1] == k for w in worst)) or "never", flush=True)


def deal(was, R, keep, ban=(), steps=400000):
    """Everybody's print anew, but for `keep`: as different as can be from all those it is in a picture with, the larger the more."""
    who = sorted(set().union(*[set(r) for r in R.values()]) | keep)
    at = {a: i for i, a in enumerate(who)}
    n = len(who)
    print(n, "tiles whose name is read,", len(keep), "keep the one they have", flush=True)
    W = np.zeros((n, n), np.float32)
    F = sorted(R)
    for f in F:
        i = np.array([at[a] for a in R[f]], int)
        h = np.minimum(np.array([R[f][a] for a in R[f]]), 45.0)
        if len(i):
            W[np.ix_(i, i)] += np.minimum(h[:, None], h[None]) ** 2
    # (And soon after one another, a fifth of a second to a second: less.)
    for f in F:
        for g in (f + 12, f + 24, f + 48):
            if g in R and R[f] and R[g]:
                i, j = np.array([at[a] for a in R[f]], int), np.array([at[a] for a in R[g]], int)
                m = np.minimum(np.minimum(np.array(list(R[f].values())), 45)[:, None], np.minimum(np.array(list(R[g].values())), 45)[None]) ** 2 * 0.12
                W[np.ix_(i, j)] += m; W[np.ix_(j, i)] += m.T
    np.fill_diagonal(W, 0)
    rng = np.random.default_rng(11)
    pool = np.array([k for k in range(64) if k not in ban])
    col = np.array([was[a] for a in who])
    free = np.array([i for i, a in enumerate(who) if a not in keep])
    col[free] = rng.choice(pool, len(free))
    S = np.stack([W @ (col == k) for k in range(64)], 1)
    T0 = float(np.percentile(W[W > 0], 60))
    for k in range(steps):
        a = free[rng.integers(len(free))]
        b = pool[rng.integers(len(pool))]
        c = col[a]
        if b == c:
            continue
        e = S[a, b] - S[a, c]
        if e <= 0 or rng.random() < math.exp(-e / (T0 * (1 - k / steps) ** 2 + 1e-3)):
            S[:, b] += W[:, a]; S[:, c] -= W[:, a]
            col[a] = b
    now = was.copy()
    now[who] = col
    return now


class Still:
    """What lies, lies."""

    def __init__(self, p, q):
        self.p, self.q = p, q

    def at(self, t):
        return self.p, self.q


if __name__ == "__main__":
    d = np.load("C:/Nerodyn/story-film/out/storm_in.npz")
    was = np.floor(d["id"] + 0.5).astype(int)
    if "storm" in ARGS:
        FROM, TO, f = 5288, 5780, os.path.join(DATA, "dealt.npz")
        s = ST.Storm(d["p0"], d["q0"], d["id"], d["tone"])
        R = readers(s, range(FROM, TO, 3), 7.0)
        say(R, was, "as the heaps have them:")
        now = was.copy()
        if "check" in ARGS:
            z = np.load(f)
            now[z["i"]] = z["now"]
        else:
            # Whose name somebody has read keeps it; and who shows so much as a letter when the others change theirs.
            keep = set().union(*[set(r) for r in readers(s, range(5234, FROM, 3), 8.0).values()]) | shown(s, range(FROM - 10, FROM + 3, 2))
            now = deal(was, R, keep)
            i = np.flatnonzero(now != was)
            np.savez_compressed(f, i=i.astype(np.int32), was=was[i].astype(np.int8), now=now[i].astype(np.int8), at=np.float64((FROM - 0.5) / 60))
        say(R, now, "as they are dealt:     ")
    if "heap" in ARGS:
        import lost as LO

        FROM, TO, f = 3465, 4164, os.path.join(DATA, "dealt_heap.npz")
        n, k = len(LO.drifts()[0]), len(LO.heap()[0])
        s = Still(d["p0"], d["q0"])
        R = readers(s, range(FROM, TO, 4), 9.0)
        say(R, was, "as the heaps have them:", 16)
        now = was.copy()
        if "check" in ARGS:
            z = np.load(f)
            now[z["tiles"]], now[n + z["heap"]] = z["tiles_now"], z["heap_now"]
        else:
            keep = shown(s, range(FROM - 5, FROM + 3, 2)) | shown(s, range(3666, 3808, 3)) | shown(s, range(TO - 5, TO + 4, 2)) | set(range(n + k, len(was)))
            now = deal(was, R, keep, ban=(32,))          # (32, Nikau, stands by Sam's)
            i = np.flatnonzero(now != was)
            a, b = i[i < n], i[i >= n] - n
            np.savez_compressed(f, tiles=a.astype(np.int32), tiles_was=was[a].astype(np.int8), tiles_now=now[a].astype(np.int8),
                                heap=b.astype(np.int32), heap_was=was[n + b].astype(np.int8), heap_now=now[n + b].astype(np.int8), at=np.float64((FROM - 0.5) / 60), to=np.float64((TO - 0.5) / 60))
            print(len(a), "in the drifts and", len(b), "on the heap have another name from", FROM, "to", TO - 1)
        say(R, now, "as they are dealt:     ", 16)
